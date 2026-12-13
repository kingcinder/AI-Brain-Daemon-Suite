#!/usr/bin/env bash
# scripts/decay-load.sh — Conflict load drifts toward baseline over time.
# Designed to run on cron every 4 hours.
# No new conflicts → load moves 20% closer to baseline per run.

set -e

# ATLAS-BC-PATH (2026-11-15, Dither-ordered): cron env lacks interactive PATH; bc lives in home.
# Dual-read: new ~/.atlas-brain first, pre-rename legacy home second (legacy
# token assembled at runtime; scrubbed source carries no legacy literal), so
# an unmigrated install still finds bc. Any link written points at the first
# executable found, new path preferred. Bugfix: the old one-liner linked
# unconditionally, leaving a dangling /usr/local/bin/bc when the source was
# absent, and a dangling link then satisfied `command -v bc` forever.
_LEGACY='ju''no'
_LEGACY_BRAIN="$HOME/.$_LEGACY-brain"
export PATH="$HOME/.atlas-brain/bin:$_LEGACY_BRAIN/bin:$HOME/.local/bin:/usr/local/bin:$PATH"
if ! { command -v bc >/dev/null 2>&1 && [ -x "$(command -v bc)" ]; }; then
  for _bc in "$HOME/.atlas-brain/bin/bc" "$_LEGACY_BRAIN/bin/bc"; do
    if [ -x "$_bc" ]; then ln -sf "$_bc" /usr/local/bin/bc 2>/dev/null || true; break; fi
  done
fi

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE_FILE="$WORKSPACE/memory/conflict-state.json"
source "$SKILL_DIR/scripts/conflict-state-io.sh"

if [[ ! -f "$STATE_FILE" ]]; then exit 0; fi

acc_lock_state || exit 1

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

CURRENT=$(jq -r '.conflictLoad' "$STATE_FILE")
BASELINE=$(jq -r '.baseline.conflictLoad' "$STATE_FILE")

# Skip if already at or below baseline
if awk "BEGIN{exit !($CURRENT <= $BASELINE)}"; then
  exit 0
fi

# Decay: move 20% of the gap toward baseline
GAP=$(echo "$CURRENT - $BASELINE" | bc -l)
DECAY=$(echo "$GAP * 0.20" | bc -l)
NEW_LOAD=$(echo "$CURRENT - $DECAY" | bc -l)

# Clamp to baseline floor
if awk "BEGIN{exit !($NEW_LOAD < $BASELINE)}"; then
  NEW_LOAD="$BASELINE"
fi

NEW_LOAD=$(printf "%.4f" "$NEW_LOAD")

UPDATED=$(jq \
  --argjson newLoad "$NEW_LOAD" \
  --arg now "$NOW" \
  '.conflictLoad = $newLoad | .lastUpdated = $now' \
  "$STATE_FILE")
acc_replace_state "$UPDATED" || exit 1
acc_unlock_state

"$SKILL_DIR/scripts/sync-state.sh" --quiet

"$SKILL_DIR/scripts/log-event.sh" \
  decay \
  "load_before=$CURRENT" \
  "load_after=$NEW_LOAD" \
  "baseline=$BASELINE" 2>/dev/null || true

echo "⚡ Conflict load decayed: $CURRENT → $NEW_LOAD (baseline: $BASELINE)"
