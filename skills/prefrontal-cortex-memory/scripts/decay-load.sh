#!/bin/bash
# decay-load.sh — Executive load eases back toward baseline over time
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/pfc-state.json"
[ ! -f "$STATE_FILE" ] && { echo "❌ No PFC state found"; exit 1; }

CURRENT=$(jq -r 'if (.executiveLoad | type) == "number" then .executiveLoad else empty end' "$STATE_FILE")
# Stored numeric is data: refuse corrupt state instead of decaying it.
if ! [[ "$CURRENT" =~ ^-?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][-+]?[0-9]+)?$ ]]; then
  echo "decay-load: non-numeric executiveLoad in state; refusing" >&2
  exit 1
fi
BASELINE=0.3
NEW=$(awk -v c="$CURRENT" -v b="$BASELINE" 'BEGIN {printf "%.3f", c + (b - c) * 0.2}')
NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
jq --argjson v "$NEW" --arg now "$NOW" '.executiveLoad = $v | .lastUpdated = $now' "$STATE_FILE" > "$STATE_FILE.tmp" && mv "$STATE_FILE.tmp" "$STATE_FILE"
echo "🧭 Executive load: $CURRENT → $NEW"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
"$SCRIPT_DIR/sync-state.sh" 2>/dev/null || true
