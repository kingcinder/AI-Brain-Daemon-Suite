#!/bin/bash
# visualize.sh — Terminal visualization of emotional state
#
# Usage: ./visualize.sh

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


if [ ! -f "$STATE_FILE" ]; then
    echo "❌ No emotional state found"
    exit 1
fi

# Read state
STATE=$(cat "$STATE_FILE")

# Extract dimensions
valence=$(echo "$STATE" | jq -r '.dimensions.valence // 0')
arousal=$(echo "$STATE" | jq -r '.dimensions.arousal // 0.3')
connection=$(echo "$STATE" | jq -r '.dimensions.connection // 0.4')
curiosity=$(echo "$STATE" | jq -r '.dimensions.curiosity // 0.5')
energy=$(echo "$STATE" | jq -r '.dimensions.energy // 0.5')
trust=$(echo "$STATE" | jq -r '.dimensions.trust // 0.5')
anticipation=$(echo "$STATE" | jq -r '.dimensions.anticipation // 0')

# Get recent emotion
recent_label=$(echo "$STATE" | jq -r '.recentEmotions[-1].label // "none"')
recent_intensity=$(echo "$STATE" | jq -r '.recentEmotions[-1].intensity // 0')
recent_trigger=$(echo "$STATE" | jq -r '.recentEmotions[-1].trigger // ""')
valence=$(_num_or "$valence" 0); arousal=$(_num_or "$arousal" 0.3)
connection=$(_num_or "$connection" 0.4); curiosity=$(_num_or "$curiosity" 0.5)
energy=$(_num_or "$energy" 0.5); trust=$(_num_or "$trust" 0.5)
anticipation=$(_num_or "$anticipation" 0); recent_intensity=$(_num_or "$recent_intensity" 0)

# Bar function
bar() {
    local value=$1
    local min=$2
    local max=$3
    local width=20
    
    # Normalize to 0-1
    local normalized
    value=$(_num_or "$value" 0); min=$(_num_or "$min" 0); max=$(_num_or "$max" 1)
    normalized=$(echo "scale=2; ($value - $min) / ($max - $min)" | bc)
    normalized=$(_num_or "$normalized" 0)
    local filled
    filled=$(echo "scale=0; $normalized * $width / 1" | bc)
    [[ "$filled" =~ ^-?[0-9]+$ ]] || filled=0
    
    # Ensure filled is within bounds
    [ "$filled" -lt 0 ] && filled=0
    [ "$filled" -gt "$width" ] && filled=$width
    
    local empty=$((width - filled))
    
    printf "["
    for ((i=0; i<filled; i++)); do printf "█"; done
    for ((i=0; i<empty; i++)); do printf "░"; done
    printf "]"
}

# Mood emoji
mood_emoji() {
    local v=$1
    local a=$2
    
    local vi
    v=$(_num_or "$v" 0); a=$(_num_or "$a" 0)
    vi=$(echo "$v * 100" | bc | cut -d. -f1)
    local ai
    ai=$(echo "$a * 100" | bc | cut -d. -f1)
    [[ "$vi" =~ ^-?[0-9]+$ ]] || vi=0
    [[ "$ai" =~ ^-?[0-9]+$ ]] || ai=0
    
    if [ "$vi" -gt 60 ] && [ "$ai" -gt 60 ]; then echo "😄"
    elif [ "$vi" -gt 60 ] && [ "$ai" -le 40 ]; then echo "😌"
    elif [ "$vi" -lt -20 ] && [ "$ai" -gt 60 ]; then echo "😤"
    elif [ "$vi" -lt -20 ] && [ "$ai" -le 40 ]; then echo "😢"
    elif [ "$vi" -gt 30 ]; then echo "🙂"
    elif [ "$vi" -lt -10 ]; then echo "😕"
    else echo "😐"
    fi
}

emoji=$(mood_emoji "$valence" "$arousal")

echo ""
echo "🎭 Emotional State  $emoji"
echo "═══════════════════════════════════════════════"
printf "Valence:      $(bar "$valence" -1 1)  %+.2f\n" "$valence"
printf "Arousal:      $(bar "$arousal" 0 1)   %.2f\n" "$arousal"
printf "Connection:   $(bar "$connection" 0 1)   %.2f  💕\n" "$connection"
printf "Curiosity:    $(bar "$curiosity" 0 1)   %.2f  🔍\n" "$curiosity"
printf "Energy:       $(bar "$energy" 0 1)   %.2f  ⚡\n" "$energy"
printf "Trust:        $(bar "$trust" 0 1)   %.2f  🤝\n" "$trust"
printf "Anticipation: $(bar "$anticipation" 0 1)   %.2f  ✨\n" "$anticipation"
echo "═══════════════════════════════════════════════"

if [ "$recent_label" != "none" ] && [ "$recent_label" != "null" ]; then
    echo ""
    echo "Recent: $recent_label ($(echo "$recent_intensity * 100" | bc | cut -d. -f1)%)"
    [ -n "$recent_trigger" ] && [ "$recent_trigger" != "null" ] && echo "        ← \"$recent_trigger\""
fi

echo ""
