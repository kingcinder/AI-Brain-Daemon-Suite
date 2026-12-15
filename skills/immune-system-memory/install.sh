#!/usr/bin/env bash
# install.sh — Set up immune-system-memory
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$WORKSPACE/memory/dashboard-fragments"
chmod +x "$SKILL_DIR"/scripts/*.sh 2>/dev/null || true
"$SKILL_DIR/scripts/generate-dashboard.sh" 2>/dev/null || true
echo "immune-system-memory installed"
