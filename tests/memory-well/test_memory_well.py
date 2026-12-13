import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
import contextlib
import io
import os

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "skills/memory-well/scripts"))
from memory_well.canonical import canonical_bytes
from memory_well.cli import main as well_main, reindex
from memory_well.ingest import capture_sweep, repair_speaker_labels, _speaker, main as ingest_main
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
        stamp = dt.datetime.fromisoformat(status["updated_at"].replace("Z", "+00:00"))
        self.assertTrue(assess(self.root, 120, stamp)["healthy"])
        self.assertEqual(assess(self.root, 120, stamp + dt.timedelta(seconds=121))["status"],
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
        status = {"status": "captured", "run": "fixture", "last_seq": 1,
                  "updated_at": now.isoformat()}
        (state / "capture-status.json").write_text(json.dumps(status))
        watermark = water / "conversation-wire-sweep.json"
        current = {"last_run": "fixture", "last_seq": 1, "updated_at": now.isoformat()}
        watermark.write_text(json.dumps(current))
        self.assertTrue(assess(self.root, 120, now)["healthy"])
        self.assertTrue(assess(self.root, 120, now + dt.timedelta(seconds=120))["healthy"])
        self.assertEqual(assess(self.root, 120, now + dt.timedelta(seconds=121))["status"], "missed_capture")
        self.assertEqual(assess(self.root, 120, now - dt.timedelta(seconds=1))["status"], "future_capture_timestamp")
        for change in ({"last_run": "other"}, {"last_seq": True},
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
            "last_run": "private-source-id", "last_seq": 1, "updated_at": stamp}))
        (state / "capture-status.json").write_text(json.dumps({
            "status": "captured", "run": "private-source-id", "last_seq": 1,
            "updated_at": stamp}))
        with patch("memory_well.scheduled_monitor.subprocess.run",
                   return_value=subprocess.CompletedProcess([], 0, "", "")) as publish:
            receipt, code = run(workspace, now)
            self.assertEqual(code, 2)
            self.assertEqual(receipt["status"], "missed_capture")
            args = publish.call_args.args[0]
            payload = json.loads(args[args.index("--payload") + 1])
            self.assertEqual(set(payload), {"status", "healthy", "age_seconds"})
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
        turns = self.root / "conversation-wire-sweep-2026-12-08-1200-turns.json"
        results = self.root / "conversation-wire-sweep-2026-12-08-1200-results.json"
        # Supply the full independent verifier's minimum fidelity sample.
        turns.write_text(json.dumps({"turns": [{"role": "user",
            "ts": "2026-12-08T12:00:00Z", "eseq": i,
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
            with sqlite3.connect(self.root / "index.sqlite") as db:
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


if __name__ == "__main__":
    unittest.main()
