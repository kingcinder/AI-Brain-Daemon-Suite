"""Synthetic schema and evidence-discontinuity checks for the Well reader."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/memory-well/scripts"))
from memory_well.cli import evidence_reference
from memory_well.ledger import WellStore, make_record
from memory_well.verify import _gap_record_error, _ledger_record_error, verify


class ReferenceCompatibility(unittest.TestCase):
    def test_schema_version_is_integer_and_unknown_fields_survive(self):
        batch = "b20261208T120000Z-corpus-001"
        record = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
            chat_kind="main", speaker="cody", speaker_raw="user", text="fixture",
            fidelity="transcript", source="corpus", source_id=None, source_seq=1,
            source_locator="fixture:1", batch_id=batch)
        with tempfile.TemporaryDirectory() as temp:
            store = WellStore(Path(temp))
            store.append_batch(batch_id=batch, source="corpus", records=[record])
            row = next(store.records())
            row["extension"] = {"preserve": True}
            self.assertIsNone(_ledger_record_error(row))
            for version in (True, 1.0, "1", 0, 2, None):
                self.assertIsNotNone(_ledger_record_error({**row, "v": version}))
            gap = dict(v=1, gap_id="fixture", kind="missing_span", chat_id="main",
                chat_kind="main", bounds={"ts_from": "2026-12-08T12:00:00Z"},
                expected_count=1, reason="fixture", evidence_locator="fixture",
                linked_seqs=[], discovered_by=batch, discovered_at="2026-12-08T12:00:00Z",
                status="open", filled_by=[], prev_gap_hash="0" * 64, gap_hash="0" * 64)
            self.assertIsNone(_gap_record_error(gap))
            for version in (True, 1.0, "1", 0, 2, None):
                self.assertIsNotNone(_gap_record_error({**gap, "v": version}))

    def test_earlier_tamper_cannot_reuse_current_head_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root, state = Path(temp) / "well", Path(temp) / "state"
            batch = "b20261208T120000Z-corpus-001"
            records = [make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
                chat_kind="main", speaker="cody", speaker_raw="user", text=f"fixture {i}",
                fidelity="transcript", source="corpus", source_id=None, source_seq=i,
                source_locator=f"fixture:{i}", batch_id=batch) for i in (1, 2)]
            store = WellStore(root)
            store.append_batch(batch_id=batch, source="corpus", records=records)
            rows = list(store.records())
            self.assertEqual(verify(root, sample_size=0)["status"], "PASS")
            state.mkdir()
            (state / "status.json").write_text(json.dumps({"last_status": "PASS",
                "verified_head_seq": 2, "verified_head_hash": rows[1]["hash"]}), encoding="utf-8")
            with patch.dict(os.environ, {"WELL_STATE": str(state)}):
                self.assertTrue(evidence_reference(root, 2, rows[1]["hash"])["verified"])
                ledger = root / "ledger.jsonl"
                ledger.write_bytes(ledger.read_bytes().replace(b"fixture 1", b"altered 1"))
                before = ledger.read_bytes()
                self.assertFalse(evidence_reference(root, 2, rows[1]["hash"])["verified"])
                self.assertEqual(ledger.read_bytes(), before)
