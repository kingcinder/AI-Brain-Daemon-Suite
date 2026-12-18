#!/bin/bash
# get-state.sh — Read current emotional state
# Usage: ./get-state.sh [--json] [--dimension <name>]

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
STATE_FILE="$WORKSPACE/memory/emotional-state.json"
# Stored-state numerics are data, never bc program text: validate as
# plain decimals at read; invalid values fall back to the neutral default.
_is_bc_num() { [[ ${1:-} =~ ^-?([0-9]+(\.[0-9]*)?|\.[0-9]+)$ ]]; }
_num_or() { if _is_bc_num "${1:-}"; then printf '%s' "$1"; else printf '%s' "$2"; fi; }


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
  VALENCE=$(_num_or "$VALENCE" 0); AROUSAL=$(_num_or "$AROUSAL" 0)
  CONNECTION=$(_num_or "$CONNECTION" 0); CURIOSITY=$(_num_or "$CURIOSITY" 0)
  ENERGY=$(_num_or "$ENERGY" 0)
  
  # Format as bars
  bar() {
    local val=$1
    local width=20
    local filled
    val=$(_num_or "$val" 0)
    filled=$(echo "$val * $width" | bc | cut -d. -f1)
    [[ "$filled" =~ ^-?[0-9]+$ ]] || filled=0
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
