#!/usr/bin/env python3
# consolidate.py — the sleep-analog consolidation cycle
# (Addendum A Task 7A Step 4).
#
# Pulls candidate rows from every organ adapter into the experience
# inbox, runs EVERY row through the placenta (filter_rows — no
# exceptions, no organ is trusted raw, Constraint 16), and appends
# admitted rows to a new immutable corpus version with a manifest
# of documented counts. Quarantined/refused rows are recorded with
# their Decision reasons; refusal is a normal, counted outcome.
#
# Triggers: the heartbeat circadian phase is winding_down/asleep,
# OR the unconsolidated inbox reaches the pressure threshold
# (>= 20,000 candidate records or >= 5M estimated tokens) —
# whichever comes first. The fired trigger is named in the result.
#
# Replay discipline (forgetting mitigation, Addendum A §6): every
# version's training view mixes the new version with a reservoir
# sample of all prior versions such that prior material is >= 20%
# of the mix by rows; the exact fraction is recorded in the mix
# manifest. First cycle only: no prior corpus exists, the floor is
# inapplicable, and the mix manifest records that explicitly as
# replay_exempt: "no_prior_corpus" (defect fix D3). Anchor accounting: rows carrying anchor: true
# (non-self-generated material admitted through the placenta) are
# counted separately, and validate_mix enforces the >= 30% anchor
# floor for growth training mixes (Addendum A Task 8 amendment (c)).
#
# Corpus versions are immutable once written: a new cycle writes a
# new version directory, never an edit.
#
# Juno Moneta, 2026-12-01.
import hashlib
import importlib.util
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import womb_bars
import womb_environment
from womb_lots import LotIntake, recalls, write_lot

EXPERIENCE_CONTRACT = "factory-experience"

HERE = os.path.dirname(os.path.abspath(__file__))

_BARS = womb_bars.load_registry()["bars"]
PRESSURE_RECORDS = _BARS["consolidation"]["pressure_records"]
PRESSURE_TOKENS = _BARS["consolidation"]["pressure_tokens"]
REPLAY_FLOOR = _BARS["diet"]["replay_min"]
ANCHOR_FLOOR = _BARS["diet"]["anchor_min"]


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pf = _load("placenta_filter", "placenta-filter.py")
adapters = _load("experience_adapters", "experience-adapters.py")


class PrefixesUndeterminedError(RuntimeError):
    """Raised when no allowed source prefixes can be determined for
    the consolidation placenta pass. Consolidation fails CLOSED —
    it never falls back to filter_rows without prefixes, which would
    disable the private/uncontracted-source rule (defect fix D2)."""


def experience_source_prefixes():
    """The contracted source set for experience integration: one
    prefix per organ in the Addendum A source map (adapters
    .SOURCE_MAP), in the adapters' own source shape
    "<organ>:<store-relative-path>". This is the consolidation
    path's equivalent of the gestation contract's corpus_sources
    that the sweep's placenta pass passes to filter_rows."""
    return sorted(f"{organ}:" for organ in adapters.SOURCE_MAP)


def _resolve_prefixes(allowed_source_prefixes):
    """Explicit prefixes win; None loads the contracted set from the
    source map; an empty result is a named failure, never allow-all."""
    if allowed_source_prefixes is not None:
        prefixes = list(allowed_source_prefixes)
    else:
        prefixes = experience_source_prefixes()
    if not prefixes:
        raise PrefixesUndeterminedError(
            "allowed_source_prefixes_undetermined: no contracted "
            "source prefixes available for the consolidation "
            "placenta pass; refusing to filter without them")
    return prefixes


def _read_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    return rows


