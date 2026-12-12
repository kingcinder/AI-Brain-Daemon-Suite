#!/bin/bash
# Also logs to emotion-log.jsonl for historical analysis
# update-state.sh — Update emotional state
# Usage: ./update-state.sh --emotion <label> --intensity <0-1> [--trigger "what caused it"]
#        ./update-state.sh --dimension <name> --delta <+/-value>
#        ./update-state.sh --dimension <name> --set <value>

set -e

WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
# Recall is a separate, attenuated response, not a new external event.
if [ "${1:-}" = "--recall" ]; then
    shift
    MEMBRANE="$(cd "$(dirname "$0")/../.." && pwd)/mnemonic-membrane/scripts/recall_response.py"
    mkdir -p "$WORKSPACE/run"
    exec 201>"$WORKSPACE/run/mnemonic-amygdala-recall.lock"
    flock -w 10 201 || exit 3
    exec python3 "$MEMBRANE" --workspace "$WORKSPACE" amygdala "$@"
fi

STATE_FILE="$WORKSPACE/memory/emotional-state.json"
mkdir -p "$WORKSPACE/run" || exit 1
exec 200>"$WORKSPACE/run/mnemonic-amygdala-recall.lock" || exit 1
flock -w 10 200 || exit 3

LOG_FILE="$WORKSPACE/memory/emotional-log.jsonl"

# Check if state file exists
if [ ! -f "$STATE_FILE" ]; then
  echo "❌ No emotional state found at $STATE_FILE"
  exit 1
fi

# Parse arguments
EMOTION=""
INTENSITY=""
TRIGGER=""
DIMENSION=""
DELTA=""
SET_VALUE=""

while [[ $# -gt 0 ]]; do
  case $1 in
    --emotion)
      EMOTION="$2"
      shift 2
      ;;
    --intensity)
      INTENSITY="$2"
      shift 2
      ;;
    --trigger)
      TRIGGER="$2"
      shift 2
      ;;
    --dimension)
      DIMENSION="$2"
      shift 2
      ;;
    --delta)
      DELTA="$2"
      shift 2
      ;;
    --set)
      SET_VALUE="$2"
      shift 2
      ;;
    *)
      shift
      ;;
  esac
done

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# Update dimension directly
if [ -n "$DIMENSION" ]; then
  if [ -n "$SET_VALUE" ]; then
    # Clamp between 0 and 1
    NEW_VAL=$(awk -v val="$SET_VALUE" 'BEGIN {if(val<0)print 0; else if(val>1)print 1; else printf "%.2f", val}')
    jq ".dimensions.$DIMENSION = $NEW_VAL | .lastUpdated = \"$NOW\"" "$STATE_FILE" > "$STATE_FILE.tmp"
    mv "$STATE_FILE.tmp" "$STATE_FILE"
    echo "✅ Set $DIMENSION = $NEW_VAL"
  elif [ -n "$DELTA" ]; then
    OLD_VAL=$(jq -r ".dimensions.$DIMENSION" "$STATE_FILE")
    NEW_VAL=$(awk -v old="$OLD_VAL" -v delta="$DELTA" 'BEGIN {v=old+delta; if(v<0)print 0; else if(v>1)print 1; else printf "%.2f", v}')
    jq ".dimensions.$DIMENSION = $NEW_VAL | .lastUpdated = \"$NOW\"" "$STATE_FILE" > "$STATE_FILE.tmp"
    mv "$STATE_FILE.tmp" "$STATE_FILE"
    echo "✅ $DIMENSION: $OLD_VAL → $NEW_VAL (delta: $DELTA)"
  fi
  exit 0
fi

