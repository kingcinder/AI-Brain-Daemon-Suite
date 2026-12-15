#!/bin/bash
# decay-emotion.sh — Return emotional state toward baseline over time
# Usage: ./decay-emotion.sh [--dry-run]
# Run via cron (e.g., every 6 hours) to gradually normalize emotions
# Now supports per-dimension decay rates!

set -e

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE
STATE_FILE="$WORKSPACE/memory/emotional-state.json"
mkdir -p "$WORKSPACE/run" || exit 1
exec 200>"$WORKSPACE/run/mnemonic-amygdala-recall.lock" || exit 1
flock -w 10 200 || exit 3


if [ ! -f "$STATE_FILE" ]; then
  echo "❌ No emotional state found"
  exit 1
fi

DRY_RUN=false
[ "$1" = "--dry-run" ] && DRY_RUN=true

# Default decay rate if not specified per-dimension
DEFAULT_DECAY_RATE=0.1

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "🎭 Emotional Decay"
echo "─────────────────────"
echo ""

# Get all dimensions
DIMENSIONS=$(jq -r '.dimensions | keys[]' "$STATE_FILE")

while IFS= read -r DIM; do
  [ -n "$DIM" ] || continue
  CURRENT=$(jq -r --arg dim "$DIM" '.dimensions[$dim] // empty' "$STATE_FILE")
  if [ -z "$CURRENT" ]; then echo "⚠️ $DIM: no numeric value, skipping" >&2; continue; fi
  BASELINE=$(jq -r --arg dim "$DIM" --argjson cur "$CURRENT" '.baseline[$dim] // $cur' "$STATE_FILE")

  # Get per-dimension decay rate if available (clamped to 0..1: >1 overshoots)
  DECAY_RATE=$(jq -r --arg dim "$DIM" --argjson def "$DEFAULT_DECAY_RATE" \
    '(.decayRates[$dim] // $def) | if . < 0 then 0 elif . > 1 then 1 else . end' "$STATE_FILE")
  
  # Calculate decay: move DECAY_RATE toward baseline
  DIFF=$(awk -v b="$BASELINE" -v c="$CURRENT" 'BEGIN {print b - c}')
  CHANGE=$(awk -v d="$DIFF" -v r="$DECAY_RATE" 'BEGIN {printf "%.3f", d * r}')
  NEW=$(awk -v c="$CURRENT" -v ch="$CHANGE" 'BEGIN {printf "%.2f", c + ch}')
  
  if [ "$DRY_RUN" = true ]; then
    echo "$DIM: $CURRENT → $NEW (baseline: $BASELINE, rate: $DECAY_RATE)"
  else
    # Update the state file
    jq --arg dim "$DIM" --argjson val "$NEW" '.dimensions[$dim] = $val' "$STATE_FILE" > "$STATE_FILE.tmp"
    mv "$STATE_FILE.tmp" "$STATE_FILE"
    echo "$DIM: $CURRENT → $NEW (rate: $DECAY_RATE)"
  fi
done <<< "$DIMENSIONS"

# Update timestamp
if [ "$DRY_RUN" = false ]; then
  jq --arg now "$NOW" '.lastUpdated = $now' "$STATE_FILE" > "$STATE_FILE.tmp"
  mv "$STATE_FILE.tmp" "$STATE_FILE"
  echo ""
  echo "✅ State decayed toward baseline"
else
  echo ""
  echo "(dry run - no changes made)"
fi

# Clear old emotions from recent list (older than 24h)
if [ "$DRY_RUN" = false ]; then
  CUTOFF=$(date -u -v-24H +"%Y-%m-%dT%H:%M:%SZ" 2>/dev/null || date -u -d "24 hours ago" +"%Y-%m-%dT%H:%M:%SZ")
  if jq --arg cutoff "$CUTOFF" '.recentEmotions = [(.recentEmotions // [])[] | select(.timestamp > $cutoff)]' "$STATE_FILE" > "$STATE_FILE.tmp"; then
    mv "$STATE_FILE.tmp" "$STATE_FILE"
  else
    rm -f "$STATE_FILE.tmp"; echo "⚠️ recent-emotion cleanup failed; state left unchanged" >&2
  fi
  
  # Sync to AMYGDALA_STATE.md for auto-injection
  SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
  WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/sync-state.sh"
fi
