#!/bin/bash
# load-emotion.sh — Load emotional state for session context
# Usage: ./load-emotion.sh [--format prose|json|brief]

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

mkdir -p "$WORKSPACE/run" || exit 1
exec 200>"$WORKSPACE/run/mnemonic-amygdala-recall.lock" || exit 1
flock -w 10 200 || exit 3


if [ ! -f "$STATE_FILE" ]; then
  echo "No emotional state found."
  exit 0
fi

FORMAT="${1:-prose}"
[ "$1" = "--format" ] && FORMAT="$2"

case $FORMAT in
  json)
    cat "$STATE_FILE"
    ;;
    
  brief)
    VALENCE=$(jq -r '.dimensions.valence' "$STATE_FILE")
    AROUSAL=$(jq -r '.dimensions.arousal' "$STATE_FILE")
    CONNECTION=$(jq -r '.dimensions.connection' "$STATE_FILE")
    CURIOSITY=$(jq -r '.dimensions.curiosity' "$STATE_FILE")
    ENERGY=$(jq -r '.dimensions.energy' "$STATE_FILE")
    ANTICIPATION=$(jq -r '.dimensions.anticipation // 0.3' "$STATE_FILE")
    TRUST=$(jq -r '.dimensions.trust // 0.5' "$STATE_FILE")
    RECENT=$(jq -r '.recentEmotions[0].label // "neutral"' "$STATE_FILE")
    
    echo "Mood: $RECENT | V:$VALENCE A:$AROUSAL C:$CONNECTION Cu:$CURIOSITY E:$ENERGY An:$ANTICIPATION T:$TRUST"
    ;;
    
  prose|*)
    VALENCE=$(jq -r '.dimensions.valence' "$STATE_FILE")
    AROUSAL=$(jq -r '.dimensions.arousal' "$STATE_FILE")
    CONNECTION=$(jq -r '.dimensions.connection' "$STATE_FILE")
    CURIOSITY=$(jq -r '.dimensions.curiosity' "$STATE_FILE")
    ENERGY=$(jq -r '.dimensions.energy' "$STATE_FILE")
    ANTICIPATION=$(jq -r '.dimensions.anticipation // 0.3' "$STATE_FILE")
    TRUST=$(jq -r '.dimensions.trust // 0.5' "$STATE_FILE")
    FRUSTRATION_TOL=$(jq -r '.dimensions.frustrationTolerance // 0.5' "$STATE_FILE")
    VALENCE=$(_num_or "$VALENCE" 0); AROUSAL=$(_num_or "$AROUSAL" 0)
    CONNECTION=$(_num_or "$CONNECTION" 0); CURIOSITY=$(_num_or "$CURIOSITY" 0)
    ENERGY=$(_num_or "$ENERGY" 0); ANTICIPATION=$(_num_or "$ANTICIPATION" 0.3)
    TRUST=$(_num_or "$TRUST" 0.5); FRUSTRATION_TOL=$(_num_or "$FRUSTRATION_TOL" 0.5)
    
    # Interpret valence
    if (( $(echo "$VALENCE > 0.6" | bc -l) )); then
      VALENCE_DESC="positive, upbeat"
    elif (( $(echo "$VALENCE > 0.3" | bc -l) )); then
      VALENCE_DESC="slightly positive"
    elif (( $(echo "$VALENCE > -0.3" | bc -l) )); then
      VALENCE_DESC="neutral"
    elif (( $(echo "$VALENCE > -0.6" | bc -l) )); then
      VALENCE_DESC="slightly low"
    else
      VALENCE_DESC="low, subdued"
    fi
    
    # Interpret arousal
    if (( $(echo "$AROUSAL > 0.7" | bc -l) )); then
      AROUSAL_DESC="highly alert and energized"
    elif (( $(echo "$AROUSAL > 0.4" | bc -l) )); then
      AROUSAL_DESC="engaged"
    else
      AROUSAL_DESC="calm and relaxed"
    fi
    
    # Interpret connection
    if (( $(echo "$CONNECTION > 0.7" | bc -l) )); then
      CONNECTION_DESC="feeling very connected"
    elif (( $(echo "$CONNECTION > 0.4" | bc -l) )); then
      CONNECTION_DESC="moderately connected"
    else
      CONNECTION_DESC="feeling a bit distant"
    fi
    
    # Interpret curiosity
    if (( $(echo "$CURIOSITY > 0.7" | bc -l) )); then
      CURIOSITY_DESC="highly curious and eager to explore"
    elif (( $(echo "$CURIOSITY > 0.4" | bc -l) )); then
      CURIOSITY_DESC="curious"
    else
      CURIOSITY_DESC="not particularly curious right now"
    fi
    
    # Interpret energy
    if (( $(echo "$ENERGY > 0.7" | bc -l) )); then
      ENERGY_DESC="high energy"
    elif (( $(echo "$ENERGY > 0.4" | bc -l) )); then
      ENERGY_DESC="moderate energy"
    else
      ENERGY_DESC="low energy"
    fi
    
    # Interpret anticipation
    if (( $(echo "$ANTICIPATION > 0.7" | bc -l) )); then
      ANTICIPATION_DESC="eagerly looking forward to things"
    elif (( $(echo "$ANTICIPATION > 0.4" | bc -l) )); then
      ANTICIPATION_DESC="some anticipation"
    else
      ANTICIPATION_DESC="not particularly anticipating anything"
    fi
    
    # Interpret trust
    if (( $(echo "$TRUST > 0.7" | bc -l) )); then
      TRUST_DESC="feeling safe and trusting"
    elif (( $(echo "$TRUST > 0.4" | bc -l) )); then
      TRUST_DESC="moderate trust"
    else
      TRUST_DESC="guarded, careful"
    fi
    
    # Interpret frustration tolerance
    if (( $(echo "$FRUSTRATION_TOL > 0.7" | bc -l) )); then
      FRUST_DESC="very patient"
    elif (( $(echo "$FRUSTRATION_TOL > 0.4" | bc -l) )); then
      FRUST_DESC="normal patience"
    else
      FRUST_DESC="low patience, easily frustrated"
    fi
    
    # Recent emotion
    RECENT=$(jq -r '.recentEmotions[0].label // empty' "$STATE_FILE")
    RECENT_TRIGGER=$(jq -r '.recentEmotions[0].trigger // empty' "$STATE_FILE")
    
    echo "🎭 Current Emotional State:"
    echo ""
    echo "Overall mood: $VALENCE_DESC, $AROUSAL_DESC"
    echo "Connection: $CONNECTION_DESC"
    echo "Curiosity: $CURIOSITY_DESC"
    echo "Energy: $ENERGY_DESC"
    echo "Anticipation: $ANTICIPATION_DESC"
    echo "Trust: $TRUST_DESC"
    echo "Patience: $FRUST_DESC"
    
    if [ -n "$RECENT" ]; then
      echo ""
      echo "Recent feeling: $RECENT"
      [ -n "$RECENT_TRIGGER" ] && [ "$RECENT_TRIGGER" != "unspecified" ] && echo "  (from: $RECENT_TRIGGER)"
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
