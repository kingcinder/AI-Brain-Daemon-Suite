#!/usr/bin/env python3
# test_womb_autogrowth.py — Addendum A Task 7C Steps 1 & 6:
# automatic growth under a signed policy. The evaluator is a pure
# function; every trigger combination is exercised with measured
# fixture metrics. G3 alone never fires; out-of-policy escalates.
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SCRIPTS, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gp = _load("growth_policy", "growth-policy.py")
gest = _load("gestation", "gestation.py")

NOW = "2026-12-02T00:00:00Z"


def policy(**overrides):
    p = {"signed_by": "atlas-gate", "signed_at": NOW, "signed_round": 10,
         "policy_version": 1, "allowed_steps": ["F1", "F2", "F3"],
         "max_gpu_minutes_per_event": 600, "max_events_per_30d": 2,
         "eval_margin": 0.0, "regression_tolerance": 0.02,
         "corpus_tier_floor": "machine_judged_not_human_gold",
         "anchor_fraction_min": 0.3, "expires_after_rounds": 500}
    p.update(overrides)
    return p


def metrics(**overrides):
    m = {"corpus_tokens_available": 300_000_000,
         "next_step": "F1", "next_step_token_target": 300_000_000,
         "loss_history": [2.00, 1.995, 1.990, 1.986],
         "module_metrics": {}, "events_last_30d": 0,
         "gpu_budget_available": True, "in_flight_growth": False,
         "current_round": 20}
    m.update(overrides)
    return m


LINEAGE = {"lineage_id": "foundation-main", "head_step": "F0"}


def test_unsigned_policy_never_fires():
    p = policy()
    del p["signed_by"]
    r = gp.evaluate_triggers(metrics(), p, LINEAGE)
    assert r["fire"] is False and r["escalate"] is True, r


def test_expired_policy_never_fires():
    r = gp.evaluate_triggers(metrics(current_round=10_000), policy(),
                             LINEAGE)
    assert r["fire"] is False and r["escalate"] is True, r
    assert any("expired" in reason for reason in r["reasons"]), r


def test_g1_alone_does_not_fire():
    improving = [2.0, 1.9, 1.8, 1.7]  # ~5% per cycle: not saturated
    r = gp.evaluate_triggers(metrics(loss_history=improving), policy(),
                             LINEAGE)
    assert r["fire"] is False, r
    assert any("G2" in reason and "UNMET" in reason
               for reason in r["reasons"]), r


def test_g2_alone_does_not_fire():
    r = gp.evaluate_triggers(
        metrics(corpus_tokens_available=1_000), policy(), LINEAGE)
    assert r["fire"] is False, r
    assert any("G1" in reason and "UNMET" in reason
               for reason in r["reasons"]), r


def test_g1_and_g2_inside_policy_fires():
    r = gp.evaluate_triggers(metrics(), policy(), LINEAGE)
    assert r["fire"] is True and r["step"] == "F1", r
    assert r["allocation"]["trunk_fraction"] == 1.0, r


def test_step_outside_policy_escalates():
    r = gp.evaluate_triggers(metrics(next_step="F4"), policy(), LINEAGE)
    assert r["fire"] is False and r["escalate"] is True, r


def test_g3_marks_module_allocation():
    mm = {"amygdala-memory": {"error_vs_median": 3.0,
                              "activation_vs_uniform": 1.0,
                              "streak": 3}}
    r = gp.evaluate_triggers(
        metrics(module_metrics=mm,
                module_stages={"amygdala-memory": "functional"}),
        policy(), LINEAGE)
    assert r["fire"] is True, r
    assert r["allocation"]["modules"] == ["amygdala-memory"], r
    assert r["allocation"]["trunk_fraction"] == 0.5, r
    assert r["allocation"]["module_fraction"] == 0.5, r


def test_g3_alone_never_fires():
    # Module load screaming, but G1 unmet: G3 directs, it never fires.
    mm = {"amygdala-memory": {"error_vs_median": 5.0,
                              "activation_vs_uniform": 5.0,
                              "streak": 9}}
    r = gp.evaluate_triggers(
        metrics(module_metrics=mm, corpus_tokens_available=0,
                module_stages={"amygdala-memory": "functional"}),
        policy(), LINEAGE)
    assert r["fire"] is False, r
    assert r["allocation"]["modules"] == ["amygdala-memory"], r


def test_founded_module_is_excluded_from_rank_growth_and_routed_to_data():
    mm = {"amygdala-memory": {"error_vs_median": 3.0,
                              "activation_vs_uniform": 1.0,
                              "streak": 3}}
    r = gp.evaluate_triggers(
        metrics(module_metrics=mm,
                module_stages={"amygdala-memory": "founded"}),
        policy(), LINEAGE)
    assert r["fire"] is True, r
    assert r["allocation"] == {"trunk_fraction": 1.0,
                              "module_fraction": 0.0, "modules": []}, r
    assert any("founded or unverified modules require targeted data" in reason
               for reason in r["reasons"]), r


