#!/usr/bin/env bash
# install.sh — Set up subconscious
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$WORKSPACE/memory/dashboard-fragments"
chmod +x "$SKILL_DIR"/scripts/*.sh 2>/dev/null || true
"$SKILL_DIR/scripts/subconscious.sh" 2>/dev/null || true
"$SKILL_DIR/scripts/generate-dashboard.sh" 2>/dev/null || true
echo "subconscious installed"
