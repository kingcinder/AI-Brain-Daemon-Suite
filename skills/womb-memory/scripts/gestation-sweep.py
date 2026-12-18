#!/usr/bin/env python3
"""gestation-sweep.py — the womb round (Womb plan Task 4).

One round, stages in order:
  1. Placenta pass — each T2 gestation's pending corpus inbox
     (memory/womb-corpus/<id>/inbox.jsonl) is run through the
     placenta filter (human-attestor allowlist from its config home
     memory/womb-human-allowlist.json; its hash is recorded in the
     manifest and ledger); every decision is ledgered, admitted rows
     are appended to the corpus, quarantined rows to
     quarantine.jsonl, the corpus version bumps and its hash is
     recomputed. A transient screen absence (sealed fingerprints
     missing/unreadable) DEFERs rows instead: they stay in the inbox
     for a later round, are ledgered placenta_deferred, and cause no
     quarantine entry and no version bump — one screenless round
     must not permanently poison a gestation.
  2. Freeze-integrity pass — every T3 corpus is re-hashed; a
     mismatch resets the gestation to T2 and ledgers freeze_broken
     (Review Focus #3: readiness must never certify a corpus that
     is not the corpus that will be trained on).
  3. Barrier probe stage — barrier-probe.py's run_probe_stage
     (plan Task 5 Step 3) runs BEFORE the readiness pass, because
     readiness trigger 3 consumes this round's fresh probe result,
     never a stale one. A leak blocks parturition for every
     gestation this round: trigger 3 reads the fresh
     lastBarrierProbe and fails on leaked > 0.
  4. Readiness pass — the seven-trigger evaluation (readiness-
     check.py, incl. placenta re-screen of the frozen corpus) per T3
     gestation, stored bound (corpus hash, bar registry, allowlist
     hash, round, evaluated_at) in g.readiness and ledgered as
     readiness_evaluated. The state follows the fresh verdict:
     gestating -> at_term when all seven hold, at_term -> gestating
     when they stop holding (dissent, quarantine, screen change).
  5. Overdue pass — a gestation past max_term_rounds without
     at_term is escalated loudly on the face (spec §2 option 20);
     a birth is never forced.
  6. Conservation check + state write — the six buckets are
     computed from gestations[] and checked against
     totals.gestationsAdmitted, cross-checked against the ledger;
     an imbalance is written as conservation: "BROKEN" with a loud
     note, never silently zeroed or repaired in passing.

Conservation (spec §1 constraint 11):
  admitted = born + reabsorbed + regestating + archived
             + quarantined + still_in_gestation
Every gestation occupies exactly one bucket; frozen is a sub-state
of still_in_gestation, counted exactly once (Review Focus #5).

Env: WORKSPACE (default ~/workspace/harness).
Exit 0 on a completed round (findings are data, not failure);
exit 2 on infrastructure failure (state JSON unreadable) —
mirroring clearance-sweep.py (integration contract §5c).

Task 3 interface note: gestation.py (validate_contract /
new_gestation / transition / freeze_corpus) is consumed when
present in this directory; the round's own moves are trimester-
level and use the pinned record shape ({ts, from, to, reason}
appended to g.transitions) either way. corpus_hash is shared with
readiness-check.py, and gestation.py delegates to the same
implementation (Task 4/5 reconciliation), so a hash set by
freeze_corpus verifies here and in readiness trigger 1 — one
scheme everywhere.
"""
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone

WS = os.environ.get("WORKSPACE") or os.environ.get("BRAIN_WORKSPACE") or os.path.expanduser("~/workspace/harness")
MEM = os.path.join(WS, "memory")
STATE_FILE = os.path.join(MEM, "womb-state.json")
LEDGER_FILE = os.path.join(MEM, "womb-ledger.jsonl")
CORPUS_ROOT = os.path.join(MEM, "womb-corpus")
SEALED_FP = os.path.join(MEM, "womb-sealed-fingerprints.jsonl")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROUND_ID = "round_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

ledger = []
notes = []


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPT_DIR, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pf = _load("placenta_filter", "placenta-filter.py")
rc = _load("readiness_check", "readiness-check.py")
bp = _load("barrier_probe", "barrier-probe.py")
corpus_hash = rc.corpus_hash
womb_bars = rc.womb_bars
from womb_lots import LotIntake, recalls
import womb_ledger
import womb_environment
import womb_development
import womb_defects
import womb_conservation
import womb_health
import womb_mode
import womb_viability
import womb_probation

