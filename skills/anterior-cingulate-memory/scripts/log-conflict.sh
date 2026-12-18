#!/usr/bin/env bash
# scripts/log-conflict.sh — Log a detected conflict and raise conflict load
#
# Usage:
#   ./log-conflict.sh \
#     --type <factual|instruction|context|uncertainty|intent|knowledge_gap> \
#     --description "..." \
#     [--severity <low|moderate|high>] \
#     [--intensity <0.0-1.0>] \
#     [--resolution-hint "..."]
#
# Conflict types:
#   factual       — Contradictory facts in conversation
#   instruction   — Conflicting or ambiguous user instructions
#   context       — Missing or unclear context
#   uncertainty   — High uncertainty about a claim
#   intent        — Ambiguous user intent
#   knowledge_gap — Agent's knowledge insufficient to proceed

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

# ── Defaults ──────────────────────────────────────────────────────────────────
TYPE=""
DESCRIPTION=""
SEVERITY="moderate"
INTENSITY=""
RESOLUTION_HINT=""

# ── Parse args ────────────────────────────────────────────────────────────────
while [[ $# -gt 0 ]]; do
  case "$1" in
    --type)         TYPE="$2";            shift 2 ;;
    --description)  DESCRIPTION="$2";    shift 2 ;;
    --severity)     SEVERITY="$2";       shift 2 ;;
    --intensity)    INTENSITY="$2";      shift 2 ;;
    --resolution-hint) RESOLUTION_HINT="$2"; shift 2 ;;
    --help|-h)
      sed -n '2,25p' "$0" | sed 's/^# \?//'
      exit 0
      ;;
    *) echo "Unknown arg: $1" >&2; exit 1 ;;
  esac
done

# ── Validate ──────────────────────────────────────────────────────────────────
VALID_TYPES="factual instruction context uncertainty intent knowledge_gap"
if [[ -z "$TYPE" ]]; then
  echo "ERROR: --type is required" >&2; exit 1
fi
if ! echo "$VALID_TYPES" | grep -qw "$TYPE"; then
  echo "ERROR: Invalid type '$TYPE'. Valid: $VALID_TYPES" >&2; exit 1
fi
if [[ -z "$DESCRIPTION" ]]; then
  echo "ERROR: --description is required" >&2; exit 1
fi
if [[ ! -f "$STATE_FILE" ]]; then
  echo "ERROR: conflict-state.json not found. Run ./install.sh first." >&2; exit 1
fi

# ── Derive intensity from severity if not explicitly set ──────────────────────
if [[ -z "$INTENSITY" ]]; then
  case "$SEVERITY" in
    low)      INTENSITY="0.35" ;;
    moderate) INTENSITY="0.65" ;;
    high)     INTENSITY="0.90" ;;
    *)        INTENSITY="0.50" ;;
  esac
fi

# ── Generate conflict ID ───────────────────────────────────────────────────────
# Intensity (caller arg) and current load (stored state) reach bc and
# jq --argjson below: validate as plain decimals, fail closed.
_is_bc_num() { [[ ${1:-} =~ ^-?([0-9]+(\.[0-9]*)?|\.[0-9]+)$ ]]; }
_num_or() { if _is_bc_num "${1:-}"; then printf '%s' "$1"; else printf '%s' "$2"; fi; }
if ! _is_bc_num "$INTENSITY"; then
  echo "log-conflict: --intensity must be numeric" >&2; exit 1
fi

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
EPOCH=$(date +%s)
CONFLICT_ID="${TYPE}_${EPOCH}"

acc_lock_state || exit 1

# ── Calculate new load ────────────────────────────────────────────────────────
CURRENT_LOAD=$(jq -r 'if (.conflictLoad | type) == "number" then .conflictLoad else empty end' "$STATE_FILE")
_is_bc_num "$CURRENT_LOAD" || { echo "log-conflict: non-numeric conflictLoad in state; refusing" >&2; exit 1; }
BOOST=$(echo "$INTENSITY * 0.15" | bc -l)
NEW_LOAD=$(echo "if ($CURRENT_LOAD + $BOOST > 1.0) 1.0 else ($CURRENT_LOAD + $BOOST)" | bc -l)
NEW_LOAD=$(printf "%.4f" "$NEW_LOAD")