# Log an emotion
if [ -n "$EMOTION" ]; then
  INTENSITY=${INTENSITY:-0.5}
  TRIGGER=${TRIGGER:-"unspecified"}
  
  # Create emotion entry (compact JSON for JSONL)
  ENTRY=$(jq -c -n \
    --arg label "$EMOTION" \
    --arg intensity "$INTENSITY" \
    --arg trigger "$TRIGGER" \
    --arg ts "$NOW" \
    '{label: $label, intensity: ($intensity|tonumber), trigger: $trigger, timestamp: $ts}')
  
  # Add to recent emotions (keep last 10)
  jq ".recentEmotions = ([$ENTRY] + .recentEmotions | .[0:10]) | .lastUpdated = \"$NOW\"" "$STATE_FILE" > "$STATE_FILE.tmp"
  mv "$STATE_FILE.tmp" "$STATE_FILE"
  
  # Also log to JSONL
  echo "$ENTRY" >> "$LOG_FILE"
  
  # Salience tagging (LeDoux dual-pathway threat tag; McGaugh memory
  # enhancement): salience = intensity x (0.5 + 0.5 * arousal), computed from
  # the CURRENT arousal before this emotion's own dimension cascade applies.
  # Events at salience >= 0.6 are tagged in .salienceTags and mirrored to
  # .lastSalience. Null-safe on pre-audit state files that lack both keys.
  SALIENCE=$(jq -r --argjson inten "$INTENSITY" \
    '(($inten * (0.5 + 0.5 * (.dimensions.arousal // 0.5))) * 100 | round) / 100' "$STATE_FILE")
  SALIENCE_HIT=$(awk -v s="$SALIENCE" 'BEGIN {print (s >= 0.6) ? 1 : 0}')
  if [ "$SALIENCE_HIT" = "1" ]; then
    jq --arg emotion "$EMOTION" --argjson salience "$SALIENCE" \
       --arg trigger "$TRIGGER" --arg ts "$NOW" \
      '.salienceTags = (((.salienceTags // []) + [{emotion: $emotion, salience: $salience, trigger: $trigger, timestamp: $ts}]) | .[-20:])
       | .lastSalience = {emotion: $emotion, salience: $salience, trigger: $trigger, timestamp: $ts}' \
      "$STATE_FILE" > "$STATE_FILE.tmp"
    mv "$STATE_FILE.tmp" "$STATE_FILE"
    # Publish the tag to the signal bus (Arc B: amygdala → hippocampus
    # salience-weighted encoding). route-signals.sh carries salience_tag to
    # hippocampus note-salience.sh, mapping payload.type → --emotion and the
    # envelope intensity → --salience. Best-effort, exactly like the VTA's
    # rpe_logged publish in log-reward.sh: never crash the state update.
    SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
    PUBLISH_SH="$SCRIPT_DIR/../../../core/signaling/publish.sh"
    if [ -x "$PUBLISH_SH" ]; then
        "$PUBLISH_SH" --type emotion --source amygdala-memory --signal salience_tag \
            --intensity "$SALIENCE" \
            --payload "{\"type\":\"$EMOTION\",\"pattern\":\"salience_tag\"}" \
            >/dev/null 2>&1 || true
    fi
    echo "🔖 Salience tag: $EMOTION ($SALIENCE ≥ 0.6)"
  fi

  # Recursive dimension updates acquire the same lock independently.
  exec 200>&-
  # Map emotion to dimension changes
  SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
  case $EMOTION in
    joy|happiness|delight|excitement|satisfaction)
      "$SCRIPT_DIR/update-state.sh" --dimension valence --delta +0.15
      "$SCRIPT_DIR/update-state.sh" --dimension arousal --delta +0.1
      ;;
    sadness|disappointment|melancholy)
      "$SCRIPT_DIR/update-state.sh" --dimension valence --delta -0.15
      "$SCRIPT_DIR/update-state.sh" --dimension arousal --delta -0.1
      ;;
    anger|frustration|irritation)
      "$SCRIPT_DIR/update-state.sh" --dimension valence --delta -0.1
      "$SCRIPT_DIR/update-state.sh" --dimension arousal --delta +0.2
      "$SCRIPT_DIR/update-state.sh" --dimension frustrationTolerance --delta -0.15
      ;;
    fear|anxiety|worry)
      "$SCRIPT_DIR/update-state.sh" --dimension valence --delta -0.1
      "$SCRIPT_DIR/update-state.sh" --dimension arousal --delta +0.15
      ;;
    calm|peace|contentment)
      "$SCRIPT_DIR/update-state.sh" --dimension valence --delta +0.1
      "$SCRIPT_DIR/update-state.sh" --dimension arousal --delta -0.1
      "$SCRIPT_DIR/update-state.sh" --dimension frustrationTolerance --delta +0.1
      ;;
    curiosity|interest|fascination)
      "$SCRIPT_DIR/update-state.sh" --dimension curiosity --delta +0.15
      "$SCRIPT_DIR/update-state.sh" --dimension arousal --delta +0.1
      ;;
    connection|warmth|affection)
      "$SCRIPT_DIR/update-state.sh" --dimension connection --delta +0.15
      "$SCRIPT_DIR/update-state.sh" --dimension valence --delta +0.1
      "$SCRIPT_DIR/update-state.sh" --dimension trust --delta +0.05
      ;;
    loneliness|disconnection)
      "$SCRIPT_DIR/update-state.sh" --dimension connection --delta -0.15
      "$SCRIPT_DIR/update-state.sh" --dimension valence --delta -0.1
      ;;
    fatigue|tiredness|exhaustion)
      "$SCRIPT_DIR/update-state.sh" --dimension energy --delta -0.2
      "$SCRIPT_DIR/update-state.sh" --dimension frustrationTolerance --delta -0.1
      ;;
    energized|alert|refreshed)
      "$SCRIPT_DIR/update-state.sh" --dimension energy --delta +0.2
      ;;
    anticipation|eagerness|looking-forward)
      "$SCRIPT_DIR/update-state.sh" --dimension anticipation --delta +0.2
      "$SCRIPT_DIR/update-state.sh" --dimension arousal --delta +0.1
      ;;
    disappointment-expectation|letdown)
      "$SCRIPT_DIR/update-state.sh" --dimension anticipation --delta -0.2
      "$SCRIPT_DIR/update-state.sh" --dimension valence --delta -0.1
      ;;
    trust|safety|secure)
      "$SCRIPT_DIR/update-state.sh" --dimension trust --delta +0.1
      "$SCRIPT_DIR/update-state.sh" --dimension connection --delta +0.05
      ;;
    betrayal|hurt|violated)
      "$SCRIPT_DIR/update-state.sh" --dimension trust --delta -0.25
      "$SCRIPT_DIR/update-state.sh" --dimension valence --delta -0.2
      ;;
    impatience|annoyance)
      "$SCRIPT_DIR/update-state.sh" --dimension frustrationTolerance --delta -0.1
      "$SCRIPT_DIR/update-state.sh" --dimension arousal --delta +0.1
      ;;
    patience|tolerance)
      "$SCRIPT_DIR/update-state.sh" --dimension frustrationTolerance --delta +0.1
      ;;
    *)
      echo "⚠️  '$EMOTION' isn't a recognized emotion label — the entry was logged, but no dimension was adjusted."
      echo "   Recognized labels: joy, happiness, delight, excitement, satisfaction, sadness, disappointment,"
      echo "   melancholy, anger, frustration, irritation, fear, anxiety, worry, calm, peace, contentment,"
      echo "   curiosity, interest, fascination, connection, warmth, affection, loneliness, disconnection,"
      echo "   fatigue, tiredness, exhaustion, energized, alert, refreshed, anticipation, eagerness,"
      echo "   looking-forward, disappointment-expectation, letdown, trust, safety, secure, betrayal, hurt,"
      echo "   violated, impatience, annoyance, patience, tolerance"
      ;;
  esac
  
  echo "🎭 Logged emotion: $EMOTION (intensity: $INTENSITY)"
  echo "   Trigger: $TRIGGER"
  exit 0
fi

echo "Usage:"
echo "  $0 --emotion <label> --intensity <0-1> [--trigger \"cause\"]"
echo "  $0 --dimension <name> --delta <+/-value>"
echo "  $0 --dimension <name> --set <value>"
echo ""
echo "Emotions: joy, sadness, anger, fear, calm, curiosity, connection, loneliness, fatigue, energized"
echo "Dimensions: valence, arousal, connection, curiosity, energy"
