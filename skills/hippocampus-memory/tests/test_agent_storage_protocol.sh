#!/usr/bin/env bash
set -eu

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
SKILL="$ROOT/skills/hippocampus-memory"
PROMPT="$SKILL/agents/hippocampus-agent.md"
ARCH="$SKILL/ARCHITECTURE.md"
UPGRADE="$SKILL/CONFIG-UPGRADE.md"
INSTALL="$SKILL/install.sh"

grep -Fq 'summarize-pending.sh --commit' "$PROMPT"
grep -Fq 'Never edit `memory/index.json`' "$PROMPT"
grep -Fq 'transaction' "$ARCH"
grep -Fq 'This is a historical design note, not an activation guide.' "$UPGRADE"
grep -Fq 'summarize-pending.sh --commit' "$INSTALL"
grep -Fq 'supplied token' "$INSTALL"
grep -Fq 'every returned source ID exactly once' "$INSTALL"

if grep -Fq 'cat ~/.openclaw/workspace/memory/pending-memories.json' "$INSTALL"; then
  echo 'Hippocampus installer still directs scheduled agents to read the raw pending queue' >&2
  exit 1
fi

if grep -Eiq 'Update memory/index\.json with proper|Save updated `?memory/index\.json|After processing, just update the files|Output: Updated index\.json' \
    "$PROMPT" "$ARCH" "$UPGRADE"; then
  echo 'Hippocampus agent instructions still request direct index writes' >&2
  exit 1
fi

echo 'PASS: Hippocampus agent and scheduled prompt use the claim/commit storage API'
