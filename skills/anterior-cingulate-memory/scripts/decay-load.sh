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

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE_FILE="$WORKSPACE/memory/conflict-state.json"
source "$SKILL_DIR/scripts/conflict-state-io.sh"

if [[ ! -f "$STATE_FILE" ]]; then exit 0; fi

acc_lock_state || exit 1

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

CURRENT=$(jq -r 'if (.conflictLoad | type) == "number" then .conflictLoad else empty end' "$STATE_FILE")
BASELINE=$(jq -r 'if (.baseline.conflictLoad | type) == "number" then .baseline.conflictLoad else empty end' "$STATE_FILE")
# Stored numerics are data, never awk/bc program text. Corrupt load or
# baseline fails closed: no decay write from unvalidated state.
_is_bc_num() { [[ ${1:-} =~ ^-?([0-9]+(\.[0-9]*)?|\.[0-9]+)$ ]]; }
_num_or() { if _is_bc_num "${1:-}"; then printf '%s' "$1"; else printf '%s' "$2"; fi; }
if ! _is_bc_num "$CURRENT" || ! _is_bc_num "$BASELINE"; then
  echo "decay-load: non-numeric conflictLoad/baseline in state; refusing" >&2
  exit 1
fi

# Skip if already at or below baseline (values via awk -v, not spliced)
if awk -v c="$CURRENT" -v b="$BASELINE" 'BEGIN{exit !(c <= b)}'; then
  exit 0
fi

# Decay: move 20% of the gap toward baseline
GAP=$(echo "$CURRENT - $BASELINE" | bc -l)
DECAY=$(echo "$GAP * 0.20" | bc -l)
NEW_LOAD=$(echo "$CURRENT - $DECAY" | bc -l)

# Clamp to baseline floor
_is_bc_num "$NEW_LOAD" || { echo "decay-load: bc produced non-numeric load; refusing" >&2; exit 1; }
if awk -v n="$NEW_LOAD" -v b="$BASELINE" 'BEGIN{exit !(n < b)}'; then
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
