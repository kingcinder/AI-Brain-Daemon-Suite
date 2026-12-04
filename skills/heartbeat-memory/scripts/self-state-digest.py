#!/usr/bin/env python3
"""self-state-digest.py — render Juno's live self-state into one citable file.

Part of the ACC structural fix for denied-own-system-state (2026-11-27):
the denial happened while the facts sat in separate state files nobody
had composed. This writer composes them, every pulse, into
memory/self-state-digest.json (+ .md): a components registry with
polarity + one-line sourced facts, so any claim about Juno's own system
has exactly one place to be checked against (insula's process stream
consumes the registry; see process-stream.py check_self_state_claims).

Facts are sourced ONLY from files inside $WORKSPACE/memory. Anything
unreadable renders as "unknown" — the digest never invents a fact.
Always exits 0: a digest failure must never fail the pulse that calls it.
"""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE = Path(os.environ.get("WORKSPACE") or os.environ.get("OPENCLAW_WORKSPACE")
                 or Path.home() / ".juno-brain" / "workspace")
MEM = WORKSPACE / "memory"


def load_json(name, default):
    try:
        return json.loads((MEM / name).read_text())
    except Exception:
        return default


def aspect_names(queue):
    names = []
    for item in queue or []:
        if isinstance(item, dict):
            names.append(str(item.get("aspect") or item.get("name") or item.get("id") or "?"))
        else:
            names.append(str(item))
    return names


def main():
    now = datetime.now(timezone.utc)
    components = {}

    fixq = load_json("immune-fix-queue.json", {})
    queue = fixq.get("queue") if isinstance(fixq, dict) else None
    if queue is None:
        components["immune queue"] = {
            "aliases": ["immune queue", "immune fix queue", "fix queue"],
            "polarity": "unknown", "fact": "unknown (immune-fix-queue.json unreadable)"}
    elif len(queue) == 0:
        components["immune queue"] = {
            "aliases": ["immune queue", "immune fix queue", "fix queue"],
            "polarity": "empty", "fact": "empty (no aspects awaiting repair)"}
    else:
        names = aspect_names(queue)
        components["immune queue"] = {
            "aliases": ["immune queue", "immune fix queue", "fix queue"],
            "polarity": "nonempty",
            "fact": "%d aspect(s) queued: %s" % (len(queue), ", ".join(names))}

    health = load_json("helm-health.json", {})
    if health:
        depth = health.get("queue_depth", "?")
        components["helm queue"] = {
            "aliases": ["helm queue"],
            "polarity": "nonempty" if (isinstance(depth, int) and depth > 0) else "empty",
            "fact": "queue_depth %s, deadletter %s" % (depth, health.get("deadletter_count", "?"))}
        fresh = (time.time() - float(health.get("epoch", 0))) < 120
        components["keeper"] = {
            "aliases": ["keeper", "helm keeper"],
            "polarity": "ok" if fresh else "stale",
            "fact": "keeper health %s (last health %s)" % ("fresh" if fresh else "STALE",
                                                           health.get("ts_utc", "?"))}
    else:
        components["helm queue"] = {"aliases": ["helm queue"], "polarity": "unknown",
                                    "fact": "unknown (helm-health.json unreadable)"}
        components["keeper"] = {"aliases": ["keeper", "helm keeper"], "polarity": "unknown",
                                "fact": "unknown (helm-health.json unreadable)"}

    jam = load_json("immune-jam.json", {})
    if jam.get("jammed"):
        organs = ", ".join("%s (%s cells)" % (o.get("organ"), o.get("cells"))
                           for o in jam.get("organs", []))
        components["immune jam"] = {"aliases": ["immune jam", "jam"], "polarity": "jammed",
                                    "fact": "JAMMED: %s" % organs}
    else:
        components["immune jam"] = {"aliases": ["immune jam", "jam"], "polarity": "clear",
                                    "fact": "no jam (no organ at >=3 cells)"}

    stations = load_json("immune-stations.json", {}).get("stations", [])
    station_lines = []
    for st in stations if isinstance(stations, list) else []:
        if isinstance(st, dict):
            station_lines.append("%s: %s cells" % (st.get("aspect") or st.get("organ") or "?",
                                                   st.get("cells", "?")))

    acc = load_json("acc-state.json", {})
    top = sorted((acc.get("activePatterns") or {}).items(),
                 key=lambda kv: -(kv[1].get("count", 0) if isinstance(kv[1], dict) else 0))[:5]
    top_lines = ["%s (%sx) — %s" % (name, d.get("count"), d.get("mitigation", ""))
                 for name, d in top if isinstance(d, dict)]

    loop = load_json("performance-loop-state.json", {})
    directive = None
    for sess in (loop.get("sessions") or {}).values():
        if isinstance(sess, dict) and sess.get("directive"):
            directive = sess["directive"]
            break

    contra_path = MEM / "self-state-contradictions.jsonl"
    contra_count = 0
    if contra_path.exists():
        with open(contra_path) as fh:
            contra_count = sum(1 for line in fh if line.strip())

    pulse_line = ""
    plog = MEM / "heartbeat-pulse.log"
    if plog.exists():
        lines = plog.read_text(errors="replace").strip().splitlines()
        if lines:
            pulse_line = lines[-1]

    digest = {
        "ts": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "components": components,
        "pulse": pulse_line,
        "stations": station_lines,
        "topAccPatterns": top_lines,
        "activeDirective": directive,
        "contradictionsRecorded": contra_count,
    }
    (MEM / "self-state-digest.json").write_text(json.dumps(digest, indent=1) + "\n")

    md = ["# Self-state digest — %s" % digest["ts"], ""]
    for name, c in components.items():
        md.append("- **%s**: %s" % (name, c["fact"]))
    if station_lines:
        md.append("- **immune stations**: %s" % "; ".join(station_lines))
    if directive:
        md.append("- **ACTIVE DIRECTIVE**: %s" % directive.get("instruction", ""))
    if top_lines:
        md.append("- **top error patterns**: %s" % "; ".join(top_lines))
    md.append("- **self-state contradictions recorded**: %d" % contra_count)
    if pulse_line:
        md.append("- **last pulse**: %s" % pulse_line)
    (MEM / "self-state-digest.md").write_text("\n".join(md) + "\n")
    print("digest written: %d components, %d contradictions on record"
          % (len(components), contra_count))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
