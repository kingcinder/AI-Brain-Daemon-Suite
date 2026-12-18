#!/bin/bash
# weekly-consolidation.sh — hippocampus weekly consolidation gate.
#
# Dyther decision #8 (2026-11-08): the weekly consolidation/reflection jobs
# were never scheduled in the bash lineage; they are scheduled now, Pacific
# basis, Sundays — consolidation 02:44, reflection 03:56 (see HELM.md).
# Day-gating lives in the scheduler, not here: since Stage 4 (2026-11-10)
# this script is invoked only by the goal-owned Sunday cron
# hippocampus-weekly-consolidation (02:44 Pacific), and brain-daemon.sh
# gained a days field on 2026-11-12. The old in-script Sunday self-gate
# was removed 2026-11-13 (Stage 4 gate push) — the script now enqueues
# the real (agent) consolidation work onto Atlas's helm queue via the
# openclaw shim whenever it is invoked.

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
  echo "weekly-consolidation: openclaw shim not found — cannot enqueue" >&2
  exit 1
fi

"$OC_BIN" sessions:spawn --label hippocampus_weekly_consolidation --task "Run hippocampus WEEKLY CONSOLIDATION (Sunday): 1. Read this week's daily notes and memory/index.json in $WORKSPACE/memory 2. Follow skills/hippocampus-memory/prompts/consolidation-guide.md: pattern separation across the week, merge duplicates, strengthen repeated themes, decay stale one-offs per the guide 3. Check emotional-signals from amygdala-memory and preserve high-charge memories verbatim 4. Run python3 skills/hippocampus-memory/scripts/index_store.py snapshot. Submit only validated importance changes via adjust as documented in SKILL.md. Report proposed merges for review. Never rewrite the index 5. Sync state: $WORKSPACE/skills/hippocampus-memory/scripts/sync-core.sh 6. Report what was consolidated, merged, and decayed"