def _append_jsonl(path, rows):
    if not rows:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def _phase(state_path, now):
    """Circadian phase: an explicit circadian.phase in the heartbeat
    state wins; otherwise derive from the hour of `now` against the
    recorded wake/sleep hours (defaults 7 / 23)."""
    mem = os.path.dirname(os.path.abspath(state_path))
    hb = os.path.join(mem, "heartbeat-state.json")
    wake, sleep = 7, 23
    try:
        data = json.load(open(hb))
        circ = data.get("circadian") or {}
        if circ.get("phase"):
            return circ["phase"]
        wake = circ.get("wakeHour", wake)
        sleep = circ.get("sleepHour", sleep)
    except Exception:
        pass
    try:
        hour = int(now[11:13])
    except Exception:
        return "active"
    if hour == (sleep - 1) % 24:
        return "winding_down"
    if sleep > wake:
        asleep = hour >= sleep or hour < wake
    else:
        asleep = sleep <= hour < wake
    return "asleep" if asleep else "active"


def collect_inbox(store_root, corpus_root):
    """Run all adapters and append not-yet-collected rows to the
    experience inbox. Returns the inbox path. Dedup is by row_id
    against the collected-ids record — a row is collected once."""
    exp_dir = os.path.join(corpus_root, "experience")
    os.makedirs(exp_dir, exist_ok=True)
    inbox_path = os.path.join(exp_dir, "inbox.jsonl")
    ids_path = os.path.join(exp_dir, "collected-ids.json")
    seen = set()
    if os.path.exists(ids_path):
        seen = set(json.load(open(ids_path)))
    rows, _ = adapters.collect_all(store_root)
    fresh = [r for r in rows if r["row_id"] not in seen]
    if fresh:
        manifest = write_lot(os.path.join(store_root, "womb-lots"), fresh,
                             source="registered experience adapters", contract=EXPERIENCE_CONTRACT,
                             expected=len(fresh))
        _append_jsonl(inbox_path, [{**row, "lot_hash": manifest["lot_hash"]} for row in fresh])
    seen.update(r["row_id"] for r in fresh)
    with open(ids_path, "w") as f:
        json.dump(sorted(seen), f)
    return inbox_path


def _version_dirs(corpus_root):
    exp_dir = os.path.join(corpus_root, "experience")
    if not os.path.isdir(exp_dir):
        return []
    out = []
    for name in sorted(os.listdir(exp_dir)):
        if name.startswith("v") and name[1:].isdigit():
            out.append(os.path.join(exp_dir, name))
    return out


def build_mix(versions, new_version, anchor_rows=None):
    """build_mix(versions, new_version, anchor_rows=None) -> manifest

    Pure function (unit-testable without the round): the training
    view for new_version = its rows + a deterministic reservoir
    sample of all prior versions' rows sized so prior material is
    >= 20% of the (new + prior) mix, + optional anchor rows sized
    toward the >= 30% anchor floor when supplied. The manifest
    records the exact fractions; validate_mix enforces the floors."""
    new_rows = _read_jsonl(os.path.join(new_version, "rows.jsonl"))
    prior_rows = []
    for v in versions:
        if os.path.abspath(v) != os.path.abspath(new_version):
            prior_rows.extend(_read_jsonl(os.path.join(v, "rows.jsonl")))
    prior_rows.sort(key=lambda r: hashlib.sha256(
        str(r.get("row_id", "")).encode()).hexdigest())
    # prior / (prior + new) >= 0.20  <=>  prior >= new / 4; aim 25%.
    want_prior = int(math.ceil(len(new_rows) / 3.0)) if new_rows else 0
    sampled_prior = prior_rows[:want_prior]
    anchor = list(anchor_rows or [])
    base = len(new_rows) + len(sampled_prior)
    # anchor / total >= 0.30 <=> anchor >= 0.3/0.7 * base
    want_anchor = int(math.ceil(base * ANCHOR_FLOOR / (1 - ANCHOR_FLOOR))) \
        if base else 0
    anchor = anchor[:want_anchor] if want_anchor else anchor
    total = base + len(anchor)
    manifest = {
        "new_version": os.path.basename(new_version),
        "new_rows": len(new_rows),
        "prior_rows_available": len(prior_rows),
        "prior_rows_sampled": len(sampled_prior),
        "anchor_rows": len(anchor),
        "total_rows": total,
        "replay_fraction": (len(sampled_prior) / total) if total else 0.0,
        "anchor_fraction": (len(anchor) / total) if total else 0.0,
    }
    # Defect fix D3: on the FIRST cycle there is no prior corpus, so
    # the replay floor is inapplicable — but that is recorded
    # EXPLICITLY as an exemption, never left as a bare 0.0 fraction
    # that reads as a floor violation (or a silent pass).
    if not prior_rows:
        manifest["replay_exempt"] = "no_prior_corpus"
    return manifest