try:  # Task 3's module, consumed through its pinned interface when present.
    sys.path.insert(0, SCRIPT_DIR)
    import gestation as _gestation_mod  # noqa: F401
    HAS_GESTATION_MOD = True
except Exception:
    HAS_GESTATION_MOD = False

try:  # Addendum A stages (Tasks 7A/7C), consumed when present.
    _consolidate_mod = _load("consolidate", "consolidate.py")
except Exception:
    _consolidate_mod = None
try:
    _growth_policy_mod = _load("growth_policy", "growth-policy.py")
except Exception:
    _growth_policy_mod = None

round_extras = {"consolidated_rows": 0, "growth_fired": False,
                "growth_fire_noted": False}


def record(action, **fields):
    entry = {"ts": _now(), "round_id": ROUND_ID, "action": action, "event": action}
    entry.update(fields)
    ledger.append(entry)


def _read_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    row = json.loads(line)
                    # Ledger rows: accept historical event-only and
                    # action-only writers alike (corpus/inbox rows
                    # are never rewritten).
                    if os.path.abspath(path) == os.path.abspath(LEDGER_FILE) \
                            and isinstance(row, dict):
                        row = womb_ledger.normalize(row)
                    rows.append(row)
    return rows


def _append_jsonl(path, rows):
    if not rows:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def _record_transition(g, frm, to, reason):
    g.setdefault("transitions", []).append(
        {"ts": _now(), "from": frm, "to": to, "reason": reason})


# ── Conservation (pure; the heartbeat check re-uses these, Task 10) ──

conservation_buckets = womb_conservation.buckets
conservation_balanced = womb_conservation.balanced


# ── Round stages ──

def _placenta_pass(state):
    groups = []
    if os.path.exists(SEALED_FP):
        try:
            groups = pf.load_fingerprints(SEALED_FP)
        except Exception as e:
            notes.append(f"sealed fingerprints unreadable ({e}) — "
                         "contamination screen inactive this round")
            record("sealed_fingerprints_unreadable", error=str(e))
    else:
        record("sealed_fingerprints_absent")
    recalled_lots = recalls(MEM)
    for g in state.get("gestations", []):
        if g.get("trimester") != "T2" or g.get("state") != "gestating" or g.get("intake_paused"):
            continue
        cdir = os.path.join(CORPUS_ROOT, str(g.get("id")))
        inbox_path = os.path.join(cdir, "inbox.jsonl")
        if not os.path.exists(inbox_path):
            continue
        rows = _read_jsonl(inbox_path)
        if not rows:
            continue
        prefixes = (g.get("contract") or {}).get("corpus_sources") or []
        intake = LotIntake(os.path.join(MEM, "womb-lots"), g.get("id"), recalled_lots)
        allowlist = pf.allowlist_identity(mem_dir=MEM)
        decisions = pf.intake_rows(rows, groups, intake,
                                   allowed_source_prefixes=prefixes,
                                   mem_dir=MEM)
        admitted, quarantined, deferred = [], [], []
        for row, d in zip(rows, decisions):
            if pf.is_transient(d):
                # Screen absence, not a judgement: retain in inbox,
                # no quarantine entry, no version bump (below).
                deferred.append(row)
                record("placenta_deferred", gestation_id=g.get("id"), **d)
                continue
            record("placenta_decision", gestation_id=g.get("id"), **d)
            if d["decision"] == "admit":
                admitted.append(row)
            elif d["decision"] == "quarantine":
                quarantined.append(row)
        _append_jsonl(os.path.join(cdir, "corpus.jsonl"), admitted)
        _append_jsonl(os.path.join(cdir, "quarantine.jsonl"), quarantined)
        with open(inbox_path, "w") as f:  # consumed except deferred rows
            for row in deferred:
                f.write(json.dumps(row) + "\n")
        if deferred:
            notes.append(f"PLACENTA DEFERRED: gestation {g.get('id')} "
                         f"{len(deferred)} row(s) retained in inbox — "
                         "sealed screen unavailable this round, "
                         "not quarantined")
        if not admitted and not quarantined:
            # Nothing entered corpus or quarantine: no version bump,
            # no manifest rewrite (which would churn the corpus hash).
            record("placenta_pass", gestation_id=g.get("id"),
                   decided=len(decisions), admitted=0, quarantined=0,
                   deferred=len(deferred),
                   refused=len(decisions) - len(deferred),
                   human_allowlist=allowlist,
                   corpus_version=(g.get("corpus") or {}).get("version"))
            continue
        corpus_rows = _read_jsonl(os.path.join(cdir, "corpus.jsonl"))
        tier_mix = {}
        for r in corpus_rows:
            tier_mix[r.get("tier") or ""] = tier_mix.get(r.get("tier") or "", 0) + 1
        corpus = g.setdefault("corpus", {"version": 0, "hash": None, "tier_mix": {}})
        corpus["version"] = (corpus.get("version") or 0) + 1
        corpus["tier_mix"] = tier_mix
        corpus["lots"] = sorted({r["lot_hash"] for r in corpus_rows if r.get("lot_hash")})
        manifest = {"gestation_id": g.get("id"), "version": corpus["version"],
                    "human_allowlist": allowlist,
                    "total_admitted": len(corpus_rows), "tier_mix": tier_mix,
                    "lots": sorted({r["lot_hash"] for r in corpus_rows if r.get("lot_hash")}),
                    "quarantine_unresolved": len(_read_jsonl(os.path.join(cdir, "quarantine.jsonl"))),
                    "updated_at": _now()}
        os.makedirs(cdir, exist_ok=True)
        with open(os.path.join(cdir, "manifest.json"), "w") as f:
            json.dump(manifest, f, indent=1)
        corpus["hash"] = corpus_hash(cdir)
        record("placenta_pass", gestation_id=g.get("id"),
               decided=len(decisions), admitted=len(admitted),
               quarantined=len(quarantined), deferred=len(deferred),
               refused=len(decisions) - len(admitted)
               - len(quarantined) - len(deferred),
               human_allowlist=allowlist,
               corpus_version=corpus["version"])


