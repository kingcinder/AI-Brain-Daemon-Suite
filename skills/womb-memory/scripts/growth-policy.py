#!/usr/bin/env python3
# growth-policy.py — automatic growth: a signed policy, measurement
# triggers, unjudged nothing (Addendum A Task 7C Step 3).
#
# Juno-as-gate signs ONE growth policy (the envelope); the machinery
# executes inside it and improvises nothing (Constraint 15). An
# unsigned, expired, or malformed policy means no automatic growth,
# full stop. evaluate_triggers is a pure function over measured
# metrics: it decides nothing it cannot point to, and every return
# carries reasons naming the specific values measured — an
# escalation a human cannot audit is a defect.
#
# Trigger list (Addendum A Task 7C Interfaces):
#   G1 corpus volume (necessary)   — admitted tier-eligible tokens
#                                    >= the ladder target for the
#                                    next step.
#   G2 capacity saturation (necessary) — held-out experience-stream
#                                    loss improves < 1% relative
#                                    across the last 3 consolidation
#                                    cycles; < 3 cycles of history
#                                    = unmet.
#   G3 module load (directing, NEVER firing) — an organ whose suite
#                                    error share > 2x the median, or
#                                    router activation share > 2x
#                                    uniform, across 3 consecutive
#                                    measurements, is marked a
#                                    growth target and sets the
#                                    allocation when G1+G2 fire.
#   G4 experience pressure (consolidation only) — handled by
#                                    consolidate.py; never growth.
# Fire rule: G1 AND G2 AND policy_valid AND step in allowed_steps
# AND events_in_last_30d < max_events_per_30d AND gpu budget.
#
# Juno Moneta, 2026-12-01.
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import womb_bars
import womb_identity

POLICY_PATH_DEFAULT = os.path.join("womb-gate", "growth-policy.json")
_BARS = womb_bars.load_registry()["bars"]
_GROWTH = _BARS["growth"]
SATURATION_IMPROVEMENT = _GROWTH["saturation_improvement"]
SATURATION_CYCLES = _GROWTH["saturation_cycles"]
_POLICY_BARS = {
    "max_gpu_minutes_per_event": _GROWTH["maximum_gpu_minutes"],
    "max_events_per_30d": _GROWTH["maximum_events"],
    "eval_margin": _BARS["evaluation"]["minimum_margin"],
    "regression_tolerance": _BARS["evaluation"]["maximum_protected_regression"],
    "anchor_fraction_min": _BARS["diet"]["anchor_min"],
}


def validate_policy(policy, current_round=None):
    """validate_policy(policy, current_round) -> list[str] errors.
    A policy that fails here can never fire growth."""
    errors = []
    if not isinstance(policy, dict):
        return ["policy: must be an object"]
    if not womb_identity.is_gate_signer(policy.get("signed_by")):
        errors.append("policy.signed_by: must be 'atlas-gate' (legacy "
                      "'juno-gate' valid) — an "
                      "unsigned policy means no automatic growth")
    if not policy.get("signed_at"):
        errors.append("policy.signed_at: missing signature timestamp")
    steps = policy.get("allowed_steps")
    if not isinstance(steps, list) or not steps:
        errors.append("policy.allowed_steps: must be a non-empty list")
    try:
        registry = womb_bars.load_registry()
        if "bar_registry" in policy:
            womb_bars.require_identity(registry, policy["bar_registry"], "growth policy")
            for field in _POLICY_BARS.keys() & policy.keys():
                errors.append(f"policy.{field}: must be read from the bar registry")
        else:
            # The pure evaluator still reads historical records when their bars
            # agree. A signed policy on disk must use the pinned reference.
            for field, authorized in _POLICY_BARS.items():
                if type(policy.get(field)) not in (int, float) or policy[field] != authorized:
                    errors.append(f"policy.{field}: does not match the constitutional bar")
    except womb_bars.BarRegistryError as exc:
        errors.append(str(exc))
    for field, minimum in (("signed_round", 0), ("expires_after_rounds", 1)):
        if type(policy.get(field)) is not int or policy[field] < minimum:
            errors.append(f"policy.{field}: requires an integer >= {minimum}")
    if "starvation_rounds" in policy and (
            type(policy["starvation_rounds"]) is not int or policy["starvation_rounds"] <= 0):
        errors.append("policy.starvation_rounds: requires a positive round count")
    if current_round is not None and \
            isinstance(policy.get("signed_round"), (int, float)) and \
            isinstance(policy.get("expires_after_rounds"), (int, float)):
        age = current_round - policy["signed_round"]
        if age > policy["expires_after_rounds"]:
            errors.append(
                f"policy expired: {age} rounds since signing exceeds "
                f"expires_after_rounds {policy['expires_after_rounds']}")
    return errors


def load_policy(mem_dir):
    """load_policy(mem_dir) -> (policy|None, errors)."""
    path = os.path.join(mem_dir, POLICY_PATH_DEFAULT)
    if not os.path.exists(path):
        return None, ["policy: no growth policy on file — automatic "
                      "growth cannot fire"]
    try:
        policy = json.load(open(path))
    except Exception as e:
        return None, [f"policy: unreadable ({e})"]
    errors = validate_policy(policy)
    if isinstance(policy, dict) and "bar_registry" not in policy:
        errors.append("policy.bar_registry: signed policy must reference the constitutional registry")
    return policy, errors


