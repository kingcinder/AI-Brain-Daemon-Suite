#!/bin/bash
# ACC: Log an error pattern
# Usage: log-error.sh --pattern "name" --context "what happened" [--mitigation "how to avoid"]

set -e

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/acc-state.json"

exec 200>"$STATE_FILE.lock"
flock 200

# Self-initialize with install.sh's exact schema if the state file doesn't
# exist yet — unlike resolve-check.sh/get-lessons.sh (where "nothing to do
# yet" is a fine response to missing state), this script's whole job is to
# record a NEW error. Silently doing nothing here would drop a real report.
# Held under the same flock acquired above, so a concurrent run can't race
# on the create. (Ported from the mirror lineage 2026-11-11, Stage 6 D1
# repair; this copy keeps its own .openclaw workspace default.)
if [ ! -f "$STATE_FILE" ]; then
    echo "No acc-state.json found — initializing it now"
    cat > "$STATE_FILE" << 'EOF'
{
  "version": "2.0",
  "lastUpdated": null,
  "activePatterns": {},
  "resolved": {},
  "stats": {
    "totalErrorsLogged": 0,
    "totalScreened": 0,
    "totalAnalyzed": 0
  }
}
EOF
fi

# Parse arguments
PATTERN=""
CONTEXT=""
MITIGATION=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --pattern) PATTERN="$2"; shift 2 ;;
        --context) CONTEXT="$2"; shift 2 ;;
        --mitigation) MITIGATION="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

if [ -z "$PATTERN" ]; then
    echo "Usage: log-error.sh --pattern 'name' --context 'what happened' [--mitigation 'how to avoid']"
    exit 1
fi

WORKSPACE="$WORKSPACE" PATTERN="$PATTERN" CONTEXT="$CONTEXT" MITIGATION="$MITIGATION" python3 - "$(dirname "$0")/../../../core/runtime" << 'PYTHON'
import json
from datetime import datetime, timezone
from pathlib import Path
import os

workspace = (os.environ.get('BRAIN_WORKSPACE') or os.environ.get('WORKSPACE') or os.path.expanduser('~/workspace/harness'))
state_file = Path(workspace) / 'memory' / 'acc-state.json'

pattern = os.environ.get('PATTERN', '')
context = os.environ.get('CONTEXT', '')
mitigation = os.environ.get('MITIGATION', '')

# Load state
with open(state_file) as f:
    state = json.load(f)

now = datetime.now(timezone.utc).isoformat()
active = state.setdefault('activePatterns', {})
resolved = state.setdefault('resolved', {})
config = state.get('config', {})
stats = state.setdefault('stats', {})

# Check if this was a resolved pattern (regression!)
regression = False
if pattern in resolved:
    print(f"⚠️ REGRESSION: '{pattern}' was resolved but occurred again!")
    # Extract lesson from old resolved data (supports both old and new format)
    old_data = resolved[pattern]
    old_lesson = old_data.get('lesson', {})
    old_mitigation = ''
    if isinstance(old_lesson, dict):
        old_mitigation = old_lesson.get('mitigation', '')
    if not old_mitigation:
        old_mitigation = old_data.get('lessonLearned', old_data.get('mitigation', ''))
    # Move back to active
    old_data_copy = resolved.pop(pattern)
    active[pattern] = {
        'count': old_data_copy.get('count', 0) + 1,
        'severity': 'critical',  # Regressions are always critical
        'firstSeen': old_data_copy.get('firstSeen', now),
        'lastSeen': now,
        'context': context or old_data_copy.get('context', ''),
        'mitigation': mitigation or old_mitigation,
        'regression': True,
        'previouslyResolvedOn': old_data_copy.get('resolvedOn'),
        'failedLesson': old_lesson if isinstance(old_lesson, dict) else {'mitigation': old_mitigation},
    }
    if isinstance(old_lesson, dict) and old_lesson:
        print(f"   Previous lesson was: {old_lesson.get('mitigation', 'unknown')}")
        print(f"   Resolution type was: {old_lesson.get('resolutionType', 'unknown')}")
    stats['totalRegressions'] = stats.get('totalRegressions', 0) + 1
    regression = True

