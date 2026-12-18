#!/bin/bash
# weekly-reflection.sh — hippocampus weekly reflection gate.
#
# Companion to weekly-consolidation.sh (Dyther decision #8, 2026-11-08).
# Day-gating lives in the scheduler, not here: since Stage 4 (2026-11-10)
# this script is invoked only by the goal-owned Sunday cron
# hippocampus-weekly-reflection (03:56 Pacific), an hour after
# consolidation, so reflection reads the consolidated week. The old
# in-script Sunday self-gate was removed 2026-11-13 (Stage 4 gate push) —
# the script enqueues whenever it is invoked.

set -u

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
export WORKSPACE

OC_BIN="$(command -v openclaw 2>/dev/null || echo "$HOME/.local/bin/openclaw")"

# Helm queue auth (docs/helm-queue-auth.md): load the 0600 token file into
# HELM_QUEUE_TOKEN; bootstrap it via the exempt health verb if absent.
if [ -z "${HELM_QUEUE_TOKEN:-}" ]; then
  _helm_ws="$WORKSPACE"
  if [ ! -f "$_helm_ws/memory/.helm-token" ]; then
    WORKSPACE="$_helm_ws" BRAIN_WORKSPACE="$_helm_ws" "$OC_BIN" health >/dev/null 2>&1 || true
  fi
  if [ -f "$_helm_ws/memory/.helm-token" ]; then
    HELM_QUEUE_TOKEN="$(cat "$_helm_ws/memory/.helm-token" 2>/dev/null || true)"
    export HELM_QUEUE_TOKEN
  fi
  unset _helm_ws
fi
if [ ! -x "$OC_BIN" ]; then
  echo "weekly-reflection: openclaw shim not found — cannot enqueue" >&2
  exit 1
fi

"$OC_BIN" sessions:spawn --label hippocampus_weekly_reflection --task "Run hippocampus WEEKLY REFLECTION (Sunday, after consolidation): 1. Read this week's consolidated memories and daily notes in $WORKSPACE/memory 2. Follow skills/hippocampus-memory/prompts/self-reflect.md and prompts/weekly-reflection-event.md: find patterns, themes, growth edges, unresolved loops across the week 3. Note where the week's record disagrees with long-term memory and flag it explicitly rather than smoothing it over 4. Write the reflection into the weekly section of the core memory file 5. Report the three sharpest observations"