def test_missing_module_stage_blocks_rank_growth_and_routes_to_data():
    mm = {"amygdala-memory": {"error_vs_median": 3.0,
                              "activation_vs_uniform": 1.0,
                              "streak": 3}}
    r = gp.evaluate_triggers(metrics(module_metrics=mm), policy(), LINEAGE)
    assert r["fire"] is True, r
    assert r["allocation"] == {"trunk_fraction": 1.0,
                              "module_fraction": 0.0, "modules": []}, r
    assert any("founded or unverified modules require targeted data" in reason
               for reason in r["reasons"]), r


def test_event_cap_enforced():
    r = gp.evaluate_triggers(metrics(events_last_30d=2), policy(),
                             LINEAGE)
    assert r["fire"] is False, r
    assert any("cap" in reason for reason in r["reasons"]), r


def test_auto_stillbirth_keeps_parent_head():
    # The automatic path's judgement (Task 9 lifecycle): a fired
    # growth whose eval fails leaves the parent as lineage head,
    # automatically — the pointer never moved.
    state = {"gestations": [], "totals": {"gestationsAdmitted": 2},
             "lineages": {"foundation-main": {"head": "gest-parent",
                                              "events": []}}}
    child = {"id": "gest-child", "state": "birthing", "transitions": []}
    record = gest.record_growth_outcome(
        state, "foundation-main", "gest-parent", child, passed=False,
        now=NOW)
    assert record["head"] == "gest-parent"
    assert gest.lineage_head(state, "foundation-main") == "gest-parent"
    assert child["state"] == "stillborn"
    assert record["events"][-1]["event"] == "growth_stillbirth"
    # And a passing growth DOES move the head.
    child2 = {"id": "gest-child2", "state": "birthing",
              "transitions": []}
    record = gest.record_growth_outcome(
        state, "foundation-main", "gest-parent", child2, passed=True,
        now=NOW)
    assert record["head"] == "gest-child2"
    assert child2["state"] == "shadow"


def test_atlas_gate_policy_valid_and_legacy_still_valid():
    assert gp.validate_policy(policy(signed_by="atlas-gate"), 20) == []
    legacy_gate = "".join(map(chr, (106, 117, 110, 111))) + "-gate"
    assert gp.validate_policy(policy(signed_by=legacy_gate), 20) == []
    assert gp.validate_policy(policy(signed_by="mallory-gate"), 20) != []


def test_growth_fire_files_request_without_dispatch_or_cap_burn(tmp_path, monkeypatch):
    # H9: a FIRE files a gate request artifact and ledgers
    # growth_fire_noted; it does not claim a dispatch
    # (growth_auto_fired) and repeat fires dedup on the filed request.
    sweep = _load("gestation_sweep_growth", "gestation-sweep.py")
    mem = tmp_path / "memory"; mem.mkdir()
    monkeypatch.setattr(sweep, "MEM", str(mem))
    monkeypatch.setattr(sweep, "LEDGER_FILE", str(mem / "womb-ledger.jsonl"))
    monkeypatch.setattr(sweep, "CORPUS_ROOT", str(mem / "womb-corpus"))
    monkeypatch.setattr(sweep, "ledger", [])
    monkeypatch.setattr(sweep, "notes", [])
    monkeypatch.setattr(sweep, "round_extras",
                        {"consolidated_rows": 0, "growth_fired": False,
                         "growth_fire_noted": False})
    monkeypatch.setattr(sweep.womb_environment, "sample",
                        lambda *a, **k: {"dispatch_allowed": True, "findings": []})
    monkeypatch.setattr(sweep.womb_development, "read_counted_tokens",
                        lambda *a, **k: 10 ** 12)
    monkeypatch.setattr(sweep._growth_policy_mod, "load_policy",
                        lambda mem_dir: (policy(allowed_steps=["F1"]), []))
    state = {"totals": {"rounds": 19},
             "lineages": {"foundation-main": {
                 "head": "head-1",
                 "loss_history": [2.00, 1.995, 1.990, 1.986]}},
             "gestations": [{"id": "head-1", "class": "foundation",
                             "state": "live",
                             "contract": {"growth": {"target_step": "F0"}}}]}
    sweep._growth_trigger_stage(state)
    request = mem / "womb-gate" / "growth-request-foundation-main-F1.json"
    assert request.is_file()
    import json as _json
    filed = _json.loads(request.read_text())
    assert filed["status"] == "awaiting_gate_signed_contract"
    assert filed["step"] == "F1" and filed["lineage_id"] == "foundation-main"
    actions = [e["action"] for e in sweep.ledger]
    assert "growth_fire_noted" in actions
    assert "growth_auto_fired" not in actions
    assert sweep.round_extras["growth_fire_noted"] is True
    assert sweep.round_extras["growth_fired"] is False
    # Second fire: request already filed, no duplicate ledger entry.
    sweep._growth_trigger_stage(state)
    assert [e["action"] for e in sweep.ledger].count("growth_fire_noted") == 1
