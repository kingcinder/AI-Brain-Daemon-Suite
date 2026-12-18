#!/bin/bash
# Womb: Load state (reader)
# Shows gestation state and stamps lastConsultedAt.

set -e

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/womb-state.json"
STATE_MD="$WORKSPACE/WOMB_STATE.md"

if [ ! -f "$STATE_FILE" ]; then
    echo "🤰 Womb: No state file yet (fresh start)"
    exit 0
fi

if [ ! -f "$STATE_MD" ]; then
    echo "🤰 Womb: State exists but no WOMB_STATE.md — run sync-state.sh"
    exit 0
fi

echo "🤰 Womb State Loaded:"
echo ""
cat "$STATE_MD"

# Best-effort staleness tracking: record that this state was actually
# read, separate from lastUpdated (write path). Never blocks output.
{ jq --arg now "$(date -u +%Y-%m-%dT%H:%M:%SZ)" '.lastConsultedAt = $now' "$STATE_FILE" > "$STATE_FILE.tmp.$$" && mv "$STATE_FILE.tmp.$$" "$STATE_FILE"; } 2>/dev/null || true
