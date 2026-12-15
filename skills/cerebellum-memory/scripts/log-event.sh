#!/bin/bash
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
LOG_FILE="$WORKSPACE/memory/brain-events.jsonl"
mkdir -p "$(dirname "$LOG_FILE")"
EVENT="${1:-unknown}"; shift 1 2>/dev/null || true
TS=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
python3 - "$EVENT" "$TS" "$LOG_FILE" "$@" << 'PYTHON'
import json, re, sys
event, ts, log_file, pairs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
entry = {"ts": ts, "type": "cerebellum", "event": event}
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