def validate_mix(manifest, anchor_fraction_min=ANCHOR_FLOOR):
    """validate_mix(manifest) -> list[str] of floor violations.
    A mix below the replay floor fails validation and cannot feed a
    training run; same for the anchor floor when anchor material
    was part of the mix contract (anchor_rows declared)."""
    errors = []
    if manifest.get("replay_exempt") == "no_prior_corpus" and \
            manifest.get("prior_rows_available", 0) > 0:
        errors.append(
            "replay_exempt 'no_prior_corpus' claimed but prior "
            "corpus rows are available — exemption invalid")
    if manifest.get("prior_rows_available", 0) > 0 and \
            manifest.get("replay_fraction", 0.0) < REPLAY_FLOOR:
        errors.append(
            f"replay_fraction {manifest.get('replay_fraction')} below "
            f"the {REPLAY_FLOOR} floor")
    if manifest.get("anchor_declared") and \
            manifest.get("anchor_fraction", 0.0) < anchor_fraction_min:
        errors.append(
            f"anchor_fraction {manifest.get('anchor_fraction')} below "
            f"the {anchor_fraction_min} anchor floor")
    return errors


def consolidate(state_path, corpus_root, now, allowed_source_prefixes=None,
                human_allowlist=None, allowlist_config_path=None,
                mem_dir=None):
    """consolidate(state_path, corpus_root, now,
                   allowed_source_prefixes=None, human_allowlist=None,
                   mem_dir=None) ->
    {"consolidated_rows": int, "corpus_version": str,
     "per_organ": {organ: int}, "replay_fraction": float,
     "trigger": str|None, ...}

    Collects the inbox, checks the triggers, and — if fired — runs
    one consolidation cycle. A cycle that does not fire returns
    zeros with trigger None; nothing is half-written.

    Every row passes the placenta WITH the allowed source prefixes
    (defect fix D2): explicit prefixes if given, else the contracted
    experience source set loaded from the adapters' source map. If
    no prefixes can be determined, the cycle raises
    PrefixesUndeterminedError — fail closed, never allow-all.
    The human-attestor allowlist resolves from its config home
    (<mem>/womb-human-allowlist.json) unless explicitly supplied;
    its identity is recorded in the version manifest and result.
    Transient screen absence defers rows: retained in the inbox,
    never rejected/quarantined, and a cycle whose rows all defer
    writes no corpus version."""
    mem = mem_dir or os.path.dirname(os.path.abspath(state_path))
    store_root = mem
    exp_dir = os.path.join(corpus_root, "experience")
    inbox_path = collect_inbox(store_root, corpus_root)
    inbox = _read_jsonl(inbox_path)
    est_tokens = sum(max(1, len(r.get("text", "")) // 4) for r in inbox)
    phase = _phase(state_path, now)
    pressure = len(inbox) >= PRESSURE_RECORDS or est_tokens >= PRESSURE_TOKENS
    circadian = phase in ("winding_down", "asleep")
    if not inbox or not (pressure or circadian):
        return {"consolidated_rows": 0, "corpus_version": "",
                "per_organ": {}, "replay_fraction": 0.0,
                "trigger": None, "phase": phase,
                "inbox_rows": len(inbox)}
    trigger = "pressure" if pressure else "circadian"

    prefixes = _resolve_prefixes(allowed_source_prefixes)
    groups = []
    fp_path = os.path.join(mem, "womb-sealed-fingerprints.jsonl")
    if os.path.exists(fp_path):
        try:
            groups = pf.load_fingerprints(fp_path)
        except Exception:
            groups = []
    with open(state_path, encoding="utf-8") as source:
        current_state = json.load(source)
    environment = womb_environment.sample(mem, current_state)
    intake = LotIntake(os.path.join(mem, "womb-lots"), EXPERIENCE_CONTRACT, recalls(mem))
    allowlist = pf.allowlist_identity(human_allowlist,
                                      config_path=allowlist_config_path,
                                      mem_dir=mem)
    decisions = pf.intake_rows(inbox, groups, intake,
                               allowed_source_prefixes=prefixes,
                               human_allowlist=human_allowlist,
                               allowlist_config_path=allowlist_config_path,
                               mem_dir=mem)
    admitted, rejected, deferred = [], [], []
    per_organ, tier_mix = {}, {}
    for row, d in zip(inbox, decisions):
        if pf.is_transient(d):
            deferred.append(row)  # screen absent: retain, never reject
            continue
        if d["decision"] == "admit" and womb_environment.cells_for_source(environment, row.get("source")):
            d.update(decision="quarantine", reason="producing_organ_under_patrol")
            _append_jsonl(os.path.join(exp_dir, "quarantine.jsonl"), [row])
        organ = (row.get("payload") or {}).get("organ") or \
            str(row.get("source", "")).split(":")[0]
        if d["decision"] == "admit":
            admitted.append(row)
            per_organ[organ] = per_organ.get(organ, 0) + 1
            tier = row.get("tier") or ""
            tier_mix[tier] = tier_mix.get(tier, 0) + 1
        else:
            rejected.append({"row_id": row.get("row_id"),
                             "decision": d["decision"],
                             "reason": d["reason"]})
    _append_jsonl(os.path.join(exp_dir, "rejected.jsonl"), rejected)
    if deferred and not admitted and not rejected:
        # Every row deferred: no version, no manifest churn; the
        # inbox keeps its rows for a round with a working screen.
        return {"consolidated_rows": 0, "corpus_version": "",
                "per_organ": {}, "replay_fraction": 0.0,
                "trigger": trigger, "phase": phase,
                "environment_state": environment,
                "deferred_rows": len(deferred), "rejected_rows": 0,
                "human_allowlist": allowlist, "tier_mix": {}}

    existing = _version_dirs(corpus_root)
    version_name = f"v{len(existing) + 1}"
    vdir = os.path.join(exp_dir, version_name)
    os.makedirs(vdir)
    _append_jsonl(os.path.join(vdir, "rows.jsonl"), admitted)
    manifest = {"version": version_name, "created_at": now,
                "human_allowlist": allowlist,
                "deferred_rows": len(deferred),
                "trigger": trigger, "inbox_rows": len(inbox),
                "environment_state": environment,
                "consolidated_rows": len(admitted),
                "rejected_rows": len(rejected),
                "per_organ": per_organ, "tier_mix": tier_mix,
                "lots": sorted({r["lot_hash"] for r in admitted}),
                "decision_ledger": "experience/rejected.jsonl + round ledger"}
    with open(os.path.join(vdir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    mix = build_mix(existing + [vdir], vdir)
    # Defect fix D3: the mix must validate before the cycle counts.
    # First cycle carries replay_exempt "no_prior_corpus" explicitly;
    # any later cycle below the replay floor fails here, named.
    mix_errors = validate_mix(mix)
    if mix_errors:
        raise ValueError(
            "mix_validation_failed: " + "; ".join(mix_errors))
    manifest["mix"] = mix
    if mix.get("replay_exempt"):
        manifest["replay_exempt"] = mix["replay_exempt"]
    with open(os.path.join(vdir, "mix-manifest.json"), "w") as f:
        json.dump(mix, f, indent=1)
    with open(os.path.join(vdir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    with open(inbox_path, "w") as f:  # consumed except deferred rows
        for row in deferred:
            f.write(json.dumps(row) + "\n")
    return {"consolidated_rows": len(admitted),
            "corpus_version": version_name,
            "per_organ": per_organ,
            "replay_fraction": mix["replay_fraction"],
            "replay_exempt": mix.get("replay_exempt"),
            "anchor_fraction": mix["anchor_fraction"],
            "trigger": trigger, "phase": phase, "environment_state": environment,
            "rejected_rows": len(rejected),
            "deferred_rows": len(deferred),
            "human_allowlist": allowlist,
            "tier_mix": tier_mix}
