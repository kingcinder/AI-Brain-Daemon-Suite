#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
mkdir -p "$WORKSPACE/run"
exec 201>"$WORKSPACE/run/mnemonic-claustrum-recall.lock"
flock 201
exec python3 "$(cd "$(dirname "$0")/../.." && pwd)/mnemonic-membrane/scripts/recall_response.py" --workspace "$WORKSPACE" claustrum "$@"
