#!/bin/bash
# subconscious.sh — snapshot the subconscious into memory/subconscious.json.
# Read-only w.r.t. every other organ; atomic write. Daemon job subconscious.
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$SCRIPT_DIR/subconscious.py" snapshot
