import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import womb_custody


@pytest.fixture
def founder(tmp_path):
    memory = tmp_path / "memory"
    births = memory / "womb-births"
    births.mkdir(parents=True)
    original = births / "original.pt"
    candidate = tmp_path / "candidate.pt"
    original.write_bytes(b"synthetic checkpoint")
    candidate.write_bytes(original.read_bytes())
    digest = hashlib.sha256(original.read_bytes()).hexdigest()
    state = {"gestations": [{"id": "child", "state": "shadow"}],
             "lineages": {"child": {"head": "child", "head_hash": digest}}}
    (memory / "womb-state.json").write_text(json.dumps(state))
    (births / "child.certificate.json").write_text(json.dumps({
        "gestation_id": "child", "type": "birth", "birth_kind": "fraternal_founder",
        "registered_state": "shadow", "child_ckpt_hash": digest}))
    (births / "child.birth-record.json").write_text(json.dumps({
        "gestation_id": "child", "status": "completed", "artifact": str(original)}))
    return memory, candidate, original


def test_preflight_is_read_only_and_does_not_authorize_runtime(founder):
    memory, candidate, original = founder
    before = {p: p.read_bytes() for p in memory.rglob("*") if p.is_file()}
    result = womb_custody.verify(memory, "child", candidate)
    assert result["candidate_integrity_verified"]
    assert not result["custody_transferred"]
    assert not result["runtime_authorized"]
    assert not result["isolation_verified"]
    assert before == {p: p.read_bytes() for p in memory.rglob("*") if p.is_file()}


def test_candidate_tampering_refused(founder):
    memory, candidate, _ = founder
    candidate.write_bytes(b"changed")
    with pytest.raises(ValueError, match="checkpoint_hash_mismatch"):
        womb_custody.verify(memory, "child", candidate)


def test_womb_owned_candidate_refused(founder):
    memory, _, original = founder
    with pytest.raises(ValueError, match="outside_womb_memory"):
        womb_custody.verify(memory, "child", original)


def test_uncertified_child_refused(founder):
    memory, candidate, _ = founder
    path = memory / "womb-state.json"
    state = json.loads(path.read_bytes())
    state["gestations"][0]["state"] = "birthing"
    path.write_text(json.dumps(state))
    with pytest.raises(ValueError, match="member_not_certified_shadow"):
        womb_custody.verify(memory, "child", candidate)


def test_missing_certificate_refused(founder):
    memory, candidate, _ = founder
    (memory / "womb-births" / "child.certificate.json").unlink()
    with pytest.raises(FileNotFoundError):
        womb_custody.verify(memory, "child", candidate)
