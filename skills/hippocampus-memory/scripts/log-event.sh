#!/bin/bash
# log-event.sh — Log hippocampus events to brain-events.jsonl
# Part of the hippocampus-memory skill (ClawHub: @ImpKind/hippocampus-memory)
#
# Usage: log-event.sh <event> [key=value ...]
# Events: encoding, decay, consolidation
#
# Examples:
#   log-event.sh encoding memories_created=3 memories_reinforced=7
#   log-event.sh decay memories_decayed=2

set -e

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
LOG_FILE="$WORKSPACE/memory/brain-events.jsonl"

mkdir -p "$(dirname "$LOG_FILE")"

EVENT="${1:-unknown}"
shift 1 2>/dev/null || true

TS=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
# Build JSON via python argv: hand-built JSON let a quote/backslash in a
# key or value corrupt brain-events.jsonl for every downstream parser.
python3 - "$TS" "hippocampus" "$EVENT" "$@" <<'PYEOF' >> "$LOG_FILE"
import json, re, sys
ts, typ, event, pairs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
obj = {"ts": ts, "type": typ, "event": event}
for pair in pairs:
    key, _, value = pair.partition("=")
    if re.fullmatch(r"-?[0-9]+(\.[0-9]+)?", value):
        obj[key] = float(value) if "." in value else int(value)
    else:
        obj[key] = value
print(json.dumps(obj))
PYEOF
