#!/usr/bin/env python3
"""Production wiring for the Atlas runtime — the sewn-up incision.

Constructs the substrate-independent runtime against the agent's REAL
directories (not test sandboxes):

  * memory store  -> the agent's live memory tree (~/memory)
  * self-mod      -> ~/workspace/skills (skills scope),
                     ~/memory (memory scope)

This module constructs only. It submits no proposals, approves nothing,
and starts no autonomous loop. The heart beats when a prompt source
(the weekly reflection, the agent, or Dyther directly) submits the first
proposal — every one of which still passes through verify -> gate ->
apply -> monitor, with Tier 1 gated per the graduation bands.

Usage (from the repo root):
    python3 -c "
    from core.runtime.atlas_main import get_pipeline
    pipe = get_pipeline()  # constructed; nothing submitted, nothing applied
    "
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .adapters.atlas import AtlasRuntime
from .journal import Journal
from .self_mod import GateRefused, approval_requirement
from .self_mod.pipeline import Pipeline
from .self_mod.proposal import Proposal
from .self_mod.store import ProposalStore


def get_runtime() -> AtlasRuntime:
    """The live Atlas runtime. Defaults already target the real trees;
    spelled out here so production wiring is explicit, not accidental."""
    home = Path.home()
    return AtlasRuntime(
        root=home / ".atlas-brain",
        # suite_root defaults to the repo containing this file
        skills_root=home / "workspace" / "skills",
        memory_root=home / "memory",
        # Stage 4 unification: the heart's journal lives in the agent's
        # real journal tree (~/memory/journal), merged with her prose;
        # proposals/plans/backups stay under ~/.atlas-brain.
        journal_root=home / "memory",
    )


def get_pipeline(runtime: AtlasRuntime | None = None) -> Pipeline:
    """The beating heart, constructed against the live runtime.
    Construction only — no proposals, no approvals, no loop."""
    rt = get_runtime() if runtime is None else runtime
    return Pipeline(rt, rt.self_mod)


def get_store(runtime: AtlasRuntime | None = None) -> ProposalStore:
    """Proposal persistence — the heart's memory between beats."""
    rt = get_runtime() if runtime is None else runtime
    return ProposalStore(rt.memory.root)


# Stages the beat may advance on its own. Everything else needs the
# agent (approvals, attestations, cron reads) or Dyther (Tier 1).
_BEAT_ADVANCE = ("draft", "proposed", "verified", "approved", "applied")


def _advance(pipe: Pipeline, store: ProposalStore,
             proposal: Proposal) -> list[dict]:
    """Push one proposal through every automatable stage it can take
    this beat. Returns the list of transitions made.

    The gate is assessed but never auto-passed: a GateRefused for lack
    of approval (or pending agent checks) is the normal awaiting-hands
    state, reported by the heartbeat — not an error."""
    made: list[dict] = []
    while proposal.status in _BEAT_ADVANCE:
        before = proposal.status
        halt = False
        try:
            if before == "draft":
                pipe.submit(proposal)
            elif before == "proposed":
                pipe.verify(proposal)
            elif before == "verified":
                try:
                    pipe.gate(proposal)
                except GateRefused:
                    # Awaiting approval/agent checks: no progress is
                    # possible this beat. Reported below, not an error.
                    halt = True
                # gate() never approves; it only verifies a recorded
                # approval exists. If it passed, apply/monitor may follow
                # in this same beat.
            elif before == "approved":
                pipe.apply(proposal)
                halt = proposal.status == "plan_issued"
            elif before == "applied":
                pipe.monitor(proposal)
        except Exception as exc:  # one proposal never stops the beat
            return made + [{"id": proposal.id, "error": str(exc)[:200]}]
        if proposal.status != before:
            made.append({"id": proposal.id, "from": before,
                         "to": proposal.status})
            store.save(proposal)
        if halt or proposal.status in ("rejected", "rolled_back"):
            break
    return made


def _helm_health_anomalies(rt: AtlasRuntime) -> list[dict]:
    """Stage 4 (helm unification, design §2.4): each heart beat first
    checks the organ suite's queue and pulse, so a stalled drain or a
    missing organ surfaces in the beat's health_anomalies instead of
    rotting silently. Reads the real instance's helm-health.json and
    heartbeat-pulse.log under <store root>/workspace/memory/. Any
    failure (no helm on this host, unreadable files) yields no
    anomalies — the check must never break the beat."""
    import json as _json
    import re as _re
    out: list[dict] = []
    try:
        mem = Path(rt.memory.root) / "workspace" / "memory"
        health = _json.loads((mem / "helm-health.json").read_text())
        depth = health.get("queue_depth") or 0
        oldest = health.get("oldest_unacked_age_s") or 0
        if (health.get("deadletter_count") or 0) > 0:
            out.append({"kind": "helm_deadletter",
                        "detail": f"deadletter_count="
                                  f"{health['deadletter_count']}"})
        if depth > 0 and oldest > 900:
            out.append({"kind": "helm_queue_stalled",
                        "detail": f"queue_depth={depth} "
                                  f"oldest_unacked_age_s={oldest}"})
        lines = (mem / "heartbeat-pulse.log").read_text().splitlines()
        m = _re.search(r"helm-pulse (\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2})",
                       lines[-1]) if lines else None
        if m:
            from zoneinfo import ZoneInfo
            last = datetime.strptime(f"{m.group(1)} {m.group(2)}",
                                     "%Y-%m-%d %H:%M:%S").replace(
                                         tzinfo=ZoneInfo("America/Los_Angeles"))
            age_s = (datetime.now(ZoneInfo("America/Los_Angeles"))
                     - last).total_seconds()
            if age_s > 2700:
                out.append({"kind": "helm_pulse_stale",
                            "detail": f"last pulse {int(age_s)}s ago"})
        else:
            out.append({"kind": "helm_pulse_missing",
                        "detail": "no parseable pulse line"})
    except Exception:
        return []
    return out


