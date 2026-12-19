#!/bin/bash
# thought-append.sh — record a thought through the harness.
# Usage: thought-append.sh "<thought>" ["<decision>"] [salience 0-1] [organs csv]
#        echo "<thought>" | thought-append.sh
# Atomic flock append to memory/thought-ledger.jsonl (size-capped rotation),
# then a best-effort heart.json refresh so the window shows it immediately.
# Schema: {timestamp, session, thought, decision, salience, organs}
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$SCRIPT_DIR/heart_window.py" append "$@"