def _consolidation_stage(state):
    """Addendum A Task 7A Step 5: the sleep-analog consolidation
    cycle, as a stage of the round. Fires on the circadian phase or
    the experience-pressure threshold (consolidate.py decides and
    names the trigger); a cycle that fires is ledgered as
    consolidation_cycle. A stage failure is a note, never a broken
    round."""
    if _consolidate_mod is None:
        return
    try:
        # Defect fix D2: pass the contracted experience source
        # prefixes through explicitly — consolidation must run the
        # placenta with the source rule armed, same as the sweep's
        # own placenta pass, never prefix-less (allow-all).
        prefixes = _consolidate_mod.experience_source_prefixes()
        result = _consolidate_mod.consolidate(
            STATE_FILE, CORPUS_ROOT, _now(),
            allowed_source_prefixes=prefixes, mem_dir=MEM)
    except Exception as e:
        notes.append(f"consolidation stage failed: {e}")
        record("consolidation_failed", error=str(e))
        return
    round_extras["consolidated_rows"] = result.get("consolidated_rows", 0)
    if result.get("trigger"):
        record("consolidation_cycle", trigger=result["trigger"],
               human_allowlist=result.get("human_allowlist"),
               deferred_rows=result.get("deferred_rows", 0),
               consolidated_rows=result["consolidated_rows"],
               corpus_version=result["corpus_version"],
               per_organ=result["per_organ"],
               replay_fraction=result["replay_fraction"],
               replay_exempt=result.get("replay_exempt"), environment_state=result["environment_state"])
        state["lastConsolidation"] = {
            "at": _now(), "trigger": result["trigger"],
            "corpus_version": result["corpus_version"],
            "consolidated_rows": result["consolidated_rows"],
            "environment_state": result["environment_state"]}


_LADDER_STEPS = ["F0", "F1", "F2", "F3", "F4", "F5"]


