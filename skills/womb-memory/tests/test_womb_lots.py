import importlib.util
import json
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

