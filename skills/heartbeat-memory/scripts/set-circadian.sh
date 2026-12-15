#!/bin/bash
# set-circadian.sh — Configure wake/sleep hours (24h, local-to-UTC-already)
# Usage: set-circadian.sh --wake 7 --sleep 23
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
STATE_FILE="$WORKSPACE/memory/heartbeat-state.json"
exec 200>"$STATE_FILE.lock"
flock 200

WAKE=""; SLEEP=""
while [[ $# -gt 0 ]]; do
    case $1 in
        --wake) WAKE="$2"; shift 2 ;;
        --sleep) SLEEP="$2"; shift 2 ;;
        *) shift ;;
    esac
done

[ -z "$WAKE" ] && [ -z "$SLEEP" ] && { echo "Usage: set-circadian.sh --wake <hour> --sleep <hour>"; exit 1; }
[ ! -f "$STATE_FILE" ] && { echo "❌ No heartbeat state found"; exit 1; }

for _h in "$WAKE" "$SLEEP"; do
    [ -z "$_h" ] && continue
    case "$_h" in *[!0-9]*) echo "❌ hour must be an integer 0-23: $_h" >&2; exit 1 ;; esac
    [ "$_h" -le 23 ] || { echo "❌ hour must be 0-23: $_h" >&2; exit 1; }
done
NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
jq --arg wake "$WAKE" --arg sleep "$SLEEP" --arg now "$NOW" '
  .circadian = (.circadian // {})
  | if $wake != "" then .circadian.wakeHour = ($wake | tonumber) else . end
  | if $sleep != "" then .circadian.sleepHour = ($sleep | tonumber) else . end
  | .lastUpdated = $now' "$STATE_FILE" > "$STATE_FILE.tmp.$$" && mv "$STATE_FILE.tmp.$$" "$STATE_FILE"

echo "✅ Circadian updated: wake=$(jq -r '.circadian.wakeHour' "$STATE_FILE") sleep=$(jq -r '.circadian.sleepHour' "$STATE_FILE") (UTC)"