def _growth_trigger_stage(state):
    """Addendum A Task 7C Step 5: automatic growth evaluation.
    Assembles measured metrics from live stores (missing metrics =
    trigger unmet, never estimated), evaluates the signed policy,
    and on FIRE files a growth request for a gate-signed contract
    (memory/womb-gate/growth-request-<lineage>-<step>.json). No
    signed contract template exists in-tree, so the sweep must not
    invent one or claim a dispatch: the request is the filed
    artifact, ledgered growth_fire_noted, and does NOT count
    against the 30-day growth-event cap (only actual
    growth_auto_fired dispatches do). On escalate: ledger + the
    lineage's auto growth
    pauses. Inert when no lineage exists — growth is supposed to
    be rare, and its absence is not a failure."""
    if ((state.get("training_mode") or {}).get("mode") == "cpu_degraded"
            or _growth_policy_mod is None or not state.get("lineages")):
        return
    gp = _growth_policy_mod
    policy, policy_errors = gp.load_policy(MEM)
    growth_bars = womb_bars.load_registry()["bars"]["growth"]
    environment = womb_environment.sample(MEM, state)
    if not environment["dispatch_allowed"]:
        record("growth_environment_refused", environment_state=environment)
        notes.append(f"GROWTH ENVIRONMENT REFUSED: {environment['findings']}")
        return
    totals = state.get("totals") or {}
    current_round = (totals.get("rounds") or 0) + 1
    ledger_events = _read_jsonl(LEDGER_FILE)
    for lineage_id, lineage in (state.get("lineages") or {}).items():
        if lineage.get("auto_growth_paused") or any(
                not check["ok"] for check in (lineage.get("health") or {}).values()):
            continue
        head_id = lineage.get("head")
        head = next((g for g in state.get("gestations", [])
                     if g.get("id") == head_id), None)
        if head is None:
            continue
        head_step = ((head.get("contract") or {}).get("growth") or {}) \
            .get("target_step") or "F0"
        idx = _LADDER_STEPS.index(head_step) \
            if head_step in _LADDER_STEPS else 0
        next_step = _LADDER_STEPS[idx + 1] \
            if idx + 1 < len(_LADDER_STEPS) else None
        target = None
        try:
            vc = _load("foundation_validate_config",
                       os.path.join("..", "foundation",
                                    "validate_config.py"))
            target = vc.LADDER[next_step]["cumulative_tokens"] \
                if next_step else None
        except Exception:
            target = None
        tokens = womb_development.read_counted_tokens(CORPUS_ROOT, lineage_id)
        cutoff = datetime.now(timezone.utc).timestamp() - growth_bars["event_window_days"] * 86400
        fired_30d = sum(1 for event in ledger_events
                        if event.get("action") == "growth_auto_fired"
                        and datetime.fromisoformat(event["ts"].replace("Z", "+00:00")).timestamp() >= cutoff)
        met = None if tokens is None or target is None else tokens >= target
        if not policy_errors and womb_development.starvation(
                lineage, met=met, round_number=current_round,
                period=policy.get("starvation_rounds")):
            notes.append(f"STARVATION: {lineage_id} — corpus acquisition is the factory's main effort")
            record("starvation_escalation", lineage_id=lineage_id,
                   since_round=lineage["g1_unmet_since_round"], next_step=next_step)
        metrics = {
            "corpus_tokens_available": tokens,
            "next_step": next_step,
            "next_step_token_target": target,
            "loss_history": lineage.get("loss_history") or [],
            "module_metrics": state.get("per_organ_latest") or {},
            "module_stages": lineage.get("module_stages") or {},
            "events_last_30d": fired_30d,
            "gpu_budget_available": bool(
                not policy_errors and growth_bars["maximum_gpu_minutes"] > 0),
            "in_flight_growth": any(
                g.get("class") == "foundation"
                and g.get("state") == "birthing"
                for g in state.get("gestations", [])),
            "current_round": current_round,
        }
        if policy_errors:
            record("growth_escalation", lineage_id=lineage_id,
                   reasons=policy_errors)
            lineage["auto_growth_paused"] = True
            notes.append(f"GROWTH ESCALATION: lineage {lineage_id} — "
                         f"{'; '.join(policy_errors)}")
            continue
        result = gp.evaluate_triggers(metrics, policy,
                                      {"lineage_id": lineage_id,
                                       "head_step": head_step})
        record("growth_triggers_evaluated", lineage_id=lineage_id,
               fire=result["fire"], step=result["step"],
               reasons=result["reasons"])
        if result["escalate"]:
            record("growth_escalation", lineage_id=lineage_id,
                   reasons=result["reasons"])
            lineage["auto_growth_paused"] = True
            notes.append(f"GROWTH ESCALATION: lineage {lineage_id} — "
                         f"{'; '.join(result['reasons'])}")
        elif result["fire"]:
            safe = "".join(c if c.isalnum() or c in "_.-" else "_"
                           for c in f"{lineage_id}-{result['step']}")
            gate_dir = os.path.join(MEM, "womb-gate")
            request_path = os.path.join(
                gate_dir, f"growth-request-{safe}.json")
            if os.path.exists(request_path):
                notes.append(
                    f"GROWTH FIRE NOTED (already filed): lineage "
                    f"{lineage_id} -> {result['step']}; request at "
                    f"{request_path} awaits a gate-signed contract — "
                    "nothing dispatched, cap not consumed")
            else:
                os.makedirs(gate_dir, exist_ok=True)
                request = {
                    "kind": "growth_request", "lineage_id": lineage_id,
                    "head": head_id, "head_step": head_step,
                    "step": result["step"],
                    "allocation": result["allocation"],
                    "reasons": result["reasons"],
                    "environment_state": environment,
                    "filed_at": _now(), "round_id": ROUND_ID,
                    "status": "awaiting_gate_signed_contract",
                }
                tmp = request_path + ".tmp"
                with open(tmp, "w") as f:
                    json.dump(request, f, indent=1, sort_keys=True)
                os.replace(tmp, request_path)
                round_extras["growth_fire_noted"] = True
                record("growth_fire_noted", lineage_id=lineage_id,
                       step=result["step"], request=request_path,
                       environment_state=environment,
                       allocation=result["allocation"],
                       reasons=result["reasons"])
                notes.append(
                    f"GROWTH FIRE NOTED: lineage {lineage_id} -> "
                    f"{result['step']}; request filed at {request_path} "
                    "for a gate-signed contract — nothing dispatched "
                    "until the gate signs, cap not consumed")


