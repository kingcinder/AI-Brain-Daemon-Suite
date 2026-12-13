"""Exercise index transactions only in temporary workspaces."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/hippocampus-memory/scripts"
sys.path.insert(0, str(SCRIPTS))
if os.name == "posix":
    import index_store as store


@unittest.skipUnless(os.name == "posix", "requires Linux flock")
class IndexTransactions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = dict(os.environ, WORKSPACE=str(self.root), HOME=str(self.root))
        self.index = self.root / "memory/index.json"
        self.queue = self.index.with_name("pending-memories.json")
        self.index.parent.mkdir()
        store.apply(self.root, "init")
        self.original = {"id": "mem_002", "content": "prior", "importance": .8,
                         "well_refs": [{"seq": 7}], "interpretationHistory": [{"version": 1}]}
        store.atomic(self.index, {"memories": [self.original], "extra": 42})
        self.items = [dict(id=f"mem_{i:03}", score=.6, raw_text="a long synthetic signal " + str(i),
                           domain="user", category="facts", created="2026-12-10") for i in (3, 4)]
        store.atomic(self.queue, {"pending": self.items, "extra": "keep"})

    def command(self, action, data=None):
        result = subprocess.run([sys.executable, str(SCRIPTS / "index_store.py"), action],
                                input=json.dumps(data), text=True, capture_output=True,
                                timeout=15, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def request(self):
        claim = store.apply(self.root, "claim", size=1)
        return {"token": claim["token"], "skipped": [], "summaries": [
            dict(id="mem_003", content="User prefers local storage", importance=.75, keywords=[])]}

    def test_concurrent_and_replayed_commits(self):
        request = self.request()
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda _: self.command("commit", request), range(4)))
        self.assertEqual(sum(row["status"] == "committed" for row in results), 1)
        current = json.loads(self.index.read_text())
        self.assertEqual([row["id"] for row in current["memories"]], ["mem_002", "mem_003"])
        self.assertEqual(current["memories"][0], self.original)
        self.assertEqual(current["extra"], 42)
        self.assertEqual(json.loads(self.queue.read_text()), {"pending": self.items[1:], "extra": "keep"})
        with self.assertRaises(ValueError):
            store.apply(self.root, "commit", {**request, "summaries": []})

    def test_interrupted_ack(self):
        request = self.request()
        with patch.object(store, "acknowledge", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                store.apply(self.root, "commit", request)
        saved = self.index.read_bytes()
        self.assertEqual(json.loads(self.queue.read_text())["pending"], self.items)
        self.assertEqual(self.command("commit", request)["status"], "already_committed")
        self.assertEqual(self.index.read_bytes(), saved)
        self.assertEqual(json.loads(self.queue.read_text())["pending"], self.items[1:])

    def test_batch_accounting_commits_skips_and_retains_filtered_sources(self):
        pending = json.loads(self.queue.read_text())
        filtered = dict(id="mem_005", score=.9, raw_text="HEARTBEAT_OK", domain="user",
                        category="facts", created="2026-12-10")
        pending["pending"].append(filtered)
        store.atomic(self.queue, pending)

        claim = self.command("claim")
        self.assertEqual([row["id"] for row in claim["signals"]], ["mem_003", "mem_004"])
        request = {"token": claim["token"], "skipped": ["mem_004"], "summaries": [
            dict(id="mem_003", content="User prefers local storage", importance=.75, keywords=[])]}
        result = self.command("commit", request)
        self.assertEqual(result, {"status": "committed", "added": 1, "skipped": 1})

        saved_index = json.loads(self.index.read_text())
        self.assertEqual([row["id"] for row in saved_index["memories"]], ["mem_002", "mem_003"])
        self.assertEqual(saved_index["lastSummaryCommit"]["added"], 1)
        self.assertEqual(saved_index["lastSummaryCommit"]["skipped"], 1)
        saved_queue = json.loads(self.queue.read_text())
        self.assertEqual(saved_queue["pending"], [filtered])
        self.assertNotIn("summary_claim", saved_queue)
        self.assertEqual(saved_queue["extra"], "keep")

    def test_failed_commit_and_bad_input(self):
        request = self.request()
        before = self.index.read_bytes(), self.queue.read_bytes()
        with patch.object(store.os, "replace", side_effect=PermissionError()):
            with self.assertRaises(PermissionError):
                store.apply(self.root, "commit", request)
        for bad in ({"skipped": ["mem_003"]}, {"token": "obsolete"}, {"summaries": []}):
            with self.assertRaises(ValueError):
                store.apply(self.root, "commit", {**request, **bad})
        self.assertEqual((self.index.read_bytes(), self.queue.read_bytes()), before)
        self.assertEqual(list(self.index.parent.glob(".*")), [])

    def test_unverified_citation_cannot_acknowledge(self):
        request = self.request()
        request["summaries"][0]["well_refs"] = [{"seq": 1, "hash": "0" * 64}]
        before = self.queue.read_bytes()
        with patch.dict(os.environ, {"WELL_HOME": str(self.root / "absent")}):
            with self.assertRaises(ValueError):
                store.apply(self.root, "commit", request)
        self.assertEqual(self.queue.read_bytes(), before)

    def test_reconsolidation_and_summary_preserve_both_effects(self):
        (self.root / ".mnemonic-membrane-enabled").touch()
        path = SCRIPTS.parents[1] / "mnemonic-membrane/scripts/reconsolidate.py"
        request = self.request()
        edit = dict(memory_id="mem_002", expected_hash=hashlib.sha256(b"prior").hexdigest(),
                    content="updated", reason="fixture")
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            future = pool.submit(self.command, "commit", request)
            proc = subprocess.run([sys.executable, str(path), "--workspace", str(self.root)],
                                  env=self.env, input=json.dumps(edit), text=True,
                                  timeout=15, capture_output=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(future.result()["status"], "committed")
        first, second = self.command("snapshot")["index"]["memories"]
        self.assertEqual(first["content"], "updated")
        self.assertEqual(first["interpretationHistory"][-1]["content"], "prior")
        self.assertEqual(first["well_refs"], self.original["well_refs"])
        self.assertEqual(second["id"], "mem_003")

    def test_adjustment_rejects_stale_snapshot(self):
        store.apply(self.root, "init")
        snapshot = self.command("snapshot")
        change = {"expected_hash": snapshot["expected_hash"], "changes": [
            {"id": "mem_002", "importance": .9, "reinforce": True}]}
        self.command("adjust", change)
        with self.assertRaises(ValueError):
            store.apply(self.root, "adjust", change)
        row = json.loads(self.index.read_text())["memories"][0]
        self.assertEqual(row["timesReinforced"], 2)
        self.assertEqual(row["well_refs"], self.original["well_refs"])

    def test_shell_claim_survives_decay_and_consult(self):
        def run(name):
            return subprocess.run(["bash", str(SCRIPTS / name)], env=self.env,
                                  capture_output=True, text=True, check=True, timeout=20).stdout
        batch = json.loads(run("summarize-pending.sh").splitlines()[0])
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            list(pool.map(run, ["decay.sh", "load-core.sh"]))
        self.assertEqual(batch, self.command("claim"))
        current = self.command("snapshot")["index"]
        self.assertIn("lastConsultedAt", current)
        self.assertIn("decayLastRun", current)
        self.assertEqual(current["memories"][0], self.original)

    def test_encoding_preserves_claim_and_allocates_after_backlog(self):
        claim = self.command("claim")
        corpus = self.root / "corpus"
        corpus.mkdir()
        row = {"type": "message", "id": "test", "timestamp": "2026-12-10T12:00:00Z",
               "message": {"role": "user", "content": "I prefer working on this project in the morning."}}
        (corpus / "fixture.jsonl").write_text(json.dumps(row) + "\n")
        result = subprocess.run(["bash", str(SCRIPTS / "encode-pipeline.sh"), "--no-spawn"],
                                env={**self.env, "TRANSCRIPT_DIR": str(corpus)},
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(claim, self.command("claim"))
        state = json.loads(self.queue.read_text())
        self.assertEqual([item["id"] for item in state["pending"]],
                         ["mem_003", "mem_004", "mem_005"], result.stdout)
        self.assertEqual(state["extra"], "keep")
        self.assertEqual(self.command("snapshot")["index"]["lastProcessedTimestamp"], row["timestamp"])

    def test_encoding_recovers_after_pending_publish_before_index_watermark(self):
        import shlex
        import shutil

        claim = self.command("claim")
        index_before = self.index.read_bytes()
        corpus = self.root / "corpus"
        corpus.mkdir()
        row = {"type": "message", "id": "recover", "timestamp": "2026-12-11T09:30:00Z",
               "message": {"role": "user", "content": "I prefer recovering interrupted fixture batches."}}
        (corpus / "fixture.jsonl").write_text(json.dumps(row) + "\n")

        fault_dir = self.root / "fault-site"
        fault_dir.mkdir()
        pending_published = fault_dir / "pending-published"
        crash_injected = fault_dir / "crash-injected"
        (fault_dir / "sitecustomize.py").write_text("""
