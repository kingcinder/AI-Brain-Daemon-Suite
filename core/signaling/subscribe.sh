#!/bin/bash
# subscribe.sh — Poll the signal bus for events matching a pattern since the
# last checkpoint. Used by skills and the thalamus to consume signals without
# directly coupling to other skills' scripts.
#
# Usage:
#   subscribe.sh --subscriber <module> [--type <filter>] [--signal <filter>]
#                [--since <timestamp>] [--max 50] [--advance]
#
# Outputs: newline-delimited JSON objects (one per matching signal).
# --advance: after printing, update the subscriber's watermark so the next
#            poll won't re-read the same events.
#
# Checkpoint files live at $WORKSPACE/memory/.signal-checkpoints/<subscriber>

set -euo pipefail

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
SIGNAL_LOG="$WORKSPACE/memory/brain-signals.jsonl"
CHECKPOINT_DIR="$WORKSPACE/memory/.signal-checkpoints"

SUBSCRIBER=""
FILTER_TYPE=""
FILTER_SIGNAL=""
SINCE=""
MAX=50
ADVANCE=false

while [[ $# -gt 0 ]]; do
    case "$1" in
        --subscriber) SUBSCRIBER="$2"; shift 2 ;;
        --type)       FILTER_TYPE="$2"; shift 2 ;;
        --signal)     FILTER_SIGNAL="$2"; shift 2 ;;
        --since)      SINCE="$2"; shift 2 ;;
        --max)        MAX="$2"; shift 2 ;;
        --advance)    ADVANCE=true; shift ;;
        *) shift ;;
    esac
done

if [[ -z "$SUBSCRIBER" ]]; then
    echo "subscribe.sh: --subscriber is required" >&2
    exit 1
fi

mkdir -p "$CHECKPOINT_DIR"
CHECKPOINT_FILE="$CHECKPOINT_DIR/$SUBSCRIBER"

[[ "$SUBSCRIBER" =~ ^[a-zA-Z0-9_-][a-zA-Z0-9_.-]*$ ]] || exit 2
BUS="$(dirname "$(readlink -f "$0")")/signal_bus.py"
exec python3 "$BUS" subscribe "$SIGNAL_LOG" "$CHECKPOINT_FILE" "$MAX" "$FILTER_TYPE" "$FILTER_SIGNAL" "$SINCE" "$ADVANCE"
