from pathlib import Path
import sys

import pytest
import torch

from test_womb_twins import founder_inputs

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import womb_episodes
import womb_experiments
import womb_founder


def episode(name, value, *, evidence_id=None, eligible=False):
    return {"event_id": name, "evidence_id": evidence_id or name, "cues": ["rare", "marker"],
            "choice": "safe", "outcome": value, "training_eligible": eligible, "lot_hash": "fixture-lot"}


def test_recall_withholding_decay_and_corroboration():
    store = womb_episodes.ingest({}, episode("rare-wake", 1, eligible=True))
    assert womb_episodes.decide(store, ["rare", "marker"], "default")["choice"] == "safe"
    assert womb_episodes.decide(store, ["rare", "marker"], "default",
                                withheld={"rare-wake"})["choice"] == "default"
    store = womb_episodes.decay(store, .01)
    assert womb_episodes.recall(store, ["rare", "marker"]) == "rare-wake"
    store = womb_episodes.rehearse(womb_episodes.rehearse(store, "rare-wake"), "rare-wake")
    assert not womb_episodes.promotable(store, "rare-wake", 2)
    store = womb_episodes.ingest(store, episode("source-two", 1))
    assert womb_episodes.promotable(store, "rare-wake", 2)
    store = womb_episodes.ingest(store, episode("new-outcome", 0))
    assert womb_episodes.decide(store, ["rare", "marker"], "default")["choice"] == "default"
    assert store["rare-wake"]["episode"]["outcome"] == 1


def _row(row_id, text):
    return {"row_id": row_id, "text": text}


def test_matched_twin_exposure_changes_withheld_probe_and_allows_fixture_succession(tmp_path):
    config, loin = founder_inputs(tmp_path)
    factors = {"projection": "blocks.0.qkv", "rank": 4, "scale": 1.0}
    common = {"replay": [_row("replay", "normal records use the baseline")],
              "anchor": [_row("anchor1", "outsider teaches normal evidence"),
                         _row("anchor2", "read the route carefully")]}
    exposed = {**common, "new": [_row("exposed1", "near the marker turn safe"),
                                _row("exposed2", "past the marker turn safe")]}
    control = {**common, "new": [_row("control1", "near the marker turn risky"),
                                _row("control2", "past the marker turn risky")]}
    probes = [{"prompt": "under the marker turn", "expected": "safe", "control": "risky"}]
    results = []
    parents = []
    for index in (1, 2):
        member = f"twin-{index}"
        model, _ = womb_founder.assemble(config, loin, {"seed": index, "embedding_gain": 1.0},
                                         fixture=True)
        parent = tmp_path / f"{member}.pt"
        torch.save({"config": config, "state_dict": model.state_dict(), "child": member}, parent)
        parents.append(parent)
        report = womb_experiments.consolidate_fixture(parent, member, config, factors, exposed, control,
                                                      probes, tmp_path / member, steps=32)
        assert report["exposed"]["holdout_margins"][0] > report["control"]["holdout_margins"][0], report
        assert report["exposed"]["verified_steps"] == report["control"]["verified_steps"] == 32
        results.append(report)
    assert results[0]["baseline_margins"] != results[1]["baseline_margins"]
    assert results[0]["parent_hash"] != results[1]["parent_hash"]

    inherited = {**loin["tensors"]}
    source = parents[0]
    name = "inherited_reward.coefficients"
    inherited[name] = {**inherited[name], "source_path": str(source),
                       "source_sha256": womb_founder._file_hash(source)}
    next_child, construction = womb_founder.assemble(
        config, {"tensors": inherited}, {"seed": 3, "embedding_gain": 1.0}, fixture=True)
    parent_control = torch.load(source, weights_only=True)["state_dict"][name]
    assert torch.equal(next_child.state_dict()[name], parent_control)
    assert construction["initialization"]["loin"]["tensors"][name]["source_path"] == str(source)
    assert torch.isfinite(next_child(torch.tensor([[1, 2, 3]]))).all()

