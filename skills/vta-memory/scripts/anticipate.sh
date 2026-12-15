#!/bin/bash
# anticipate.sh — Add or remove things to look forward to
# Usage: ./anticipate.sh --add "morning conversation"
#        ./anticipate.sh --remove "morning conversation"
#        ./anticipate.sh --list
#        ./anticipate.sh --clear

set -e

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/reward-state.json"
mkdir -p "$WORKSPACE/run" || exit 1
exec 200>"$WORKSPACE/run/mnemonic-vta-recall.lock" || exit 1
flock -w 10 200 || exit 3


if [ ! -f "$STATE_FILE" ]; then
  echo "❌ No reward state found"
  exit 1
fi

ACTION=""
ITEM=""

while [[ $# -gt 0 ]]; do
  case $1 in
    --add)
      ACTION="add"
      ITEM="$2"
      shift 2
      ;;
    --remove)
      ACTION="remove"
      ITEM="$2"
      shift 2
      ;;
    --list)
      ACTION="list"
      shift
      ;;
    --clear)
      ACTION="clear"
      shift
      ;;
    *)
      shift
      ;;
  esac
done

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

case $ACTION in
  add)
    if [ -z "$ITEM" ]; then
      echo "Usage: $0 --add \"thing to look forward to\""
      exit 1
    fi
    # Duplicate add is a no-op: no list change, no drive farming (P5-24).
    if jq -e --arg item "$ITEM" '.anticipating | index($item)' "$STATE_FILE" >/dev/null; then
      echo "⭐ Already looking forward to: $ITEM (no change)"
    else
    # Add to both anticipating array and anticipatingMeta (with timestamp).
    # Legacy meta is synthesized from anticipating first, so the decay
    # sync cannot drop pre-existing items. Order is insertion order.
    jq --arg item "$ITEM" --arg now "$NOW" \
       '
       .anticipatingMeta = ((.anticipatingMeta // [.anticipating[]? | {item: ., addedAt: null}])
         + [{item: $item, addedAt: $now}]) |
       .anticipating = [.anticipatingMeta[].item] |
       .lastUpdated = $now
       ' "$STATE_FILE" > "$STATE_FILE.tmp"
    mv "$STATE_FILE.tmp" "$STATE_FILE"
    echo "⭐ Now looking forward to: $ITEM"
    # Anticipation boosts drive slightly (new items only)
    CURRENT_DRIVE=$(jq -r '.drive' "$STATE_FILE")
    NEW_DRIVE=$(awk -v d="$CURRENT_DRIVE" 'BEGIN {v=d+0.05; if(v>1)print 1; else printf "%.2f", v}')
    jq --argjson drive "$NEW_DRIVE" '.drive = $drive' "$STATE_FILE" > "$STATE_FILE.tmp"
    mv "$STATE_FILE.tmp" "$STATE_FILE"
    echo "   Drive: $CURRENT_DRIVE → $NEW_DRIVE (+0.05)"
    fi
    ;;
    
  remove)
    if [ -z "$ITEM" ]; then
      echo "Usage: $0 --remove \"thing to remove\""
      exit 1
    fi
    jq --arg item "$ITEM" --arg now "$NOW" \
       '
       .anticipating = [.anticipating[] | select(. != $item)] |
       .anticipatingMeta = [(.anticipatingMeta // [])[] | select(.item != $item)] |
       .lastUpdated = $now
       ' "$STATE_FILE" > "$STATE_FILE.tmp"
    mv "$STATE_FILE.tmp" "$STATE_FILE"
    echo "⭐ Removed from anticipation: $ITEM"
    ;;
    
  list)
    echo "⭐ Looking forward to:"
    jq -r '.anticipating[]?' "$STATE_FILE" | while read -r item; do
      echo "  • $item"
    done
    COUNT=$(jq -r '.anticipating | length' "$STATE_FILE")
    if [ "$COUNT" = "0" ]; then
      echo "  (nothing specific)"
    fi
    ;;
    
  clear)
    jq --arg now "$NOW" '.anticipating = [] | .anticipatingMeta = [] | .lastUpdated = $now' "$STATE_FILE" > "$STATE_FILE.tmp"
    mv "$STATE_FILE.tmp" "$STATE_FILE"
    echo "⭐ Cleared all anticipations"
    ;;
    
  *)
    echo "Usage:"
    echo "  $0 --add \"thing to look forward to\""
    echo "  $0 --remove \"thing\""
    echo "  $0 --list"
    echo "  $0 --clear"
    ;;
esac
