#!/bin/bash
# update-watermark.sh — Advance the watermark after processing emotional signals
#
# Usage:
#   update-watermark.sh --from-signals   # Set to last signal ID
#   update-watermark.sh --to <id>        # Set to specific ID

set -e

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/emotional-state.json"
BRAIN_STATE_IO="$(cd "$(dirname "$0")/../../../core/runtime" && pwd)" || exit 1
export BRAIN_STATE_IO
mkdir -p "$WORKSPACE/run" || exit 1
exec 200>"$WORKSPACE/run/mnemonic-amygdala-recall.lock" || exit 1
flock -w 10 200 || exit 3

SIGNALS_FILE="$WORKSPACE/memory/emotional-signals.jsonl"

# Parse args
FROM_SIGNALS=false
SPECIFIC_ID=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --from-signals) FROM_SIGNALS=true; shift ;;
        --to) SPECIFIC_ID="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

if [ "$FROM_SIGNALS" = true ]; then
    # Check if signals file exists and has content
    if [ ! -f "$SIGNALS_FILE" ]; then
        echo "ℹ️ No signals file found - nothing to update"
        exit 0
    fi
    
    if [ ! -s "$SIGNALS_FILE" ]; then
        echo "ℹ️ Signals file is empty - nothing to update"
        exit 0
    fi
    
    LAST_ID=$(tail -1 "$SIGNALS_FILE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('id',''))" 2>/dev/null || echo "")
    
    if [ -z "$LAST_ID" ]; then
        echo "ℹ️ No valid signal ID found - nothing to update"
        exit 0
    fi
    
    SPECIFIC_ID="$LAST_ID"
fi

if [ -z "$SPECIFIC_ID" ]; then
    echo "Usage: update-watermark.sh --from-signals OR --to <id>"
    exit 1
fi

# Update the state file
if [ ! -f "$STATE_FILE" ]; then
    echo "⚠️ No state file found at $STATE_FILE"
    exit 1
fi

OLD_WATERMARK=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("lastProcessedSignal","(none)"))' "$STATE_FILE" 2>/dev/null || echo "(none)")

python3 - "$STATE_FILE" "$SPECIFIC_ID" << 'PY'
import json, os, sys
from datetime import datetime, timezone
state_file, specific_id = sys.argv[1], sys.argv[2]
with open(state_file) as f:
    state = json.load(f)
state['lastProcessedSignal'] = specific_id
state['lastUpdated'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
sys.path.insert(0, os.environ['BRAIN_STATE_IO'])
from atomic_state import publish
publish(state_file, state)
PY

echo "✅ Watermark updated: $OLD_WATERMARK → $SPECIFIC_ID"