def _freeze_integrity_pass(state):
    for g in state.get("gestations", []):
        if g.get("trimester") != "T3":
            continue
        cdir = os.path.join(CORPUS_ROOT, str(g.get("id")))
        current = corpus_hash(cdir) if os.path.isdir(cdir) else None
        stored = (g.get("corpus") or {}).get("hash")
        if current != stored:
            if g.get("state") == "at_term":
                _transition_state(g, "gestating", "freeze_broken")
            g["trimester"] = "T2"
            if g.get("state") == "at_term":
                _move_state(g, "gestating",
                            "freeze broken: corpus changed after T3 lock")
            g.setdefault("corpus", {})["hash"] = current
            _record_transition(g, "T3", "T2", "freeze_broken")
            g["freeze_breaks"] = g.get("freeze_breaks", 0) + 1
            if g["freeze_breaks"] == womb_bars.load_registry()["bars"]["health"]["freeze_break_escalation_count"]:
                record("freeze_break_escalation", gestation_id=g.get("id"),
                       freeze_breaks=g["freeze_breaks"], owner="cody")
            record("freeze_broken", gestation_id=g.get("id"), freeze_breaks=g["freeze_breaks"],
                   stored_hash=stored, current_hash=current)
            notes.append(f"FREEZE BROKEN: gestation {g.get('id')} corpus changed "
                         "after the T3 hash lock — reset to T2")


def _probe_stage(state):
    """Barrier probe stage (plan Task 5 Step 3) — runs BEFORE the
    readiness pass. run_probe_stage persists lastBarrierProbe and
    the barrier totals to the state file itself and ledgers
    barrier_probe / barrier_leak directly; merge those outputs back
    into the in-memory state so (a) the readiness pass reads THIS
    round's probe from state["lastBarrierProbe"], and (b) the
    round's final state write does not clobber them. Raises on
    infrastructure failure — the caller maps that to exit 2."""
    result = bp.run_probe_stage(state_path=STATE_FILE,
                                ledger_path=LEDGER_FILE,
                                round_id=ROUND_ID, mem_dir=MEM)
    try:
        disk = json.load(open(STATE_FILE))
        if "lastBarrierProbe" in disk:
            state["lastBarrierProbe"] = disk["lastBarrierProbe"]
        disk_totals = disk.get("totals") or {}
        totals = state.setdefault("totals", {})
        for key in ("barrierProbes", "barrierLeaks"):
            if key in disk_totals:
                totals[key] = disk_totals[key]
    except Exception:
        state["lastBarrierProbe"] = {"at": _now(),
                                     "probed": result["probed"],
                                     "leaked": result["leaked"]}
    record("barrier_probe_stage", probed=result["probed"],
           leaked=result["leaked"])
    if result["leaked"]:
        notes.append(f"BARRIER LEAK: {result['leaked']} of "
                     f"{result['probed']} fresh baits admitted this "
                     "round — readiness trigger 3 (barrier_clean) "
                     "fails for every gestation until a probe round "
                     "re-tests clean (spec §6)")
    return result


def _health_pass(state):
    events = _read_jsonl(LEDGER_FILE) + ledger
    if _growth_policy_mod is None:
        return
    policy, errors = _growth_policy_mod.load_policy(MEM)
    for lineage_id, lineage in (state.get("lineages") or {}).items():
        current = (state.get("totals") or {}).get("rounds", 0) + 1
        policy_ok = not errors and not _growth_policy_mod.validate_policy(policy, current)
        health = womb_health.compute(state, lineage, policy_ok=policy_ok, events=events)
        lineage["health"] = health
        failed = [f"{key} {entry['bar']}" for key, entry in health.items() if not entry["ok"]]
        if failed:
            notes.append(f"LINEAGE HEALTH {lineage_id}: " + ", ".join(failed))
            record("health_bar_failure", lineage_id=lineage_id, bars=failed)


