#!/usr/bin/env python3
"""immune-face-write.py — write the immune system's face, IMMUNE_STATE.md.

The patrol (immune-patrol.sh) is read-only by design and speaks only to the
patrol log; the stations update keeps its own JSON. Nothing ever rendered
their results into IMMUNE_STATE.md, so the face froze at its 2026-11-24 seed
census while the body changed around it. This writer closes that gap: it
renders the latest patrol block, the stations, the fix queue and the last
pulse into the face. It runs at the end of every pulse cycle (helm-pulse.sh)
and on demand from the heartbeat doctor. It changes nothing but the face.
"""
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

WS = (os.environ.get("WORKSPACE") or os.environ.get("BRAIN_WORKSPACE")
      or os.path.expanduser("~/workspace/harness"))
MEM = os.path.join(WS, "memory")
FACE = os.path.join(WS, "IMMUNE_STATE.md")
PT = ZoneInfo("America/Los_Angeles")


def tail_patrol_block():
    path = os.path.join(MEM, "immune-patrol.log")
    if not os.path.exists(path):
        return [], None, None
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    blocks = text.split("## Immune patrol — ")
    if len(blocks) < 2:
        return [], None, None
    last = blocks[-1]
    lines = [ln.rstrip() for ln in last.splitlines()]
    stamp = lines[0].strip() if lines else None
    verdict_lines = [ln for ln in lines[1:] if ln.startswith("- ") or ln.startswith("VERDICT")]
    stations_line = [ln for ln in lines[1:] if ln.startswith("stations=")]
    return (verdict_lines, stamp, stations_line[-1] if stations_line else None)


def load_json(name):
    path = os.path.join(MEM, name)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"immune-face-write: CORRUPT {name} ({e}) — rendered as absent, WARNING", file=sys.stderr)
        return {"__corrupt__": str(e)}


def last_pulse():
    path = os.path.join(MEM, "heartbeat-pulse.log")
    if not os.path.exists(path):
        return "none recorded"
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = [ln.strip() for ln in f if "helm-pulse" in ln]
    return lines[-1] if lines else "none recorded"


def main():
    now = datetime.now(PT).strftime("%Y-%m-%d %H:%M:%S %Z")
    patrol_lines, patrol_stamp, stations_line = tail_patrol_block()
    queue = load_json("immune-fix-queue.json") or {}
    queued = queue.get("queue", [])
    jam = load_json("immune-jam.json") or {}
    stations_data = load_json("immune-stations.json") or {}
    organ_cells = stations_data.get("organCells", {})
    verdict = "unknown — no patrol block found"
    for ln in patrol_lines:
        if ln.startswith("VERDICT"):
            verdict = ln
    warnings = [ln for ln in patrol_lines if "WARNING" in ln]
    out = []
    out.append("# IMMUNE_STATE.md — the immune system's face")
    out.append("")
    out.append(f"Rendered: {now} by immune-face-write.py from the latest patrol"
               f" ({patrol_stamp or 'no patrol yet'}), the stations file and the fix queue.")
    out.append("This face is rewritten every pulse cycle. The original hand-seeded census of"
               " 2026-11-24 is preserved as IMMUNE_STATE.seed-2026-11-24.md.")
    out.append("")
    if jam.get("jammed"):
        out.append("## 🛑 IMMUNE JAM — THE SYSTEM IS JAMMED UNTIL ATLAS REPAIRS IT")
        out.append("")
        for j in jam.get("organs", []):
            out.append(f"- **{j.get('organ')}**: {j.get('cells')} immune cells accumulated "
                       f"(bar: under 3) — aspects: {', '.join(j.get('aspects', []))}")
        out.append(f"- Jammed since: {jam.get('since')}. Spawn-type organ work is deferred "
                   "while the jam holds. Only a patrol that measures these aspects at bar "
                   "clears it — no script, no hand edit, no mute.")
        out.append("")
    esc=(jam.get("escalation") or stations_data.get("escalation") or {})
    if not esc and organ_cells:
        _mx=max(int(v) for v in organ_cells.values()); _lv=min(_mx,3)
        esc={"level":_lv,"name":["clear","yellow-green","orange","red"][_lv],"maxCells":_mx,"blocked":_lv>=3,"annoying":_lv==2}
    if esc:
        icon={0:"🟢",1:"🟡🟢",2:"🟠",3:"🔴"}.get(esc.get("level"),"⚪")
        out.append(f"## {icon} IMMUNE ESCALATION: {str(esc.get('name','')).upper()} — max {esc.get('maxCells')} cell(s) (1=yellow-green, 2=orange, 3+=red)")
        if esc.get("blocked"): out.append("**🔴 RED: Atlas is BLOCKED from non-immune-fix work until this is repaired. Daemon jobs paused except immune/dashboard. Gate ingress rejects non-immune-fix signals.**")
        elif esc.get("annoying"):
            for _ in range(3): out.append("**🟠 ORANGE: fix this now — gate penalizes non-immune work and this warning repeats everywhere until cells drop.**")
        out.append("")
    out.append(f"## Overall: {verdict}")
    out.append("")
    out.append(f"Last pulse: {last_pulse()}")
    out.append("")
    out.append("## Per-aspect verdicts (latest patrol)")
    out.extend(patrol_lines if patrol_lines else ["- no patrol data yet"])
    out.append("")
    out.append("## Stations")
    out.append(f"- {stations_line}" if stations_line else "- no stations line in latest patrol")
    out.append("")
    out.append("## Cells by organ")
    loaded = {k: v for k, v in sorted(organ_cells.items(), key=lambda kv: -kv[1]) if v}
    if loaded:
        for organ, cells in loaded.items():
            marker = " — 🔴 RED/JAMMED" if cells >= 3 else (" — 🟠 ORANGE" if cells==2 else " — 🟡🟢 yellow-green")
            out.append(f"- {organ}: {cells} cell(s){marker}")
    else:
        out.append("- no cells stationed anywhere — every organ passing through clean")
    out.append("")
    out.append(f"## Fix queue ({len(queued)} open)")
    if queued:
        for item in queued:
            out.append(f"- {item.get('aspect')}: {item.get('cellsAccumulated')} cells accumulated,"
                       f" open since {item.get('since')}, queued {item.get('queuedAt')}")
    else:
        out.append("- empty — nothing waiting for repair")
    out.append("")
    out.append(f"## Open warnings: {len(warnings)}")
    out.extend(warnings if warnings else ["- none"])
    out.append("")
    fd, tmp = tempfile.mkstemp(dir=WS, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(out)); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, FACE)
    except BaseException:
        try: os.unlink(tmp)
        except OSError: pass
        raise
    print(f"immune face written {now}: {verdict}; warnings={len(warnings)} queue={len(queued)}")


if __name__ == "__main__":
    main()
