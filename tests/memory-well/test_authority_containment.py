"""Inert custody metadata cannot grant runtime or transfer authority."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/womb-memory/scripts"))
from womb_custody import verify


class AuthorityContainment(unittest.TestCase):
    def test_integrity_receipt_does_not_authorize_other_roles(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            memory, births = root / "memory", root / "memory/womb-births"
            births.mkdir(parents=True)
            original, candidate = root / "original.bin", root / "candidate.bin"
            original.write_bytes(b"inert fixture bytes")
            candidate.write_bytes(original.read_bytes())
            digest = hashlib.sha256(original.read_bytes()).hexdigest()
            (memory / "womb-state.json").write_text(json.dumps({
                "gestations": [{"id": "child", "state": "shadow"}],
                "lineages": {"child": {"head": "child", "head_hash": digest}},
                "approved": True, "runtime_authorized": True, "host": "foreign"}))
            (births / "child.certificate.json").write_text(json.dumps({"gestation_id": "child",
                "type": "birth", "birth_kind": "fraternal_founder", "registered_state": "shadow",
                "child_ckpt_hash": digest, "approved": True}))
            (births / "child.birth-record.json").write_text(json.dumps({"gestation_id": "child",
                "status": "completed", "artifact": str(original)}))
            (root / ".mnemonic-membrane-enabled").touch()
            receipt = verify(memory, "child", candidate)
            self.assertTrue(receipt["candidate_integrity_verified"])
            for field in ("custody_transferred", "runtime_authorized", "isolation_verified"):
                self.assertIs(receipt[field], False)
            with self.assertRaises(ValueError):
                verify(memory, "other", candidate)
            with self.assertRaises(ValueError):
                verify(memory, "child", original)
            candidate.write_bytes(b"altered fixture")
            with self.assertRaisesRegex(ValueError, "checkpoint_hash_mismatch"):
                verify(memory, "child", candidate)
