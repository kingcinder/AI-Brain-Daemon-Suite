import importlib.util
import json
import os
import shutil
import subprocess
from pathlib import Path
import sys

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from womb_lots import LotIntake, recount_lot, write_lot


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def row():
    return {"row_id": "row-1", "source": "hippocampus-memory:lesson",
            "tier": "harness_transcript_unadjudicated", "validator": "fixture",
            "text": "Admissible test text"}


def test_counted_lot_recounts_and_rejects_modified_rows(tmp_path):
    entry = row()
    manifest = write_lot(tmp_path, [entry], source="fixture", contract="child", expected=2)
    key = manifest["lot_hash"]
    assert manifest["recount"] == "SHORTFALL"
    assert recount_lot(tmp_path, key) == (manifest, [entry])
    tagged = {**entry, "lot_hash": key}
    assert LotIntake(tmp_path, "child").refusal(tagged) is None
    assert LotIntake(tmp_path, "sibling").refusal(tagged) == "feedstock_lot_wrong_contract"
    assert LotIntake(tmp_path, "child", {key}).refusal(tagged) == "feedstock_lot_recalled"
    assert LotIntake(tmp_path, "child").refusal({**tagged, "tier": "human_gold"}) == "feedstock_lot_row_mismatch"
    with (tmp_path / key / "rows.jsonl").open("a") as stream:
        stream.write("{}\n")
    with pytest.raises(ValueError, match="lot_file_hash_mismatch"):
        recount_lot(tmp_path, key)


def test_both_intake_paths_reject_unlotted_item(tmp_path, monkeypatch):
    pf = _load("placenta-filter")
    cons = _load("consolidate")
    corpus = tmp_path / "womb-corpus"
    state = tmp_path / "womb-state.json"
    state.write_text("{}")
    inbox = corpus / "experience" / "inbox.jsonl"
    inbox.parent.mkdir(parents=True)
    inbox.write_text(json.dumps(row()) + "\n")
    monkeypatch.setattr(cons, "_phase", lambda *_: "asleep")
    prefixes = ["hippocampus-memory:"]
    decisions = pf.intake_rows([row()], [], LotIntake(tmp_path / "womb-lots", "child"),
                               allowed_source_prefixes=prefixes)
    assert decisions[0]["decision"] == "refuse"
    assert decisions[0]["reason"] == "feedstock_unlotted"
    result = cons.consolidate(state, corpus, "2026-12-04T20:00:00Z", prefixes)
    assert result["consolidated_rows"] == 0
    rejected = next(record for record in map(json.loads, (inbox.parent / "rejected.jsonl").read_text().splitlines())
                    if record["row_id"] == "row-1")
    assert rejected["reason"] == "feedstock_unlotted"


def test_lot_directory_preserves_inherited_named_user_acl(tmp_path):
    if os.name != "posix" or not shutil.which("setfacl") or not shutil.which("getfacl"):
        pytest.skip("POSIX ACL tools unavailable")
    root = tmp_path / "womb-lots"
    root.mkdir(mode=0o750)
    subprocess.run(["setfacl", "-m", "u:nobody:r-x,g::---,m::r-x,d:u:nobody:r-x,d:g::---,d:m:r-x", str(root)],
                   check=True, capture_output=True, text=True)

    manifest = write_lot(root, [row()], source="fixture", contract="child", expected=1)
    access_acl = subprocess.run(["getfacl", "-cp", str(root / manifest["lot_hash"])],
                                check=True, capture_output=True, text=True).stdout

    assert "user:nobody:r-x" in access_acl
    assert "mask::r-x" in access_acl
    assert "group::---" in access_acl


def test_lot_directory_without_default_acl_stays_private(tmp_path):
    if os.name != "posix":
        pytest.skip("POSIX mode semantics required")
    root = tmp_path / "womb-lots"
    root.mkdir(mode=0o755)
    manifest = write_lot(root, [row()], source="fixture", contract="child", expected=1)

    assert (root / manifest["lot_hash"]).stat().st_mode & 0o777 == 0o700