import os
from pathlib import Path
import index_store

if os.environ.get("HIPPO_FIXTURE_CRASH") == "after_pending_publish":
    pending = Path(os.environ["HIPPO_FIXTURE_PENDING_PATH"]).resolve()
    index = Path(os.environ["HIPPO_FIXTURE_INDEX_PATH"]).resolve()
    published = Path(os.environ["HIPPO_FIXTURE_PENDING_MARKER"])
    crashed = Path(os.environ["HIPPO_FIXTURE_CRASH_MARKER"])
    real_atomic = index_store.atomic

    def atomic(path, value):
        path = Path(path).resolve()
        if path == pending:
            result = real_atomic(path, value)
            published.touch()
            return result
        if path == index and published.exists() and not crashed.exists():
            crashed.touch()
            os._exit(79)
        return real_atomic(path, value)

    index_store.atomic = atomic
""", encoding="utf-8")

        python3 = shutil.which("python3")
        self.assertIsNotNone(python3)
        wrapper_dir = self.root / "bin"
        wrapper_dir.mkdir()
        temp_dir = self.root / "tmp"
        temp_dir.mkdir()
        wrapper = wrapper_dir / "python3"
        wrapper.write_text(
            "#!/bin/sh\n"
            f"if [ \"$1\" = \"-\" ] && [ \"$2\" = {shlex.quote(str(SCRIPTS))} ]; then\n"
            "  export HIPPO_FIXTURE_CRASH=after_pending_publish\n"
            "fi\n"
            f"exec {shlex.quote(python3)} \"$@\"\n",
            encoding="utf-8")
        wrapper.chmod(0o755)
        env = {
            key: value for key, value in self.env.items()
            if not any(secret in key.upper()
                       for secret in ("API_KEY", "TOKEN", "SECRET", "CREDENTIAL", "PASSWORD"))
        }
        env.update({
            "HOME": str(self.root),
            "WORKSPACE": str(self.root),
            "BRAIN_WORKSPACE": str(self.root),
            "OPENCLAW_WORKSPACE": str(self.root),
            "TMPDIR": str(temp_dir),
            "XDG_CONFIG_HOME": str(self.root / "xdg-config"),
            "XDG_CACHE_HOME": str(self.root / "xdg-cache"),
            "XDG_DATA_HOME": str(self.root / "xdg-data"),
            "PATH": str(wrapper_dir) + os.pathsep + self.env["PATH"],
            "PYTHONPATH": str(fault_dir) + os.pathsep + str(SCRIPTS),
            "TRANSCRIPT_DIR": str(corpus),
            "HIPPO_FIXTURE_PENDING_PATH": str(self.queue),
            "HIPPO_FIXTURE_INDEX_PATH": str(self.index),
            "HIPPO_FIXTURE_PENDING_MARKER": str(pending_published),
            "HIPPO_FIXTURE_CRASH_MARKER": str(crash_injected),
        })

        interrupted = subprocess.run(["bash", str(SCRIPTS / "encode-pipeline.sh"), "--no-spawn"],
                                     env=env, capture_output=True, text=True, timeout=20)
        self.assertEqual(interrupted.returncode, 79, interrupted.stdout + interrupted.stderr)
        self.assertTrue(pending_published.exists())
        self.assertTrue(crash_injected.exists())
        self.assertEqual(self.index.read_bytes(), index_before)
        after_interruption = json.loads(self.queue.read_text())
        self.assertEqual([item["id"] for item in after_interruption["pending"]],
                         ["mem_003", "mem_004", "mem_005"])
        self.assertEqual(after_interruption["pending"][-1]["raw_text"], row["message"]["content"])
        self.assertEqual(after_interruption["summary_claim"]["token"], claim["token"])
        self.assertEqual(list(self.index.parent.glob(".pending-memories.json.*")), [])
        self.assertEqual(list(self.index.parent.glob(".index.json.*")), [])

        resumed = subprocess.run(["bash", str(SCRIPTS / "encode-pipeline.sh"), "--no-spawn"],
                                 env={**env, "PATH": self.env["PATH"],
                                      "PYTHONPATH": "", "TRANSCRIPT_DIR": str(corpus)},
                                 capture_output=True, text=True, timeout=20)
        self.assertEqual(resumed.returncode, 0, resumed.stdout + resumed.stderr)
        recovered = json.loads(self.queue.read_text())
        self.assertEqual([item["id"] for item in recovered["pending"]],
                         ["mem_003", "mem_004", "mem_005"])
        self.assertEqual(len({item["id"] for item in recovered["pending"]}), 3)
        self.assertEqual(self.command("claim"), claim)
        self.assertEqual(self.command("snapshot")["index"]["lastProcessedTimestamp"], row["timestamp"])
        self.assertEqual(list(self.index.parent.glob(".pending-memories.json.*")), [])
