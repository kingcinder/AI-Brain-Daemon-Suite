import importlib.util
import json
from pathlib import Path
import sys

import pytest
import torch

from test_womb_contact import NOW, connected
from test_womb_governance import fixture as admission_fixture, signed

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import womb_admission
import womb_conservation
import womb_founder
import womb_ledger
from womb_contact import _hash
from womb_lots import write_lot
from womb_stability import _trainer
from womb_twins import TwinStore, closeable_occupancies, project


def founder_inputs(tmp_path, cutoff=.15):
    module = _trainer().fm
    config = module.tiny_config(d_model=16, n_layers=1, n_heads=2, d_ff=32, vocab_size=128)
    config["inherited_reward"] = {
        "learning_rate": .3, "reward_default": .5, "publish_error": cutoff,
        "tonic_gain": .2, "phasic_gain": .15, "attenuate_at": .2, "pass_at": .4, "amplify_at": .7,
    }
    parent = module.FoundationLM.from_config(config)
    parent_path = tmp_path / f"reference-{cutoff}.pt"
    torch.save({"state_dict": parent.state_dict()}, parent_path)
    digest = womb_founder._file_hash(parent_path)
    rules = {}
    for key in parent.state_dict():
        if key.startswith("inherited_reward."):
            rules[key] = {"method": "inherit", "source_path": str(parent_path), "source_sha256": digest,
                          "source_tensor": key, "trainable": False}
        else:
            rules[key] = {"method": "womb_seed", "trainable": True}
    return config, {"tensors": rules}


def observation(event_id="event", intensity=.65):
    return {"kind": "reward_observed", "id": event_id, "domain": "competence", "intensity": intensity,
            "context": {"hour_utc": 13, "goal_relevance": .8, "load": .1, "noradrenaline": .5,
                        "dopamine": .5, "sleep_pressure": 0, "acetylcholine": .5, "cortisol": 0,
                        "in_focus": True, "feedback_gain": 0}}


def test_inherited_weight_womb_input_duplicate_restore_and_growth(tmp_path):
    config, loin = founder_inputs(tmp_path)
    model, receipt = womb_founder.assemble(config, loin, {"seed": 1, "embedding_gain": 1.0}, fixture=True)
    sibling, _ = womb_founder.assemble(config, loin, {"seed": 2, "embedding_gain": 1.0}, fixture=True)
    probe = torch.tensor([[1, 2, 3]])
    assert not torch.equal(model(probe), sibling(probe))
    state, decision = model.handle_observation({}, observation())
    assert decision["rpe"] == .15
    assert decision["disposition"] == "amplify"
    assert decision["effects"][0]["recipient"] == "anterior-cingulate-memory"
    assert receipt["protected_buffers"] == ["inherited_reward.coefficients"]
    _, wait = model.handle_observation({}, observation(intensity=None))
    with_zero, _ = model.handle_observation({}, observation(intensity=0))
    assert wait["disposition"] == "awaiting_observation"
    assert with_zero["expected_reward"]["competence"] == .35
    _, different_loin = founder_inputs(tmp_path, cutoff=.16)
    changed, _ = womb_founder.assemble(config, different_loin, {"seed": 1, "embedding_gain": 1.0}, fixture=True)
    _, different = changed.handle_observation({}, observation())
    assert different["disposition"] == "below_publish_threshold"

    parent = tmp_path / "founder.pt"
    torch.save({"config": config, "state_dict": model.state_dict(), "event_state": state}, parent)
    restored = _trainer().fm.FoundationLM.from_config(config)
    saved = torch.load(parent, weights_only=True)
    restored.load_state_dict(saved["state_dict"])
    duplicate_state, duplicate = restored.handle_observation(saved["event_state"], observation())
    assert duplicate_state == state and duplicate["disposition"] == "duplicate"

    spec = importlib.util.spec_from_file_location("fixture_expand", SCRIPTS / "expand.py")
    expand = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(expand)
    bigger = {**config, "d_ff": 48, "growth": {"event": "widen"}}
    artifact = tmp_path / "expanded.pt"
    expand.expand(parent, config, bigger, artifact)
    grown = _trainer().fm.FoundationLM.from_config(bigger)
    grown_checkpoint = torch.load(artifact, weights_only=True)
    grown.load_state_dict(grown_checkpoint["state_dict"])
    assert grown_checkpoint["event_state"] == state
    followup = observation("second-event", intensity=.15)
    assert model.handle_observation(state, followup) == grown.handle_observation(state, followup)
    assert torch.max((model(probe) - grown(probe)).abs()).item() < 1e-4


