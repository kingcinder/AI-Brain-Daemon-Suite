#!/bin/bash
# heart-window.sh — snapshot the harness's heart into memory/heart.json.
# Read-only w.r.t. every other organ; atomic write. Daemon job heart_window.
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$SCRIPT_DIR/heart_window.py" snapshot
