"""Synthetic cohesion checks across existing Rev6 interfaces.

This matrix exercises the surrounding interfaces only. The verified archive
reference records integrity, not semantic support; no real memory, provider,
model, deployment, birth, or custody action is involved.
"""
import concurrent.futures
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills/memory-well/scripts"))
sys.path.insert(0, str(ROOT / "skills/mnemonic-membrane/scripts"))
sys.path.insert(0, str(ROOT / "skills/hippocampus-memory/scripts"))
sys.path.insert(0, str(ROOT / "skills/womb-memory/scripts"))

from memory_well.cli import evidence_reference, main as well_main
from memory_well.ingest import main as well_ingest_main
from memory_well.verify import main as well_verify_main, verify as verify_well
from membrane import digest
from recall_cycle import dispatch, run_cycle
from reconsolidate import reconsolidate
import womb_custody
if os.name == "posix":
    from index_store import apply as index_apply, atomic as index_atomic


@unittest.skipUnless(os.name == "posix", "integration writers require POSIX flock")
class Rev6CohesionMatrix(unittest.TestCase):
    def test_verified_archive_to_interpretation_with_concurrent_updates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            well = root / "memory-well"
            state = root / "well-state"
            workspace = root / "workspace"
            for fixture_path in (well, state, workspace):
                self.assertTrue(fixture_path.resolve().is_relative_to(root.resolve()))
            source_text = "I prefer morning work blocks for focused project tasks."
            timestamp = "2026-12-11T09:30:00Z"
            run_key = "conversation-wire-sweep-2026-12-11-0930"
            turns_path = well / f"{run_key}-turns.json"
            results_path = well / f"{run_key}-results.json"
            turns_path.parent.mkdir(parents=True, exist_ok=True)
            turns_path.write_text(json.dumps({"sweep_time_utc": timestamp, "turns": [{
                "role": "user", "ts": timestamp, "eseq": 1, "msg_id": "fixture-row-1",
                "chat_id": "synthetic-main", "chat_kind": "main", "text": source_text}],
                "skipped": []}), encoding="utf-8")
            results_path.write_text(json.dumps({"results": []}), encoding="utf-8")

            ingest_output = io.StringIO()
            ingest_args = ["well-ingest", "sweep", "--turns", str(turns_path),
                           "--results", str(results_path)]
            with patch.dict(os.environ, {"WELL_HOME": str(well)}), \
                    patch("sys.argv", ingest_args), contextlib.redirect_stdout(ingest_output):
                self.assertEqual(well_ingest_main(), 0)
            captured = json.loads(ingest_output.getvalue())
            self.assertEqual(captured["status"], "captured")
            self.assertEqual(captured["records"], 1)
            self.assertEqual(captured["index_status"], "current")
            self.assertEqual(captured["index_head_seq"], 1)
            seq, head = captured["head_seq"], captured["index_head_hash"]

            output = io.StringIO()
            with patch.dict(os.environ, {"WELL_HOME": str(well), "WELL_STATE": str(state)}), \
                    contextlib.redirect_stdout(output):
                self.assertEqual(well_main(["get", str(seq), "--json"]), 0)
            captured_hit = json.loads(output.getvalue())["hit"]
            captured_source = captured_hit["sources"][0]
            self.assertEqual(captured_source["source"], "wiresweep")
            self.assertEqual(captured_source["source_id"], "fixture-row-1")
            self.assertEqual(captured_source["source_seq"], 1)
            self.assertIn(str(turns_path), captured_source["source_locator"])

            output = io.StringIO()
            with patch.dict(os.environ, {"WELL_HOME": str(well), "WELL_STATE": str(state)}), \
                    contextlib.redirect_stdout(output):
                self.assertEqual(well_verify_main(), 0)
            verification = json.loads(output.getvalue())
            self.assertEqual(verification["status"], "PASS")
            status = json.loads((state / "status.json").read_text(encoding="utf-8"))
            self.assertEqual((status["verified_head_seq"], status["verified_head_hash"]), (seq, head))

            with patch.dict(os.environ, {"WELL_HOME": str(well), "WELL_STATE": str(state)}):
                reference = evidence_reference(well, seq, head)
                self.assertTrue(reference["verified"])
                self.assertEqual(reference["semantic_support"], "not_evaluated")
                self.assertNotIn(source_text, json.dumps(reference))
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(well_main(["get", str(seq), "--json"]), 0)
                retrieved = json.loads(output.getvalue())["hit"]
                self.assertEqual(retrieved["text"], source_text)
                self.assertTrue(retrieved["verified"])

            archive_before = {
                path.relative_to(well): path.read_bytes()
                for path in (turns_path, results_path, well / "ledger.jsonl",
                             well / "manifests" / f"batch-{captured['batch_id']}.json",
                             well / "manifests" / "INDEX.jsonl")
            }
            reference_row = reference["reference"]

            memory = workspace / "memory"
            memory.mkdir(parents=True)
            (workspace / ".mnemonic-membrane-enabled").touch()
            old_text = "User prefers morning work."
            new_text = "User prefers focused morning work blocks."
            index_path = memory / "index.json"
            original = {"id": "mem_002", "content": old_text, "importance": .65,
                        "timesReinforced": 4, "well_refs": [reference_row],
                        "interpretationHistory": [], "unknown_fixture_field": "preserve"}
            index_atomic(index_path, {"version": 1, "memories": [original],
                                      "unknown_index_field": {"fixture": True}})
            queue_path = memory / "pending-memories.json"
            index_atomic(queue_path, {"pending": [{"id": "mem_003", "score": .8,
                "raw_text": "Synthetic summary input for concurrent test.", "domain": "user",
                "category": "preferences", "created": "2026-12-11"}],
                "unknown_queue_field": "preserve"})
            claim = index_apply(workspace, "claim")
            commit = {"token": claim["token"], "skipped": [], "summaries": [{
                "id": "mem_003", "content": "User prefers focused morning tasks.",
                "importance": .7, "keywords": ["morning"], "well_refs": [reference_row]}]}
            rewrite = {"memory_id": "mem_002", "expected_hash": digest(old_text),
                       "content": new_text, "reason": "synthetic integration fixture"}
            start = threading.Barrier(3)

            def commit_summary():
                start.wait(timeout=10)
                with patch.dict(os.environ, {"WELL_HOME": str(well), "WELL_STATE": str(state)}):
                    return index_apply(workspace, "commit", commit)

            def reconsolidate_memory():
                start.wait(timeout=10)
                return reconsolidate(workspace, rewrite)

            with concurrent.futures.ThreadPoolExecutor(2) as pool:
                committed = pool.submit(commit_summary)
                reconsolidated = pool.submit(reconsolidate_memory)
                start.wait(timeout=10)
                self.assertEqual(committed.result(timeout=20)["status"], "committed")
                self.assertEqual(reconsolidated.result(timeout=20)["status"], "reconsolidated")

            current = json.loads(index_path.read_text(encoding="utf-8"))
            rows = {row["id"]: row for row in current["memories"]}
            interpreted = rows["mem_002"]
            self.assertEqual(interpreted["content"], new_text)
            self.assertEqual(interpreted["timesReinforced"], 4)
            self.assertEqual(interpreted["well_refs"], [reference_row])
            self.assertEqual(interpreted["interpretationHistory"][-1]["content"], old_text)
            self.assertEqual(interpreted["interpretationEvidenceStatus"], "requires_semantic_revalidation")
            self.assertEqual(interpreted["unknown_fixture_field"], "preserve")
            self.assertEqual(current["unknown_index_field"], {"fixture": True})
            self.assertEqual(rows["mem_003"]["well_refs"], [reference_row])
            self.assertEqual(json.loads(queue_path.read_text(encoding="utf-8"))["pending"], [])
            self.assertEqual(json.loads(queue_path.read_text(encoding="utf-8"))["unknown_queue_field"], "preserve")

            stale_before = index_path.read_bytes()
            self.assertEqual(reconsolidate(workspace, rewrite)["status"], "stale_interpretation")
            self.assertEqual(index_path.read_bytes(), stale_before)

            from membrane import recall
            surfaced = recall(workspace, "mem_002", .8, .7, .6, 0)
            self.assertEqual(surfaced["interpretation"], new_text)
            self.assertFalse(surfaced["new_experience"])
            self.assertFalse(surfaced["persisted"])

            reward_state = memory / "reward-state.json"
            reward_state.write_text(json.dumps({"drive": .1, "recentRewards": [],
                "recentRPE": [], "rewardHistory": {"totalRewards": 0, "byType": {}},
                "expectedReward": {"social": .5}}), encoding="utf-8")
            cycle_request = {"cycle_id": "cohesion-vta-1", "memory_id": "mem_002",
                "interpretation_hash": digest(new_text), "salience": .7, "relevance": .8,
                "arousal": .4, "responses": {"vta": {"label": "social", "intensity": .5}}}
            race = threading.Barrier(2)

            def synchronized_dispatch(ws, organ, request, spec):
                if organ == "vta":
                    race.wait(timeout=10)
                return dispatch(ws, organ, request, spec)

            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                   "WORKSPACE": str(workspace), "OPENCLAW_WORKSPACE": str(workspace),
                   "BRAIN_WORKSPACE": str(workspace), "HOME": str(root),
                   "XDG_CONFIG_HOME": str(root / "xdg/config"),
                   "XDG_CACHE_HOME": str(root / "xdg/cache"),
                   "XDG_STATE_HOME": str(root / "xdg/state")}
            reward_script = ROOT / "skills/vta-memory/scripts/log-reward.sh"

            def ordinary_reward():
                race.wait(timeout=10)
                return subprocess.run(["bash", str(reward_script), "--type", "social",
                    "--source", "synthetic-cohesion", "--intensity", ".5"], env=env,
                    capture_output=True, text=True, timeout=20, check=True)

            with patch.dict(os.environ, env, clear=True):
                with concurrent.futures.ThreadPoolExecutor(2) as pool:
                    ordinary = pool.submit(ordinary_reward)
                    recalled = pool.submit(run_cycle, workspace, cycle_request, synchronized_dispatch)
                    reward_result = ordinary.result(timeout=30)
                    cycle_result = recalled.result(timeout=30)
            self.assertEqual(cycle_result["status"], "completed")
            self.assertEqual(cycle_result["organs"]["vta"]["status"], "applied")
            self.assertIn("Reward logged!", reward_result.stdout)
            before_replay = reward_state.read_bytes()
            replay = run_cycle(workspace, cycle_request, synchronized_dispatch)
            self.assertTrue(replay["existing_receipt"])
            self.assertEqual(reward_state.read_bytes(), before_replay)
            reward = json.loads(reward_state.read_text(encoding="utf-8"))
            self.assertEqual(reward["rewardHistory"]["totalRewards"], 1)
            self.assertEqual(len(reward["recentRPE"]), 1)
            self.assertEqual(len(reward["recallResponses"]), 1)
            self.assertEqual(json.loads(index_path.read_text(encoding="utf-8"))["memories"][0]["timesReinforced"], 4)

            for relative, original_bytes in archive_before.items():
                self.assertEqual((well / relative).read_bytes(), original_bytes)
            with patch.dict(os.environ, {"WELL_HOME": str(well), "WELL_STATE": str(state)}):
                self.assertTrue(evidence_reference(well, seq, head)["verified"])

            ledger = well / "ledger.jsonl"
            corrupted = ledger.read_text(encoding="utf-8").replace(source_text, "altered source text")
            ledger.write_text(corrupted, encoding="utf-8")
            self.assertEqual(evidence_reference(well, seq, head)["status"], "citation_mismatch")
            self.assertEqual(verify_well(well, sample_size=0)["status"], "FAIL")
            index_atomic(queue_path, {"pending": [{"id": "mem_004", "score": .8,
                "raw_text": "Second synthetic summary input for corrupted evidence.",
                "domain": "user", "category": "preferences", "created": "2026-12-11"}]})
            bad_claim = index_apply(workspace, "claim")
            bad_commit = {"token": bad_claim["token"], "skipped": [], "summaries": [{
                "id": "mem_004", "content": "User prefers evening work.",
                "importance": .6, "keywords": [], "well_refs": [reference_row]}]}
            before_rejection = index_path.read_bytes(), queue_path.read_bytes()
            with patch.dict(os.environ, {"WELL_HOME": str(well), "WELL_STATE": str(state)}), \
                    self.assertRaisesRegex(ValueError, "unverified citation"):
                index_apply(workspace, "commit", bad_commit)
            self.assertEqual((index_path.read_bytes(), queue_path.read_bytes()), before_rejection)
            self.assertEqual([row["id"] for row in json.loads(queue_path.read_text())["pending"]], ["mem_004"])

    def test_disabled_cycle_does_not_create_receipt_or_mutate_state(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp)
            memory = workspace / "memory"
            memory.mkdir()
            index = memory / "index.json"
            index.write_text(json.dumps({"memories": [{"id": "mem_002", "content": "fixture"}]}),
                             encoding="utf-8")
            before = index.read_bytes()
            request = {"cycle_id": "disabled", "memory_id": "mem_002",
                "interpretation_hash": digest("fixture"), "salience": .5, "relevance": .5,
                "arousal": .5, "responses": {"vta": {"label": "social", "intensity": .5}}}
            with self.assertRaisesRegex(ValueError, "not enabled"):
                run_cycle(workspace, request)
            self.assertEqual(index.read_bytes(), before)
            self.assertFalse((workspace / "run").exists())