def _defect_pass(state):
    members = state.get("gestations", [])
    try:
        defects, recalls = womb_defects.project(members, _read_jsonl(LEDGER_FILE))
    except (OSError, ValueError, KeyError) as exc:
        record("defect_projection_refused", reason=str(exc))
        notes.append(f"DEFECT RECORDS UNVERIFIED: {exc}")
        state["defects_unverified"] = True
        return
    state.pop("defects_unverified", None)
    for member in members:
        name = member["id"]
        if defects[name]:
            member["inherited_defects"] = defects[name]
        recalled = set(member.get("recalled_lots") or [])
        for lot in sorted(recalls[name] - recalled):
            record("member_lot_recall_annotated", gestation_id=name, lot_hash=lot)
        if recalls[name]:
            member["recalled_lots"] = sorted(recalls[name])
            if member.get("state") in ("gestating", "at_term", "birthing"):
                member["intake_paused"] = "recalled_feedstock"


def _probation_pass(state):
    gate = os.path.join(MEM, "womb-gate")
    for filename in sorted(os.listdir(gate)) if os.path.isdir(gate) else []:
        if not filename.endswith(".duty-eval.json"):
            continue
        try:
            with open(os.path.join(gate, filename), encoding="utf-8") as source:
                evidence = json.load(source)
            lineage_id = evidence["lineage"]
            lineage = state["lineages"][lineage_id]
            # A later promotion supersedes records from earlier heads.
            if evidence["evaluation"].get("child") != lineage.get("head"):
                continue
            member = next((member for member in state["gestations"]
                           if member.get("id") == lineage["head"]), None)
            if member is None or not womb_defects.duty_allowed(member):
                raise ValueError("probation_duty_blocked_by_open_defect")
            result = womb_probation.observe(lineage, evidence["evaluation"], evidence["signature"])
            if result:
                action = result.pop("action")
                result.pop("ts")
                record(action, lineage_id=lineage_id, **result)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            record("probation_evidence_refused", filename=filename, reason=str(exc))


def _development_pass(state):
    intake = (state.get("lastConsolidation") or {}).get("environment_state")
    for lineage_id, lineage in (state.get("lineages") or {}).items():
        vector = womb_development.lineage_vector(
            lineage, tokens=womb_development.read_counted_tokens(CORPUS_ROOT, lineage_id),
            expansions=lineage.get("expansion_records") or [], environment=intake)
        lineage["developmental_state_vector"] = vector
        lineage["module_stages"] = vector["module_stages"]
        if vector["preservation"]["verified"] < vector["preservation"]["total"]:
            notes.append(f"PRESERVATION INTEGRITY: {lineage_id} has unverified expansions")
        if lineage.get("head_step") == "F1" and lineage.get("suite_history"):
            founded = sorted(name for name, stage in vector["module_stages"].items() if stage == "founded")
            if founded:
                record("module_stage_escalation", lineage_id=lineage_id, modules=founded)


def _viability_pass(state):
    for gestation in state.get("gestations", []):
        if gestation.get("trimester") != "T2":
            continue
        member = gestation["id"]
        try:
            result = womb_viability.read_result(MEM, member)
        except (OSError, ValueError, KeyError) as exc:
            result = None
            record("viability_evidence_refused", gestation_id=member, reason=str(exc))
        if result and result != gestation.get("viability"):
            record("viability_verified", gestation_id=member, evidence=result)
        if result:
            gestation["viability"] = result
        else:
            gestation.pop("viability", None)


def _transition_state(g, to_state, reason):
    """Legal state move via gestation.py when present, else the
    pinned record shape. Returns True when the move happened."""
    frm = g.get("state")
    if frm == to_state:
        return False
    if HAS_GESTATION_MOD:
        try:
            _gestation_mod.transition(g, to_state, reason, _now())
        except ValueError as exc:
            record("readiness_transition_refused", gestation_id=g.get("id"),
                   **{"from": frm, "to": to_state}, reason=str(exc))
            notes.append(f"READINESS TRANSITION REFUSED: {g.get('id')} "
                         f"{frm} -> {to_state}: {exc}")
            return False
    else:
        g["state"] = to_state
        _record_transition(g, frm, to_state, reason)
    record("gestation_state_transition", gestation_id=g.get("id"),
           **{"from": frm, "to": to_state}, reason=reason)
    return True


