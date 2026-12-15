#!/bin/bash
# Also logs to emotion-log.jsonl for historical analysis
# update-state.sh — Update emotional state
# Usage: ./update-state.sh --emotion <label> --intensity <0-1> [--trigger "what caused it"]
#        ./update-state.sh --dimension <name> --delta <+/-value>
#        ./update-state.sh --dimension <name> --set <value>

set -e

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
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
      echo "Unknown option: $1" >&2; exit 2
      ;;
  esac
done

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# Update dimension directly. Dimension name reaches jq only via --arg
# (it was interpolated into the jq program: jq injection). Valence is
# -1..1; every other dimension is 0..1 (the old clamp forced valence >= 0).
if [ -n "$DIMENSION" ]; then
  if ! jq -e --arg dim "$DIMENSION" '.dimensions | has($dim)' "$STATE_FILE" >/dev/null; then
    echo "❌ Unknown dimension: $DIMENSION" >&2; exit 2
  fi
  LO=0; [ "$DIMENSION" = "valence" ] && LO=-1
  clamp() { awk -v v="$1" -v lo="$LO" 'BEGIN {if(v<lo)printf "%.2f",lo; else if(v>1)printf "%.2f",1; else printf "%.2f",v}'; }
  is_num() { [[ "$1" =~ ^-?[0-9]+(\.[0-9]+)?$ ]]; }
  if [ -n "$SET_VALUE" ]; then
    is_num "$SET_VALUE" || { echo "❌ --set must be numeric: $SET_VALUE" >&2; exit 2; }
    NEW_VAL=$(clamp "$SET_VALUE")
    tmp=$(mktemp "$STATE_FILE.tmp.XXXXXX")
    jq --arg dim "$DIMENSION" --argjson val "$NEW_VAL" --arg now "$NOW" \
      '.dimensions[$dim] = $val | .lastUpdated = $now' "$STATE_FILE" > "$tmp" && mv "$tmp" "$STATE_FILE"
    echo "✅ Set $DIMENSION = $NEW_VAL"
  elif [ -n "$DELTA" ]; then
    is_num "$DELTA" || { echo "❌ --delta must be numeric: $DELTA" >&2; exit 2; }
    OLD_VAL=$(jq -r --arg dim "$DIMENSION" '.dimensions[$dim]' "$STATE_FILE")
    NEW_VAL=$(clamp "$(awk -v old="$OLD_VAL" -v delta="$DELTA" 'BEGIN {printf "%.4f", old+delta}')")
    tmp=$(mktemp "$STATE_FILE.tmp.XXXXXX")
    jq --arg dim "$DIMENSION" --argjson val "$NEW_VAL" --arg now "$NOW" \
      '.dimensions[$dim] = $val | .lastUpdated = $now' "$STATE_FILE" > "$tmp" && mv "$tmp" "$STATE_FILE"
    echo "✅ $DIMENSION: $OLD_VAL → $NEW_VAL (delta: $DELTA)"
  else
    echo "❌ --dimension requires --set or --delta" >&2; exit 2
  fi
  # Keep the auto-injected face in step with the state just written.
  SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
  WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/sync-state.sh" >/dev/null 2>&1 || echo "⚠️ sync-state failed after dimension update" >&2
  exit 0
fi

