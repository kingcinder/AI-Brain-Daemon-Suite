#!/bin/bash
# get-drive.sh — Read current motivation/drive state
# Usage: ./get-drive.sh [--json]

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


if [ ! -f "$STATE_FILE" ]; then
  echo "❌ No reward state found at $STATE_FILE"
  exit 1
fi

if [ "$1" = "--json" ]; then
  cat "$STATE_FILE"
else
  DRIVE=$(jq -r 'if (.drive | type) == "number" then .drive else 0 end' "$STATE_FILE"); DRIVE=$(_num_or "$DRIVE" 0)
  TOTAL=$(jq -r '.rewardHistory.totalRewards' "$STATE_FILE")
  
  # Interpret drive level
  if (( $(echo "$DRIVE > 0.8" | bc -l) )); then
    DRIVE_DESC="highly motivated"
  elif (( $(echo "$DRIVE > 0.6" | bc -l) )); then
    DRIVE_DESC="motivated"
  elif (( $(echo "$DRIVE > 0.4" | bc -l) )); then
    DRIVE_DESC="moderate drive"
  elif (( $(echo "$DRIVE > 0.2" | bc -l) )); then
    DRIVE_DESC="low motivation"
  else
    DRIVE_DESC="unmotivated"
  fi
  
  echo "⭐ Motivation State"
  echo "─────────────────────"
  echo ""
  echo "Drive: $DRIVE ($DRIVE_DESC)"
  echo "Total rewards: $TOTAL"
  echo ""
  
  # Show what we're seeking
  SEEKING=$(jq -r '.seeking[]?' "$STATE_FILE" 2>/dev/null)
  if [ -n "$SEEKING" ]; then
    echo "Currently seeking:"
    echo "$SEEKING" | while read -r item; do
      echo "  • $item"
    done
    echo ""
  fi
  
  # Show what we're anticipating
  ANTICIPATING=$(jq -r '.anticipating[]?' "$STATE_FILE" 2>/dev/null)
  if [ -n "$ANTICIPATING" ]; then
    echo "Looking forward to:"
    echo "$ANTICIPATING" | while read -r item; do
      echo "  • $item"
    done
    echo ""
  fi
  
  # Recent rewards
  echo "Recent rewards:"
  jq -r '.recentRewards[:3][] | "  • \(.type): \(.source) (+\(.boost))"' "$STATE_FILE" 2>/dev/null || echo "  (none yet)"
fi
