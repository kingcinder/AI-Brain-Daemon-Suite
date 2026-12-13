"""Synthetic exchange records only. No founder, model, or training process."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import womb_ledger
from womb_lots import write_lot
from womb_twins import TwinStore


@pytest.fixture
def pair(tmp_path):
    store = TwinStore(tmp_path, fixture=True)
    addresses, rows, states = [], {}, []
    for member in ("left", "right"):
        channel = "fixture-" + member
        states.append({"id": member, "state": "gestating", "occupancy_id": "pair"})
        addresses.append({"member": member, "channel": channel, "corpus_sources": ["fixture:"]})
        row = {"row_id": "entry-" + member, "text": "Synthetic observation for " + member,
               "source": "fixture:episode", "validator": "fixture-extractor",
               "tier": "ai_adjudicated_candidate_not_human_gold", "training_eligible": False}
        lot = write_lot(tmp_path / "womb-lots", [row], source="fixture", contract=member, expected=1)
        rows[member] = {"channel": channel, "rows": [{**row, "lot_hash": lot["lot_hash"]}]}
    womb_ledger.append(store.contact.ledger, [{"action": "contact_transition", "attempt_id": "pair",
                       "record": {"terminal": {"outcome": "started", "receipt": {"members": addresses}}}}])
    (tmp_path / "womb-state.json").write_text(json.dumps({"gestations": states}))
    (tmp_path / "womb-sealed-fingerprints.jsonl").write_text(json.dumps({"shingles": ["0" * 64]}) + "\n")
    return store, rows, states


@pytest.mark.parametrize("case", ["absent", "missing", "duplicate", "wrong_pair", "malformed",
                                  "certificate", "birth_certified", "stillbirth_certified", "closed"])
def test_unavailable_before_reading_artifacts(tmp_path, pair, case):
    store, rows, states = pair
    assert store.deliver("pair", "first", "fixture", rows) == ["left", "right"]
    path = tmp_path / "womb-state.json"
    if case == "absent":
        path.unlink()
    elif case == "certificate":
        folder = tmp_path / "womb-births"
        folder.mkdir()
        (folder / "left.certificate.json").write_text("{")
    elif case == "closed":
        womb_ledger.append(store.contact.ledger, [{"action": "gestation_occupancy_closed", "attempt_id": "pair"}])
    elif case.endswith("_certified"):
        womb_ledger.append(store.contact.ledger, [{"event": case, "gestation_id": "left"}])
    else:
        if case == "missing":
            states.pop(0)
        elif case == "duplicate":
            states.append(dict(states[0]))
        elif case == "wrong_pair":
            states[0]["occupancy_id"] = "other"
        else:
            states[0]["state"] = []
        path.write_text(json.dumps({"gestations": states}))
    before = store.contact.ledger.read_bytes()
    assert store.deliver("pair", "first", "fixture", rows) == ["left", "right"]
    with pytest.raises(ValueError, match="unavailable|occupancy_closed"):
        store.deliver("pair", "second", "fixture", rows)
    with pytest.raises(ValueError, match="unavailable|occupancy_closed"):
        store.consume("pair", "left", "first", tmp_path / "absent", {"fault": "fixture"})
    assert store.contact.ledger.read_bytes() == before


def test_concurrent_siblings_and_duplicate_requests(tmp_path, pair):
    store, rows, _ = pair
    womb_ledger.append(store.contact.ledger, [{"event": "birth_certified", "gestation_id": "left"}])

    def send(member):
        try:
            return store.deliver("pair", member, "fixture", {member: rows[member]})
        except ValueError as exc:
            return str(exc)

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(send, ["left", "right"] * 3))
    assert results[::2] == ["placental_delivery_recipient_unavailable"] * 3
    assert results[1::2] == [["right"]] * 3
    assert store.episodes("left") == []
    assert len(store.episodes("right")) == 1
    assert store.episodes("right")[0]["episode"]["row_id"] == "entry-right"


def test_sibling_metadata_consumption_is_isolated(tmp_path, pair):
    import torch
    store, rows, states = pair
    store.deliver("pair", "shared", "fixture", rows)
    states[0]["state"] = "certified"
    (tmp_path / "womb-state.json").write_text(json.dumps({"gestations": states}))
    artifact = tmp_path / "metadata.pt"
    torch.save({"child": "right"}, artifact)
    outcome = {"fault": "synthetic"}
    with pytest.raises(ValueError, match="recipient_unavailable"):
        store.consume("pair", "left", "shared", artifact, outcome)
    with pytest.raises(ValueError, match="missing_delivery"):
        store.consume("pair", "right", "unordered", artifact, outcome)
    receipt = store.consume("pair", "right", "shared", artifact, outcome)
    assert receipt["recipient"] == "right"
    before = store.contact.ledger.read_bytes()
    assert store.consume("pair", "right", "shared", artifact, outcome) == receipt
    assert store.contact.ledger.read_bytes() == before