elif pattern in active:
    # Existing pattern - increment
    data = active[pattern]
    data['count'] = data.get('count', 0) + 1
    data['lastSeen'] = now
    if context:
        data['context'] = context
    if mitigation:
        data['mitigation'] = mitigation
    
    # Update severity based on count
    count = data['count']
    if count >= config.get('criticalThreshold', 3):
        data['severity'] = 'critical'
    elif count >= config.get('warningThreshold', 2):
        data['severity'] = 'warning'
    
    print(f"📈 Error pattern '{pattern}' count: {count} (severity: {data['severity']})")

else:
    # New pattern
    active[pattern] = {
        'count': 1,
        'severity': 'normal',
        'firstSeen': now,
        'lastSeen': now,
        'context': context,
        'mitigation': mitigation or 'be more careful'
    }
    print(f"📝 New error pattern logged: '{pattern}'")

stats['totalErrorsLogged'] = stats.get('totalErrorsLogged', 0) + 1
state['lastUpdated'] = now

import sys
import subprocess
sys.path.insert(0, sys.argv[1])
from atomic_state import publish
receipt = os.environ.get("THALAMUS_RECEIPT_ID")
if receipt:
    state["lastDeliveryId"] = receipt
publish(state_file, state)
if receipt:
    subprocess.run([sys.executable, os.environ["THALAMUS_RECEIPT_HELPER"], "ack",
                    os.environ["THALAMUS_RECEIPT_DIR"], receipt, "acc-error-memory",
                    json.dumps({"count": stats["totalErrorsLogged"]})], check=True)

# Check if we should alert (5+ occurrences)
if pattern in active:
    count = active[pattern].get('count', 0)
    if count >= config.get('alertThreshold', 5) and count % 5 == 0:
        print(f"🔴 ALERT: Error pattern '{pattern}' has occurred {count} times!")
        print(f"   Consider structural fix.")
        # Persist the crossing (2026-11-28 fixall, audit D-01/D-02): the
        # stdout alert above went nowhere for this organ's whole life —
        # 22 patterns crossed >=10 with no durable artifact. Crossings now
        # land in memory/pattern-fix-queue.json (shape mirrors the immune
        # fix queue: {"updated", "queue"}), one OPEN entry per pattern,
        # updated in place on later crossings. Written under the same
        # flock this script already holds on the state file.
        queue_file = Path(workspace) / 'memory' / 'pattern-fix-queue.json'
        try:
            if queue_file.exists():
                qdata = json.loads(queue_file.read_text())
            else:
                qdata = {'updated': None, 'queue': []}
        except Exception:
            qdata = {'updated': None, 'queue': []}
        entries = qdata.setdefault('queue', [])
        pdata = active[pattern]
        open_entry = next(
            (e for e in entries
             if e.get('pattern') == pattern and e.get('status', 'open') == 'open'),
            None)
        if open_entry is not None:
            open_entry['count'] = count
            open_entry['severity'] = pdata.get('severity', open_entry.get('severity'))
            open_entry['lastSeen'] = pdata.get('lastSeen', now)
            open_entry['context'] = pdata.get('context', open_entry.get('context', ''))
            open_entry['mitigation'] = pdata.get('mitigation', open_entry.get('mitigation', ''))
            open_entry['updatedAt'] = now
        else:
            entries.append({
                'pattern': pattern,
                'count': count,
                'severity': pdata.get('severity', ''),
                'firstSeen': pdata.get('firstSeen', now),
                'lastSeen': pdata.get('lastSeen', now),
                'context': pdata.get('context', ''),
                'mitigation': pdata.get('mitigation', ''),
                'queuedAt': now,
                'status': 'open',
            })
        qdata['updated'] = now
        with open(queue_file, 'w') as f:
            json.dump(qdata, f, indent=2)
        print(f"   📌 Structural-fix entry persisted to pattern-fix-queue.json (count {count}).")
PYTHON

# Sync state to markdown (this module's own sync-state.sh, not a sibling's)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
bash "$SCRIPT_DIR/sync-state.sh"
