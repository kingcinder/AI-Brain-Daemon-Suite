"""Coverage report from the ledger and gap registry; unknown denominators stay unknown."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
from collections import Counter, defaultdict
from typing import Any


def _date(stamp: str) -> dt.date:
    return dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).date()


def _week(day: dt.date) -> tuple[dt.date, dt.date]:
    start = day - dt.timedelta(days=day.weekday())
    return start, start + dt.timedelta(days=6)


def render(root: pathlib.Path) -> str:
    ledger = root / "ledger.jsonl"
    gaps_path = root / "gaps.jsonl"
    counts: dict[str, Counter] = defaultdict(Counter)
    records = []
    head_hash = "0" * 64
    if ledger.exists():
        with ledger.open(encoding="utf-8") as source:
            for line in source:
                row = json.loads(line)
                records.append(row)
                period = _week(_date(row["ts_utc"]))[0].isoformat()
                counts[period][row["fidelity"]] += 1
                head_hash = row["hash"]
    gaps: dict[str, dict[str, Any]] = {}
    if gaps_path.exists():
        with gaps_path.open(encoding="utf-8") as source:
            for line in source:
                row = json.loads(line)
                gaps[row["gap_id"]] = row
    for gap in gaps.values():
        lower = gap.get("bounds", {}).get("ts_from")
        if lower:
            period = _week(_date(lower))[0].isoformat()
            counts[period]["gap"] += 1
    dated = [row["ts_utc"] for row in records if row.get("fidelity") == "verbatim"]
    start = min(dated)[:10] if dated else "not measured"
    generated = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    lines = ["# Memory Well — Coverage Report", "",
             f"generated_at: {generated}", "generator: well-coverage 0.1.0",
             f"ledger_head_hash: {head_hash}", "supersedes: none", "",
             f"VERBATIM RECORD STARTS: {start}",
             "Denominator basis: unknown. Source census and reconciliation are incomplete; no fractions are reported.", "",
             "## Per-period counts", "",
             "| Period | Verbatim n | Verbatim fraction | Transcript n | Transcript fraction | Paraphrase n | Paraphrase fraction | Gap n | Gap fraction | Est. total talk | Estimator |",
             "|---|---:|---|---:|---|---:|---|---:|---|---|---|"]
    all_months: dict[str, Counter] = defaultdict(Counter)
    for period in sorted(counts):
        values = counts[period]
        start_day = dt.date.fromisoformat(period)
        end_day = start_day + dt.timedelta(days=6)
        month = start_day.strftime("%Y-%m")
        all_months[month].update(values)
        iso = start_day.isocalendar()
        label = f"{iso.year}-W{iso.week:02d} ({start_day}–{end_day})"
        lines.append(f"| {label} | {values['verbatim']} | not reported (denominator unknown) | {values['transcript']} | not reported (denominator unknown) | {values['paraphrase']} | not reported (denominator unknown) | {values['gap']} | not reported (denominator unknown) | denominator unknown | unknown |")
    for month in sorted(all_months):
        values = all_months[month]
        lines.append(f"| {month} roll-up | {values['verbatim']} | not reported (denominator unknown) | {values['transcript']} | not reported (denominator unknown) | {values['paraphrase']} | not reported (denominator unknown) | {values['gap']} | not reported (denominator unknown) | denominator unknown | unknown |")
    total = Counter()
    for values in counts.values():
        total.update(values)
    if counts:
        lines.append(f"| All-time roll-up | {total['verbatim']} | not reported (denominator unknown) | {total['transcript']} | not reported (denominator unknown) | {total['paraphrase']} | not reported (denominator unknown) | {total['gap']} | not reported (denominator unknown) | denominator unknown | unknown |")
    lines += ["", "## Gaps"]
    for gap in sorted(gaps.values(), key=lambda row: row["gap_id"]):
        bounds = gap.get("bounds", {})
        lower, upper = bounds.get("ts_from"), bounds.get("ts_to")
        period = _week(_date(lower))[0].strftime("%G-W%V") if lower else "unknown"
        bounds_text = f"{lower or bounds.get('eseq_from') or bounds.get('msg_ids')} → {upper or bounds.get('eseq_to') or bounds.get('msg_ids')}"
        lines.append(f"- GAP {gap['gap_id']} | period {period} | chat {gap.get('chat_id') or gap.get('chat_kind') or '—'} | bounds {bounds_text} | count {gap.get('expected_count') if gap.get('expected_count') is not None else 'unknown'} | reason {gap.get('kind')} | recoverable unknown | {gap.get('reason', '')}")
    lines += ["", "## Limits", "",
              "Raw record counts come from the current ledger. The denominator is unknown until runtime DB, side-chat, voice, connector, and source-census reconciliation complete.",
              "No coverage fraction is inferred from a partial file inventory or from paraphrase bytes.", ""]
    return "\n".join(lines)


def write(root: pathlib.Path) -> pathlib.Path:
    path = root / "coverage.md"
    if path.exists():
        history = root / "coverage-history"
        history.mkdir(exist_ok=True)
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        (history / f"coverage-{stamp}.md").write_bytes(path.read_bytes())
    path.write_text(render(root), encoding="utf-8")
    return path
