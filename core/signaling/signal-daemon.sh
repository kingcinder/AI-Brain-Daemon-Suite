#!/bin/bash
# signal-daemon.sh — Background dispatcher for the brain's signal bus.
#
# Watches brain-signals.jsonl for new events, routes each through the thalamus
# attention gate, and dispatches to target skills. Runs as a lightweight poll
# loop (every 30s) — the deep-brain-kernel already has the heavy scheduling;
# this is a dedicated signal processor.
#
# Usage:
#   signal-daemon.sh [--once]   # --once: process once and exit (for cron/direct jobs)
#
# Scheduled by deep-brain-kernel as a direct job every 2 minutes.

set -euo pipefail

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ONCE=false
[[ "${1:-}" = "--once" ]] && ONCE=true

CHECKPOINT_DIR="$WORKSPACE/memory/.signal-checkpoints"
mkdir -p "$CHECKPOINT_DIR"

process_signals() {
    # Both schedulers use the gate's lock, receipts and cursor. Never
    # dispatch around an unavailable gate or rescore via a second cursor.
    local gate="$WORKSPACE/skills/thalamus-memory/scripts/gate.sh"
    if [[ ! -f "$gate" ]]; then
        gate="$SCRIPT_DIR/../../skills/thalamus-memory/scripts/gate.sh"
    fi
    WORKSPACE="$WORKSPACE" bash "$gate" --process
    # Retain the old numeric checkpoint as a diagnostic for existing readers.
    local tmp
    tmp=$(mktemp "$CHECKPOINT_DIR/.signal-daemon.XXXXXX")
    head -1 "$CHECKPOINT_DIR/thalamus-gate" > "$tmp"
    mv -- "$tmp" "$CHECKPOINT_DIR/signal-daemon"
}

process_signals

if [[ "$ONCE" = false ]]; then
    # Continuous mode (for standalone daemon invocation, not typical)
    while true; do
        sleep 30
        process_signals
    done
fi

exit 0
