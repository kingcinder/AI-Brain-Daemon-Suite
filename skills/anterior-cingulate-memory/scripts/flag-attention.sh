#!/usr/bin/env bash
# scripts/flag-attention.sh — Add or remove attention flags for risky topics
#
# Usage:
#   ./flag-attention.sh --add "topic name" --reason "why it needs attention"
#   ./flag-attention.sh --remove "topic name"
#   ./flag-attention.sh --list

set -e

WORKSPACE="${WORKSPACE:-${OPENCLAW_WORKSPACE:-$HOME/.openclaw/workspace}}"
# Recall-only pathway; does not count as a new observation.
if [ "${1:-}" = "--recall" ]; then
    shift
    MEMBRANE="$(cd "$(dirname "$0")/../.." && pwd)/mnemonic-membrane/scripts/recall_response.py"
    mkdir -p "$WORKSPACE/run"
    exec 201>"$WORKSPACE/run/mnemonic-acc-recall.lock"
    flock 201
    exec python3 "$MEMBRANE" --workspace "$WORKSPACE" acc "$@"
fi

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE_FILE="$WORKSPACE/memory/conflict-state.json"
source "$SKILL_DIR/scripts/conflict-state-io.sh"

ACTION=""
TOPIC=""
REASON=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --add)    ACTION="add";    TOPIC="$2"; shift 2 ;;
    --remove) ACTION="remove"; TOPIC="$2"; shift 2 ;;
    --list)   ACTION="list";   shift ;;
    --reason) REASON="$2";     shift 2 ;;
    --help|-h)
      sed -n '2,8p' "$0" | sed 's/^# \?//'
      exit 0
      ;;
    *) echo "Unknown arg: $1" >&2; exit 1 ;;
  esac
done

[[ -z "$ACTION" ]] && ACTION="list"

if [[ ! -f "$STATE_FILE" ]]; then
  echo "ERROR: conflict-state.json not found. Run ./install.sh first." >&2; exit 1
fi

acc_lock_state || exit 1

ack_flag() {
    [[ -n "${THALAMUS_RECEIPT_ID:-}" ]] || return 0
    python3 "${THALAMUS_RECEIPT_HELPER:?}" ack "${THALAMUS_RECEIPT_DIR:?}" "$THALAMUS_RECEIPT_ID" anterior-cingulate-memory \
      "$(jq -nc --arg topic "$TOPIC_ESCAPED" --arg outcome "$1" '{topic:$topic,outcome:$outcome}')"
}

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

case "$ACTION" in
  list)
    COUNT=$(jq '.attentionFlags | length' "$STATE_FILE")
    if [[ "$COUNT" -eq 0 ]]; then
      echo "⚡ No attention flags set."
    else
      echo "⚡ Attention flags ($COUNT):"
      jq -r '.attentionFlags[] | "   📌 \(.topic)\n      \(.reason)"' "$STATE_FILE"
    fi
    ;;

  add)
    [[ -z "$TOPIC" ]] && { echo "ERROR: topic required with --add" >&2; exit 1; }

    TOPIC_ESCAPED=$(echo "$TOPIC" | sed 's/"/\\"/g')
    REASON_ESCAPED=$(echo "${REASON:-flagged for attention}" | sed 's/"/\\"/g')

    # Check if already flagged
    EXISTS=$(jq --arg t "$TOPIC_ESCAPED" '.attentionFlags[] | select(.topic == $t) // empty' "$STATE_FILE")
    if [[ -n "$EXISTS" ]]; then
      ack_flag already_present || exit 1
      echo "⚡ '$TOPIC' is already flagged for attention."
      exit 0
    fi

    UPDATED=$(jq \
      --arg topic "$TOPIC_ESCAPED" \
      --arg reason "$REASON_ESCAPED" \
      --arg now "$NOW" \
      '
      .attentionFlags += [{topic: $topic, reason: $reason, addedAt: $now}] |
      .lastUpdated = $now |
      .stats.totalAttentionFlags += 1
      ' "$STATE_FILE")

    acc_replace_state "$UPDATED" || exit 1
    ack_flag added || exit 1
    acc_unlock_state
    "$SKILL_DIR/scripts/sync-state.sh" --quiet
    echo "⚡ Flagged for attention: $TOPIC"
    [[ -n "$REASON" ]] && echo "   Reason: $REASON"
    ;;

  remove)
    [[ -z "$TOPIC" ]] && { echo "ERROR: topic required with --remove" >&2; exit 1; }

    TOPIC_ESCAPED=$(echo "$TOPIC" | sed 's/"/\\"/g')

    UPDATED=$(jq \
      --arg topic "$TOPIC_ESCAPED" \
      --arg now "$NOW" \
      '
      .attentionFlags = [.attentionFlags[] | select(.topic != $topic)] |
      .lastUpdated = $now
      ' "$STATE_FILE")

    acc_replace_state "$UPDATED" || exit 1
    acc_unlock_state
    "$SKILL_DIR/scripts/sync-state.sh" --quiet
    echo "⚡ Removed attention flag: $TOPIC"
    ;;
esac
