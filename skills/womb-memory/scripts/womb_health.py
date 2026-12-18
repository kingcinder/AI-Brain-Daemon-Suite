"""Compute H1–H13 from measured lineage records."""
from datetime import datetime, timedelta, timezone
import math

import womb_bars
import womb_conservation
import womb_development
import womb_ledger

GATES = ("S0", "S1", "S2", "S3", "S4")


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _age(now, value):
    try:
        when = datetime.fromisoformat(value.replace("Z", "+00:00"))
        age = (now - when).total_seconds()
        return age if age >= 0 else None
    except (TypeError, ValueError, AttributeError):
        return None


def compute(state, lineage, *, policy_ok, events, now=None):
    now = now or datetime.now(timezone.utc)
    bars = womb_bars.load_registry()["bars"]
    health = bars["health"]
    results = {}

    def put(key, ok, measured, rule):
        results[key] = {"ok": bool(ok), "measured": measured, "bar": rule}

    put("H1", womb_conservation.balanced(state), womb_conservation.buckets(state),
        "every admitted member occupies one conservation bucket")
    probe = state.get("lastBarrierProbe") or {}
    put("H2", womb_bars.barrier_clean(womb_bars.load_registry(), probe, now), probe,
        "minimum complete fresh barrier evidence with zero leaks")
    expansions = lineage.get("expansion_records") or []
    record = expansions[-1] if expansions else None
    preservation = bars["preservation"]
    put("H3", record is None or (
        record.get("preserved") is True and _number(record.get("max_logit_diff"))
        and 0 <= record["max_logit_diff"] < preservation["max_logit_diff"]
        and type(record.get("n_probes")) is int and record["n_probes"] >= preservation["minimum_probes"]
        and record.get("dtype") == "fp32" and record.get("eval_mode") is True
        and record.get("negative_control") is True), record, "last expansion meets the preservation protocol")

    evals = lineage.get("sealed_evaluations") or []
    current = evals[-1] if evals else {}
    parent, score = current.get("parent_score"), current.get("score")
    margin = bars["evaluation"]["minimum_margin"]
    sealed_ok = _number(score) and (parent is None or (
        _number(parent) and score > parent and score - parent >= margin))
    prior = current.get("prior_same_suite_score")
    if prior is not None:
        sealed_ok = sealed_ok and _number(prior) and score >= prior
    put("H4", sealed_ok or not lineage.get("head"), current, "sealed margin and no unexplained drop")
    floors = lineage.get("organ_floors") or {}
    scores = current.get("per_organ_scores") or {}
    parent_scores = current.get("parent_per_organ_scores") or {}
    tolerance = bars["evaluation"]["maximum_protected_regression"]
    put("H5", all(_number(scores.get(key)) and scores[key] >= floor
                  for key, floor in floors.items()) and
        all(_number(scores.get(key)) and score - scores[key] <= tolerance
            for key, score in parent_scores.items()) and (bool(floors) or not lineage.get("head")),
        scores, "per-organ floors and maximum parent regression")

    window = health["router_consecutive_measurements"]
    history = (lineage.get("router_history") or [])[-window:]
    entropy = womb_development._router_entropy(history[-1]) if history else None
    collapsed = []
    if len(history) == window and all(isinstance(item, dict) and item
                                     and all(_number(v) and v >= 0 for v in item.values())
                                     for item in history):
        common = set.intersection(*(set(item) for item in history))
        collapsed = sorted(key for key in common if all(
            item[key] * len(item) > health["router_max_uniform_ratio"] * sum(item.values())
            for item in history))
    put("H6", (not history and not lineage.get("head")) or (
        _number(entropy) and entropy >= health["router_min_relative_entropy"] and not collapsed),
        {"relative_entropy": entropy, "overactive_modules": collapsed}, "router entropy and uniform-share streak")

    mix = lineage.get("latest_verified_mix")
    replay_floor = bars["diet"]["replay_min"]
    anchor_floor = bars["diet"]["first_growth_anchor_min"] if lineage.get("head_step") == "F1" else bars["diet"]["anchor_min"]
    diet_ok = mix is None and not expansions
    if mix:
        counts = mix.get("recounted_rows") or {}
        if all(type(counts.get(key)) is int and counts[key] >= 0 for key in ("total", "replay", "anchor")):
            total, replay, anchor = (counts[key] for key in ("total", "replay", "anchor"))
            first = mix.get("replay_exempt") == "no_prior_corpus" and mix.get("prior_rows_available") == 0
            diet_ok = (total > 0 and replay + anchor <= total and
                       anchor / total >= anchor_floor and
                       (replay / total >= replay_floor or (replay == 0 and first)))
    put("H7", diet_ok, mix, "recounted replay and anchor floors")

    versions = list(lineage.get("consumed_manifest_hashes") or [])
    recounts = lineage.get("corpus_recounts") or {}
    stale = []
    for version in versions:
        report = recounts.get(version) or {}
        age = _age(now, report.get("at"))
        if report.get("recount") != "MATCH" or age is None or age > health["maximum_corpus_recount_age_days"] * 86400:
            stale.append(version)
    put("H8", not stale, {"unverified": stale}, "consumed corpus recount freshness")
    retained = lineage.get("retained_checkpoints") or {}
    bad = []
    for key, report in retained.items():
        if not report.get("expected_sha256") or report.get("expected_sha256") != report.get("measured_sha256"):
            bad.append(key)
    put("H9", not bad, {"unverified": bad}, "all retained checkpoint hashes match")

    horizon = health["training_history_days"] * 86400
    recent = []
    late = []
    acknowledgments = {event.get("run_id") for event in events
                       if womb_ledger.event_name(event) == "training_run_death_acknowledged"}
    for event in events:
        if lineage.get("member_ids") and event.get("child") not in lineage["member_ids"]:
            continue
        age = _age(now, event.get("ts"))
        if age is not None and age <= horizon:
            recent.append(event)
        if (womb_ledger.event_name(event) == "training_run_died" and event.get("run_id") not in acknowledgments
                and (age is None or age > health["maximum_unacknowledged_death_hours"] * 3600)):
            late.append(event.get("run_id"))
    completed = sum(womb_ledger.event_name(event) == "training_block_verified" for event in recent)
    aborted = sum(womb_ledger.event_name(event) in ("training_block_aborted", "training_run_died") for event in recent)
    ratio = aborted / (completed + aborted) if completed + aborted else 0.0
    put("H10", not late and ratio < health["maximum_abort_fraction_exclusive"],
        {"abort_fraction": ratio, "overdue_run_ids": late}, "run-death acknowledgment and block abort rate")
    attempts = [event["required_stability_gate"] for event in recent
                if event.get("required_stability_gate") in GATES]
    required = max(attempts, key=GATES.index) if attempts else None
    if lineage.get("head_step") in ("F2", "F3"):
        floor = {"F2": "S3", "F3": "S4"}[lineage["head_step"]]
        required = max((required or "S0", floor), key=GATES.index)
    held = lineage.get("verified_stability_gate")
    put("H11", required is None or held in GATES and GATES.index(held) >= GATES.index(required),
        {"held": held, "required": required}, "current measured stability gate covers attempted scale")
    put("H12", policy_ok or lineage.get("auto_growth_paused") is True,
        {"policy_valid": policy_ok, "paused": lineage.get("auto_growth_paused") is True},
        "valid growth policy or explicit pause")

    loss_window = (lineage.get("loss_history") or [])[-(health["experience_loss_intervals"] + 1):]
    increase = None
    if len(loss_window) == health["experience_loss_intervals"] + 1 and all(
            _number(loss) and loss > 0 for loss in loss_window):
        increase = (loss_window[-1] - loss_window[0]) / loss_window[0]
    put("H13", increase is None or increase <= health["maximum_experience_loss_increase"],
        increase, "held-out experience loss increase")
    return results

