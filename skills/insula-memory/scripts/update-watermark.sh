#!/usr/bin/env bash
# update-watermark.sh — Advance lastProcessedSignal watermark
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
STATE_FILE="$WORKSPACE/memory/interoceptive-state.json"
mkdir -p "$WORKSPACE/run" || exit 1
exec 200>"$WORKSPACE/run/mnemonic-insula-recall.lock" || exit 1
flock -w 10 200 || exit 3

NEW_WATERMARK="${1:?Usage: $0 <signal_id_or_timestamp>}"
[ ! -f "$STATE_FILE" ] && echo "No state file found" && exit 1
UPDATED=$(jq --arg w "$NEW_WATERMARK" '.lastProcessedSignal = $w | .lastUpdated = now | .lastUpdated |= todate' "$STATE_FILE")
temporary=$(mktemp "$STATE_FILE.tmp.XXXXXX")
trap 'rm -f -- "$temporary"' EXIT
printf '%s\n' "$UPDATED" > "$temporary"
mv -- "$temporary" "$STATE_FILE"
echo "✅ Watermark → $NEW_WATERMARK"
