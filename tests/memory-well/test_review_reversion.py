"""Synthetic selected-evidence review and reversion. No live semantic evaluator."""
import contextlib
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "skills/memory-well/scripts"),
                str(ROOT / "skills/mnemonic-membrane/scripts")]
from memory_well.ledger import WellStore, make_record
from membrane import digest, plan, recall, surface
from reconsolidate import reconsolidate


def sequential_windows_lock():
    if os.name != "nt":
        return contextlib.nullcontext()
    import msvcrt
    def flock(fd, _):
        fd = fd.fileno() if hasattr(fd, "fileno") else fd
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
    # Windows substitute for the single-threaded fixture only.
    return patch.dict(sys.modules, {"fcntl": types.SimpleNamespace(LOCK_EX=1, flock=flock)})


class ReviewReversion(unittest.TestCase):
    def test_selected_evidence_review_and_reversion(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ws, well, state = root / "workspace", root / "well", root / "state"
            (ws / "memory").mkdir(parents=True)
            (ws / ".mnemonic-membrane-enabled").touch()
            state.mkdir()
            batch = "b20261208T120000Z-legacy_store-001"
            record = make_record(ts_raw="2026-12-08T12:00:00Z", chat_id="main",
                chat_kind="main", speaker="cody", speaker_raw="user", text="Original wording.",
                fidelity="verbatim", source="legacy_store", source_id=None, source_seq=1,
                source_locator="fixture:1", batch_id=batch)
            store = WellStore(well)
            store.append_batch(batch_id=batch, source="legacy_store", records=[record])
            row = next(store.records())
            (state / "status.json").write_text(json.dumps({"last_status": "PASS",
                "verified_head_seq": 1, "verified_head_hash": row["hash"]}), encoding="utf-8")
            index = ws / "memory/index.json"
            index.write_text(json.dumps({"memories": [{"id": "m1", "content": "Original wording.",
                "timesReinforced": 4, "well_refs": [{"seq": 1, "hash": row["hash"]}]}]}), encoding="utf-8")
            original = (well / "ledger.jsonl").read_bytes()
            with patch.dict(os.environ, {"WELL_STATE": str(state)}), sequential_windows_lock():
                plan(ws)
                request = {"memory_id": "m1", "expected_hash": digest("Original wording."),
                           "content": "Changed wording.", "reason": "synthetic proposal"}
                self.assertEqual(reconsolidate(ws, request)["version"], 2)
                self.assertEqual(len(plan(ws)["selected"]), 1)
                review = surface(ws, well, "m1")
                self.assertEqual(review["status"], "review_required")
                self.assertEqual(review["evidence"][0]["text"], "Original wording.")
                ledger = well / "ledger.jsonl"
                ledger.write_bytes(original.replace(b"Original wording.", b"Altered wording."))
                self.assertEqual(surface(ws, well, "m1")["status"], "archive_integrity_failed")
                ledger.write_bytes(original)
                # The fixture reviewer chooses the known original wording.
                current = {**request, "expected_hash": digest("Changed wording."),
                           "content": review["evidence"][0]["text"], "reason": "fixture review reversion"}
                self.assertEqual(reconsolidate(ws, current)["version"], 3)
                before = index.read_bytes()
                self.assertEqual(reconsolidate(ws, {**current, "expected_hash": digest(current["content"])})["status"], "unchanged")
                self.assertEqual(index.read_bytes(), before)
                self.assertEqual(recall(ws, "m1", .5, .5, .5, 0)["interpretation"], "Original wording.")
                saved = json.loads(before)["memories"][0]
                self.assertEqual(saved["timesReinforced"], 4)
                self.assertEqual([h["hash"] for h in saved["interpretationHistory"]],
                                 [digest("Original wording."), digest("Changed wording.")])
                self.assertEqual((well / "ledger.jsonl").read_bytes(), original)
                self.assertEqual(surface(ws, well, "m1")["status"], "interpretation_changed")
                # A fresh plan must still reject the altered archive.
                plan(ws)
                self.assertEqual(surface(ws, well, "m1")["status"], "not_selected")
