#!/usr/bin/env bash
set -eu

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
SKILL="$ROOT/skills/hippocampus-memory"
PROMPT="$SKILL/agents/hippocampus-agent.md"
ARCH="$SKILL/ARCHITECTURE.md"
UPGRADE="$SKILL/CONFIG-UPGRADE.md"

grep -Fq 'summarize-pending.sh --commit' "$PROMPT"
grep -Fq 'Never edit `memory/index.json`' "$PROMPT"
grep -Fq 'transaction' "$ARCH"
grep -Fq 'This is a historical design note, not an activation guide.' "$UPGRADE"

if grep -Eiq 'Update memory/index\.json with proper|Save updated `?memory/index\.json|After processing, just update the files|Output: Updated index\.json' \
    "$PROMPT" "$ARCH" "$UPGRADE"; then
  echo 'Hippocampus agent instructions still request direct index writes' >&2
  exit 1
fi

echo 'PASS: Hippocampus agent uses the claim/commit storage API'
