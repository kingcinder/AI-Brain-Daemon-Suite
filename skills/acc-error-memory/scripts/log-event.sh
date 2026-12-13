#!/usr/bin/env bash
# log-event.sh — Append a structured event to brain-events.jsonl
# Usage: ./scripts/log-event.sh <event_name> [key=value ...]
# Example: ./scripts/log-event.sh analysis errors_found=2 patterns_active=3
#
# Event type is always "acc-error" to distinguish from anterior-cingulate-memory
# which writes "acc-conflict" events.

set -euo pipefail

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
EVENTS_FILE="$WORKSPACE/memory/brain-events.jsonl"

EVENT="${1:-unknown}"
shift || true

TS="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
mkdir -p "$(dirname "$EVENTS_FILE")"
python3 - "$EVENT" "$TS" "$EVENTS_FILE" "$@" << 'PYTHON'
import json, re, sys
event, ts, log_file, pairs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
entry = {"ts": ts, "type": "acc-error", "event": event}
for pair in pairs:
    if "=" not in pair:
        continue
    key, _, raw = pair.partition("=")
    if key in entry:  # reserved ts/type/event cannot be overwritten
        continue
    if re.fullmatch(r"-?[0-9]+", raw):
        value = int(raw)
    elif re.fullmatch(r"-?[0-9]+\.[0-9]+", raw):
        value = float(raw)
    else:
        value = raw
    entry[key] = value
with open(log_file, "a", encoding="utf-8") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
PYTHON
