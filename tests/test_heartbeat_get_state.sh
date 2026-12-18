#!/bin/bash
# Unit: heartbeat get-state reads heartbeat-state fields (human + --json).
# Declared in skills/heartbeat-memory/capability-manifest.json since the
# manifest was written, but the file itself was never created at the suite
# root — sibling modules (amygdala, pfc) ship the same-named test for their
# own get-state.sh. Created 2026-11-27 as a gate-repair defect-fix.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export WORKSPACE; WORKSPACE=$(mktemp -d)
trap 'case "$WORKSPACE" in /tmp/*|/private/tmp/*) rm -rf -- "$WORKSPACE";; *) echo "REFUSING rm -rf outside /tmp: $WORKSPACE" >&2;; esac' EXIT
mkdir -p "$WORKSPACE/memory"
cat > "$WORKSPACE/memory/heartbeat-state.json" << 'EOF'
{"beatCount":42,"lastBeat":"2026-11-27T00:00:00Z","lastChosenAction":"patrol","circadian":{"wakeHour":7,"sleepHour":23},"projects":[{"name":"a","status":"active"},{"name":"b","status":"paused"}],"actionHistory":[{"timestamp":"2026-11-27T00:00:00Z","action":"patrol","skipped":false,"note":"rounds done"}]}
EOF
OUT=$(WORKSPACE="$WORKSPACE" bash "$ROOT/skills/heartbeat-memory/scripts/get-state.sh")
echo "$OUT" | grep -q 'Beats so far:    42'
echo "$OUT" | grep -q 'Active projects: 1'
echo "$OUT" | grep -q 'patrol'
J=$(WORKSPACE="$WORKSPACE" bash "$ROOT/skills/heartbeat-memory/scripts/get-state.sh" --json)
echo "$J" | jq -e '.beatCount == 42 and .circadian.wakeHour == 7 and .circadian.sleepHour == 23' >/dev/null
# Missing state file is an error, never a silent empty read.
EMPTY_WS=$(mktemp -d)
mkdir -p "$EMPTY_WS/memory"
if WORKSPACE="$EMPTY_WS" bash "$ROOT/skills/heartbeat-memory/scripts/get-state.sh" >/dev/null 2>&1; then
  echo "FAIL: get-state should exit non-zero when heartbeat-state.json is absent" >&2
  case "$EMPTY_WS" in /tmp/*|/private/tmp/*) rm -rf -- "$EMPTY_WS";; *) echo "REFUSING rm -rf outside /tmp: $EMPTY_WS" >&2;; esac
  exit 1
fi
case "$EMPTY_WS" in /tmp/*|/private/tmp/*) rm -rf -- "$EMPTY_WS";; *) echo "REFUSING rm -rf outside /tmp: $EMPTY_WS" >&2;; esac
echo "PASS: heartbeat get-state"
