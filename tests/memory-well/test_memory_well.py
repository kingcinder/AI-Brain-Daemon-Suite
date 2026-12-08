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
from memory_well.ingest import capture_sweep, repair_speaker_labels, _speaker
from memory_well.ledger import WellStore, make_record
from memory_well.verify import verify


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


if __name__ == "__main__":
    unittest.main()

