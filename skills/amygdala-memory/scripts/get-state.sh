#!/bin/bash
# get-state.sh — Read current emotional state
# Usage: ./get-state.sh [--json] [--dimension <name>]

set -e

# JUNO-BC-PATH (2026-11-15, Dither-ordered): cron env lacks interactive PATH; bc lives in home.
export PATH="$HOME/.juno-brain/bin:$HOME/.local/bin:/usr/local/bin:$PATH"
command -v bc >/dev/null 2>&1 || ln -sf "$HOME/.juno-brain/bin/bc" /usr/local/bin/bc 2>/dev/null || true

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/emotional-state.json"

# Check if state file exists
if [ ! -f "$STATE_FILE" ]; then
  echo "❌ No emotional state found at $STATE_FILE"
  exit 1
fi

# Parse arguments
JSON_OUTPUT=false
DIMENSION=""

while [[ $# -gt 0 ]]; do
  case $1 in
    --json)
      JSON_OUTPUT=true
      shift
      ;;
    --dimension)
      DIMENSION="$2"
      shift 2
      ;;
    *)
      shift
      ;;
  esac
done

# If specific dimension requested
if [ -n "$DIMENSION" ]; then
  VALUE=$(jq -c --arg dim "$DIMENSION" '.dimensions[$dim] // null' "$STATE_FILE")
  if [ "$VALUE" = "null" ]; then
    if [ "$JSON_OUTPUT" = true ]; then
      jq -cn --arg dim "$DIMENSION" '{error: "unknown dimension", dimension: $dim}'
    else
      echo "$DIMENSION: unknown"
    fi
    exit 1
  fi
  if [ "$JSON_OUTPUT" = true ]; then
    jq -cn --arg dim "$DIMENSION" --argjson val "$VALUE" '{($dim): $val}'
  else
    echo "$DIMENSION: $(jq -r . <<< "$VALUE")"
  fi
  exit 0
fi

# Full output
if [ "$JSON_OUTPUT" = true ]; then
  cat "$STATE_FILE"
else
  echo "🎭 Emotional State"
  echo "─────────────────────"
  echo ""
  
  # Read dimensions
  VALENCE=$(jq -r '.dimensions.valence // 0' "$STATE_FILE")
  AROUSAL=$(jq -r '.dimensions.arousal // 0' "$STATE_FILE")
  CONNECTION=$(jq -r '.dimensions.connection // 0' "$STATE_FILE")
  CURIOSITY=$(jq -r '.dimensions.curiosity // 0' "$STATE_FILE")
  ENERGY=$(jq -r '.dimensions.energy // 0' "$STATE_FILE")
  
  # Format as bars
  bar() {
    local val=$1
    local width=20
    local filled
    filled=$(echo "$val * $width" | bc | cut -d. -f1)
    [ -z "$filled" ] && filled=0
    [ "$filled" -lt 0 ] && filled=0
    [ "$filled" -gt "$width" ] && filled=$width
    local empty=$((width - filled))
    printf "["
    for ((i=0; i<filled; i++)); do printf "█"; done
    for ((i=0; i<empty; i++)); do printf "░"; done
    printf "]"
  }
  
  printf "Valence:    %s %.2f\n" "$(bar "$(awk -v v="$VALENCE" 'BEGIN {printf "%.4f", (v+1)/2}')")" "$VALENCE"
  printf "Arousal:    %s %.2f\n" "$(bar "$AROUSAL")" "$AROUSAL"
  printf "Connection: %s %.2f\n" "$(bar "$CONNECTION")" "$CONNECTION"
  printf "Curiosity:  %s %.2f\n" "$(bar "$CURIOSITY")" "$CURIOSITY"
  printf "Energy:     %s %.2f\n" "$(bar "$ENERGY")" "$ENERGY"
  
  echo ""
  echo "Last updated: $(jq -r '.lastUpdated' "$STATE_FILE")"
  
  # Recent emotions
  RECENT=$(jq -r '.recentEmotions[0].label // "none"' "$STATE_FILE")
  if [ "$RECENT" != "none" ]; then
    echo ""
    echo "Recent: $RECENT"
  fi
fi
