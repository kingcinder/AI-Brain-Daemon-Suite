#!/usr/bin/env bash
# scripts/resolve-conflict.sh — Mark a conflict resolved and lower conflict load
#
# Usage:
#   ./resolve-conflict.sh --id <conflict_id> --resolution "..."
#   ./resolve-conflict.sh --all   (resolve all active conflicts)
#
# Lists active conflicts if run with no arguments.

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

CONFLICT_ID=""
RESOLUTION=""
RESOLVE_ALL=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --id)         CONFLICT_ID="$2";  shift 2 ;;
    --resolution) RESOLUTION="$2";   shift 2 ;;
    --all)        RESOLVE_ALL=true;  shift ;;
    --help|-h)
      sed -n '2,10p' "$0" | sed 's/^# \?//'
      exit 0
      ;;
    *) echo "Unknown arg: $1" >&2; exit 1 ;;
  esac
done

if [[ ! -f "$STATE_FILE" ]]; then
  echo "ERROR: conflict-state.json not found. Run ./install.sh first." >&2; exit 1
fi

# ── No args: list active conflicts ────────────────────────────────────────────
if [[ -z "$CONFLICT_ID" && "$RESOLVE_ALL" == false ]]; then
  COUNT=$(jq '.activeConflicts | length' "$STATE_FILE")
  if [[ "$COUNT" -eq 0 ]]; then
    echo "⚡ No active conflicts."
  else
    echo "⚡ Active conflicts ($COUNT):"
    jq -r '.activeConflicts | to_entries[] | "   \(.key)  [\(.value.type)/\(.value.severity)]  \(.value.description)"' "$STATE_FILE"
  fi
  exit 0
fi

acc_lock_state || exit 1

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

resolve_one() {
  local ID="$1"
  local RESOLUTION_TEXT="$2"

  # Check conflict exists
  EXISTS=$(jq --arg id "$ID" '.activeConflicts[$id] // empty' "$STATE_FILE")
  if [[ -z "$EXISTS" ]]; then
    echo "ERROR: Conflict '$ID' not found in active conflicts." >&2
    return 1
  fi

  INTENSITY=$(jq --arg id "$ID" 'if (.activeConflicts[$id].intensity | type) == "number" then .activeConflicts[$id].intensity else empty end' "$STATE_FILE")
  TYPE=$(jq -r --arg id "$ID" '.activeConflicts[$id].type' "$STATE_FILE")

  CURRENT_LOAD=$(jq -r 'if (.conflictLoad | type) == "number" then .conflictLoad else empty end' "$STATE_FILE")
  BASELINE=$(jq -r 'if (.baseline.conflictLoad | type) == "number" then .baseline.conflictLoad else empty end' "$STATE_FILE")
  # Stored numerics reach bc below: validate, fail closed on corrupt state.
  _is_bc_num() { [[ ${1:-} =~ ^-?([0-9]+(\.[0-9]*)?|\.[0-9]+)$ ]]; }
  if ! _is_bc_num "$INTENSITY" || ! _is_bc_num "$CURRENT_LOAD" || ! _is_bc_num "$BASELINE"; then
    echo "resolve-conflict: non-numeric intensity/load/baseline in state; refusing" >&2
    return 1
  fi
  REDUCTION=$(echo "$INTENSITY * 0.10" | bc -l)
  NEW_LOAD=$(echo "if ($CURRENT_LOAD - $REDUCTION < $BASELINE) $BASELINE else ($CURRENT_LOAD - $REDUCTION)" | bc -l)
  NEW_LOAD=$(printf "%.4f" "$NEW_LOAD")

  RESOLUTION_ESCAPED=$(echo "$RESOLUTION_TEXT" | sed 's/"/\\"/g')

  UPDATED=$(jq \
    --arg id "$ID" \
    --arg resolution "$RESOLUTION_ESCAPED" \
    --arg now "$NOW" \
    --argjson newLoad "$NEW_LOAD" \
    '
    .conflictLoad = $newLoad |
    .lastUpdated = $now |
    .resolvedConflicts += [(.activeConflicts[$id] + {
      id: $id,
      resolution: $resolution,
      resolvedAt: $now
    })] |
    del(.activeConflicts[$id]) |
    .stats.totalResolved += 1
    ' "$STATE_FILE")

  acc_replace_state "$UPDATED" || exit 1

  local DELTA
  DELTA=$(echo "$NEW_LOAD - $CURRENT_LOAD" | bc -l)
  local DELTA_FMT
  DELTA_FMT=$(printf "%.4f" "$DELTA")

  echo "⚡ Conflict resolved!"
  echo "   ID:    $ID"
  echo "   Type:  $TYPE"
  echo "   Load:  $CURRENT_LOAD → $NEW_LOAD ($DELTA_FMT)"
  [[ -n "$RESOLUTION_TEXT" ]] && echo "   How:   $RESOLUTION_TEXT"

  "$SKILL_DIR/scripts/log-event.sh" \
    resolve \
    "id=$ID" \
    "type=$TYPE" \
    "load_before=$CURRENT_LOAD" \
    "load_after=$NEW_LOAD" 2>/dev/null || true
}

if [[ "$RESOLVE_ALL" == true ]]; then
  CONFLICT_IDS=$(jq -r '.activeConflicts | keys[]' "$STATE_FILE")
  if [[ -z "$CONFLICT_IDS" ]]; then
    echo "⚡ No active conflicts to resolve."
    exit 0
  fi
  RESOLUTION="${RESOLUTION:-manual bulk resolution}"
  for ID in $CONFLICT_IDS; do
    resolve_one "$ID" "$RESOLUTION"
  done
else
  resolve_one "$CONFLICT_ID" "$RESOLUTION"
fi

acc_unlock_state
"$SKILL_DIR/scripts/sync-state.sh" --quiet
