#!/usr/bin/env bash
# scripts/load-state.sh — Human-readable conflict state for session context

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/conflict-state.json"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/conflict-state-io.sh" || exit 1

if [[ ! -f "$STATE_FILE" ]]; then
  echo "⚡ No conflict state found. Run ./install.sh first." >&2
  exit 1
fi

SNAPSHOT=$(cat "$STATE_FILE") || exit 1
jq -e 'type == "object"' >/dev/null <<< "$SNAPSHOT" || exit 1

LOAD=$(jq -r 'if (.conflictLoad | type) == "number" then .conflictLoad else 0 end' <<< "$SNAPSHOT")
ACTIVE=$(jq '.activeConflicts | length' <<< "$SNAPSHOT")
FLAGS=$(jq '.attentionFlags | length' <<< "$SNAPSHOT")
ZONES=$(jq '.uncertaintyZones | length' <<< "$SNAPSHOT")
TOTAL_LOGGED=$(jq '.stats.totalConflictsLogged' <<< "$SNAPSHOT")
TOTAL_RESOLVED=$(jq '.stats.totalResolved' <<< "$SNAPSHOT")
UPDATED=$(jq -r '.lastUpdated' <<< "$SNAPSHOT")

# ── Determine load status ─────────────────────────────────────────────────────
LOAD_NUM=$(echo "$LOAD" | awk '{printf "%.4f", $1}')
if   awk -v v="$LOAD_NUM" 'BEGIN{exit !(v < 0.2)}';  then STATUS="🟢 clear — proceed normally"
elif awk -v v="$LOAD_NUM" 'BEGIN{exit !(v < 0.4)}';  then STATUS="🟡 low — minor ambiguities present"
elif awk -v v="$LOAD_NUM" 'BEGIN{exit !(v < 0.6)}';  then STATUS="🟠 moderate — verify key claims"
elif awk -v v="$LOAD_NUM" 'BEGIN{exit !(v < 0.8)}';  then STATUS="🔴 elevated — ask before proceeding"
else                                              STATUS="🚨 critical — explicit caution required"
fi

echo "⚡ Anterior Cingulate (Conflict State)"
echo "   Conflict load: $LOAD_NUM ($STATUS)"
echo "   Active conflicts: $ACTIVE"
echo "   Attention flags:  $FLAGS"
echo "   Uncertainty zones: $ZONES"
echo "   Lifetime: $TOTAL_LOGGED logged, $TOTAL_RESOLVED resolved"
echo "   Updated: $UPDATED"

# ── Active conflicts detail ───────────────────────────────────────────────────
if [[ "$ACTIVE" -gt 0 ]]; then
  echo ""
  echo "   ── Active Conflicts ──"
  jq -r '
    .activeConflicts | to_entries[] |
    "   • [\(.value.type)/\(.value.severity)] \(.value.description)" +
    (if .value.resolutionHint != "" then "\n     → \(.value.resolutionHint)" else "" end)
  ' <<< "$SNAPSHOT"
fi

# ── Attention flags detail ────────────────────────────────────────────────────
if [[ "$FLAGS" -gt 0 ]]; then
  echo ""
  echo "   ── Attention Flags ──"
  jq -r '.attentionFlags[] | "   📌 \(.topic): \(.reason)"' <<< "$SNAPSHOT"
fi

# ── Uncertainty zones detail ──────────────────────────────────────────────────
if [[ "$ZONES" -gt 0 ]]; then
  echo ""
  echo "   ── Uncertainty Zones ──"
  jq -r '
    .uncertaintyZones | to_entries[] |
    "   ⚠️  \(.key) (level: \(.value.level)): \(.value.reason)"
  ' <<< "$SNAPSHOT"
fi

# Best-effort staleness tracking: do not block behind a writer. Read again
# while holding the shared lock so a stale snapshot cannot overwrite a mutation.
(
  exec 201>"${STATE_FILE}.lock" || exit 1
  flock -n -x 201 || exit 1
  UPDATED=$(jq --arg now "$(date -u +%Y-%m-%dT%H:%M:%SZ)" '.lastConsultedAt = $now' "$STATE_FILE") || exit 1
  acc_replace_state "$UPDATED"
) 2>/dev/null || true
