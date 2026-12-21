import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
import contextlib
import hashlib
import io
import os

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "skills/memory-well/scripts"))
from memory_well import ingest as ingest_module
from memory_well.canonical import canonical_bytes
from memory_well.cli import main as well_main, reindex
from memory_well.ingest import (capture_sweep, plan_speaker_repair,
    repair_speaker_labels, _speaker, main as ingest_main)
from memory_well.ledger import WellStore, make_record, whole_run_lock
from memory_well.verify import verify, main as verify_main


class CanonicalTests(unittest.TestCase):
    def test_sha256_v1_exact_escapes_and_unicode(self):
        value = {"é": "line\nquote\"slash\\", "a": [0, True, None]}
        self.assertEqual(canonical_bytes(value),
                         b'{"a":[0,true,null],"\xc3\xa9":"line\\u000aquote\\\"slash\\\\"}')

    def test_float_rejected(self):
        with self.assertRaises(ValueError):
            canonical_bytes({"x": 1.5})


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name) / "well"
        self.store = WellStore(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_append_chain_gap_first_and_reindex(self):
        batch_id = "b20261208T120000Z-corpus-001"
        record = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user", text="hello",
            fidelity="transcript", source="corpus", source_id=None, source_seq=1,
            source_locator="corpus.jsonl:1", batch_id=batch_id)
        manifest = self.store.append_batch(batch_id=batch_id, source="corpus", records=[record],
            gaps=[{"kind": "missing_span", "chat_id": "main", "chat_kind": "main",
                "bounds": {"ts_from": "2026-12-08T11:00:00Z", "ts_to": None,
                    "eseq_from": None, "eseq_to": None, "msg_ids": []},
                "expected_count": 1, "reason": "fixture gap", "evidence_locator": "fixture",
                "linked_seqs": [], "discovered_by": batch_id,
                "discovered_at": "2026-12-08T12:00:00Z", "status": "open", "filled_by": []}])
        self.store.append_batch(batch_id=batch_id, source="corpus", records=[record])
        rows = list(self.store.records())
        self.assertEqual([r["seq"] for r in rows], [1])
        self.assertEqual(rows[0]["prev_hash"], "0" * 64)
        with (self.root / "gaps.jsonl").open(encoding="utf-8") as gaps:
            self.assertEqual(sum(1 for _ in gaps), 1)
        result = verify(self.root, sample_size=0)
        self.assertEqual(result["status"], "PASS", result["failures"])
        count, head = reindex(self.root)
        self.assertEqual((count, head), (1, rows[0]["hash"]))
        self.assertEqual(json.loads((self.root / "manifests" / f"batch-{batch_id}.json").read_text()), manifest)
        output = io.StringIO()
        with patch.dict(os.environ, {"WELL_HOME": str(self.root)}), contextlib.redirect_stdout(output):
            self.assertEqual(well_main(["quote", "hello", "--full", "--json"]), 0)
        response = json.loads(output.getvalue())
        self.assertEqual(response["count_total"], 1)
        self.assertEqual(response["hits"][0]["text"], "hello")
        self.assertFalse(response["hits"][0]["verified"])

    def test_default_verification_state_matches(self):
        from memory_well.cli import _verification_gate
        state = self.root / "state"
        state.mkdir(exist_ok=True)
        seq, head = self.store.head()
        (state / "status.json").write_text(json.dumps({
            "last_status": "PASS", "verified_head_seq": seq,
            "verified_head_hash": head}), encoding="utf-8")
        with patch.dict(os.environ, {"WELL_HOME": str(self.root)}):
            os.environ.pop("WELL_STATE", None)
            self.assertTrue(_verification_gate(self.root, seq))
            os.environ["WELL_STATE"] = str(self.root / "missing")
            self.assertFalse(_verification_gate(self.root, seq))

    def test_whitespace_tamper_fails_verifier(self):
        batch_id = "b20261208T120000Z-corpus-001"
        record = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user", text="hello",
            fidelity="transcript", source="corpus", source_id=None, source_seq=1,
            source_locator="corpus.jsonl:1", batch_id=batch_id)
        self.store.append_batch(batch_id=batch_id, source="corpus", records=[record])
        ledger = self.root / "ledger.jsonl"
        ledger.write_bytes(ledger.read_bytes().replace(b'{', b'{ ', 1))
        self.assertEqual(verify(self.root, sample_size=0)["status"], "FAIL")

    def test_missing_source_role_stays_raw_none_and_repair_rehashes_chain(self):
        self.assertEqual(_speaker(None), ("system", None))
        source = self.root / "wire.json"
        source.write_text(json.dumps({"skipped": [{"text": "fixture"}],
                                      "turns": [{"text": "next", "role": "system"}]}), encoding="utf-8")
        batch_one = "b20261208T120000Z-wiresweep-001"
        row = make_record(ts_raw=None, chat_id="main", chat_kind="main",
            speaker="system", speaker_raw="unknown", text="fixture", fidelity="transcript",
            source="wiresweep", source_id=None, source_seq=None,
            source_locator=f"{source}#/skipped/0", batch_id=batch_one)
        self.store.append_batch(batch_id=batch_one, source="wiresweep", records=[row],
            input_counts={"items_seen": 1, "turns_extracted": 1, "skipped_per_item": 1,
                          "skipped_aggregate": 0})
        batch_two = "b20261208T120100Z-wiresweep-001"
        following = make_record(ts_raw=None, chat_id="main", chat_kind="main",
            speaker="system", speaker_raw="system", text="next", fidelity="transcript",
            source="wiresweep", source_id=None, source_seq=None,
            source_locator=f"{source}#/turns/0", batch_id=batch_two)
        self.store.append_batch(batch_id=batch_two, source="wiresweep", records=[following])
        old_tail = self.store.head()[1]
        result = repair_speaker_labels(self.root, {1})
        repaired = list(self.store.records())
        self.assertEqual(result["repaired"], 1)
        self.assertIsNone(repaired[0]["speaker_raw"])
        self.assertNotEqual(old_tail, self.store.head()[1])
        self.store.gaps.touch()
        result = verify(self.root, sample_size=2)
        self.assertEqual(result["status"], "PASS", result)

    def test_sweep_aggregate_gap_uses_single_eseq_as_bound(self):
        turns_path = self.root / "conversation-wire-sweep-2026-12-08-1200-turns.json"
        results_path = self.root / "conversation-wire-sweep-2026-12-08-1200-results.json"
        turns_path.write_text(json.dumps({"turns": [], "skipped": [{"eseq": 430811}]}),
                              encoding="utf-8")
        results_path.write_text(json.dumps({"results": []}), encoding="utf-8")
        self.store.ledger.touch()

        result = capture_sweep(self.root, turns_path, results_path)

        self.assertEqual(result["gaps"], 1)
        gap = json.loads((self.root / "gaps.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(gap["bounds"]["eseq_from"], 430811)
        self.assertEqual(gap["bounds"]["eseq_to"], 430811)
        verification = verify(self.root, sample_size=0)
        self.assertEqual(verification["status"], "PASS", verification)

    def test_sensitive_quote_never_returns_credential_text(self):
        batch_id = "b20261208T120000Z-corpus-001"
        secret = "password=do-not-print-this"
        record = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user", text=secret,
            fidelity="transcript", source="corpus", source_id=None, source_seq=1,
            source_locator="corpus.jsonl:1", batch_id=batch_id)
        self.assertTrue(record["sensitive"])
        self.store.append_batch(batch_id=batch_id, source="corpus", records=[record])
        reindex(self.root)

        output = io.StringIO()
        with patch.dict(os.environ, {"WELL_HOME": str(self.root)}), contextlib.redirect_stdout(output):
            self.assertEqual(well_main(["quote", "password", "--full", "--json"]), 0)
        response = json.loads(output.getvalue())
        hit = response["hits"][0]
        self.assertTrue(hit["sensitive"])
        self.assertTrue(hit["text_redacted"])
        self.assertNotIn(secret, output.getvalue())
        self.assertEqual(hit["text"], "[REDACTED: sensitive record]")

    def test_capture_sweep_preserves_nontext_turn_type(self):
        turns_path = self.root / "conversation-wire-sweep-2026-12-08-1200-turns.json"
        results_path = self.root / "conversation-wire-sweep-2026-12-08-1200-results.json"
        turns_path.write_text(json.dumps({"turns": [{"role": "user", "ts": "2026-12-08T12:00:00Z",
            "eseq": 430812, "content": [{"type": "image"}]}], "skipped": []}), encoding="utf-8")
        results_path.write_text(json.dumps({"results": []}), encoding="utf-8")

        result = capture_sweep(self.root, turns_path, results_path)

        self.assertEqual(result["records"], 1)
        row = list(self.store.records())[0]
        self.assertEqual(row["text"], "")
        self.assertEqual(row["record_type"], "nontext:image")
        self.assertEqual(row["sources"][0]["source_locator"], f"{turns_path}#/turns/0")
        reindex(self.root)
        output = io.StringIO()
        with patch.dict(os.environ, {"WELL_HOME": str(self.root)}), contextlib.redirect_stdout(output):
            self.assertEqual(well_main(["get", "1", "--json"]), 0)
        hit = json.loads(output.getvalue())["hit"]
        self.assertEqual(hit["text"], "")
        self.assertEqual(hit["record_type"], "nontext:image")
        verification = verify(self.root, sample_size=1)
        self.assertEqual(verification["status"], "PASS", verification)

    def test_sweep_cli_recovers_index_after_committed_capture(self):
        turns = self.root / "conversation-wire-sweep-2026-12-08-1200-turns.json"
        results = self.root / "conversation-wire-sweep-2026-12-08-1200-results.json"
        turns.write_text(json.dumps({"turns": [{"role": "user",
            "ts": "2026-12-08T12:00:00Z", "eseq": 1,
            "text": "fixture retrieval"}]}), encoding="utf-8")
        results.write_text(json.dumps({"results": []}), encoding="utf-8")
        args = ["well-ingest", "sweep", "--turns", str(turns), "--results", str(results)]
        with patch.dict(os.environ, {"WELL_HOME": str(self.root)}), patch("sys.argv", args):
            output = io.StringIO()
            with contextlib.redirect_stdout(output), patch("memory_well.cli.reindex", side_effect=OSError("fixture")):
                self.assertEqual(ingest_main(), 4)
            self.assertEqual(json.loads(output.getvalue())["index_status"], "refresh_pending")
            before = self.store.head()
            self.assertEqual(before[0], 1)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(ingest_main(), 0)
            result = json.loads(output.getvalue())
            self.assertEqual(result["status"], "already_captured")
            self.assertEqual(result["index_status"], "current")
            self.assertEqual(self.store.head(), before)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(well_main(["quote", "fixture", "--json"]), 0)
            self.assertEqual(json.loads(output.getvalue())["count_total"], 1)

    def test_capture_receipt_recovered_without_renewing_timestamp(self):
        import datetime as dt
        from memory_well.capture_health import assess
        turns = self.root / "conversation-wire-sweep-2026-12-08-1200-turns.json"
        results = self.root / "conversation-wire-sweep-2026-12-08-1200-results.json"
        turns.write_text(json.dumps({"turns": [{"role": "user",
            "ts": "2026-12-08T12:00:00Z", "eseq": 1,
            "text": "fixture"}]}), encoding="utf-8")
        results.write_text(json.dumps({"results": []}), encoding="utf-8")
        with patch("memory_well.ingest._publish_capture_status", side_effect=OSError("fixture")):
            with self.assertRaises(OSError):
                capture_sweep(self.root, turns, results)
        before = self.store.head()
        state = self.root / "state"
        watermark = state / "capture-watermarks" / "conversation-wire-sweep.json"
        original = watermark.read_bytes()
        evidence = json.loads(original)
        receipt = state / "capture-status.json"
        self.assertFalse(receipt.exists())
        self.assertEqual(capture_sweep(self.root, turns, results)["status"], "already_captured")
        self.assertEqual(self.store.head(), before)
        self.assertEqual(watermark.read_bytes(), original)
        status = json.loads(receipt.read_text(encoding="utf-8"))
        self.assertEqual(status["updated_at"], evidence["updated_at"])
        self.assertEqual(status["last_seq"], evidence["last_seq"])
        self.assertEqual(status["sweep_time_utc"], "2026-12-08T12:00:00Z")
        stamp = dt.datetime(2026, 12, 8, 12, tzinfo=dt.timezone.utc)
        # Records exist but verify/index never ran: unproven, not green.
        self.assertEqual(assess(self.root, 120, stamp)["status"],
                         "verify_unknown")
        reindex(self.root)
        head_seq, head_hash = self.store.head()
        (state / "status.json").write_text(json.dumps({
            "last_status": "PASS", "verified_head_seq": head_seq,
            "verified_head_hash": head_hash}), encoding="utf-8")
        self.assertTrue(assess(self.root, 120, stamp)["healthy"])
        self.assertEqual(assess(self.root, 120, stamp + dt.timedelta(seconds=121))["status"],
                         "missed_capture")
        # Ingesting an old sweep late does not make it fresh.
        ingest_stamp = dt.datetime.fromisoformat(
            status["updated_at"].replace("Z", "+00:00"))
        self.assertEqual(assess(self.root, 120, ingest_stamp)["status"],
                         "missed_capture")

    def test_index_hash_mismatch_is_stale_even_with_same_sequence(self):
        import sqlite3
        reindex(self.root)
        path = self.root / "index.sqlite"
        with sqlite3.connect(path) as db:
            db.execute("UPDATE meta SET value=? WHERE key='ledger_head_hash'", ("f" * 64,))
        output = io.StringIO()
        with patch.dict(os.environ, {"WELL_HOME": str(self.root)}), contextlib.redirect_stdout(output):
            self.assertEqual(well_main(["status"]), 0)
        self.assertTrue(json.loads(output.getvalue())["index_stale"])
        reindex(self.root, only_if_stale=True)
        output = io.StringIO()
        with patch.dict(os.environ, {"WELL_HOME": str(self.root)}), contextlib.redirect_stdout(output):
            self.assertEqual(well_main(["status"]), 0)
        self.assertFalse(json.loads(output.getvalue())["index_stale"])

    def test_capture_health_reports_missing_stale_and_inconsistent_evidence(self):
        import datetime as dt
        from memory_well.capture_health import assess
        now = dt.datetime(2026, 12, 10, 12, tzinfo=dt.timezone.utc)
        self.assertEqual(assess(self.root, 120, now)["status"], "capture_evidence_unavailable")
        state = self.root / "state"
        water = state / "capture-watermarks"
        water.mkdir(parents=True, exist_ok=True)
        # Empty/new well: genesis receipt, verify/index never run.
        status = {"status": "captured", "run": "fixture", "last_seq": 0,
                  "updated_at": now.isoformat(),
                  "sweep_time_utc": now.isoformat()}
        (state / "capture-status.json").write_text(json.dumps(status))
        watermark = water / "conversation-wire-sweep.json"
        current = {"last_run": "fixture", "last_seq": 0,
                   "updated_at": now.isoformat(),
                   "sweep_time_utc": now.isoformat()}
        watermark.write_text(json.dumps(current))
        self.assertTrue(assess(self.root, 120, now)["healthy"])
        self.assertTrue(assess(self.root, 120, now + dt.timedelta(seconds=120))["healthy"])
        self.assertEqual(assess(self.root, 120, now + dt.timedelta(seconds=121))["status"], "missed_capture")
        self.assertEqual(assess(self.root, 120, now - dt.timedelta(seconds=1))["status"], "future_capture_timestamp")
        for change in ({"last_run": "other"}, {"last_seq": True},
                       {"sweep_time_utc": (now - dt.timedelta(days=1)).isoformat()},
                       {"updated_at": (now - dt.timedelta(days=1)).isoformat()}):
            watermark.write_text(json.dumps({**current, **change}))
            self.assertEqual(assess(self.root, 120, now)["status"], "inconsistent_capture")
        watermark.write_text("{")
        self.assertEqual(assess(self.root, 120, now)["status"], "capture_evidence_unavailable")

    def test_scheduled_capture_monitor_is_opt_in_and_metadata_only(self):
        import datetime as dt
        import subprocess
        from memory_well.scheduled_monitor import run, CONFIG, RECEIPT
        workspace = self.root.parent / "workspace"
        workspace.mkdir()
        now = dt.datetime(2026, 12, 10, 12, tzinfo=dt.timezone.utc)
        with patch("memory_well.scheduled_monitor.subprocess.run") as publish:
            self.assertEqual(run(workspace, now)[0]["status"], "not_configured")
            publish.assert_not_called()
        for interval in (0, -1, True, 1.5, "60", None):
            (workspace / CONFIG).write_text(json.dumps({
                "well_home": str(self.root), "sweep_interval_seconds": interval}))
            with patch("memory_well.scheduled_monitor.subprocess.run",
                       return_value=subprocess.CompletedProcess([], 0, "", "")):
                receipt, code = run(workspace, now)
            self.assertEqual((receipt["status"], code), ("monitor_config_invalid", 2))
            self.assertNotIn(str(self.root), json.dumps(receipt))
        (workspace / CONFIG).write_text(json.dumps({"well_home": str(self.root),
            "sweep_interval_seconds": 60}))
        state = self.root / "state"
        water = state / "capture-watermarks"
        water.mkdir(parents=True, exist_ok=True)
        stamp = (now - dt.timedelta(seconds=121)).isoformat()
        (water / "conversation-wire-sweep.json").write_text(json.dumps({
            "last_run": "private-source-id", "last_seq": 1, "updated_at": stamp,
            "sweep_time_utc": stamp}))
        (state / "capture-status.json").write_text(json.dumps({
            "status": "captured", "run": "private-source-id", "last_seq": 1,
            "updated_at": stamp, "sweep_time_utc": stamp}))
        with patch("memory_well.scheduled_monitor.subprocess.run",
                   return_value=subprocess.CompletedProcess([], 0, "", "")) as publish:
            receipt, code = run(workspace, now)
            self.assertEqual(code, 2)
            self.assertEqual(receipt["status"], "missed_capture")
            args = publish.call_args.args[0]
            payload = json.loads(args[args.index("--payload") + 1])
            self.assertEqual(set(payload), {"status", "healthy", "age_seconds",
                                            "verify_status", "index_status",
                                            "pending_batch"})
            self.assertNotIn("private-source-id", json.dumps(receipt))
            self.assertEqual(json.loads((workspace / RECEIPT).read_text()), receipt)
        with patch("memory_well.scheduled_monitor.subprocess.run",
                   return_value=subprocess.CompletedProcess([], 0, "", "signal dropped")):
            receipt, code = run(workspace, now)
            self.assertEqual(code, 3)
            self.assertEqual(receipt["signal_delivery"], "failed")

    def test_recovery_preflight_requires_consistent_external_evidence(self):
        import datetime as dt
        import sqlite3
        from memory_well.recovery_preflight import inspect
        sweep_stamp = dt.datetime.now(dt.timezone.utc).replace(
            second=0, microsecond=0)
        run_key = sweep_stamp.strftime("conversation-wire-sweep-%Y-%m-%d-%H%M")
        turns = self.root / f"{run_key}-turns.json"
        results = self.root / f"{run_key}-results.json"
        # Supply the full independent verifier's minimum fidelity sample.
        turns.write_text(json.dumps({"turns": [{"role": "user",
            "ts": sweep_stamp.isoformat().replace("+00:00", "Z"), "eseq": i,
            "text": f"fixture {i}"} for i in range(1, 101)]}), encoding="utf-8")
        results.write_text(json.dumps({"results": []}), encoding="utf-8")
        capture_sweep(self.root, turns, results)
        reindex(self.root)
        state = self.root.parent / "external-state"
        state.mkdir()
        with patch.dict(os.environ, {"WELL_HOME": str(self.root), "WELL_STATE": str(state)}), \
                contextlib.redirect_stdout(io.StringIO()) as verification:
            code = verify_main()
            self.assertEqual(code, 0, verification.getvalue())
        now = dt.datetime.now(dt.timezone.utc)
        report = inspect(self.root, state, 60, now)
        self.assertEqual(report["status"], "PASS", report)
        self.assertEqual(report["ledger_records"], report["index_records"])
        self.assertEqual(inspect(self.root, self.root / "state", 60, now)["status"], "FAIL")
        for name in ("status.json", "anchors.jsonl"):
            path = state / name
            saved = path.read_bytes()
            path.unlink()
            self.assertEqual(inspect(self.root, state, 60, now)["status"], "FAIL")
            path.write_bytes(b"{}\n")
            self.assertEqual(inspect(self.root, state, 60, now)["status"], "FAIL")
            path.write_bytes(saved)
        anchor = state / "anchors.jsonl"
        saved = anchor.read_bytes()
        altered = json.loads(saved)
        altered["anchor_hash"] = "0" * 64
        anchor.write_text(json.dumps(altered) + "\n")
        self.assertFalse(inspect(self.root, state, 60, now)["checks"]["anchor_matches"])
        anchor.write_bytes(saved.rstrip())
        self.assertEqual(inspect(self.root, state, 60, now)["status"], "FAIL")
        anchor.write_bytes(saved)
        pending = self.root / "manifests/staging/test.pending.json"
        pending.parent.mkdir(exist_ok=True)
        pending.touch()
        self.assertFalse(inspect(self.root, state, 60, now)["checks"]["no_pending_batch"])
        pending.unlink()
        self.assertFalse(inspect(self.root, state, 60, now + dt.timedelta(days=1))["checks"]["capture_current"])
        self.assertEqual(inspect(self.root, state, 60, now)["status"], "PASS")
        with sqlite3.connect(self.root / "index.sqlite") as db:
            db.execute("UPDATE turns SET hash = ?", ("0" * 64,))
        self.assertFalse(inspect(self.root, state, 60, now)["checks"]["index_matches"])
        with sqlite3.connect(self.root / "index.sqlite") as db:
            db.execute("DELETE FROM turns")
        report = inspect(self.root, state, 60, now)
        self.assertEqual(report["status"], "FAIL")
        self.assertFalse(report["checks"]["index_matches"])
        with whole_run_lock(self.root):
            self.assertEqual(inspect(self.root, state, 60, now)["status"], "DEFERRED")

    def test_thalamus_and_claustrum_consume_only_current_health_metadata(self):
        import datetime as dt
        import importlib.util
        import subprocess
        repo = pathlib.Path(__file__).resolve().parents[2]
        workspace = self.root.parent / "workspace"
        (workspace / "run").mkdir(parents=True)
        (workspace / "memory").mkdir()
        (workspace / ".memory-well-monitor.json").write_text("{}")
        now = dt.datetime.now(dt.timezone.utc)
        receipt = workspace / "run/memory-well-monitor.json"
        receipt.write_text(json.dumps({"status": "current", "healthy": True,
            "checked_at": now.isoformat(), "secret_extra": "not-for-other-organs"}))
        route = "memory-well|capture_health|thalamus-memory|scripts/note-memory-well-health.sh|"
        self.assertIn(route, (repo / "core/signaling/route-signals.sh").read_text().splitlines())
        path = repo / "skills/thalamus-memory/scripts/note-memory-well-health.py"
        spec = importlib.util.spec_from_file_location("well_health_receiver", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.receive(workspace, now)
        self.assertTrue(result["healthy"])
        self.assertNotIn("secret_extra", result)
        self.assertEqual(json.loads((workspace / "run/memory-well-thalamus.json").read_text()), result)
        stale = module.receive(workspace, now + dt.timedelta(seconds=3601))
        self.assertFalse(stale["healthy"])
        self.assertEqual(stale["status"], "monitor_receipt_stale")
        subprocess.run([sys.executable, str(repo / "skills/claustrum-memory/scripts/bind.py")],
                       env={**os.environ, "WORKSPACE": str(workspace)}, check=True, capture_output=True)
        binding = json.loads((workspace / "memory/cortical.json").read_text())["binding"]
        observed = binding["organs"]["memory-well"]
        self.assertTrue(observed["healthy"])
        self.assertNotIn("lastConsultedAt", observed)
        self.assertNotIn("secret_extra", observed)
        self.assertEqual(binding["coherence"]["incoherences"], [])

    def test_structured_reference_reads_authoritative_record_and_never_text(self):
        import sqlite3
        from memory_well.cli import evidence_reference
        batch = "b20261208T120000Z-corpus-001"
        record = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user", text="fixture evidence",
            fidelity="transcript", source="corpus", source_id=None, source_seq=1,
            source_locator="corpus.jsonl:1", batch_id=batch)
        self.store.append_batch(batch_id=batch, source="corpus", records=[record])
        seq, head = reindex(self.root)
        state = self.root / "state"
        state.mkdir(exist_ok=True)
        with patch.dict(os.environ, {"WELL_HOME": str(self.root), "WELL_STATE": str(state)}):
            self.assertEqual(evidence_reference(self.root, seq, head)["status"],
                             "verification_not_current")
            (state / "status.json").write_text(json.dumps({"last_status": "PASS",
                "verified_head_seq": seq, "verified_head_hash": head}))
            result = evidence_reference(self.root, seq, head)
            self.assertTrue(result["verified"])
            self.assertEqual(result["semantic_support"], "not_evaluated")
            self.assertEqual(result["reference"], {"seq": seq, "hash": head, "fidelity": "transcript"})
            self.assertNotIn("fixture evidence", json.dumps(result))
            self.assertEqual(evidence_reference(self.root, seq, "f" * 64)["status"], "citation_mismatch")
            with contextlib.closing(sqlite3.connect(self.root / "index.sqlite")) as db, db:
                db.execute("UPDATE turns SET text='altered derived text' WHERE seq=?", (seq,))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(well_main(["get", str(seq), "--json"]), 0)
            self.assertEqual(json.loads(output.getvalue())["hit"]["text"], "fixture evidence")

    def test_whole_run_lock_refuses_second_writer(self):
        with whole_run_lock(self.root):
            with self.assertRaisesRegex(RuntimeError, "another memory-well ingest/reindex"):
                with whole_run_lock(self.root):
                    self.fail("second writer acquired ledger lock")

    def test_verifier_defers_without_touching_status_during_ingest(self):
        state = self.root / "state"
        state.mkdir(parents=True)
        status = state / "status.json"
        status.write_text('{"last_status":"PASS"}', encoding="utf-8")
        with patch.dict(os.environ, {"WELL_HOME": str(self.root), "WELL_STATE": str(state)}):
            with patch("sys.argv", ["well-verify"]), contextlib.redirect_stderr(io.StringIO()):
                with whole_run_lock(self.root):
                    self.assertEqual(verify_main(), 3)
                self.assertEqual(status.read_text(encoding="utf-8"), '{"last_status":"PASS"}')
                self.assertFalse((state / "anchors.jsonl").exists())
                self.assertFalse((state / "verification").exists())
                def assert_locked(root, state_dir):
                    self.assertEqual(root, self.root)
                    self.assertEqual(state_dir, state)
                    with self.assertRaisesRegex(RuntimeError, "holds ledger.lock"):
                        with whole_run_lock(root):
                            self.fail("verification failed to hold the lock")
                    return 0
                with patch("memory_well.verify._verify_and_publish", side_effect=assert_locked):
                    self.assertEqual(verify_main(), 0)

    def test_partial_batch_resume_proves_prefix_and_finishes(self):
        batch_id = "b20261208T120000Z-corpus-001"
        records = [make_record(ts_raw=f"2026-12-08T12:00:0{index}Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user", text=f"turn {index}",
            fidelity="transcript", source="corpus", source_id=None, source_seq=index,
            source_locator=f"corpus.jsonl:{index}", batch_id=batch_id)
            for index in (1, 2)]
        import shutil

        def interrupt_after_first_row(source, destination, length=0):
            destination.write(source.readline())
            raise OSError("simulated interrupted append")

        with patch("shutil.copyfileobj", side_effect=interrupt_after_first_row):
            with self.assertRaisesRegex(OSError, "simulated interrupted append"):
                self.store.append_batch(batch_id=batch_id, source="corpus", records=records)
        self.assertEqual(self.store.head()[0], 1)
        self.assertTrue((self.root / "manifests" / "staging" / f"{batch_id}.pending.json").exists())

        manifest = self.store.append_batch(batch_id=batch_id, source="corpus", records=records)

        self.assertEqual(self.store.head()[0], 2)
        self.assertEqual(manifest["output_counts"]["appended"], 2)
        verification = verify(self.root, sample_size=0)
        self.assertEqual(verification["status"], "PASS", verification)


class VerifyThresholdAndSweepDedupTests(unittest.TestCase):
    """Regression: verify PASS below 100 records; sweep dedup; batch collision."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name) / "well"
        self.store = WellStore(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def _sweep(self, minute, turns, skipped=None, stamp=None):
        turns_path = self.root / f"conversation-wire-sweep-2026-12-08-{minute}-turns.json"
        results_path = self.root / f"conversation-wire-sweep-2026-12-08-{minute}-results.json"
        doc = {"turns": turns, "skipped": skipped or []}
        if stamp:
            doc["sweep_time_utc"] = stamp
        turns_path.write_text(json.dumps(doc), encoding="utf-8")
        results_path.write_text(json.dumps({"results": []}), encoding="utf-8")
        return turns_path, results_path

    @staticmethod
    def _turn(eseq, text, msg_id=None):
        turn = {"role": "user", "ts": "2026-12-08T12:00:00Z",
                "eseq": eseq, "text": text}
        if msg_id:
            turn["msg_id"] = msg_id
        return turn

    def test_verify_passes_below_100_records_proportionally(self):
        turns, results = self._sweep("1200", [self._turn(i, f"turn {i}", f"m{i}")
                                              for i in (1, 2, 3)])
        capture_sweep(self.root, turns, results)
        result = verify(self.root)  # default sample_size=100
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["ledger_count"], 3)
        fidelity = result["fidelity_sample"]
        self.assertEqual((fidelity["sampled"], fidelity["required"],
                          fidelity["requested"]), (3, 3, 100))

    def test_verify_passes_empty_valid_well(self):
        self.store.append_batch(batch_id="b20261208T120000Z-wiresweep-001",
                                source="wiresweep", records=[])
        result = verify(self.root)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["fidelity_sample"]["sampled"], 0)
        self.assertEqual(result["fidelity_sample"]["required"], 0)

    def test_verify_still_fails_below_100_on_fidelity_defect(self):
        turns, results = self._sweep("1200", [self._turn(1, "original", "m1")])
        capture_sweep(self.root, turns, results)
        doc = json.loads(turns.read_text(encoding="utf-8"))
        doc["turns"][0]["text"] = "tampered source"
        turns.write_text(json.dumps(doc), encoding="utf-8")
        result = verify(self.root)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertTrue(result["fidelity_sample"]["defects"])

    def test_sweep_dedups_overlap_within_batch_and_gaps(self):
        skipped = [{"eseq_from": 50, "eseq_to": 52, "count": 3,
                    "reason": "aggregate"}]
        turns, results = self._sweep(
            "1200", [self._turn(1, "one", "m1"), self._turn(2, "two", "m2"),
                     self._turn(2, "two", "m2")], skipped=skipped)
        first = capture_sweep(self.root, turns, results)
        self.assertEqual((first["records"], first["extracted"],
                          first["merged_into_existing"]), (2, 3, 1))
        # Overlapping later sweep: m2 already in the well, m3 is new,
        # the same aggregate gap must not be re-registered.
        turns, results = self._sweep(
            "1201", [self._turn(2, "two", "m2"), self._turn(3, "three", "m3")],
            skipped=skipped)
        second = capture_sweep(self.root, turns, results)
        self.assertEqual((second["records"], second["merged_into_existing"],
                          second["gaps"]), (1, 1, 0))
        self.assertEqual([r["text"] for r in self.store.records()],
                         ["one", "two", "three"])
        with (self.root / "gaps.jsonl").open(encoding="utf-8") as gaps:
            self.assertEqual(sum(1 for _ in gaps), 1)
        manifest = json.loads((self.root / "manifests" /
                               f"batch-{second['batch_id']}.json").read_text())
        self.assertEqual(manifest["dedup_counts"]["by_message_id"], 1)
        self.assertEqual(manifest["output_counts"]["merged_into_existing"], 1)
        self.assertEqual(verify(self.root)["status"], "PASS")

    def test_sweep_batch_id_collision_suffixes_instead_of_dropping(self):
        stamp = "2026-12-08T12:00:00Z"
        turns, results = self._sweep("1200", [self._turn(1, "one", "m1")],
                                     stamp=stamp)
        first = capture_sweep(self.root, turns, results)
        # Distinct run, same sweep timestamp: same derived batch_id.
        turns, results = self._sweep("1201", [self._turn(2, "two", "m2")],
                                     stamp=stamp)
        second = capture_sweep(self.root, turns, results)
        self.assertEqual(first["batch_id"], "b20261208T120000Z-wiresweep-001")
        self.assertEqual(second["batch_id"], "b20261208T120000Z-wiresweep-002")
        self.assertEqual(second["records"], 1)
        self.assertEqual([r["text"] for r in self.store.records()],
                         ["one", "two"])
        self.assertEqual(verify(self.root)["status"], "PASS")

    def test_sweep_text_conflict_appends_with_gap_and_then_merges(self):
        turns, results = self._sweep("1200", [self._turn(1, "one", "m1")])
        capture_sweep(self.root, turns, results)
        turns, results = self._sweep("1201", [self._turn(1, "one edited", "m1")])
        conflict = capture_sweep(self.root, turns, results)
        self.assertEqual((conflict["records"], conflict["text_conflicts"]), (1, 1))
        self.assertEqual([r["text"] for r in self.store.records()],
                         ["one", "one edited"])
        gap = json.loads((self.root / "gaps.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(gap["kind"], "text_conflict")
        self.assertEqual(gap["linked_seqs"], [1, 2])
        # Re-sweeping the conflict version merges; it must not multiply.
        turns, results = self._sweep("1202", [self._turn(1, "one edited", "m1")])
        again = capture_sweep(self.root, turns, results)
        self.assertEqual((again["records"], again["merged_into_existing"]), (0, 1))
        self.assertEqual(self.store.head()[0], 2)
        self.assertEqual(verify(self.root)["status"], "PASS")

    def test_recapture_after_watermark_loss_merges_not_duplicates(self):
        turns, results = self._sweep("1200", [self._turn(1, "one")])
        capture_sweep(self.root, turns, results)
        (self.root / "state/capture-watermarks"
         / "conversation-wire-sweep.json").unlink()
        again = capture_sweep(self.root, turns, results)
        self.assertEqual(again["batch_id"], "b20261208T120000Z-wiresweep-002")
        self.assertEqual((again["records"], again["merged_into_existing"]), (0, 1))
        self.assertEqual(self.store.head()[0], 1)
        self.assertEqual(verify(self.root)["status"], "PASS")

    def test_foreign_staged_batch_collision_errors_not_drops(self):
        staging = self.root / "manifests" / "staging"
        staging.mkdir(parents=True)
        (staging / "b20261208T120000Z-wiresweep-001.pending.json").write_text(
            json.dumps({"batch_id": "b20261208T120000Z-wiresweep-001",
                        "source": "wiresweep",
                        "source_locators": ["/elsewhere/turns.json"]}),
            encoding="utf-8")
        turns, results = self._sweep("1200", [self._turn(1, "one", "m1")])
        with self.assertRaisesRegex(RuntimeError, "must resume first"):
            capture_sweep(self.root, turns, results)
        self.assertEqual(self.store.head()[0], 0)

    def test_verify_main_publishes_pass_and_anchor_below_100(self):
        turns, results = self._sweep("1200", [self._turn(1, "one", "m1")])
        capture_sweep(self.root, turns, results)
        state = self.root / "state"
        with patch.dict(os.environ, {"WELL_HOME": str(self.root),
                                     "WELL_STATE": str(state)}), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(verify_main(), 0)
        status = json.loads((state / "status.json").read_text(encoding="utf-8"))
        self.assertEqual(status["last_status"], "PASS")
        self.assertEqual(status["verified_head_seq"], 1)
        self.assertTrue((state / "anchors.jsonl").exists())

    def test_append_batch_collision_errors_instead_of_dropping(self):
        batch_id = "b20261208T120000Z-corpus-001"
        record = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user", text="hello",
            fidelity="transcript", source="corpus", source_id=None, source_seq=1,
            source_locator="corpus.jsonl:1", batch_id=batch_id)
        self.store.append_batch(batch_id=batch_id, source="corpus", records=[record])
        # Identical replay stays idempotent.
        self.store.append_batch(batch_id=batch_id, source="corpus", records=[record])
        self.assertEqual(self.store.head()[0], 1)
        # Same batch_id, different record: error, nothing dropped or added.
        other = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user", text="other",
            fidelity="transcript", source="corpus", source_id=None, source_seq=2,
            source_locator="corpus.jsonl:2", batch_id=batch_id)
        with self.assertRaisesRegex(ValueError, "batch_id collision"):
            self.store.append_batch(batch_id=batch_id, source="corpus",
                                    records=[other])
        self.assertEqual([r["text"] for r in self.store.records()], ["hello"])


class SpeakerIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name) / "well"
        self.store = WellStore(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def _seed(self, rows):
        batch_id = "b20261208T120000Z-corpus-001"
        records = [make_record(ts_raw=f"2026-12-08T12:0{index}:00Z",
            chat_id="main", chat_kind="main", speaker=speaker,
            speaker_raw=raw, text=text, fidelity="transcript",
            source="corpus", source_id=None, source_seq=index + 1,
            source_locator=f"corpus.jsonl:{index + 1}", batch_id=batch_id)
            for index, (speaker, raw, text) in enumerate(rows)]
        self.store.append_batch(batch_id=batch_id, source="corpus", records=records)
        return records

    def test_speaker_mapping_canonical_and_historical(self):
        self.assertEqual(_speaker("user"), ("cody", "user"))
        self.assertEqual(_speaker("human"), ("cody", "human"))
        self.assertEqual(_speaker("cody"), ("cody", "cody"))
        # Dither is Cody's historical handle: canonical id, raw preserved.
        self.assertEqual(_speaker("dither"), ("cody", "dither"))
        self.assertEqual(_speaker("assistant"), ("atlas", "assistant"))
        self.assertEqual(_speaker("atlas"), ("atlas", "atlas"))
        # Atlas is not Juno: explicit juno stays juno in either era, and
        # a generic assistant is Juno only for historical sources.
        self.assertEqual(_speaker("juno"), ("juno", "juno"))
        self.assertEqual(_speaker("juno", agent_speaker="juno"), ("juno", "juno"))
        self.assertEqual(_speaker("assistant", agent_speaker="juno"),
                         ("juno", "assistant"))
        self.assertEqual(_speaker("worker"), ("worker", "worker"))
        self.assertEqual(_speaker(None), ("system", None))
        with self.assertRaises(ValueError):
            _speaker("assistant", agent_speaker="cody")

    def test_mixed_canonical_and_historical_rows_verify(self):
        self._seed([("dither", "user", "historical cody"),
                    ("juno", "assistant", "predecessor"),
                    ("cody", "user", "current cody"),
                    ("atlas", "assistant", "successor")])
        result = verify(self.root, sample_size=0)
        self.assertEqual(result["status"], "PASS", result["failures"])

    def test_cli_speaker_filter_alias_rules(self):
        self._seed([("dither", "dither", "alpha historical"),
                    ("cody", "user", "alpha current"),
                    ("juno", "assistant", "alpha predecessor"),
                    ("atlas", "assistant", "alpha successor")])
        reindex(self.root)

        def run(argv):
            output = io.StringIO()
            with patch.dict(os.environ, {"WELL_HOME": str(self.root)}), \
                    contextlib.redirect_stdout(output):
                self.assertEqual(well_main(argv), 0)
            return json.loads(output.getvalue())

        cody = run(["quote", "alpha", "--speaker", "cody", "--json"])
        self.assertEqual({hit["speaker"] for hit in cody["hits"]},
                         {"cody", "dither"})
        atlas = run(["quote", "alpha", "--speaker", "atlas", "--json"])
        self.assertEqual([hit["speaker"] for hit in atlas["hits"]], ["atlas"])
        juno = run(["quote", "alpha", "--speaker", "juno", "--json"])
        self.assertEqual([hit["speaker"] for hit in juno["hits"]], ["juno"])
        about = run(["about", "alpha", "--both", "--json"])
        self.assertEqual({hit["speaker"] for hit in about["hits"]},
                         {"cody", "dither"})
        self.assertEqual([hit["speaker"] for hit in about["atlas_hits"]],
                         ["atlas"])
        self.assertNotIn("juno_hits", about)

    def test_capture_sweep_canonical_speakers_and_chat_identity(self):
        turns_path = self.root / "conversation-wire-sweep-2026-12-08-1200-turns.json"
        results_path = self.root / "conversation-wire-sweep-2026-12-08-1200-results.json"
        turns_path.write_text(json.dumps({"turns": [
            {"role": "user", "ts": "2026-12-08T12:00:00Z", "eseq": 1,
             "chat_id": "side-9", "chat_kind": "side", "text": "hi atlas"},
            {"role": "assistant", "ts": "2026-12-08T12:01:00Z", "eseq": 2,
             "chat_id": "side-9", "chat_kind": "side", "text": "hi cody"},
            {"role": "juno", "ts": "2026-12-08T12:02:00Z", "eseq": 3,
             "text": "historical predecessor turn"},
        ], "skipped": []}), encoding="utf-8")
        results_path.write_text(json.dumps({"results": []}), encoding="utf-8")
        capture_sweep(self.root, turns_path, results_path)
        rows = list(self.store.records())
        self.assertEqual([row["speaker"] for row in rows],
                         ["cody", "atlas", "juno"])
        self.assertEqual([row["chat_id"] for row in rows],
                         ["side-9", "side-9", "main"])
        self.assertEqual([row["chat_kind"] for row in rows],
                         ["side", "side", "main"])

    def test_relabel_plan_is_dry_run_and_apply_preserves_raw(self):
        self._seed([("juno", "assistant", "actually atlas era"),
                    ("dither", "user", "actually cody era")])
        before = (self.root / "ledger.jsonl").read_bytes()
        plan = plan_speaker_repair(self.root, {1, 2}, {1: "atlas", 2: "cody"})
        self.assertEqual((self.root / "ledger.jsonl").read_bytes(), before)
        self.assertEqual(plan["changes"], [
            {"seq": 1, "field": "speaker", "from": "juno", "to": "atlas"},
            {"seq": 2, "field": "speaker", "from": "dither", "to": "cody"}])
        self.assertIsNone(plan["blocked_reason"])
        result = repair_speaker_labels(self.root, {1, 2},
                                       {1: "atlas", 2: "cody"})
        self.assertEqual(result["head_hash"], plan["predicted_head_hash"])
        self.assertEqual(result["old_head_hash"], plan["old_head_hash"])
        rows = list(self.store.records())
        self.assertEqual([row["speaker"] for row in rows], ["atlas", "cody"])
        self.assertEqual([row["speaker_raw"] for row in rows],
                         ["assistant", "user"])
        self.assertEqual(rows[0]["speaker_repairs"],
                         [{"from": "juno", "to": "atlas",
                           "basis": "operator_explicit_relabel"}])
        self.assertEqual(verify(self.root, sample_size=0)["status"], "PASS")

    def test_relabel_refuses_inferred_or_cross_identity_transitions(self):
        self._seed([("juno", "assistant", "predecessor")])
        # No explicit relabel: a non-skipped row is not silently rewritten.
        with self.assertRaises(ValueError):
            repair_speaker_labels(self.root, {1})
        # Juno -> Cody is not a speaker transition at all.
        with self.assertRaises(ValueError):
            repair_speaker_labels(self.root, {1}, {1: "cody"})
        self.assertEqual(list(self.store.records())[0]["speaker"], "juno")

    def test_repair_blocked_while_anchors_exist(self):
        self._seed([("juno", "assistant", "actually atlas era")])
        state = self.root / "state"
        state.mkdir(exist_ok=True)
        (state / "anchors.jsonl").write_text('{"anchor_hash": "x"}\n',
                                             encoding="utf-8")
        before = (self.root / "ledger.jsonl").read_bytes()
        plan = plan_speaker_repair(self.root, {1}, {1: "atlas"})
        self.assertTrue(plan["anchors_present"])
        self.assertIn("anchor", plan["blocked_reason"])
        with self.assertRaises(RuntimeError):
            repair_speaker_labels(self.root, {1}, {1: "atlas"})
        self.assertEqual((self.root / "ledger.jsonl").read_bytes(), before)



    def _repair_snapshot(self):
        paths = [self.root / "ledger.jsonl",
                 *sorted((self.root / "manifests").glob("batch-*.json")),
                 self.root / "manifests" / "INDEX.jsonl"]
        return {str(path.relative_to(self.root)): path.read_bytes()
                for path in paths if path.exists()}

    def _tamper_manifest(self, mutate):
        """Rewrite the sole manifest and re-point the index at it, so
        only the mutated inconsistency remains for preflight to catch."""
        manifest_path = next((self.root / "manifests").glob("batch-*.json"))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        mutate(manifest)
        data = canonical_bytes(manifest)
        manifest_path.write_bytes(data)
        index_path = self.root / "manifests" / "INDEX.jsonl"
        entry = json.loads(index_path.read_text(encoding="utf-8"))
        entry["manifest_sha256"] = hashlib.sha256(data).hexdigest()
        entry["head_hash_after"] = manifest["hash_range"]["head_hash_after"]
        index_path.write_bytes(canonical_bytes(entry) + b"\n")

    def test_repair_plan_preflight_refuses_stale_manifest_hash_range(self):
        self._seed([("juno", "assistant", "actually atlas era")])
        self._tamper_manifest(
            lambda m: m["hash_range"].update(head_hash_after="f" * 64))
        before = self._repair_snapshot()
        with self.assertRaisesRegex(ValueError, "preflight.*hash_range"):
            plan_speaker_repair(self.root, {1}, {1: "atlas"})
        with self.assertRaisesRegex(ValueError, "preflight"):
            repair_speaker_labels(self.root, {1}, {1: "atlas"})
        self.assertEqual(self._repair_snapshot(), before)

    def test_repair_plan_preflight_refuses_missing_index(self):
        self._seed([("juno", "assistant", "actually atlas era")])
        (self.root / "manifests" / "INDEX.jsonl").unlink()
        with self.assertRaisesRegex(ValueError, "preflight.*index missing"):
            plan_speaker_repair(self.root, {1}, {1: "atlas"})

    def test_repair_plan_preflight_refuses_manifest_missing_from_index(self):
        self._seed([("juno", "assistant", "actually atlas era")])
        (self.root / "manifests" / "INDEX.jsonl").write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "missing from index"):
            plan_speaker_repair(self.root, {1}, {1: "atlas"})

    def test_repair_plan_preflight_refuses_seq_range_outside_ledger(self):
        self._seed([("juno", "assistant", "actually atlas era")])
        self._tamper_manifest(lambda m: m["seq_range"].update(last=99))
        with self.assertRaisesRegex(ValueError, "preflight.*seq_range"):
            plan_speaker_repair(self.root, {1}, {1: "atlas"})

    def test_repair_apply_expected_head_must_match_plan(self):
        self._seed([("juno", "assistant", "actually atlas era")])
        plan = plan_speaker_repair(self.root, {1}, {1: "atlas"})
        self.assertEqual(plan["manifests_checked"], 1)
        self.assertTrue(plan["index_present"])
        before = self._repair_snapshot()
        with self.assertRaisesRegex(ValueError, "head moved since the plan"):
            repair_speaker_labels(self.root, {1}, {1: "atlas"},
                                  expected_head_hash="0" * 64)
        self.assertEqual(self._repair_snapshot(), before)
        result = repair_speaker_labels(
            self.root, {1}, {1: "atlas"},
            expected_head_hash=plan["old_head_hash"])
        self.assertEqual(result["head_hash"], plan["predicted_head_hash"])
        self.assertEqual(verify(self.root, sample_size=0)["status"], "PASS")

    def test_repair_failure_mid_apply_rolls_back_every_file(self):
        self._seed([("juno", "assistant", "actually atlas era")])
        before = self._repair_snapshot()
        real_replace = os.replace
        index_path = self.root / "manifests" / "INDEX.jsonl"

        failures = []
        def failing_replace(src, dst):
            # One-shot transient failure: rollback's restore of the
            # index must be allowed to succeed.
            if pathlib.Path(dst) == index_path and not failures:
                failures.append(dst)
                raise OSError("simulated failure replacing index")
            return real_replace(src, dst)

        with patch.object(ingest_module.os, "replace", failing_replace):
            with self.assertRaises(OSError):
                repair_speaker_labels(self.root, {1}, {1: "atlas"})
        # Manifest was already replaced when the index failed; rollback
        # must restore it, and the ledger must never have moved.
        self.assertEqual(self._repair_snapshot(), before)
        self.assertFalse((self.root / "state" /
                          "speaker-repair-journal.json").exists())
        self.assertEqual(list(self.store.records())[0]["speaker"], "juno")
        self.assertEqual(verify(self.root, sample_size=0)["status"], "PASS")

    def test_repair_crash_journal_recovers_on_next_plan(self):
        self._seed([("juno", "assistant", "actually atlas era")])
        before = self._repair_snapshot()
        real_replace = os.replace
        ledger_path = self.root / "ledger.jsonl"

        def crashing_replace(src, dst):
            if pathlib.Path(dst) == ledger_path:
                raise KeyboardInterrupt  # hard crash: no in-process rollback
            return real_replace(src, dst)

        with patch.object(ingest_module.os, "replace", crashing_replace):
            with self.assertRaises(KeyboardInterrupt):
                repair_speaker_labels(self.root, {1}, {1: "atlas"})
        journal = self.root / "state" / "speaker-repair-journal.json"
        self.assertTrue(journal.exists())
        self.assertNotEqual(self._repair_snapshot(), before)
        # Next plan rolls the interrupted repair back before planning.
        plan = plan_speaker_repair(self.root, {1}, {1: "atlas"})
        self.assertEqual(self._repair_snapshot(), before)
        self.assertFalse(journal.exists())
        self.assertEqual(list(self.store.records())[0]["speaker"], "juno")
        self.assertEqual(verify(self.root, sample_size=0)["status"], "PASS")
        result = repair_speaker_labels(
            self.root, {1}, {1: "atlas"},
            expected_head_hash=plan["old_head_hash"])
        self.assertEqual(result["head_hash"], plan["predicted_head_hash"])
        self.assertEqual(list(self.store.records())[0]["speaker"], "atlas")
        self.assertEqual(verify(self.root, sample_size=0)["status"], "PASS")



    def test_repair_rehashes_empty_batch_manifest_anchor(self):
        self._seed([("juno", "assistant", "actually atlas era")])
        self.store.append_batch(
            batch_id="b20261208T120100Z-corpus-001", source="corpus",
            records=[])
        plan = plan_speaker_repair(self.root, {1}, {1: "atlas"})
        self.assertEqual(plan["manifests_checked"], 2)
        result = repair_speaker_labels(
            self.root, {1}, {1: "atlas"},
            expected_head_hash=plan["old_head_hash"])
        self.assertEqual(result["manifests_rehashed"], 2)
        self.assertEqual(verify(self.root, sample_size=0)["status"], "PASS")



class CrashResumeAndSemanticDedupTests(unittest.TestCase):
    """Regression: crash-resume accounting, semantic dedup, collision
    content checks, and capture-health surfacing."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name) / "well"
        self.store = WellStore(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def _sweep(self, minute, turns):
        turns_path = self.root / f"conversation-wire-sweep-2026-12-08-{minute}-turns.json"
        results_path = self.root / f"conversation-wire-sweep-2026-12-08-{minute}-results.json"
        turns_path.write_text(json.dumps({"turns": turns, "skipped": []}),
                              encoding="utf-8")
        results_path.write_text(json.dumps({"results": []}), encoding="utf-8")
        return turns_path, results_path

    @staticmethod
    def _turn(eseq, text, msg_id=None, role="user",
              ts="2026-12-08T12:00:00Z"):
        turn = {"role": role, "ts": ts, "eseq": eseq, "text": text}
        if msg_id:
            turn["msg_id"] = msg_id
        return turn

    @staticmethod
    def _interrupt_after_first_row(source, destination, length=0):
        destination.write(source.readline())
        raise OSError("simulated interrupted append")

    def test_partial_append_sweep_resume_verifies_pass(self):
        turns, results = self._sweep("1200", [self._turn(1, "one", "m1")])
        capture_sweep(self.root, turns, results)
        turns, results = self._sweep("1201", [
            self._turn(1, "one", "m1"), self._turn(2, "two", "m2"),
            self._turn(3, "three", "m3")])
        with patch("shutil.copyfileobj",
                   side_effect=self._interrupt_after_first_row):
            with self.assertRaisesRegex(OSError, "interrupted append"):
                capture_sweep(self.root, turns, results)
        self.assertEqual(self.store.head()[0], 2)
        resumed = capture_sweep(self.root, turns, results)
        self.assertEqual(resumed["status"], "captured")
        self.assertEqual((resumed["records"], resumed["merged_into_existing"],
                          resumed["merged_into_seqs"]), (2, 1, [1]))
        self.assertEqual(self.store.head()[0], 3)
        manifest = json.loads((self.root / "manifests" /
                               f"batch-{resumed['batch_id']}.json").read_text())
        self.assertEqual(manifest["output_counts"]["appended"], 2)
        self.assertEqual(manifest["output_counts"]["merged_into_existing"], 1)
        self.assertEqual(manifest["merged_into_seqs"], [1])
        result = verify(self.root)
        self.assertEqual(result["status"], "PASS", result)

    def test_ledger_resume_subset_uses_staged_output_counts(self):
        batch_id = "b20261208T120000Z-corpus-001"
        records = [make_record(ts_raw=f"2026-12-08T12:00:0{i}Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user",
            text=f"turn {i}", fidelity="transcript", source="corpus",
            source_id=None, source_seq=i, source_locator=f"corpus.jsonl:{i}",
            batch_id=batch_id) for i in (1, 2)]
        counts = {"items_seen": 2, "turns_extracted": 2,
                  "skipped_per_item": 0, "skipped_aggregate": 0}
        with patch("shutil.copyfileobj",
                   side_effect=self._interrupt_after_first_row):
            with self.assertRaises(OSError):
                self.store.append_batch(batch_id=batch_id, source="corpus",
                                        records=records, input_counts=counts)
        # A caller that re-deduped against the partial ledger reports the
        # already-appended row as merged; the manifest must not.
        manifest = self.store.append_batch(
            batch_id=batch_id, source="corpus", records=records[1:],
            input_counts=counts, merged_into_existing=1)
        self.assertEqual(manifest["output_counts"]["appended"], 2)
        self.assertEqual(manifest["output_counts"]["merged_into_existing"], 0)
        self.assertEqual(verify(self.root, sample_size=0)["status"], "PASS")

    def test_speaker_and_timestamp_disagreement_conflict_not_merge(self):
        turns, results = self._sweep("1200", [self._turn(1, "one", "m1")])
        capture_sweep(self.root, turns, results)
        turns, results = self._sweep(
            "1201", [self._turn(1, "one", "m1", role="assistant")])
        speaker = capture_sweep(self.root, turns, results)
        self.assertEqual((speaker["records"], speaker["text_conflicts"],
                          speaker["merged_into_existing"]), (1, 1, 0))
        turns, results = self._sweep(
            "1202", [self._turn(1, "one", "m1", ts="2026-12-08T12:05:00Z")])
        stamp = capture_sweep(self.root, turns, results)
        self.assertEqual((stamp["records"], stamp["text_conflicts"]), (1, 1))
        gaps = [json.loads(line) for line in
                (self.root / "gaps.jsonl").read_text().splitlines()]
        self.assertIn("speaker disagreement", gaps[0]["reason"])
        self.assertIn("timestamp disagreement", gaps[1]["reason"])
        self.assertEqual(verify(self.root)["status"], "PASS")

    def test_id_eseq_disagreement_is_conflict(self):
        turns, results = self._sweep("1200", [self._turn(1, "one", "m1"),
                                              self._turn(2, "two", "m2")])
        capture_sweep(self.root, turns, results)
        turns, results = self._sweep("1201", [self._turn(2, "one", "m1")])
        result = capture_sweep(self.root, turns, results)
        self.assertEqual((result["records"], result["text_conflicts"],
                          result["merged_into_existing"]), (1, 1, 0))
        gap = json.loads((self.root / "gaps.jsonl").read_text())
        self.assertIn("identify different records", gap["reason"])
        self.assertEqual(gap["linked_seqs"], [1, 2, 3])
        self.assertEqual(verify(self.root)["status"], "PASS")

    def test_identity_scoped_by_chat(self):
        batch_id = "b20261208T120000Z-wiresweep-001"
        side = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="side-1",
            chat_kind="side", speaker="dither", speaker_raw="user", text="one",
            fidelity="transcript", source="wiresweep", source_id="m1",
            source_seq=1, source_locator="side.json#/turns/0",
            batch_id=batch_id)
        self.store.append_batch(batch_id=batch_id, source="wiresweep",
                                records=[side])
        turns, results = self._sweep("1201", [self._turn(1, "one", "m1")])
        result = capture_sweep(self.root, turns, results)
        self.assertEqual((result["records"], result["merged_into_existing"]),
                         (1, 0))
        self.assertEqual(self.store.head()[0], 2)

    def test_merge_all_chat_and_speaker_scope(self):
        from memory_well.ingest import _merge_all
        batch_id = "b20261208T120000Z-wiresweep-001"
        def candidate(chat_id, chat_kind, speaker, raw):
            return make_record(ts_raw="2026-12-08T12:00:00Z", chat_id=chat_id,
                chat_kind=chat_kind, speaker=speaker, speaker_raw=raw,
                text="one", fidelity="transcript", source="wiresweep",
                source_id="m1", source_seq=1,
                source_locator=f"{chat_id}.json#/turns/0", batch_id=batch_id)
        records, dedup, conflicts = _merge_all([
            candidate("main", "main", "dither", "user"),
            candidate("side-1", "side", "dither", "user"),
            candidate("main", "main", "juno", "assistant")])
        self.assertEqual(len(records), 3)
        self.assertEqual(dedup["text_conflict"], 1)
        self.assertEqual(conflicts[0]["reason"],
                         "same identity and text but speaker disagreement")
        self.assertEqual(len(conflicts[0]["linked_indexes"]), 2)

    def test_staged_resume_rejects_different_content(self):
        batch_id = "b20261208T120000Z-corpus-001"
        def record(text, seq):
            return make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
                chat_kind="main", speaker="dither", speaker_raw="user",
                text=text, fidelity="transcript", source="corpus",
                source_id=None, source_seq=seq,
                source_locator=f"corpus.jsonl:{seq}", batch_id=batch_id)
        records = [record("one", 1), record("two", 2)]
        with patch("shutil.copyfileobj",
                   side_effect=self._interrupt_after_first_row):
            with self.assertRaises(OSError):
                self.store.append_batch(batch_id=batch_id, source="corpus",
                                        records=records)
        with self.assertRaisesRegex(ValueError, "batch_id collision"):
            self.store.append_batch(batch_id=batch_id, source="corpus",
                                    records=[record("one", 1),
                                             record("foreign", 2)])
        self.assertEqual(self.store.head()[0], 1)
        self.store.append_batch(batch_id=batch_id, source="corpus",
                                records=records)
        self.assertEqual([row["text"] for row in self.store.records()],
                         ["one", "two"])
        # Full-identity fingerprint: same text/locator, different urgency
        # is a different record, not an idempotent replay.
        altered = record("one", 1)
        altered["urgency"] = "high"
        with self.assertRaisesRegex(ValueError, "batch_id collision"):
            self.store.append_batch(batch_id=batch_id, source="corpus",
                                    records=[altered])
        # A leftover pending file does not exempt foreign records either.
        staging = self.root / "manifests" / "staging"
        (staging / f"{batch_id}.pending.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "batch_id collision"):
            self.store.append_batch(batch_id=batch_id, source="corpus",
                                    records=[record("foreign", 9)])
        (staging / f"{batch_id}.pending.json").unlink()
        self.assertEqual(verify(self.root, sample_size=0)["status"], "PASS")

    def test_validation_before_file_creation(self):
        root = pathlib.Path(self.temp.name) / "fresh"
        store = WellStore(root)
        batch_id = "b20261208T120000Z-corpus-001"
        bad = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user", text="one",
            fidelity="transcript", source="corpus", source_id=None,
            source_seq=1, source_locator="corpus.jsonl:1", batch_id=batch_id)
        bad["text_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "schema validation"):
            store.append_batch(batch_id=batch_id, source="corpus", records=[bad])
        self.assertFalse((root / "ledger.jsonl").exists())
        self.assertFalse((root / "gaps.jsonl").exists())
        with self.assertRaisesRegex(ValueError, "placeholder"):
            store.append_batch(batch_id=batch_id, source="corpus", records=[{}])
        self.assertFalse((root / "ledger.jsonl").exists())

    def test_capture_health_surfaces_verify_index_pending(self):
        import datetime as dt
        from memory_well.capture_health import assess
        now = dt.datetime(2026, 12, 10, 12, tzinfo=dt.timezone.utc)
        state = self.root / "state"
        water = state / "capture-watermarks"
        water.mkdir(parents=True, exist_ok=True)
        stamp = now.isoformat()
        (state / "capture-status.json").write_text(json.dumps({
            "status": "captured", "run": "fixture", "last_seq": 1,
            "updated_at": stamp, "sweep_time_utc": stamp}))
        (water / "conversation-wire-sweep.json").write_text(json.dumps({
            "last_run": "fixture", "last_seq": 1, "updated_at": stamp,
            "sweep_time_utc": stamp}))
        result = assess(self.root, 120, now)
        self.assertFalse(result["healthy"], result)
        self.assertEqual(result["status"], "ledger_unavailable")
        self.assertEqual(result["verify_status"], "unknown")
        self.assertEqual(result["index_status"], "unknown")
        (state / "status.json").write_text(json.dumps({
            "last_status": "FAIL", "verified_head_seq": 1,
            "verified_head_hash": "0" * 64}))
        result = assess(self.root, 120, now)
        self.assertEqual((result["status"], result["healthy"],
                          result["verify_status"]),
                         ("verify_failed", False, "FAIL"))
        (state / "status.json").unlink()
        batch_id = "b20261208T120000Z-corpus-001"
        record = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user", text="one",
            fidelity="transcript", source="corpus", source_id=None,
            source_seq=1, source_locator="corpus.jsonl:1", batch_id=batch_id)
        self.store.append_batch(batch_id=batch_id, source="corpus",
                                records=[record])
        reindex(self.root)
        result = assess(self.root, 120, now)
        self.assertEqual(result["index_status"], "current")
        # Index current but verify never ran on a non-empty well.
        self.assertEqual((result["status"], result["healthy"]),
                         ("verify_unknown", False))
        batch_two = "b20261208T120100Z-corpus-001"
        record_two = make_record(ts_raw="2026-12-08T12:01:00Z", chat_id="main",
            chat_kind="main", speaker="dither", speaker_raw="user", text="two",
            fidelity="transcript", source="corpus", source_id=None,
            source_seq=2, source_locator="corpus.jsonl:2", batch_id=batch_two)
        self.store.append_batch(batch_id=batch_two, source="corpus",
                                records=[record_two])
        result = assess(self.root, 120, now)
        self.assertEqual((result["status"], result["healthy"],
                          result["index_status"], result["index_head_seq"],
                          result["ledger_head_seq"]),
                         ("index_stale", False, "stale", 1, 2))
        staging = self.root / "manifests" / "staging"
        staging.mkdir(exist_ok=True)
        (staging / "b20261208T120200Z-corpus-001.pending.json").touch()
        result = assess(self.root, 120, now)
        self.assertEqual((result["status"], result["pending_batch"]),
                         ("pending_batch", True))




