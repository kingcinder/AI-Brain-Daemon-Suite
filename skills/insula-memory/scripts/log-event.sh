#!/usr/bin/env bash
# log-event.sh — Append structured event to brain-events.jsonl
# Usage: ./scripts/log-event.sh <event_name> [key=value ...]
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
EVENTS_FILE="$WORKSPACE/memory/brain-events.jsonl"
EVENT="${1:-unknown}"; shift || true
TS="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
mkdir -p "$(dirname "$EVENTS_FILE")"
# Build JSON via python argv: hand-built JSON let a quote/backslash in a
# key or value corrupt brain-events.jsonl for every downstream parser.
python3 - "$TS" "insula" "$EVENT" "$@" <<'PYEOF' >> "$EVENTS_FILE"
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
