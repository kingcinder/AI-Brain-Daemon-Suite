from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sys

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import womb_bars
from womb_contact import ContactStore
import womb_ledger
import womb_mode
import womb_stability

NOW = datetime(2026, 12, 4, 20, tzinfo=timezone.utc)


def connected(tmp_path, initiator):
    store = ContactStore(tmp_path)
    original = store.initiate("womb-fixture", "loin-fixture", initiator, now=NOW)
    attempt = original["attempt_id"]
    assert store.initiate("womb-fixture", "loin-fixture", "womb", now=NOW)["attempt_id"] == attempt

    def action(key, role, method, details=None, seconds=0):
        return store.apply(attempt, key, role, method, details, now=NOW + timedelta(seconds=seconds))

    with pytest.raises(ValueError, match="contact_exchange_not_reciprocal"):
        action("early", "loin", "contribute", {"sha256": "a" * 64})
    action("womb-online", "womb", "connect")
    action("loin-online", "loin", "connect")
    terms = {"bar_registry": womb_bars.identity(womb_bars.load_registry()), "sustain_seconds": 4,
             "challenge_seconds": 7, "recovery_seconds": 5, "term_seconds": 40,
             "disqualifiers": {"layout": {"evidence_kind": "mismatch",
                                          "counterevidence_kind": "matched-recount"}}}
    record = action("terms", "womb", "lock_terms", terms)
    return store, record, action


@pytest.mark.parametrize("initiator", ["womb", "loin"])
def test_clearance_is_binding_across_silence_recovery_and_expiry(tmp_path, initiator):
    store, record, action = connected(tmp_path, initiator)
    attempt = record["attempt_id"]
    other = "loin" if initiator == "womb" else "womb"
    pending = action("pending", other, "evaluate", {"completed": False}, 1)
    assert pending["clearances"] == {}
    first = action("first-clear", initiator, "evaluate", {"completed": True, "uncertain": True}, 2)
    assert not store.permits_dispatch(initiator, record["pair"][initiator], attempt, contract_serving=False, now=NOW + timedelta(seconds=2))
    assert store.permits_dispatch(initiator, record["pair"][initiator], attempt, contract_serving=True, now=NOW + timedelta(seconds=2))
    action("disconnect", other, "disconnect", seconds=3)
    with pytest.raises(ValueError, match="contact_exchange_not_reciprocal"):
        action("withdrawn-transfer", "loin", "contribute", {"sha256": "a" * 64}, seconds=4)
    restored = action("reconnect", other, "connect", seconds=5)
    assert restored["clearances"] == first["clearances"]
    second = action("second-clear", other, "evaluate", {"completed": True}, 6)
    assert len(second["clearances"]) == 2
    assert action("second-clear", other, "evaluate", {"completed": True}, 7) == second
    expired = action("race-start", "womb", "start", {}, 40)
    assert expired["terminal"]["outcome"] == "expired"
    restored_store = ContactStore(tmp_path)
    assert restored_store.apply(attempt, "late-tick", "loin", "tick", now=NOW + timedelta(seconds=41)) == expired
    entries, _ = womb_ledger.read(store.ledger, require_chain=True)
    assert sum(bool(item["record"]["terminal"]) for item in entries) == 1


def _evidence(root, record, role, kind, claim=None):
    document = {"attempt_id": record["attempt_id"], "condition": "layout", "kind": kind,
                "by": role, "claim_sha256": claim, "measurement": {"shape": [8, 16]}}
    payload = json.dumps(document).encode()
    digest = hashlib.sha256(payload).hexdigest()
    path = root / "womb-contact-evidence" / record["attempt_id"]
    path.mkdir(parents=True, exist_ok=True)
    (path / f"{digest}.json").write_bytes(payload)
    return {"condition": "layout", "kind": kind, "sha256": digest, "claim_sha256": claim}


@pytest.mark.parametrize("arbitration,outcome", [
    ("defeated", None), ("upheld", "denied"), ("waived", "denied"), ("unused", "denied"),
])
def test_denial_requires_sustained_evidence_and_has_one_challenge(tmp_path, arbitration, outcome):
    _, record, action = connected(tmp_path, "loin")
    claim = _evidence(tmp_path, record, "womb", "mismatch")
    first = action("claim1", "womb", "evaluate", {**claim, "completed": True}, 1)
    assert "challenge_until" not in first["denial"]
    proven = action("claim2", "womb", "evaluate", {**claim, "completed": True}, 5)
    assert proven["denial"]["challenge_until"]
    if arbitration == "unused":
        final = action("window", "loin", "tick", seconds=12)
    elif arbitration == "waived":
        final = action("waiver", "loin", "waive", seconds=6)
    elif arbitration == "upheld":
        final = action("weak", "loin", "challenge", {"sha256": "c" * 64}, 6)
    else:
        counter = _evidence(tmp_path, record, "loin", "matched-recount", claim["sha256"])
        final = action("counter", "loin", "challenge", counter, 6)
        assert final["challenge_used"] and "womb" in final["clearances"]
        with pytest.raises(ValueError, match="contact_challenge_unavailable"):
            action("again", "loin", "challenge", counter, 7)
    assert (final.get("terminal") or {}).get("outcome") == outcome


def test_mode_requires_gate_act_and_current_repass(tmp_path):
    bars = womb_bars.identity(womb_bars.load_registry())
    enter = {"signed_by": "atlas-gate", "at": "2020-01-01T00:00:00+00:00",
             "act_id": "enter", "mode": "cpu_degraded", "cause": "driver changed",
             "bar_registry": bars, "invalidated_gate": "S1", "failure_evidence": "fixture"}
    with pytest.raises(ValueError, match="training_mode_requires_signed_gate_act"):
        womb_mode.decide([], {**enter, "signed_by": "womb"})
    event = womb_mode.decide([], enter)
    assert womb_mode.current([event])["mode"] == "cpu_degraded"
    exit_act = {**enter, "mode": "directml", "act_id": "exit"}
    with pytest.raises(ValueError, match="training_mode_ladder_repass_required"):
        womb_mode.decide([event], exit_act, fingerprint="current")
    stability_bars = womb_bars.load_registry()["bars"]["stability"]
    pass_s0 = womb_stability.record_attempt(
        tmp_path, "S0", "current", {},
        {"seconds": stability_bars["S0"]["seconds"], "losses": [2.0, 1.0]})
    pass_s1 = womb_stability.record_attempt(
        tmp_path, "S1", "current", {},
        {"seconds": stability_bars["S1"]["seconds"], "losses": [2.0, 1.0]})
    assert womb_mode.decide([event], exit_act, [pass_s0, pass_s1], "current")["mode"] == "directml"

