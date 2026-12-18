#!/usr/bin/env python3
"""Proposal data model for Atlas self-modification.

A proposal is an explicit, reviewable unit of intended change. The embedded
mind (the agent) authors proposals; this module provides the structure and
the status machine — never the judgment.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .tiers import Tier


# Legal status transitions. Anything else raises StatusTransitionError —
# the pipeline cannot skip verification or gating by "forgetting" a step.
LEGAL_TRANSITIONS = {
    "draft": ("proposed", "rejected"),
    "proposed": ("verified", "rejected"),
    "verified": ("approved", "rejected"),
    "approved": ("applied", "plan_issued", "rejected"),
    "applied": ("rolled_back", "done"),
    "plan_issued": ("done", "rejected"),
    "rejected": (),
    "rolled_back": (),
    "done": (),
}


class StatusTransitionError(Exception):
    """An illegal status transition was attempted."""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


# Where a proposal came from. Required on every proposal, at every
# graduation band — nothing is ever unprompted. The streak only shrinks
# *who approves*, never *whether a prompt exists*.
PROMPT_SOURCES = frozenset({
    "dyther_direct",   # Dyther asked for the change in conversation
    "weekly_review",   # the weekly reflection surfaced it as a finding
    "scheduled",       # a scheduled job (incl. the monitor) produced it
})


@dataclass
class Approval:
    approver: str            # "self" | "dyther"
    statement: str           # recorded verbatim; never inferred
    at: str = field(default_factory=utc_now_iso)
    # Approvals never expire on their own (Dyther's rule) — only explicit
    # revocation ends them. A revoked approval counts as absent everywhere.
    revoked: bool = False
    revoked_at: str | None = None
    revoke_note: str = ""
    # Hash of the proposal content this approval was given for
    # (Proposal.content_hash at approval time). An approval for other
    # content — or a legacy approval with no hash — does not authorize
    # applying mutated content (P6 C2).
    content_hash: str = ""

    def to_dict(self) -> dict:
        return {"approver": self.approver, "statement": self.statement,
                "at": self.at, "revoked": self.revoked,
                "revoked_at": self.revoked_at,
                "revoke_note": self.revoke_note,
                "content_hash": self.content_hash}

    @classmethod
    def from_dict(cls, d: dict) -> "Approval":
        return cls(approver=d["approver"], statement=d["statement"],
                   at=d.get("at") or utc_now_iso(),
                   revoked=d.get("revoked", False),
                   revoked_at=d.get("revoked_at"),
                   revoke_note=d.get("revoke_note", ""),
                   content_hash=d.get("content_hash", "") or "")


@dataclass
class Proposal:
    """One intended change.

    scope: "skills" | "memory" | "cron" — where the target lives.
    target: path within the scope (or cron job id for scope "cron").
    change_kind: "text" | "code" | "config" | "schedule".
    change: human description of what will change and why it is safe.
    new_content: full replacement bytes for file targets (None for cron).
    rationale: link to the review finding that motivates this.
    verification_plan: ordered steps; see verify.py for the step schema.
    rollback_plan: human description of how to undo (the code snapshots
        regardless — this documents intent for the reviewer).
    """

    id: str
    scope: str
    target: str
    change_kind: str
    change: str
    rationale: str
    prompt_source: str       # required: "dyther_direct" | "weekly_review" | "scheduled"
    verification_plan: list[dict] = field(default_factory=list)
    rollback_plan: str = ""
    new_content: str | None = None

    # Pipeline-managed:
    tier: Tier | None = None
    hard_rule_flags: tuple[str, ...] = ()
    gate_requirement: str | None = None  # set by gate(): "dyther"|"self"|"self_notify"
    verified_hash: str | None = None     # content_hash at verify() success
    status: str = "draft"
    approvals: list[Approval] = field(default_factory=list)
    agent_checks: list[dict] = field(default_factory=list)  # pending/resolved
    history: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.scope not in ("skills", "memory", "cron"):
            raise ValueError(f"unknown scope {self.scope!r}")
        if self.change_kind not in ("text", "code", "config", "schedule"):
            raise ValueError(f"unknown change_kind {self.change_kind!r}")
        if not self.target or not self.target.strip():
            raise ValueError("target must be non-empty")
        if self.prompt_source not in PROMPT_SOURCES:
            raise ValueError(
                f"prompt_source must be one of {sorted(PROMPT_SOURCES)}, "
                f"got {self.prompt_source!r} — nothing is ever unprompted")
        if ".." in self.target.replace("\\", "/").split("/"):
            raise ValueError(f"target escapes scope: {self.target!r}")

    # -- persistence ---------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "id": self.id, "scope": self.scope, "target": self.target,
            "change_kind": self.change_kind, "change": self.change,
            "rationale": self.rationale,
            "prompt_source": self.prompt_source,
            "verification_plan": self.verification_plan,
            "rollback_plan": self.rollback_plan,
            "new_content": self.new_content,
            "tier": self.tier.value if self.tier else None,
            "hard_rule_flags": list(self.hard_rule_flags),
            "gate_requirement": self.gate_requirement,
            "verified_hash": self.verified_hash,
            "status": self.status,
            "approvals": [a.to_dict() for a in self.approvals],
            "agent_checks": self.agent_checks,
            "history": self.history,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Proposal":
        p = cls(
            id=d["id"], scope=d["scope"], target=d["target"],
            change_kind=d["change_kind"], change=d["change"],
            rationale=d["rationale"], prompt_source=d["prompt_source"],
            verification_plan=d.get("verification_plan", []),
            rollback_plan=d.get("rollback_plan", ""),
            new_content=d.get("new_content"),
        )
        p.tier = Tier(d["tier"]) if d.get("tier") else None
        p.hard_rule_flags = tuple(d.get("hard_rule_flags", ()))
        p.gate_requirement = d.get("gate_requirement")
        p.verified_hash = d.get("verified_hash")
        p.status = d.get("status", "draft")
        p.approvals = [Approval.from_dict(a)
                       for a in d.get("approvals", [])]
        p.agent_checks = d.get("agent_checks", [])
        p.history = d.get("history", [])
        return p

    # -- status machine ----------------------------------------------------
    def transition(self, new_status: str, note: str = "") -> None:
        allowed = LEGAL_TRANSITIONS.get(self.status, ())
        if new_status not in allowed:
            raise StatusTransitionError(
                f"illegal transition {self.status!r} -> {new_status!r} "
                f"for proposal {self.id}")
        self.status = new_status
        self.history.append({"at": utc_now_iso(), "to": new_status,
                             "note": note})

    def content_hash(self) -> str:
        """SHA-256 binding approvals/verification to exactly what would
        be applied: scope, target, change_kind, description, new
        content, verification and rollback plans. Mutating any of
        these after approval/verification changes the hash and the
        old approval no longer authorizes the new content."""
        bound = {
            "scope": self.scope, "target": self.target,
            "change_kind": self.change_kind, "change": self.change,
            "rationale": self.rationale,
            "prompt_source": self.prompt_source,
            "verification_plan": self.verification_plan,
            "rollback_plan": self.rollback_plan,
            "new_content": self.new_content,
        }
        blob = json.dumps(bound, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, default=str)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    # -- approvals ----------------------------------------------------------
    # Recording vs. authorization are separate: these methods record who
    # said what; the pipeline gate decides whether a recorded approval
    # satisfies the graduation-band requirement. A recorded approval the
    # gate refuses is harmless — apply stays blocked.
    def approve_self(self, statement: str) -> None:
        if not statement or not statement.strip():
            raise ValueError("self-approval must carry a statement — "
                             "silence is never approval")
        self.approvals.append(Approval(approver="self",
                                       statement=statement.strip(),
                                       content_hash=self.content_hash()))

    def approve_dyther(self, statement: str) -> None:
        if not statement or not statement.strip():
            raise ValueError("Dyther's approval must carry a statement — "
                             "silence is never approval")
        self.approvals.append(Approval(approver="dyther",
                                       statement=statement.strip(),
                                       content_hash=self.content_hash()))

    def revoke_approval(self, approver: str, note: str = "") -> None:
        """Explicitly revoke this approver's approval(s). Approvals never
        expire on their own — only this ends them. Revocation does not
        auto-roll-back an already-applied change; it marks the approval
        absent (blocking future applies under it) and flags the proposal
        for re-review. Rollback is a separate explicit decision."""
        targets = [a for a in self.approvals
                   if a.approver == approver and not a.revoked]
        if not targets:
            raise ValueError(f"no active approval by {approver!r} to revoke")
        for a in targets:
            a.revoked = True
            a.revoked_at = utc_now_iso()
            a.revoke_note = note
        self.history.append({"at": utc_now_iso(), "to": self.status,
                             "note": f"approval revoked: {approver} "
                                     f"({note})" if note else
                             f"approval revoked: {approver}"})

    def dyther_approved(self) -> bool:
        """Active Dyther approval FOR THE CURRENT CONTENT (hash-bound)."""
        h = self.content_hash()
        return any(a.approver == "dyther" and not a.revoked
                   and a.content_hash == h for a in self.approvals)

    def self_approved(self) -> bool:
        """Active self-approval FOR THE CURRENT CONTENT (hash-bound)."""
        h = self.content_hash()
        return any(a.approver == "self" and not a.revoked
                   and a.content_hash == h for a in self.approvals)

    # -- agent checks --------------------------------------------------------
    def record_agent_check(self, description: str, passed: bool | None,
                           note: str = "") -> None:
        """Record or resolve one agent-executed verification step. Only the
        agent performing the check may call this — the pipeline never marks
        its own homework complete. Re-recording the same description
        replaces the earlier entry (pending -> resolved)."""
        self.agent_checks = [c for c in self.agent_checks
                             if c["description"] != description]
        self.agent_checks.append({"description": description,
                                  "passed": passed, "note": note,
                                  "at": utc_now_iso()})

    def agent_checks_clear(self) -> bool:
        """True when every recorded agent check passed. Vacuously true when
        the verification plan declared no agent checks."""
        return all(c["passed"] is True for c in self.agent_checks)