def _g3_marked_modules(module_metrics):
    """module_metrics: {organ: {"error_vs_median": float,
    "activation_vs_uniform": float, "streak": int}} — ratios are
    measured by the round (Task 7C Step 4); the evaluator only
    applies the > 2x across 3 consecutive measurements rule."""
    marked = []
    for organ, m in sorted((module_metrics or {}).items()):
        if not isinstance(m, dict):
            continue
        streak = m.get("streak", 0)
        if streak >= _GROWTH["module_load_cycles"] and (
                max(m.get("error_vs_median", 0), m.get("activation_vs_uniform", 0))
                > _GROWTH["module_load_ratio"]):
            marked.append(organ)
    return marked


def evaluate_triggers(metrics, policy, lineage):
    """evaluate_triggers(metrics, policy, lineage) ->
    {"fire": bool, "step": str|None, "allocation": {...},
     "reasons": [str], "escalate": bool}

    metrics (all measured by the round from live stores; a missing
    metric is a trigger unmet, never an estimate):
      corpus_tokens_available, next_step, next_step_token_target,
      loss_history (per-cycle probe losses, oldest first),
      module_metrics, module_stages (missing stages are unverified),
      events_last_30d, gpu_budget_available,
      in_flight_growth, current_round
    lineage: {"lineage_id": ..., "head_step": ...}"""
    reasons = []
    out = {"fire": False, "step": None,
           "allocation": {"trunk_fraction": 1.0, "module_fraction": 0.0,
                          "modules": []},
           "reasons": reasons, "escalate": False}

    policy_errors = validate_policy(policy, metrics.get("current_round"))
    if policy_errors:
        out["escalate"] = True
        reasons.append("policy invalid: " + "; ".join(policy_errors))
        return out

    step = metrics.get("next_step") or (lineage or {}).get("next_step")
    out["step"] = step
    if step not in (policy.get("allowed_steps") or []):
        out["escalate"] = True
        reasons.append(f"next step {step} is not in policy "
                       f"allowed_steps {policy.get('allowed_steps')} — "
                       "outside the signed envelope: escalate, never "
                       "improvise")
        return out

    if step in ("F4", "F5"):
        out["escalate"] = True
        reasons.append(f"{step} requires hardware not owned")
        return out
    if metrics.get("in_flight_growth"):
        reasons.append("a growth is already in flight for this "
                       "lineage — in-flight is a fire-blocker")
        return out

    # G1 — corpus volume (necessary).
    available = metrics.get("corpus_tokens_available")
    target = metrics.get("next_step_token_target")
    if available is None or target is None:
        reasons.append("G1 unmet: corpus token count or ladder "
                       "target missing — missing metrics are unmet, "
                       "never estimated")
        g1 = False
    else:
        g1 = available >= target
        reasons.append(f"G1 corpus volume: {available} tokens "
                       f"available vs {target} required for {step} "
                       f"— {'met' if g1 else 'UNMET'}")

    # G2 — capacity saturation (necessary).
    history = metrics.get("loss_history") or []
    if len(history) < SATURATION_CYCLES + 1:
        g2 = False
        reasons.append(f"G2 unmet: only {len(history)} loss cycles "
                       f"of history; {SATURATION_CYCLES} consecutive "
                       "plateau cycles are required")
    else:
        recent = history[-(SATURATION_CYCLES + 1):]
        improvements = [(recent[i] - recent[i + 1]) / recent[i]
                        if recent[i] else 0.0
                        for i in range(SATURATION_CYCLES)]
        g2 = all(imp < SATURATION_IMPROVEMENT for imp in improvements)
        reasons.append(
            "G2 capacity saturation: last "
            f"{SATURATION_CYCLES} relative improvements "
            f"{[round(x, 4) for x in improvements]} vs the "
            f"{SATURATION_IMPROVEMENT} plateau bar — "
            f"{'met' if g2 else 'UNMET'}")

    # G3 — module load (directing only; can never fire or block).
    marked = _g3_marked_modules(metrics.get("module_metrics"))
    stages = metrics.get("module_stages")
    if not isinstance(stages, dict):
        stages = {}
    data = [name for name in marked
            if stages.get(name) not in ("differentiating", "functional", "mature")]
    marked = [name for name in marked if name not in data]
    if data:
        reasons.append(f"G3 founded or unverified modules require targeted data: {data}")
    if marked:
        out["allocation"] = {"trunk_fraction": 0.5,
                             "module_fraction": 0.5,
                             "modules": marked}
        reasons.append(f"G3 module load: {marked} marked (>2x across "
                       "3 measurements) — allocation split 50/50 "
                       "trunk/modules")
    else:
        reasons.append("G3 module load: no organ marked — allocation "
                       "100% trunk")

    if not (g1 and g2):
        return out

    events = metrics.get("events_last_30d", 0)
    cap = _GROWTH["maximum_events"]
    if events >= cap:
        reasons.append(f"event cap reached: {events} growth events "
                       f"in the last 30d at policy cap {cap} — "
                       "fire refused")
        return out
    if not metrics.get("gpu_budget_available"):
        reasons.append("GPU budget unavailable within the policy "
                       "envelope — fire refused")
        return out

    out["fire"] = True
    reasons.append(f"FIRE: G1 and G2 met inside policy "
                   f"(step {step}, events_last_30d {events}/{cap})")
    return out
