import importlib.util
import json
from pathlib import Path
import sys

import pytest
import torch

from test_womb_twins import founder_inputs, observation

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "foundation"))

import inherited_flows as flows
import womb_blocks
import womb_founder

CATALOG, MAP_HASH = flows.load_map()
ROUTES = CATALOG["routes"]


def make_event(route, *, event_id="input", revision=1, delay=0, record=None):
    return {"id": event_id, "child": "child-proof", "flow": route["id"],
            "owner": route["state_owner"], "observed_at": 20, "deliver_after": 20 + delay,
            "revision": revision, "record": record if record is not None else {"measured": {"a": 1}}}


def exercise(model, route):
    router = model.flow_router
    prior = router.new_state("child-proof")
    first = make_event(route, delay=5)
    pending, deferred = model.handle_flow(prior, first, 20)
    assert deferred["action"] == "deferred" and deferred["effects"] == []
    assert router.release_ready(pending, 24) == (pending, [])
    after, receipts = router.release_ready(pending, 25)
    assert len(receipts) == 1
    receipt = receipts[0]
    expected = {"append": "appended", "merge": "merged", "replace": "replaced"}
    assert receipt["action"] == expected[route["semantics"]]
    assert receipt["state_owner"] == route["state_owner"]
    assert set(effect["recipient"] for effect in receipt["effects"]) == set(route["recipients"])
    key = "input" if route["semantics"] == "append" else "snapshot"
    assert after["stores"][route["store"]][key]["record"] == first["record"]
    dupe_state, dupe_decision = model.handle_flow(after, first, 26)
    assert dupe_state == after and dupe_decision == {"action": "duplicate", "flow": route["id"], "effects": []}
    assert router.release_ready(after, 26) == (after, [])
    for effect in receipt["effects"]:
        recipient = effect["recipient"]
        assert router.pending_effects(after, recipient) == [effect]
        assert effect["delivery"] == ("one_time" if route["queue"] else "state_update")
        with pytest.raises(ValueError, match="child_flow_ack_recipient_mismatch"):
            router.acknowledge(after, effect["id"], "impostor", "receipt")
        after = router.acknowledge(after, effect["id"], recipient, "receipt")
        assert router.acknowledge(after, effect["id"], recipient, "receipt") == after
        assert router.pending_effects(after, recipient) == []
    second = make_event(route, event_id="newer", revision=2, record={"measured": {"b": 2}})
    updated, next_receipt = model.handle_flow(after, second, 26)
    if route["semantics"] == "append":
        assert len(updated["stores"][route["store"]]) == 2
    else:
        result = updated["stores"][route["store"]]["snapshot"]["record"]
        expected_record = {"measured": {"a": 1, "b": 2}} if route["semantics"] == "merge" else second["record"]
        assert result == expected_record
        late = make_event(route, event_id="older", revision=1)
        unchanged, stale = model.handle_flow(updated, late, 27)
        assert stale["action"] == "stale"
        assert unchanged["stores"] == updated["stores"]
    return updated, (receipt, next_receipt), first


@pytest.fixture(scope="module")
def mapped_model():
    config = womb_blocks.TRAINER.fm.tiny_config(d_model=16, n_layers=1, n_heads=2,
                                               d_ff=32, vocab_size=128, child_flow_map_hash=MAP_HASH)
    return womb_blocks.build_model(config, None)


@pytest.mark.parametrize("route", ROUTES, ids=[route["id"] for route in ROUTES])
def test_mapped_flow_delivery(mapped_model, route, tmp_path):
    state, receipts, first = exercise(mapped_model, route)
    artifact = tmp_path / "restored.pt"
    torch.save({"flow_state": state, "state_dict": mapped_model.state_dict()}, artifact)
    restored = torch.load(artifact, weights_only=True)
    model = womb_blocks.build_model(mapped_model.cfg, None)
    model.load_state_dict(restored["state_dict"])
    repeated_state, decision = model.handle_flow(restored["flow_state"], first, 28)
    assert repeated_state == state and decision["action"] == "duplicate"
    assert tuple(receipts[0]["effects"]) != ()


def test_four_reward_edges_share_one_child_transition(tmp_path):
    config, _ = founder_inputs(tmp_path)
    model = womb_blocks.build_model({**config, "child_flow_map_hash": MAP_HASH}, None)
    empty = model.flow_router.new_state("child-proof")
    after, choice, receipts = model.handle_reward_flow(empty, observation(), 10)
    assert choice["disposition"] == "amplify"
    assert [receipt["flow"] for receipt in receipts] == ["reward-state", "brain-signals",
                                                       "thalamus-state", "conflict-state"]
    assert after["stores"]["memory/reward-state.json"]["snapshot"]["record"]["expected_reward"] == {
        "competence": .545
    }
    assert after["stores"]["memory/conflict-state.json"]["rpe_competence"]["record"]["recipient"] == (
        "anterior-cingulate-memory"
    )
    assert "memory/acc-state.json" not in after["stores"]
    state, duplicate, emitted = model.handle_reward_flow(after, observation(), 11)
    assert state == after and duplicate["disposition"] == "duplicate" and emitted == []
    zero = observation("quiet", intensity=.545)
    _, quiet, receipts = model.handle_reward_flow(after, zero, 10)
    assert quiet["disposition"] == "below_publish_threshold" and len(receipts) == 1
    assert receipts[0]["action"] == "merged"


