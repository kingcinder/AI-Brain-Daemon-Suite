#!/bin/bash
# Womb gestation sweep — the organ's pipeline.
# Runs one womb round: placenta pass, freeze-integrity pass,
# readiness pass, overdue pass, conservation check; every event
# lands in memory/womb-ledger.jsonl with provenance and the
# conservation identity is printed and stored in womb-state.json.
# Usage: gestation-sweep.sh [--no-spawn]   (flag accepted, ignored —
# the sweep never spawns; it is a single deterministic pass)
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
python3 "$SCRIPT_DIR/gestation-sweep.py"
# Sync the state face after each sweep
WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/sync-state.sh" 2>/dev/null || true
