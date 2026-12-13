#!/usr/bin/env python3
"""Portable schedule-table logic — extracted from deep-brain-kernel.py.

This module owns the suite's dispatch semantics: the cron-spec language,
the date-qualified dedupe key, and the due_now() predicate. It is pure
(stdlib only, no I/O, no substrate) so any runtime — the kernel's asyncio
loop, a future non-Python scheduler, or an agent-runtime adapter — shares
identical scheduling behavior.

deep-brain-kernel.py imports these names from here; the JOBS table and all
dispatch machinery stay in the kernel. Do not fork this logic — import it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


def parse_spec(spec: str, hi: int) -> set[int] | None:
    """Parse a cron-spec field. Returns the set of matching values, or
    None for "*" (match all). Grammar: comma-separated items, each
    "*", "N", "N-M", optionally with "/step" ("*/15", "9-17/2").
    Leading zeros are fine ("01" == 1).

    Invalid specs RAISE ValueError — the old string-membership matcher
    silently never fired for "01", ranges like "9-17", or garbage,
    which is the worst failure mode for a scheduler (P6 H8)."""
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError(f"schedule spec must be a non-empty string: {spec!r}")
    spec = spec.strip()
    if spec == "*":
        return None
    values: set[int] = set()
    for item in spec.split(","):
        item = item.strip()
        if not item:
            raise ValueError(f"empty item in schedule spec {spec!r}")
        base, slash, step_s = item.partition("/")
        step = 1
        if slash:
            if not step_s.isdigit() or int(step_s) < 1:
                raise ValueError(f"bad step in schedule spec item {item!r}")
            step = int(step_s)
        if base == "*":
            lo, hi_v = 0, hi
        elif "-" in base:
            lo_s, _, hi_s = base.partition("-")
            if not (lo_s.isdigit() and hi_s.isdigit()):
                raise ValueError(f"bad range in schedule spec item {item!r}")
            lo, hi_v = int(lo_s), int(hi_s)
            if lo > hi_v:
                raise ValueError(f"reversed range in schedule spec item {item!r}")
        elif base.isdigit():
            lo = hi_v = int(base)
        else:
            raise ValueError(f"bad schedule spec item {item!r} in {spec!r}")
        if lo < 0 or hi_v > hi:
            raise ValueError(
                f"schedule spec item {item!r} out of range 0..{hi}")
        values.update(range(lo, hi_v + 1, step))
    if not values:
        raise ValueError(f"schedule spec matches nothing: {spec!r}")
    return values


def validate_spec(spec: str, hi: int) -> None:
    parse_spec(spec, hi)


@dataclass
class Job:
    name: str
    kind: str  # "direct" or "spawn"
    hours: str  # "*" or comma-separated ints
    minutes: str  # comma-separated ints
    target: str  # direct: path relative to SKILLS_DIR ; spawn: task text
    days: str = "*"  # "*" or comma-separated weekday ints, Python convention:
                      # 0=Monday .. 6=Sunday (datetime.weekday()). "*" = every day.
    spawn_max_steps: int = 8   # per-job override for agent-loop MAX_STEPS
    direct_reply: bool = False  # when True, auto-append a direct-reply
                                   # prompt suffix so Atlas answers with tool
                                   # calls or a final answer immediately
    last_fired_key: Optional[str] = field(default=None, repr=False)

    def __post_init__(self) -> None:
        # Fail at construction, not silently-never at dispatch time.
        parse_spec(self.days, 6)
        parse_spec(self.hours, 23)
        parse_spec(self.minutes, 59)


def _spec_matches(spec: str, value: int, hi: int = 59) -> bool:
    """True if `value` matches `spec`. `hi` is the field maximum
    (6 days / 23 hours / 59 minutes) used for "*" ranges and bounds;
    the default keeps legacy two-arg callers working. Invalid specs
    raise ValueError (see parse_spec)."""
    parsed = parse_spec(spec, hi)
    return parsed is None or value in parsed


def _job_key(moment: datetime) -> str:
    """Dedupe key for a scheduling moment: date + hour + minute.

    BUG FIX (preserved verbatim from deep-brain-kernel.py): the key previously
    omitted the date ("H:M" only). A job's last_fired_key is stored per-job
    and never reset, so on the day after a job first fired, today's "H:M"
    would be byte-identical to yesterday's — due_now() would return False
    permanently. Every job would fire exactly once, ever. Including the date
    fixes it; it is what makes weekly jobs viable at all.
    """
    return f"{moment.date().isoformat()}:{moment.hour}:{moment.minute}"


def due_now(job: Job, moment: datetime) -> bool:
    key = _job_key(moment)
    if job.last_fired_key == key:
        return False
    return (_spec_matches(job.days, moment.weekday(), 6)
            and _spec_matches(job.hours, moment.hour, 23)
            and _spec_matches(job.minutes, moment.minute, 59))


class ScheduleTable:
    """A portable schedule table: a list of Jobs with a due_at() query.

    Adapters use this to share the kernel's dispatch semantics without
    importing the kernel. The table does not fire jobs — it answers
    "what is due at this moment"; firing stays substrate-side.
    """

    def __init__(self, jobs: list[Job] | None = None):
        self.jobs: list[Job] = list(jobs or [])

    def add(self, job: Job) -> None:
        self.jobs.append(job)

    def due_at(self, moment: datetime) -> list[Job]:
        """Jobs due at `moment` that have not already fired for its key."""
        return [j for j in self.jobs if due_now(j, moment)]

    def mark_fired(self, job: Job, moment: datetime) -> None:
        """Record a firing so the date-qualified dedupe key suppresses
        re-fire within the same minute."""
        job.last_fired_key = _job_key(moment)

    def minute_collisions(self) -> dict[str, list[str]]:
        """Map minute value -> job names where >1 job can fire that minute.

        The suite's convention is globally unique minute values per table
        (see BRAIN_DAEMON_SCHEDULE.md); this reports violations. Compared
        by parsed minute VALUES, not spec strings: "5,10" vs "5" collides
        at minute 5 even though the strings differ. A "*" minutes spec
        collides with every other job at every minute it uses (reported
        per concrete minute of the other jobs; two "*" jobs collide at
        all 60)."""
        by_minute: dict[int, list[str]] = {}
        star_jobs: list[str] = []
        for j in self.jobs:
            parsed = parse_spec(j.minutes, 59)
            if parsed is None:
                star_jobs.append(j.name)
            else:
                for m in parsed:
                    by_minute.setdefault(m, []).append(j.name)
        for name in star_jobs:
            for m in range(60):
                by_minute.setdefault(m, []).append(name)
        return {str(m): names for m, names in sorted(by_minute.items())
                if len(names) > 1}
