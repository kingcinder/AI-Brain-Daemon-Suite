#!/bin/bash
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
LOG_FILE="$WORKSPACE/memory/brain-events.jsonl"
mkdir -p "$(dirname "$LOG_FILE")"
EVENT="${1:-unknown}"; shift 1 2>/dev/null || true
TS=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
JSON="{\"ts\":\"$TS\",\"type\":\"prefrontal\",\"event\":\"$EVENT\""
for arg in "$@"; do
    KEY="${arg%%=*}"; VALUE="${arg#*=}"
    if [[ "$VALUE" =~ ^-?[0-9]+\.?[0-9]*$ ]]; then JSON="$JSON,\"$KEY\":$VALUE"
    else VALUE="${VALUE//\"/\\\"}"; JSON="$JSON,\"$KEY\":\"$VALUE\""; fi
done
JSON="$JSON}"
echo "$JSON" >> "$LOG_FILE"
