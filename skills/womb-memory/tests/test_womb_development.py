from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys

import pytest
import torch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import womb_bars
import womb_blocks
import womb_development
import womb_conservation
import womb_defects
import womb_health
import womb_environment
import womb_probation
import womb_viability
from womb_lots import write_lot


def test_environment_refuses_jam_and_clears_with_new_census(tmp_path):
    (tmp_path / "womb-gate").mkdir()
    bar = {"signed_by": "atlas-gate", "bar_registry": womb_bars.identity(womb_bars.load_registry()),
           "merge_latency_p90_max_seconds": 5}
    (tmp_path / "womb-gate" / "environment-bar.json").write_text(json.dumps(bar))
    (tmp_path / "helm-health.json").write_text('{"merge_latency_p90_s":2}')
    stations = tmp_path / "immune-stations.json"
    now = datetime.now(timezone.utc)
    state = {"lastBarrierProbe": {"at": now.isoformat(), "probed": 40, "leaked": 0}}
    stations.write_text('{"organCells":{"hippocampus":3}}')
    jammed = womb_environment.sample(tmp_path, state, now)
    assert jammed["findings"] == ["immune_jam"]
    assert not jammed["dispatch_allowed"]
    assert womb_environment.cells_for_source(jammed, "hippocampus-memory:episodes") == 3
    stations.write_text('{"organCells":{}}')
    assert womb_environment.sample(tmp_path, state, now)["dispatch_allowed"]


def test_environment_refuses_stale_barrier_and_recovers_with_fresh_probe(tmp_path):
    (tmp_path / "womb-gate").mkdir()
    bar = {"signed_by": "atlas-gate", "bar_registry": womb_bars.identity(womb_bars.load_registry()),
           "merge_latency_p90_max_seconds": 5}
    (tmp_path / "womb-gate" / "environment-bar.json").write_text(json.dumps(bar))
    (tmp_path / "helm-health.json").write_text('{"merge_latency_p90_s":2}')
    (tmp_path / "immune-stations.json").write_text('{"organCells":{}}')
    now = datetime.now(timezone.utc)
    state = {"lastBarrierProbe": {"at": (now - timedelta(hours=27)).isoformat(),
                                  "probed": 40, "leaked": 0}}

    stale = womb_environment.sample(tmp_path, state, now)
    assert stale["findings"] == ["barrier_probe_not_fresh_and_clean"]
    assert not stale["dispatch_allowed"]

    state["lastBarrierProbe"]["at"] = (now - timedelta(hours=26)).isoformat()
    fresh = womb_environment.sample(tmp_path, state, now)
    assert fresh["findings"] == []
    assert fresh["dispatch_allowed"]


def test_viability_executes_restore_and_detects_modified_artifact(tmp_path):
    member = "restore-member"
    directory = tmp_path / "womb-viability" / member
    directory.mkdir(parents=True)
    config = womb_blocks.TRAINER.fm.tiny_config(d_model=16, n_layers=1, n_heads=2, d_ff=32, vocab_size=128)
    model = womb_blocks.build_model(config, None)
    saved = directory / "checkpoint.pt"
    torch.save({"config": config, "state_dict": model.state_dict()}, saved)
    episodes = directory / "episodes.jsonl"
    episodes.write_text('{"event_id":"episode-one","lesson":"evidence"}\n')
    row = {"row_id": "training-1", "text": "prior lesson", "source": "fixture:experience",
           "validator": "fixture-validator", "tier": "harness_transcript_unadjudicated"}
    lot = write_lot(tmp_path / "womb-lots", [row], source="fixture", contract=member, expected=1)
    manifest = {"child": member, "lots": [lot["lot_hash"]], "probes": [[1, 2, 3]],
                "checkpoint_hash": womb_viability.file_hash(saved),
                "episode_store_hash": womb_viability.file_hash(episodes),
                "config_hash": womb_blocks.digest({"model": config, "factors": None})}
    (directory / "manifest.json").write_text(json.dumps(manifest))
    assert womb_viability.read_result(tmp_path, member) is None
    report = womb_viability.execute(tmp_path, member)
    (directory / "report.json").write_text(json.dumps(report))
    assert womb_viability.read_result(tmp_path, member) == report
    assert report["restore_executed"] and report["episodes_lossless"] and report["episode_count"] == 1
    episodes.write_text("")
    with pytest.raises(ValueError, match="viability_report_mismatch"):
        womb_viability.read_result(tmp_path, member)