def measure_parity(mapped_model, tmp_path):
    config = mapped_model.cfg
    input = tmp_path / "parent.pt"
    state = mapped_model.flow_router.new_state("child-proof")
    first = ROUTES[0]
    state, _ = mapped_model.handle_flow(state, make_event(first), 20)
    torch.save({"config": config, "state_dict": mapped_model.state_dict(),
                "child": "child-proof", "flow_state": state}, input)
    def row(name):
        return {"row_id": name, "text": f"A separate training row for {name}"}
    mix = {"new": [row("fresh")], "replay": [row("replay")], "anchor": [row("anchor")]}
    run = {"run_id": "verify", "child": "child-proof", "config": config,
           "parent": {"path": str(input), "sha256": womb_founder._file_hash(input)},
           "factors": {"projection": "blocks.0.qkv", "rank": 2, "scale": 1.0},
           "steps": 2, "block_steps": 2, "seed": 17, "probes": ["test probe"],
           "mix": {"corpus_version": "wiring-fixture", "categories": mix}}
    out = tmp_path / "training"
    result = womb_blocks.run_blocks(run, out, mode="fixture")
    assert result["step"] == 2
    trained_artifact = out / "verify" / "block-000000000002.pt"
    trained_case = torch.load(trained_artifact, weights_only=True)
    assert trained_case["flow_state"] == state
    trained = womb_blocks.build_model(config, run["factors"])
    trained.load_state_dict(trained_case["state_dict"])

    spec = importlib.util.spec_from_file_location("womb_route_expand", SCRIPTS / "expand.py")
    expand = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(expand)
    wider = {**config, "d_ff": 48, "growth": {"event": "widen"}}
    target = tmp_path / "widened.pt"
    expand.expand(input, config, wider, target)
    grown = womb_blocks.build_model(wider, None)
    grown_case = torch.load(target, weights_only=True)
    grown.load_state_dict(grown_case["state_dict"])
    assert grown_case["flow_state"] == state
    for route in ROUTES:
        expected, receipts, _ = exercise(mapped_model, route)
        assert exercise(trained, route)[:2] == (expected, receipts)
        assert exercise(grown, route)[:2] == (expected, receipts)
    return {"mapped_flows": len(ROUTES), "steps": result["step"], "training_checkpoint_hash":
            result["checkpoint_hash"], "widening_checkpoint_hash": womb_founder._file_hash(target),
            "post_training_action_destination_state_parity": True,
            "post_widening_action_destination_state_parity": True}


def test_all_routes_preserved_through_block_and_widen(mapped_model, tmp_path):
    report = measure_parity(mapped_model, tmp_path)
    assert report["mapped_flows"] == 77


@pytest.mark.parametrize("context, expected", [
    ({"hour_utc": 2, "load": 1.0}, "suppress"),
    ({"hour_utc": 7, "load": .6}, "attenuate"),
    ({"hour_utc": 7, "load": .1}, "pass"),
    ({"hour_utc": 13, "load": .1, "goal_relevance": .8}, "amplify"),
])
def test_reward_dispositions_and_destination_are_child_owned(tmp_path, context, expected):
    config, _ = founder_inputs(tmp_path)
    model = womb_blocks.build_model({**config, "child_flow_map_hash": MAP_HASH}, None)
    value = observation(intensity=1.0)
    value["context"].update(goal_relevance=0, **{k: v for k, v in context.items() if k != "goal_relevance"})
    if "goal_relevance" in context:
        value["context"]["goal_relevance"] = context["goal_relevance"]
    state, choice, receipts = model.handle_reward_flow(model.flow_router.new_state("child-proof"), value, 20)
    assert choice["disposition"] == expected
    assert state["stores"]["memory/thalamus-state.json"]["event"]["record"]["disposition"] == expected
    if expected == "suppress":
        assert choice["effects"] == [] and all(row["flow"] != "conflict-state" for row in receipts)
    else:
        assert choice["effects"][0]["recipient"] == "anterior-cingulate-memory"
        assert receipts[-1]["effects"][0]["recipient"] == "anterior-cingulate-memory"


def test_sources_and_loaded_route_buffers_fail_closed(mapped_model):
    route = ROUTES[0]
    original = mapped_model.flow_router.new_state("child-proof")
    with pytest.raises(ValueError, match="child_flow_source_owner_mismatch"):
        mapped_model.handle_flow(original, {**make_event(route), "owner": "foreign"}, 20)
    with pytest.raises(ValueError, match="child_flow_recipient_child_mismatch"):
        mapped_model.handle_flow(original, {**make_event(route), "child": "other"}, 20)
    state = {name: tensor.clone() for name, tensor in mapped_model.state_dict().items()}
    state["flow_router.routes_tensor"][0, 0] = 2
    with pytest.raises(ValueError, match="child_flow_protected_buffer_changed"):
        womb_blocks.build_model(mapped_model.cfg, None).load_state_dict(state)