class AdversarialFixTests(unittest.TestCase):
    """P1/P2 regressions: health false-green, cody/dither dedup alias,
    identity-bridge false merge; plus agent_speaker/case/relabel P3s."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name) / "well"
        self.store = WellStore(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def _assess(self, now):
        from memory_well.capture_health import assess
        with patch.dict(os.environ,
                        {"WELL_STATE": str(self.root / "state")}):
            return assess(self.root, 120, now)

    def _receipt(self, now, last_seq):
        state = self.root / "state"
        water = state / "capture-watermarks"
        water.mkdir(parents=True, exist_ok=True)
        stamp = now.isoformat()
        (state / "capture-status.json").write_text(json.dumps({
            "status": "captured", "run": "fixture", "last_seq": last_seq,
            "updated_at": stamp, "sweep_time_utc": stamp}))
        (water / "conversation-wire-sweep.json").write_text(json.dumps({
            "last_run": "fixture", "last_seq": last_seq,
            "updated_at": stamp, "sweep_time_utc": stamp}))

    def _seed_one(self, speaker="dither", raw="user", source_id="m1",
                  source_seq=1, text="one"):
        batch_id = "b20261208T120000Z-wiresweep-001"
        record = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
            chat_kind="main", speaker=speaker, speaker_raw=raw, text=text,
            fidelity="transcript", source="wiresweep", source_id=source_id,
            source_seq=source_seq, source_locator="seed.json#/turns/0",
            batch_id=batch_id)
        self.store.append_batch(batch_id=batch_id, source="wiresweep",
                                records=[record])
        return record

    def _sweep(self, minute, turns, skipped=None):
        turns_path = self.root / f"conversation-wire-sweep-2026-12-08-{minute}-turns.json"
        results_path = self.root / f"conversation-wire-sweep-2026-12-08-{minute}-results.json"
        turns_path.write_text(json.dumps(
            {"turns": turns, "skipped": skipped or []}), encoding="utf-8")
        results_path.write_text(json.dumps({"results": []}), encoding="utf-8")
        return turns_path, results_path

    @staticmethod
    def _turn(eseq, text, msg_id=None, role="user"):
        turn = {"role": role, "ts": "2026-12-08T12:00:00Z", "text": text}
        if eseq is not None:
            turn["eseq"] = eseq
        if msg_id:
            turn["msg_id"] = msg_id
        return turn

    def test_health_corrupt_ledger_receipt_999_not_green(self):
        import datetime as dt
        now = dt.datetime(2026, 12, 10, 12, tzinfo=dt.timezone.utc)
        self._receipt(now, 999)
        (self.root / "ledger.jsonl").write_text("{corrupt\n", encoding="utf-8")
        result = self._assess(now)
        self.assertEqual((result["status"], result["healthy"],
                          result["ledger_status"]),
                         ("ledger_unavailable", False, "corrupt"))

    def test_health_unknown_gates_only_once_established(self):
        import datetime as dt
        now = dt.datetime(2026, 12, 10, 12, tzinfo=dt.timezone.utc)
        self._receipt(now, 0)
        result = self._assess(now)
        self.assertTrue(result["healthy"], result)  # empty/new well
        self.assertEqual((result["verify_status"], result["index_status"]),
                         ("unknown", "unknown"))
        self._seed_one()
        self._receipt(now, 1)
        self.assertEqual(self._assess(now)["status"], "verify_unknown")
        head_seq, head_hash = self.store.head()
        state = self.root / "state"
        (state / "status.json").write_text(json.dumps({
            "last_status": "PASS", "verified_head_seq": head_seq,
            "verified_head_hash": head_hash}))
        result = self._assess(now)
        self.assertEqual((result["status"], result["healthy"],
                          result["verify_current"]),
                         ("index_unknown", False, True))
        reindex(self.root)
        self.assertTrue(self._assess(now)["healthy"])

    def test_health_stale_pass_unavailable_and_mismatch_not_green(self):
        import datetime as dt
        now = dt.datetime(2026, 12, 10, 12, tzinfo=dt.timezone.utc)
        self._seed_one()
        reindex(self.root)
        state = self.root / "state"
        state.mkdir(parents=True, exist_ok=True)
        # Stale PASS: verified an older/other head.
        (state / "status.json").write_text(json.dumps({
            "last_status": "PASS", "verified_head_seq": 0,
            "verified_head_hash": "0" * 64}))
        self._receipt(now, 1)
        result = self._assess(now)
        self.assertEqual((result["status"], result["healthy"],
                          result["verify_current"]),
                         ("verify_stale", False, False))
        # Corrupt verify evidence is unavailable, not unknown/healthy.
        (state / "status.json").write_text("{")
        self.assertEqual(self._assess(now)["status"], "verify_unavailable")
        # Current PASS + current index, but receipt disagrees with head.
        head_seq, head_hash = self.store.head()
        (state / "status.json").write_text(json.dumps({
            "last_status": "PASS", "verified_head_seq": head_seq,
            "verified_head_hash": head_hash}))
        self._receipt(now, 999)
        result = self._assess(now)
        self.assertEqual((result["status"], result["healthy"]),
                         ("receipt_ledger_mismatch", False))
        self._receipt(now, 1)
        self.assertTrue(self._assess(now)["healthy"])
        # Corrupt index file: unavailable, not green.
        (self.root / "index.sqlite").write_bytes(b"not sqlite")
        result = self._assess(now)
        self.assertEqual((result["status"], result["healthy"],
                          result["index_status"]),
                         ("index_unavailable", False, "unavailable"))

    def test_dither_row_recaptured_as_cody_merges_atlas_juno_do_not(self):
        self._seed_one(speaker="dither", raw="dither")
        turns, results = self._sweep("1201", [self._turn(1, "one", "m1")])
        result = capture_sweep(self.root, turns, results)
        self.assertEqual((result["records"], result["merged_into_existing"],
                          result["text_conflicts"]), (0, 1, 0))
        self.assertEqual(self.store.head()[0], 1)
        self.assertEqual(list(self.store.records())[0]["speaker"], "dither")

    def test_juno_row_recaptured_as_atlas_conflicts(self):
        self._seed_one(speaker="juno", raw="assistant")
        turns, results = self._sweep(
            "1201", [self._turn(1, "one", "m1", role="assistant")])
        result = capture_sweep(self.root, turns, results)
        self.assertEqual((result["records"], result["merged_into_existing"],
                          result["text_conflicts"]), (1, 0, 1))
        self.assertEqual([r["speaker"] for r in self.store.records()],
                         ["juno", "atlas"])

    def test_merge_all_alias_and_identity_bridge(self):
        from memory_well.ingest import _merge_all
        batch_id = "b20261208T120000Z-wiresweep-001"
        def candidate(speaker, raw, source_id, source_seq):
            return make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
                chat_kind="main", speaker=speaker, speaker_raw=raw,
                text="one", fidelity="transcript", source="wiresweep",
                source_id=source_id, source_seq=source_seq,
                source_locator=f"{source_id}.json#/turns/{source_seq}",
                batch_id=batch_id)
        records, dedup, conflicts = _merge_all([
            candidate("dither", "dither", "m1", 1),
            candidate("cody", "user", "m1", 1)])
        self.assertEqual((len(records), dedup["message_id"],
                          dedup["text_conflict"]), (1, 1, 0))
        # A(m1,eseq1)+B(m1,eseq2)+C(m2,eseq2): bridged identities are
        # three records with conflicts, never one merged record.
        records, dedup, conflicts = _merge_all([
            candidate("cody", "user", "m1", 1),
            candidate("cody", "user", "m1", 2),
            candidate("cody", "user", "m2", 2)])
        self.assertEqual(len(records), 3)
        self.assertEqual(dedup["text_conflict"], 2)
        self.assertTrue(all("do not both match" in c["reason"]
                            for c in conflicts), conflicts)

    def test_sweep_identity_bridge_conflicts_not_aliases(self):
        turns, results = self._sweep("1200", [
            self._turn(1, "one", "m1"), self._turn(2, "one", "m1"),
            self._turn(2, "one", "m2")])
        result = capture_sweep(self.root, turns, results)
        self.assertEqual((result["records"], result["merged_into_existing"],
                          result["text_conflicts"]), (3, 0, 2))
        gaps = [json.loads(line) for line in
                (self.root / "gaps.jsonl").read_text().splitlines()]
        self.assertTrue(all("do not both match" in g["reason"]
                            for g in gaps), gaps)
        self.assertEqual(verify(self.root)["status"], "PASS")

    def test_sweep_learned_key_then_mismatch_conflicts(self):
        # B legitimately teaches eseq2 for m1; C(m2,eseq2) and
        # D(m1,eseq3) then mismatch a known key and must conflict.
        turns, results = self._sweep("1200", [
            self._turn(None, "one", "m1"), self._turn(2, "one", "m1"),
            self._turn(2, "one", "m2"), self._turn(3, "one", "m1")])
        result = capture_sweep(self.root, turns, results)
        self.assertEqual((result["records"], result["merged_into_existing"],
                          result["text_conflicts"]), (3, 1, 2))

    def test_capture_sweep_agent_speaker_juno_replay(self):
        turns, results = self._sweep("1200", [
            self._turn(1, "hi", "m1"),
            self._turn(2, "hello", "m2", role="assistant"),
            self._turn(3, "explicit", "m3", role="atlas")],
            skipped=[{"role": "assistant", "ts": "2026-12-08T12:00:00Z",
                      "eseq": 4, "msg_id": "m4", "text": "skipped turn",
                      "reason": "fixture"}])
        capture_sweep(self.root, turns, results, agent_speaker="juno")
        self.assertEqual([r["speaker"] for r in self.store.records()],
                         ["cody", "juno", "atlas", "juno"])
        with self.assertRaises(ValueError):
            capture_sweep(self.root, turns, results, agent_speaker="cody")

    def test_speaker_role_case_insensitive_raw_preserved(self):
        self.assertEqual(_speaker("User"), ("cody", "User"))
        self.assertEqual(_speaker("DITHER"), ("cody", "DITHER"))
        self.assertEqual(_speaker("ASSISTANT", agent_speaker="JUNO"),
                         ("juno", "ASSISTANT"))
        self.assertEqual(_speaker("Juno"), ("juno", "Juno"))
        self.assertEqual(_speaker(" Atlas "), ("atlas", " Atlas "))

    def test_duplicate_relabel_rejected(self):
        args = ["well-ingest", "repair-speakers",
                "--relabel", "1:atlas", "--relabel", "1:juno"]
        stderr = io.StringIO()
        with patch.dict(os.environ, {"WELL_HOME": str(self.root)}), \
                patch("sys.argv", args), contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as caught:
                ingest_main()
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("duplicate --relabel", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