class SyntheticAuthorityMatrix(unittest.TestCase):
    def test_foreign_authority_metadata_never_confers_runtime_or_custody(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            memory = root / "memory"
            births = memory / "womb-births"
            births.mkdir(parents=True)
            original = births / "original.pt"
            candidate = root / "candidate.pt"
            original.write_bytes(b"synthetic checkpoint")
            candidate.write_bytes(original.read_bytes())
            expected = hashlib.sha256(original.read_bytes()).hexdigest()
            (memory / "womb-state.json").write_text(json.dumps({
                "gestations": [{"id": "fixture-child", "state": "shadow"}],
                "lineages": {"fixture-child": {"head": "fixture-child", "head_hash": expected}}}),
                encoding="utf-8")
            (births / "fixture-child.certificate.json").write_text(json.dumps({
                "gestation_id": "fixture-child", "type": "birth",
                "birth_kind": "fraternal_founder", "registered_state": "shadow",
                "child_ckpt_hash": expected, "approved": True,
                "runtime_authorized": True, "host_id": "foreign-fixture-host"}), encoding="utf-8")
            (births / "fixture-child.birth-record.json").write_text(json.dumps({
                "gestation_id": "fixture-child", "status": "completed",
                "artifact": str(original), "custody_granted": True}), encoding="utf-8")
            before = {path.relative_to(memory): path.read_bytes()
                      for path in memory.rglob("*") if path.is_file()}
            result = womb_custody.verify(memory, "fixture-child", candidate)
            self.assertTrue(result["candidate_integrity_verified"])
            self.assertFalse(result["runtime_authorized"])
            self.assertFalse(result["custody_transferred"])
            self.assertFalse(result["isolation_verified"])
            self.assertEqual(before, {path.relative_to(memory): path.read_bytes()
                                      for path in memory.rglob("*") if path.is_file()})