# Log an emotion
if [ -n "$EMOTION" ]; then
  INTENSITY=${INTENSITY:-0.5}
  if ! [[ "$INTENSITY" =~ ^[0-9]+(\.[0-9]+)?$ ]] || ! awk -v i="$INTENSITY" 'BEGIN {exit !(i>=0 && i<=1)}'; then
    echo "❌ --intensity must be a number in 0..1: $INTENSITY" >&2; exit 2
  fi
  TRIGGER=${TRIGGER:-"unspecified"}
  
  # Create emotion entry (compact JSON for JSONL)
  ENTRY=$(jq -c -n \
    --arg label "$EMOTION" \
    --arg intensity "$INTENSITY" \
    --arg trigger "$TRIGGER" \
    --arg ts "$NOW" \
    '{label: $label, intensity: ($intensity|tonumber), trigger: $trigger, timestamp: $ts}')
  
  # Publish the event and its dimension cascade as one snapshot.
  staged=$(jq --argjson entry "$ENTRY" --arg now "$NOW" --arg id "${THALAMUS_RECEIPT_ID:-}" '
    .recentEmotions = ([$entry] + .recentEmotions | .[0:10]) | .lastUpdated = $now |
    if $id != "" then .lastDeliveryId = $id else . end' "$STATE_FILE")
  apply_delta() {
    local dimension="$1" delta="$2" old value
    old=$(jq -r --arg key "$dimension" '.dimensions[$key]' <<< "$staged")
    local lo=0; [ "$dimension" = "valence" ] && lo=-1
    value=$(awk -v old="$old" -v delta="$delta" -v lo="$lo" 'BEGIN {v=old+delta; if(v<lo)printf "%.2f",lo; else if(v>1)printf "%.2f",1; else printf "%.2f",v}')
    staged=$(jq --arg key "$dimension" --argjson value "$value" '.dimensions[$key] = $value' <<< "$staged")
    echo "✅ $dimension: $old → $value (delta: $delta)"
  }

  # Salience tagging (LeDoux dual-pathway threat tag; McGaugh memory
  # enhancement): salience = intensity x (0.5 + 0.5 * arousal), computed from
  # the CURRENT arousal before this emotion's own dimension cascade applies.
  # Events at salience >= 0.6 are tagged in .salienceTags and mirrored to
  # .lastSalience. Null-safe on pre-audit state files that lack both keys.
  SALIENCE=$(jq -r --argjson inten "$INTENSITY" \
    '(($inten * (0.5 + 0.5 * (.dimensions.arousal // 0.5))) * 100 | round) / 100' "$STATE_FILE")
  SALIENCE_HIT=$(awk -v s="$SALIENCE" 'BEGIN {print (s >= 0.6) ? 1 : 0}')
  if [ "$SALIENCE_HIT" = "1" ]; then
    staged=$(jq --arg emotion "$EMOTION" --argjson salience "$SALIENCE" \
       --arg trigger "$TRIGGER" --arg ts "$NOW" \
      '.salienceTags = (((.salienceTags // []) + [{emotion: $emotion, salience: $salience, trigger: $trigger, timestamp: $ts}]) | .[-20:])
       | .lastSalience = {emotion: $emotion, salience: $salience, trigger: $trigger, timestamp: $ts}' \
      <<< "$staged")
  fi

  case $EMOTION in
    joy|happiness|delight|excitement|satisfaction)
      apply_delta valence +0.15
      apply_delta arousal +0.1
      ;;
    sadness|disappointment|melancholy)
      apply_delta valence -0.15
      apply_delta arousal -0.1
      ;;
    anger|frustration|irritation)
      apply_delta valence -0.1
      apply_delta arousal +0.2
      apply_delta frustrationTolerance -0.15
      ;;
    fear|anxiety|worry)
      apply_delta valence -0.1
      apply_delta arousal +0.15
      ;;
    calm|peace|contentment)
      apply_delta valence +0.1
      apply_delta arousal -0.1
      apply_delta frustrationTolerance +0.1
      ;;
    curiosity|interest|fascination)
      apply_delta curiosity +0.15
      apply_delta arousal +0.1
      ;;
    connection|warmth|affection)
      apply_delta connection +0.15
      apply_delta valence +0.1
      apply_delta trust +0.05
      ;;
    loneliness|disconnection)
      apply_delta connection -0.15
      apply_delta valence -0.1
      ;;
    fatigue|tiredness|exhaustion)
      apply_delta energy -0.2
      apply_delta frustrationTolerance -0.1
      ;;
    energized|alert|refreshed)
      apply_delta energy +0.2
      ;;
    anticipation|eagerness|looking-forward)
      apply_delta anticipation +0.2
      apply_delta arousal +0.1
      ;;
    disappointment-expectation|letdown)
      apply_delta anticipation -0.2
      apply_delta valence -0.1
      ;;
    trust|safety|secure)
      apply_delta trust +0.1
      apply_delta connection +0.05
      ;;
    betrayal|hurt|violated)
      apply_delta trust -0.25
      apply_delta valence -0.2
      ;;
    impatience|annoyance)
      apply_delta frustrationTolerance -0.1
      apply_delta arousal +0.1
      ;;
    patience|tolerance)
      apply_delta frustrationTolerance +0.1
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
  
  temp=$(mktemp "$STATE_FILE.tmp.XXXXXX")
  trap 'rm -f -- "$temp"' EXIT
  printf '%s\n' "$staged" > "$temp"
  mv -- "$temp" "$STATE_FILE"
  echo "$ENTRY" >> "$LOG_FILE"
  if [[ -n "${THALAMUS_RECEIPT_ID:-}" ]]; then
    python3 "${THALAMUS_RECEIPT_HELPER:?}" ack "${THALAMUS_RECEIPT_DIR:?}" "$THALAMUS_RECEIPT_ID" amygdala-memory \
      "$(jq -c '{label,intensity}' <<< "$ENTRY")"
  fi
  if [ "$SALIENCE_HIT" = "1" ]; then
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
            --payload "$(jq -cn --arg type "$EMOTION" '{type: $type, pattern: "salience_tag"}')" \
            >/dev/null 2>&1 || true
    fi
    echo "🔖 Salience tag: $EMOTION ($SALIENCE ≥ 0.6)"
  fi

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
echo "Dimensions: valence (-1..1), arousal, connection, curiosity, energy (0..1)"
exit 2
