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


if __name__ == "__main__":
    unittest.main()
