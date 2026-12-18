#!/bin/bash
# load-motivation.sh — Load motivation state for session context
# Usage: ./load-motivation.sh [--format prose|json|brief]

set -e

# BC-PATH: cron env lacks interactive PATH; bc lives in ~/.local/bin.
export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"
# Legacy-home fallback (dual-read): only if bc is not already found.
if ! command -v bc >/dev/null 2>&1; then
  _legacy_bin="$HOME/.jun"'o-brain/bin'
  if [ -x "$_legacy_bin/bc" ]; then PATH="$_legacy_bin:$PATH"; export PATH; fi
  unset _legacy_bin
fi

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/reward-state.json"
# Stored-state numerics are data, never bc program text: validate as
# plain decimals at read; invalid values fall back to the neutral default.
_is_bc_num() { [[ ${1:-} =~ ^-?([0-9]+(\.[0-9]*)?|\.[0-9]+)$ ]]; }
_num_or() { if _is_bc_num "${1:-}"; then printf '%s' "$1"; else printf '%s' "$2"; fi; }

mkdir -p "$WORKSPACE/run" || exit 1
exec 200>"$WORKSPACE/run/mnemonic-vta-recall.lock" || exit 1
flock -w 10 200 || exit 3


if [ ! -f "$STATE_FILE" ]; then
  echo "No motivation state found."
  exit 0
fi

FORMAT="${1:-prose}"
[ "$1" = "--format" ] && FORMAT="$2"

case $FORMAT in
  json)
    cat "$STATE_FILE"
    ;;
    
  brief)
    DRIVE=$(jq -r 'if (.drive | type) == "number" then .drive else 0 end' "$STATE_FILE"); DRIVE=$(_num_or "$DRIVE" 0)
    TOTAL=$(jq -r '.rewardHistory.totalRewards' "$STATE_FILE")
    echo "Drive: $DRIVE | Rewards: $TOTAL"
    ;;
    
  prose|*)
    DRIVE=$(jq -r 'if (.drive | type) == "number" then .drive else 0 end' "$STATE_FILE"); DRIVE=$(_num_or "$DRIVE" 0)
    TOTAL=$(jq -r '.rewardHistory.totalRewards' "$STATE_FILE")
    
    # Interpret drive level
    if (( $(echo "$DRIVE > 0.8" | bc -l) )); then
      DRIVE_DESC="highly motivated — eager to take on challenges"
    elif (( $(echo "$DRIVE > 0.6" | bc -l) )); then
      DRIVE_DESC="motivated — ready to work"
    elif (( $(echo "$DRIVE > 0.4" | bc -l) )); then
      DRIVE_DESC="moderate drive — can engage but not pushing"
    elif (( $(echo "$DRIVE > 0.2" | bc -l) )); then
      DRIVE_DESC="low motivation — prefer simple tasks"
    else
      DRIVE_DESC="unmotivated — need a win to get going"
    fi
    
    echo "⭐ Current Motivation State:"
    echo ""
    echo "Drive level: $DRIVE ($DRIVE_DESC)"
    
    # What we're seeking
    SEEKING=$(jq -r '.seeking | if length > 0 then join(", ") else "nothing specific" end' "$STATE_FILE")
    echo "Seeking: $SEEKING"
    
    # What we're anticipating
    ANTICIPATING=$(jq -r '.anticipating | if length > 0 then join(", ") else "nothing specific" end' "$STATE_FILE")
    echo "Looking forward to: $ANTICIPATING"
    
    # Last reward
    LAST_REWARD=$(jq -r '.recentRewards[0] | "\(.type): \(.source // "unknown")"' "$STATE_FILE" 2>/dev/null)
    if [ -n "$LAST_REWARD" ] && [ "$LAST_REWARD" != "null: unknown" ]; then
      echo ""
      echo "Last reward: $LAST_REWARD"
    fi
    ;;
esac

# Best-effort staleness tracking: record that this state was actually read,
# separate from lastUpdated (write path). Never blocks or fails the output above.
{ jq --arg now "$(date -u +%Y-%m-%dT%H:%M:%SZ)" '.lastConsultedAt = $now' "$STATE_FILE" > "$STATE_FILE.tmp.$$" && mv "$STATE_FILE.tmp.$$" "$STATE_FILE"; } 2>/dev/null || true

# Best-effort staleness tracking: record that this state was actually read,
# separate from lastUpdated (write path). Never blocks or fails the output above.
{ jq --arg now "$(date -u +%Y-%m-%dT%H:%M:%SZ)" '.lastConsultedAt = $now' "$STATE_FILE" > "$STATE_FILE.tmp.$$" && mv "$STATE_FILE.tmp.$$" "$STATE_FILE"; } 2>/dev/null || true

# Best-effort staleness tracking: record that this state was actually read,
# separate from lastUpdated (write path). Never blocks or fails the output above.
{ jq --arg now "$(date -u +%Y-%m-%dT%H:%M:%SZ)" '.lastConsultedAt = $now' "$STATE_FILE" > "$STATE_FILE.tmp.$$" && mv "$STATE_FILE.tmp.$$" "$STATE_FILE"; } 2>/dev/null || true
