#!/bin/bash
# thought-append.sh — record a thought through the harness (operator entry).
# Usage: thought-append.sh "<thought>" ["<decision>"] [salience 0-1] [organs csv]
# Delegates to the heart-window organ; resolves it beside this script's tree
# or under $WORKSPACE/skills, so a copy in ~/.atlas-brain/bin still works.
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
for candidate in \
  "$SCRIPT_DIR/../skills/heart-window/scripts/thought-append.sh" \
  "$WORKSPACE/skills/heart-window/scripts/thought-append.sh"; do
  if [ -f "$candidate" ]; then
    exec bash "$candidate" "$@"
  fi
done
echo "thought-append: heart-window organ not found (looked beside $SCRIPT_DIR and under $WORKSPACE/skills)" >&2
exit 1