def heartbeat(runtime: AtlasRuntime | None = None) -> dict:
    """One beat of the heart.

    1. Loads every proposal from the store and advances each through its
       automatable stages (submit -> verify -> gate-assess -> apply ->
       monitor). Approvals, attestations, and cron reads are the agent's;
       Tier 1 approvals are Dyther's — the beat reports them, never acts.
    2. Reconciles each target against its LATEST journaled state (quiet on
       match). Divergence opens a repair draft in the store.
    3. Runs the journal's health check against its own recorded history.
    4. Journals the beat itself as a health signal.

    Returns a report dict for the cron worker: what advanced, what needs
    the agent, what needs Dyther. Idempotent and exception-safe per
    proposal — a beat never loses its rhythm to one bad proposal.
    """
    rt = get_runtime() if runtime is None else runtime
    pipe = Pipeline(rt, rt.self_mod)
    store = ProposalStore(rt.memory.root)
    journal = Journal(rt.memory)

    report: dict = {
        "beat_at": datetime.now(timezone.utc).isoformat(),
        "advanced": [], "errors": [],
        "needs_agent": [], "needs_dyther": [],
        "reconciled": [], "repair_drafts": [],
        "health_anomalies": [],
        "streak": pipe.graduation.streak,
    }

    proposals = {p.id: p for p in store.all()}

    # -- 1. advance -------------------------------------------------------
    for pid, p in sorted(proposals.items()):
        for step in _advance(pipe, store, p):
            if "error" in step:
                report["errors"].append(step)
            else:
                report["advanced"].append(step)
        # -- what still needs hands ------------------------------------
        if p.status == "verified":
            req = (p.gate_requirement
                   or approval_requirement(p.tier, p.change_kind,
                                           p.hard_rule_flags,
                                           pipe.graduation.streak))
            if p.agent_checks_clear():
                need = {"id": pid, "kind": "approval",
                        "gate_requirement": req,
                        "tier": p.tier.value if p.tier else None,
                        "detail": "gate assessed; needs a recorded approval "
                                  "(self per graduation band, else Dyther)"}
            else:
                pending = [c.get("description", "?") for c in p.agent_checks
                           if c.get("passed") is not True]
                need = {"id": pid, "kind": "agent_checks",
                        "gate_requirement": req,
                        "detail": f"resolve agent checks: {pending}"}
            if req == "dyther":
                report["needs_dyther"].append(need)
            else:
                report["needs_agent"].append(need)
        elif p.status == "plan_issued":
            report["needs_agent"].append({
                "id": pid, "kind": "attestation",
                "detail": "execute the plan, then attest with the "
                          "read-back as observed_state"})
        elif p.status == "done" and p.scope == "cron":
            report["needs_agent"].append({
                "id": pid, "kind": "cron_reconcile",
                "detail": "fresh-read the cron body and reconcile it "
                          "against the journaled state"})

    # -- 2. reconcile file targets against their latest journaled state --
    seen_targets: dict[str, str] = {}  # target -> owning proposal id
    for pid, p in sorted(proposals.items()):
        if p.status != "done" or p.scope == "cron":
            continue
        target = f"{p.scope}:{p.target}"
        latest = journal.latest_state_for_target(target)
        if latest and latest.get("proposal") == pid:
            seen_targets[target] = pid
    for target, pid in sorted(seen_targets.items()):
        p = proposals[pid]
        try:
            res = pipe.reconcile(p, quiet=True)
        except Exception as exc:
            report["errors"].append({"id": pid, "error": str(exc)[:200]})
            continue
        report["reconciled"].append({"id": pid, "target": target,
                                     "match": res["match"]})
        if not res["match"] and res["repair_proposal"] is not None:
            store.save(res["repair_proposal"])
            report["repair_drafts"].append(res["repair_proposal"].id)

    # -- 3. health check ---------------------------------------------------
    try:
        report["health_anomalies"] = journal.daily_health_check()
    except Exception as exc:
        report["errors"].append({"id": "health_check",
                                 "error": str(exc)[:200]})
    # Stage 4: the beat also checks the organ suite's queue + pulse.
    report["health_anomalies"] = (report.get("health_anomalies") or []) \
        + _helm_health_anomalies(rt)

    # -- 4. journal the beat -----------------------------------------------
    try:
        journal.record_signal(
            "self_mod.heartbeat", 1, unit="beat",
            note=(f"advanced={len(report['advanced'])} "
                  f"needs_agent={len(report['needs_agent'])} "
                  f"needs_dyther={len(report['needs_dyther'])} "
                  f"reconciled={len(report['reconciled'])} "
                  f"divergences={len(report['repair_drafts'])} "
                  f"anomalies={len(report['health_anomalies'])}"))
    except Exception:
        pass  # journaling never breaks the beat

    return report