def test_development_is_based_on_scores_and_verified_targeted_experience():
    organ = "hippocampus-memory"
    lineage = {"organ_slots": [organ], "organ_floors": {organ: 0.6},
               "module_stages": {organ: "mature"},
               "suite_history": [{organ: 0.7}] * 3}
    vector = womb_development.lineage_vector(lineage, tokens=None, expansions=[], environment=None)
    assert vector["module_stages"] == {organ: "founded"}
    lineage["trained_consolidations"] = [{"verified": True, "targeted_rows": {organ: 5}}]
    vector = womb_development.lineage_vector(lineage, tokens=20, expansions=[], environment=None)
    assert vector["module_stages"] == {organ: "mature"}
    assert len(vector) == 8
    assert vector["differentiation"]["minimum_suite_score"] == 0.7
    config = {"d_model": 256, "vocab_size": 32768, "router": {"top_k": 3}}
    pin = womb_development.alphabet(config)
    womb_development.require_alphabet(config, {**config, "n_layers": 7}, pin)
    with pytest.raises(ValueError, match="developmental_alphabet_changed"):
        womb_development.require_alphabet(config, {**config, "router": {"top_k": 4}}, pin)


def test_starvation_fires_then_resets_on_g1():
    lineage = {}
    assert not womb_development.starvation(lineage, met=False, round_number=3, period=2)
    assert womb_development.starvation(lineage, met=False, round_number=5, period=2)
    assert not womb_development.starvation(lineage, met=True, round_number=6, period=2)
    assert "g1_unmet_since_round" not in lineage
    assert not womb_development.starvation(lineage, met=False, round_number=7, period=2)


def test_counted_token_manifest_sums_only_nonnegative_counts_for_hex_lot_hashes(tmp_path):
    manifest_path = tmp_path / "lineages" / "lineage-a" / "counted-token-manifest.json"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(json.dumps({"admitted_token_counts": {
        "a" * 64: 12, "0" * 64: 30}}), encoding="utf-8")
    assert womb_development.read_counted_tokens(tmp_path, "lineage-a") == 42


@pytest.mark.parametrize("contents", ["{", "null", "[]", "{}", "{\"admitted_token_counts\": {}}"])
def test_counted_token_manifest_malformed_or_empty_is_unmet(tmp_path, contents):
    manifest_path = tmp_path / "lineages" / "lineage-a" / "counted-token-manifest.json"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(contents, encoding="utf-8")
    assert womb_development.read_counted_tokens(tmp_path, "lineage-a") is None


@pytest.mark.parametrize("key,count", [
    ("z" * 64, 100_000_000),
    ("A" * 64, 100_000_000),
    ("a" * 64, True),
    ("a" * 64, -1),
    ("a" * 64, 1.5),
])
def test_counted_token_manifest_rejects_invalid_hashes_or_counts(tmp_path, key, count):
    manifest_path = tmp_path / "lineages" / "lineage-a" / "counted-token-manifest.json"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(json.dumps({"admitted_token_counts": {key: count}}), encoding="utf-8")
    assert womb_development.read_counted_tokens(tmp_path, "lineage-a") is None


def test_probation_reverts_duty_without_moving_head():
    lineage = {"head": "child", "head_hash": "checkpoint"}
    womb_probation.start(lineage, "parent", "child", {"memory": 0.6}, "suite")

    def observe(index, score):
        evaluation = {"evaluation_id": str(index), "child": "child", "head_hash": "checkpoint",
                      "suite_version": "suite", "verified_by": "independent-verifier",
                      "per_organ_scores": {"memory": score}}
        signature = {"signed_by": "atlas-gate", "evaluation_id": str(index),
                     "at": "2026-12-04T20:00:00Z"}
        return womb_probation.observe(lineage, evaluation, signature)

    assert lineage["on_duty"] == "parent"
    assert observe(1, 0.6) is None
    assert observe(1, 0.6) is None
    assert lineage["on_duty"] == "parent"
    assert observe(2, 0.7)["action"] == "duty_restored"
    assert lineage["on_duty"] == "child"
    assert observe(3, 0.5)["action"] == "duty_reverted"
    assert lineage["on_duty"] == "parent" and lineage["head"] == "child"



def test_amended_conservation_counts_quarantine_and_heartbeat_recomputes():
    state = {"gestations": [{"id": "in-hold", "state": "quarantined"}],
             "totals": {"gestationsAdmitted": 1}}
    counts = womb_conservation.buckets(state)
    assert counts["quarantined"] == 1
    old_equation = sum(value for key, value in counts.items() if key != "quarantined")
    assert old_equation != state["totals"]["gestationsAdmitted"]
    state["lastRound"] = {"conservation": "OK", "admitted": 1, **counts}
    assert womb_conservation.heartbeat(state)
    del state["lastRound"]["quarantined"]
    assert not womb_conservation.heartbeat(state)
    state["gestations"].clear()
    assert not womb_conservation.balanced(state)


