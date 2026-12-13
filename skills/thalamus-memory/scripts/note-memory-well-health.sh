#!/usr/bin/env bash
set -euo pipefail
: "${WORKSPACE:?WORKSPACE required}"
export WORKSPACE
mkdir -p "$WORKSPACE/run"
exec 200>"$WORKSPACE/run/memory-well-thalamus.lock"
flock 200
exec python3 "$(cd "$(dirname "$0")" && pwd)/note-memory-well-health.py"