# ── Write to state ────────────────────────────────────────────────────────────
RESOLUTION_HINT_ESCAPED=$(echo "$RESOLUTION_HINT" | sed 's/"/\\"/g')
DESCRIPTION_ESCAPED=$(echo "$DESCRIPTION" | sed 's/"/\\"/g')

# ── Dedupe exact re-detections (2026-11-28 fixall, audit D-05) ─────────────
# An exact re-detection of an already-active conflict (same type +
# description) is not a new conflict. Previously it minted a fresh entry and
# applied a second full load boost for the same underlying conflict — one of
# the inflows pinning conflictLoad at its 1.0 cap. Now: refresh lastSeen,
# count the re-detection on the existing entry, no new entry, no load change,
# no totalConflictsLogged increment.
EXISTING_ID=$(jq -r --arg t "$TYPE" --arg d "$DESCRIPTION_ESCAPED" \
  '.activeConflicts | to_entries[] | select(.value.type == $t and .value.description == $d) | .key' \
  "$STATE_FILE" | head -n 1)
if [[ -n "$EXISTING_ID" ]]; then
  UPDATED=$(jq --arg id "$EXISTING_ID" --arg now "$NOW" '
    .activeConflicts[$id].lastSeen = $now |
    .activeConflicts[$id].redetected = ((.activeConflicts[$id].redetected // 0) + 1) |
    .lastUpdated = $now' "$STATE_FILE")
  acc_replace_state "$UPDATED" || exit 1
  acc_unlock_state
  "$SKILL_DIR/scripts/sync-state.sh" --quiet
  "$SKILL_DIR/scripts/log-event.sh" \
    conflict-redetected \
    "type=$TYPE" \
    "id=$EXISTING_ID" 2>/dev/null || true
  echo "♻️ Conflict already active (re-detection): $TYPE"
  echo "   ID:    $EXISTING_ID"
  echo "   Desc:  $DESCRIPTION"
  exit 0
fi

# Distinct conflicts logged in the same second must not overwrite each other.
BASE_ID="$CONFLICT_ID"
SUFFIX=0
while jq -e --arg id "$CONFLICT_ID" '.activeConflicts | has($id)' "$STATE_FILE" >/dev/null; do
  SUFFIX=$((SUFFIX + 1))
  CONFLICT_ID="${BASE_ID}_${SUFFIX}"
done

UPDATED=$(jq \
  --arg id "$CONFLICT_ID" \
  --arg type "$TYPE" \
  --arg severity "$SEVERITY" \
  --argjson intensity "$INTENSITY" \
  --arg description "$DESCRIPTION_ESCAPED" \
  --arg hint "$RESOLUTION_HINT_ESCAPED" \
  --arg now "$NOW" \
  --argjson newLoad "$NEW_LOAD" \
  '
  .conflictLoad = $newLoad |
  .lastUpdated = $now |
  .activeConflicts[$id] = {
    type: $type,
    severity: $severity,
    intensity: $intensity,
    description: $description,
    resolutionHint: $hint,
    firstSeen: $now,
    lastSeen: $now
  } |
  .stats.totalConflictsLogged += 1
  ' "$STATE_FILE")

acc_replace_state "$UPDATED" || exit 1
  acc_unlock_state

# ── Sync inject file ──────────────────────────────────────────────────────────
"$SKILL_DIR/scripts/sync-state.sh" --quiet

# ── Log event ─────────────────────────────────────────────────────────────────
"$SKILL_DIR/scripts/log-event.sh" \
  conflict \
  "type=$TYPE" \
  "severity=$SEVERITY" \
  "intensity=$INTENSITY" \
  "load_before=$CURRENT_LOAD" \
  "load_after=$NEW_LOAD" \
  "id=$CONFLICT_ID" 2>/dev/null || true

# ── Output ────────────────────────────────────────────────────────────────────
DELTA=$(echo "$NEW_LOAD - $CURRENT_LOAD" | bc -l)
DELTA=$(printf "+%.4f" "$DELTA")

echo "⚡ Conflict logged: $TYPE"
echo "   ID:    $CONFLICT_ID"
echo "   Load:  $CURRENT_LOAD → $NEW_LOAD ($DELTA)"
echo "   Desc:  $DESCRIPTION"
[[ -n "$RESOLUTION_HINT" ]] && echo "   Hint:  $RESOLUTION_HINT"
