#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
mkdir -p "$WORKSPACE/run"
exec 200>"$WORKSPACE/run/memory-well-thalamus.lock"
flock -w "${THALAMUS_LOCK_TIMEOUT:-10}" 200 || { echo "note-memory-well-health.sh: timed out waiting for lock" >&2; exit 75; }
exec python3 "$(cd "$(dirname "$0")" && pwd)/note-memory-well-health.py"