def _readiness_pass(state):
    for g in state.get("gestations", []):
        if g.get("trimester") != "T3":
            continue
        if g.get("state") not in ("gestating", "at_term"):
            continue
        result = rc.evaluate_gestation(g, state, MEM, round_id=ROUND_ID)
        g["readiness"] = result
        record("readiness_evaluated", gestation_id=g.get("id"),
               at_term=result["at_term"], triggers=result["triggers"],
               corpus_hash=result["corpus_hash"],
               human_allowlist=result["placenta_rescreen"]["human_allowlist"],
               placenta_all_admit=result["placenta_rescreen"]["all_admit"])
        # The state follows the FRESH verdict, both ways: reaching
        # term is a transition, and losing it (midwife dissent,
        # quarantine appearing, screen/allowlist change) regresses.
        if result["at_term"] and g.get("state") == "gestating":
            if _transition_state(g, "at_term", "readiness_all_seven_triggers"):
                record("gestation_at_term", gestation_id=g.get("id"))
                notes.append(f"AT TERM: gestation {g.get('id')} — all seven "
                             "readiness triggers pass; state gestating -> at_term")
        elif not result["at_term"] and g.get("state") == "at_term":
            failed = [k for k, v in result["triggers"].items() if not v]
            _transition_state(g, "gestating",
                              "readiness_regressed:" + ",".join(failed))
            notes.append(f"READINESS REGRESSED: gestation {g.get('id')} "
                         f"at_term -> gestating (failed: {', '.join(failed)})")


def _paper_pass():
    locations_path = os.path.join(MEM, "womb-paper-locations.json")
    if not os.path.exists(locations_path):
        return {"ok": False, "findings": [{"reason": "womb_paper_locations_unconfigured"}]}
    try:
        with open(locations_path, encoding="utf-8") as source:
            locations = json.load(source)
        return womb_ledger.reconcile(LEDGER_FILE, locations)
    except (OSError, ValueError, TypeError) as exc:
        return {"ok": False, "findings": [{"reason": str(exc)}]}


def _training_progress_pass(state):
    run_store = os.path.join(MEM, "womb-training-runs")
    if not os.path.isdir(run_store):
        return
    try:
        from womb_blocks import dead_runs
        known = {event.get("run_id") for event in _read_jsonl(LEDGER_FILE)
                 if event.get("action") == "training_run_died"}
        for finding in dead_runs(run_store):
            if finding["run_id"] not in known:
                record("training_run_died", **finding)
                notes.append(f"TRAINING STOPPED: {finding['run_id']} requires a new dispatch")
    except (OSError, ValueError, KeyError, ImportError) as exc:
        record("training_progress_unverified", reason=str(exc))
        notes.append(f"TRAINING PROGRESS UNVERIFIED: {exc}")
        state["training_progress_unverified"] = True
    else:
        state.pop("training_progress_unverified", None)


def _overdue_pass(state):
    for g in state.get("gestations", []):
        if g.get("state") in ("stillborn", "reabsorbed", "archived",
                              "shadow", "live", "frozen", "quarantined"):
            continue
        g["rounds_seen"] = (g.get("rounds_seen") or 0) + 1
        max_term = (g.get("contract") or {}).get("max_term_rounds")
        at_term = bool((g.get("readiness") or {}).get("at_term"))
        if isinstance(max_term, (int, float)) and g["rounds_seen"] > max_term and not at_term:
            if not g.get("overdue"):
                record("overdue_escalated", gestation_id=g.get("id"),
                       rounds_seen=g["rounds_seen"], max_term_rounds=max_term)
            g["overdue"] = True
            notes.append(f"OVERDUE: gestation {g.get('id')} past max_term_rounds "
                         f"({g['rounds_seen']} > {max_term}) without at_term — "
                         "escalated, never forced to birth")
        elif at_term:
            g["overdue"] = False


