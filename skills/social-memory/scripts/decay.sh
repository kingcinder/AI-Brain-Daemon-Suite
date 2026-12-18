#!/bin/bash
# decay.sh — Trust/affinity drift gently toward neutral (0.5) without contact.
# Models distance, not punishment: only relationships untouched for 7+ days move.
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/social-state.json"
BRAIN_STATE_IO="$(cd "$(dirname "$0")/../../../core/runtime" && pwd)" || exit 1
export BRAIN_STATE_IO
exec 200>"$STATE_FILE.lock" || exit 1
flock -w 10 200 || exit 3

[ ! -f "$STATE_FILE" ] && { echo "❌ No social state found"; exit 1; }

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# Path/timestamp pass via env, never spliced into the program text.
STATE_FILE="$STATE_FILE" NOW="$NOW" python3 -c "
import json, os
from datetime import datetime, timezone

state = json.load(open(os.environ['STATE_FILE']))
now = datetime.fromisoformat(os.environ['NOW'].replace('Z', '+00:00'))
changed = 0

for rid, r in state.get('relationships', {}).items():
    last = r.get('lastContact')
    if not last:
        continue
    try:
        last_dt = datetime.fromisoformat(last.replace('Z', '+00:00'))
    except Exception:
        continue
    days = (now - last_dt).total_seconds() / 86400
    if days < 7:
        continue
    for field in ('trust', 'affinity'):
        v = r.get(field, 0.5)
        r[field] = round(v + (0.5 - v) * 0.05, 3)
    changed += 1

state['lastUpdated'] = os.environ['NOW']
import os, sys
sys.path.insert(0, os.environ['BRAIN_STATE_IO'])
from atomic_state import publish
publish(os.environ['STATE_FILE'], state)
print(f'🫂 Decayed {changed} relationship(s) untouched for 7+ days toward neutral')
"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
"$SCRIPT_DIR/sync-state.sh" 2>/dev/null || true