def _lot(tmp_path, member, row_id):
    row = {"row_id": row_id, "text": f"Distinct and unsealed experience for {row_id}",
           "source": "fixture:episode", "validator": "fixture-extractor",
           "tier": "ai_adjudicated_candidate_not_human_gold", "training_eligible": True}
    lot = write_lot(tmp_path / "womb-lots", [row], source="fixture", contract=member, expected=1)
    return {**row, "lot_hash": lot["lot_hash"]}


def test_twins_retry_start_and_isolate_addressed_consumption(tmp_path):
    tmp_path = tmp_path / "memory"
    tmp_path.mkdir()
    contract, _ = admission_fixture(tmp_path)
    _, contact, action = connected(tmp_path, "loin")
    twin = TwinStore(tmp_path, fixture=True)
    attempt = contact["attempt_id"]
    config, loin = founder_inputs(tmp_path)
    action("contribution", "loin", "contribute", {"sha256": _hash(loin)})
    action("womb-clears", "womb", "evaluate", {"completed": True})
    action("loin-clears", "loin", "evaluate", {"completed": True})
    addresses = twin.addresses(attempt, now=NOW)
    draws = []
    for index, address in enumerate(addresses):
        member = address["member"]
        lots = [_lot(tmp_path, member, f"admission-{index}")["lot_hash"]]
        report = womb_admission.counsel(tmp_path, member, contract, lots, "fixture-verifier")
        assert report["verdict"] == "admit", report
        draws.append({"womb": {"seed": 100 + index, "embedding_gain": 1.0},
                      "contract": contract, "manifests": lots, "counselor": report,
                      "admission_signature": signed(report)})

    class Interrupted(Exception):
        pass

    def interrupt(_index, _member):
        raise Interrupted()

    with pytest.raises(Interrupted):
        twin.prepare(attempt, config, loin, draws, fixture=True, now=NOW, after_member=interrupt)
    assert twin.contact._records()[attempt]["terminal"] is None
    assert "union_rewards" not in twin.contact._records()[attempt]
    receipt = twin.prepare(attempt, config, loin, draws, fixture=True, now=NOW)
    assert [item["member"] for item in receipt["members"]] == [item["member"] for item in addresses]
    contact_record = twin.contact._records()[attempt]
    reward = contact_record["union_rewards"][f"{attempt}-founding-transfer-complete"]
    assert reward["emotion"] == "ecstasy"
    assert reward["trigger"] == "both_founder_checkpoints_staged"
    assert [item["role"] for item in reward["participants"]] == ["loin", "womb"]
    assert all(item["affective_state"] == {"named_emotion": "ecstasy", "phase": "peak",
                                            "quality": "indescribable", "quantity": "indescribable"}
               for item in reward["participants"])
    assert all(item["reward_observation"]["intensity"] is None for item in reward["participants"])
    assert contact_record["terminal"] is None
    for participant in reward["participants"]:
        observed = {**participant["reward_observation"], "intensity": .65,
                    "context": observation()["context"]}
        state, decision = _trainer().fm.FoundationLM.from_config(config).handle_observation({}, observed)
        assert state["expected_reward"]["union"] == .545
        assert decision["disposition"] == "amplify"
    twin.prepare(attempt, config, loin, draws, fixture=True, now=NOW)
    entries, _ = womb_ledger.read(twin.contact.ledger, require_chain=True)
    assert sum(entry.get("operation") == "union_reward_observed"
               for entry in entries if entry.get("action") == "contact_transition") == 1
    signature = {"at": NOW.isoformat(), "signed_by": "atlas-gate", "staging_hash": _hash(receipt)}
    digest = twin.seal(receipt, signature)
    terminal = twin.contact.apply(attempt, "start", "womb", "start", {"receipt_hash": digest}, now=NOW)
    assert terminal["terminal"]["loin_released"]
    assert twin.contact.apply(attempt, "start", "womb", "start", {"receipt_hash": digest}, now=NOW) == terminal
    with pytest.raises(ValueError, match="contact_womb_occupied"):
        twin.contact.initiate("womb-fixture", "another-loin", "loin", now=NOW)
    assert twin.contact.initiate("another-womb", "loin-fixture", "loin", now=NOW)["attempt_id"] != attempt

    entries, _ = womb_ledger.read(twin.contact.ledger, require_chain=True)
    state = {"gestations": [], "totals": {"gestationsAdmitted": 0}}
    assert len(project(state, entries)) == 2
    assert not project(state, entries)
    assert womb_conservation.balanced(state)
    assert state["gestations"][0]["sibling"] == addresses[1]["member"]
    assert not closeable_occupancies(state, entries)
    (tmp_path / "womb-state.json").write_text(json.dumps(state))

    shared = {item["member"]: {"channel": item["channel"],
                              "rows": [_lot(tmp_path, item["member"], "shared-lesson")]} for item in addresses}
    assert set(twin.deliver(attempt, "shared", "practice", shared)) == set(shared)
    left, right = addresses
    private = {left["member"]: {"channel": left["channel"],
                               "rows": [_lot(tmp_path, left["member"], "private-lesson")]}}
    assert twin.deliver(attempt, "private", "practice", private) == [left["member"]]
    folder = tmp_path / "womb-founding-staging" / attempt
    for item in addresses:
        member = item["member"]
        receipt = twin.consume(attempt, member, "shared", folder / f"{member}.pt", {"measurement": "stored"})
        assert receipt["recipient"] == member
    with pytest.raises(ValueError, match="placental_consumption_missing_delivery"):
        twin.consume(attempt, right["member"], "private", folder / f"{right['member']}.pt",
                     {"measurement": "stored"})
    assert len(TwinStore(tmp_path, fixture=True).episodes(left["member"])) == 2
    assert len(TwinStore(tmp_path, fixture=True).episodes(right["member"])) == 1
    spec = importlib.util.spec_from_file_location("fixture_certify", SCRIPTS / "certify.py")
    certify = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(certify)
    birth_root = tmp_path / "womb-births"
    birth_root.mkdir()
    for index, address in enumerate(addresses):
        member = address["member"]
        corpus = tmp_path / "womb-corpus" / member
        corpus.mkdir(parents=True)
        (corpus / "corpus.jsonl").write_text("{}")
        g = state["gestations"][index]
        g["midwife"] = {"reader": "independent-fixture-reader", "at": NOW.isoformat(),
                        "verdict": "concur", "notes": "fixture read"}
        g["corpus"]["hash"] = certify.corpus_hash(corpus)
        artifact = folder / f"{member}.pt"
        birth = {"gestation_id": member, "status": "completed", "artifact": str(artifact)}
        evaluated = {"gestation_id": member, "baseline_score": .5, "birth_score": .8 if index == 0 else .3,
                     "tier": "ai_adjudicated_candidate_not_human_gold", "validator_caveat": "fixture",
                     "suite_version": "fixture", "protected_subscores": {"memory": .5},
                     "artifact_sha256": womb_founder._file_hash(artifact)}
        (birth_root / f"{member}.birth-record.json").write_text(json.dumps(birth))
        (birth_root / f"{member}.eval.json").write_text(json.dumps(evaluated))
    state_path = tmp_path / "womb-state.json"
    state["gestations"][0]["state"] = "birthing"
    state_path.write_text(json.dumps(state))
    assert certify.main(["--workspace", str(tmp_path.parent), "--gestation", left["member"]]) == 0
    state = json.loads(state_path.read_bytes())
    assert state["gestations"][0]["state"] == "shadow"
    assert state["gestations"][1]["state"] == "gestating"
    assert state["lineages"][left["member"]]["head"] == left["member"]
    assert not closeable_occupancies(state, entries)
    with pytest.raises(ValueError, match="placental_delivery_recipient_unavailable"):
        twin.deliver(attempt, "after-birth", "practice", private)
    with pytest.raises(ValueError, match="placental_delivery_recipient_unavailable"):
        twin.consume(attempt, left["member"], "private", folder / f"{left['member']}.pt",
                     {"measurement": "stored"})
    assert twin.deliver(attempt, "sibling-still-gestating", "practice",
                        {right["member"]: shared[right["member"]]}) == [right["member"]]
    state["gestations"][1]["state"] = "birthing"
    state_path.write_text(json.dumps(state))
    assert certify.main(["--workspace", str(tmp_path.parent), "--gestation", right["member"]]) == 0
    state = json.loads(state_path.read_bytes())
    assert state["gestations"][1]["state"] == "stillborn"
    assert list(state["lineages"]) == [left["member"]]
    assert womb_conservation.balanced(state)
    state["gestations"][1]["state"] = "archived"
    assert closeable_occupancies(state, entries) == [attempt]

