#!/bin/bash
# Hypothalamus regulation pass — the organ's pipeline.
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
export WORKSPACE
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
python3 "$SCRIPT_DIR/regulate.py"
WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/sync-state.sh" 2>/dev/null || true
