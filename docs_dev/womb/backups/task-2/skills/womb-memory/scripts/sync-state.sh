#!/bin/bash
# Womb: render WOMB_STATE.md from womb-state.json
set -e
WORKSPACE="${WORKSPACE:-$HOME/.atlas-brain/workspace}"
STATE_FILE="$WORKSPACE/memory/womb-state.json"
OUTPUT_FILE="$WORKSPACE/WOMB_STATE.md"
[ ! -f "$STATE_FILE" ] && { echo "❌ No womb state found"; exit 1; }

python3 - "$STATE_FILE" "$OUTPUT_FILE" <<'PY'
import json, sys
state = json.load(open(sys.argv[1]))
t = state.get("totals", {})
last = state.get("lastRound") or {}
lines = ["# 🤰 Womb State", ""]
lines.append(f"Last round: {state.get('lastRoundAt') or 'never'}")
lines.append(f"Last consulted: {state.get('lastConsultedAt') or 'never'}")
lines.append("")
lines.append("## Lifetime totals")
lines.append(f"- Rounds: {t.get('rounds', 0)}")
lines.append(f"- Gestations admitted: {t.get('gestationsAdmitted', 0)}")
lines.append(f"- Births: {t.get('births', 0)}")
lines.append(f"- Stillbirths: {t.get('stillbirths', 0)}")
lines.append(f"- Reabsorbed: {t.get('reabsorbed', 0)}")
lines.append(f"- Barrier probes: {t.get('barrierProbes', 0)}")
lines.append(f"- Barrier leaks: {t.get('barrierLeaks', 0)}")
if last:
    lines.append("")
    lines.append("## Last round")
    lines.append(f"- Round: {last.get('round_id') or 'none'}")
    lines.append(f"- Admitted: {last.get('admitted', 0)} · Born: {last.get('born', 0)} · Reabsorbed: {last.get('reabsorbed', 0)} · Regestating: {last.get('regestating', 0)} · Archived: {last.get('archived', 0)} · Still in gestation: {last.get('still_in_gestation', 0)}")
    lines.append(f"- Conservation: {last.get('conservation', 'OK')}")
    for note in last.get("notes", [])[:8]:
        lines.append(f"- {note}")
lines.append("")
lines.append("## Gestations")
gestations = state.get("gestations", [])
if not gestations:
    lines.append("- none")
for g in gestations:
    r = g.get("readiness") or {}
    if r.get("at_term"):
        summary = "at term"
    elif r:
        met = sum(1 for v in (r.get("triggers") or {}).values() if v)
        total = len(r.get("triggers") or {})
        summary = f"{met}/{total} triggers met"
    else:
        summary = "not yet evaluated"
    lines.append(f"- {g.get('id')}: class {g.get('class')}, trimester {g.get('trimester')}, state {g.get('state')} — readiness: {summary}")
open(sys.argv[2], "w").write("\n".join(lines) + "\n")
print(f"✅ Synced to {sys.argv[2]}")
PY