def test_defect_flags_consumers_and_descendants_only():
    parent = {"id": "parent", "corpus": {"lots": ["recalled"]}}
    consumer = {"id": "consumer", "corpus": {"lots": ["recalled"]}}
    child = {"id": "child", "contract": {"growth": {"parent_gestation": "parent"},
                                          "owning_organ_domain": "memory"}}
    unrelated = {"id": "unrelated"}
    members = [parent, consumer, child, unrelated]
    recall = {"action": "lot_recalled", "lot_hash": "recalled", "defect_id": "problem",
              "domain": "memory", "evidence_hash": "evidence"}
    flags, recalled = womb_defects.project(members, [recall])
    assert {key for key, value in flags.items() if value} == {"parent", "consumer", "child"}
    assert not recalled["unrelated"]
    cleared = {"action": "defect_test_recorded", "member_id": "child", "defect_id": "problem",
               "result": "tested-present-open"}
    with pytest.raises(ValueError, match="defect_clearing_requires_recorded_test"):
        womb_defects.project(members, [recall, cleared])
    flags, _ = womb_defects.project(members, [recall, {**cleared, "test_evidence_hash": "ref"}])
    assert not womb_defects.duty_allowed({**child, "inherited_defects": flags["child"]})


def test_health_recomputes_every_bar_and_reports_router_and_unacknowledged_death():
    now = datetime.now(timezone.utc)
    state = {"gestations": [], "totals": {"gestationsAdmitted": 0},
             "lastBarrierProbe": {"at": now.isoformat(), "probed": 40, "leaked": 0}}
    healthy = womb_health.compute(state, {}, policy_ok=True, events=[], now=now)
    assert set(healthy) == {f"H{i}" for i in range(1, 14)}
    assert all(row["ok"] for row in healthy.values())
    router = {"a": .95, "b": .01, "c": .02, "d": .02}
    event = {"action": "training_run_died", "run_id": "run", "ts": (now - timedelta(hours=25)).isoformat()}
    unhealthy = womb_health.compute(state, {"router_history": [router] * 3},
                                    policy_ok=True, events=[event], now=now)
    assert {key for key, row in unhealthy.items() if not row["ok"]} == {"H6", "H10"}


@pytest.mark.parametrize("metric", [f"H{i}" for i in range(1, 14)])
def test_health_fails_each_bar_independently(metric):
    now = datetime.now(timezone.utc)
    state = {"gestations": [], "totals": {"gestationsAdmitted": 0},
             "lastBarrierProbe": {"at": now.isoformat(), "probed": 40, "leaked": 0}}
    lineage = {
        "head": "f0",
        "organ_floors": {"a": 0.0},
        "sealed_evaluations": [{"score": 1.0, "per_organ_scores": {"a": 0.0}}],
        "router_history": [{"a": .25, "b": .25, "c": .25, "d": .25}] * 3,
        "latest_verified_mix": {"recounted_rows": {"total": 100, "replay": 20, "anchor": 30}},
    }
    events = []
    policy_ok = True

    if metric == "H1":
        state["totals"]["gestationsAdmitted"] = 1
    elif metric == "H2":
        state["lastBarrierProbe"]["leaked"] = 1
    elif metric == "H3":
        lineage["expansion_records"] = [{"preserved": False}]
    elif metric == "H4":
        lineage["sealed_evaluations"] = [{"per_organ_scores": {"a": 0.0}}]
    elif metric == "H5":
        lineage.update(head="f0", organ_floors={"a": 0.5},
                       sealed_evaluations=[{"score": 1.0, "per_organ_scores": {"a": 0.4}}])
    elif metric == "H6":
        lineage["router_history"] = [{"a": .95, "b": .01, "c": .02, "d": .02}] * 3
    elif metric == "H7":
        lineage["latest_verified_mix"] = {"recounted_rows": {"total": 100, "replay": 20, "anchor": 20}}
    elif metric == "H8":
        lineage["consumed_manifest_hashes"] = ["manifest-v1"]
    elif metric == "H9":
        lineage["retained_checkpoints"] = {"ckpt": {"expected_sha256": "a", "measured_sha256": "b"}}
    elif metric == "H10":
        events = [{"action": "training_run_died", "run_id": "run-1",
                   "ts": (now - timedelta(hours=25)).isoformat()}]
    elif metric == "H11":
        events = [{"required_stability_gate": "S2", "ts": now.isoformat()}]
    elif metric == "H12":
        policy_ok = False
    elif metric == "H13":
        lineage["loss_history"] = [1.0, 1.0, 1.0, 1.02]

    result = womb_health.compute(state, lineage, policy_ok=policy_ok, events=events, now=now)
    assert {key for key, row in result.items() if not row["ok"]} == {metric}