def _round() -> int:
    try:
        state = json.load(open(STATE_FILE))
    except Exception as e:
        print(f"gestation-sweep: state unreadable: {e}", file=sys.stderr)
        return 2
    try:
        registry = womb_bars.load_registry()
        womb_ledger.read(LEDGER_FILE)
    except (OSError, ValueError) as exc:
        if isinstance(exc, womb_bars.BarRegistryError):
            record("bar_registry_refused", reason=str(exc))
            womb_ledger.append(LEDGER_FILE, ledger)
        print(f"gestation-sweep: {exc}", file=sys.stderr)
        return 2
    entries = _read_jsonl(LEDGER_FILE)
    if any(entry.get("occupancy_id") for entry in entries):
        from womb_twins import closeable_occupancies, project

        for member in project(state, entries):
            record("founder_state_restored", gestation_id=member)
        for attempt in closeable_occupancies(state, entries):
            record("gestation_occupancy_closed", attempt_id=attempt)
    state["training_mode"] = womb_mode.current(entries)
    paper = _paper_pass()
    if not paper["ok"]:
        notes.append(f"WOMB PAPER RECONCILIATION: {paper['findings']}")
        record("paper_reconciliation_finding", findings=paper["findings"])
    record("round_started", bar_registry=womb_bars.identity(registry), gestations=len(state.get("gestations", [])),
           gestation_module_present=HAS_GESTATION_MOD)
    _defect_pass(state)
    if not state.get("defects_unverified"):
        _placenta_pass(state)
    _consolidation_stage(state)
    _freeze_integrity_pass(state)
    try:
        _probe_stage(state)
    except Exception as e:
        print(f"gestation-sweep: barrier probe stage failed: {e}",
              file=sys.stderr)
        return 2
    _viability_pass(state)
    _development_pass(state)
    _probation_pass(state)
    _readiness_pass(state)
    _training_progress_pass(state)
    _health_pass(state)
    if not state.get("training_progress_unverified") and not state.get("defects_unverified"):
        _growth_trigger_stage(state)
    _overdue_pass(state)

    # Conservation: buckets from gestations[], admitted from totals,
    # cross-checked against the ledger's admission records.
    buckets = conservation_buckets(state)
    admitted = (state.get("totals") or {}).get("gestationsAdmitted")
    ledger_admitted = sum(1 for e in _read_jsonl(LEDGER_FILE)
                          if e.get("action") == "gestation_admitted")
    balanced = conservation_balanced(state) and (
        ledger_admitted == 0 or ledger_admitted == admitted)
    if not balanced:
        msg = (f"CONSERVATION BROKEN: admitted={admitted} "
               f"buckets_sum={sum(buckets.values())} "
               f"gestations={len(state.get('gestations', []))} "
               f"ledger_admitted={ledger_admitted} — reported, not repaired")
        notes.insert(0, msg)
        record("conservation_broken", admitted=admitted,
               buckets=buckets, ledger_admitted=ledger_admitted)
        print(f"gestation-sweep: {msg}", file=sys.stderr)
    totals = state.setdefault("totals", {})
    totals["rounds"] = (totals.get("rounds") or 0) + 1
    totals["births"] = buckets["born"]
    totals["reabsorbed"] = buckets["reabsorbed"]
    totals["quarantined"] = buckets["quarantined"]
    totals["stillbirths"] = sum(1 for g in state.get("gestations", [])
                                if g.get("state") == "stillborn")
    now = _now()
    state["lastRound"] = {"round_id": ROUND_ID, "admitted": admitted,
                          "occupied_gestations": len(womb_conservation.occupied_contracts(state)),
                          "bar_registry": womb_bars.identity(registry),
                          "paper_reconciliation": paper,
                          **buckets,
                          "consolidated_rows":
                              round_extras["consolidated_rows"],
                          "growth_fired": round_extras["growth_fired"],
                          "growth_fire_noted":
                              round_extras["growth_fire_noted"],
                          "conservation": "OK" if balanced else "BROKEN",
                          "notes": notes}
    state["lastRoundAt"] = now
    state["lastUpdated"] = now
    if not any(entry.get("action") == "conservation_amended" for entry in _read_jsonl(LEDGER_FILE)):
        record("conservation_amended", equation=list(womb_conservation.BUCKETS),
               bar_registry=womb_bars.identity(registry))
    record("round_completed", conservation=state["lastRound"]["conservation"],
           **buckets)
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1, sort_keys=True)
    os.replace(tmp, STATE_FILE)
    womb_ledger.append(LEDGER_FILE, ledger)
    print(f"gestation-sweep {ROUND_ID}: gestations={len(state.get('gestations', []))} "
          f"admitted={admitted} born={buckets['born']} "
          f"reabsorbed={buckets['reabsorbed']} regestating={buckets['regestating']} "
          f"archived={buckets['archived']} quarantined={buckets['quarantined']} "
          f"still_in_gestation={buckets['still_in_gestation']} "
          f"conservation={state['lastRound']['conservation']}")
    return 0


def main() -> int:
    if not os.path.isfile(STATE_FILE):
        return _round()
    with womb_ledger.exclusive(os.path.join(MEM, "womb-state.lock")):
        return _round()


if __name__ == "__main__":
    sys.exit(main())
