#!/bin/bash
# summarize-pending.sh — Memory summarization (Atlas's task, in her drain turn)
#
# Processes pending signals in BATCHES to avoid context overflow.
# Each run processes up to BATCH_SIZE signals, then re-runs if more remain.
#
# Usage: ./summarize-pending.sh [--batch-size N]
#
# Environment:
#   BATCH_SIZE - Signals per batch (default: 30)

set -e

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
export WORKSPACE
STORE="$(dirname "$0")/index_store.py"
if [[ "${1:-}" == "--commit" ]]; then
    exec python3 "$STORE" commit
fi
if [[ "${1:-}" == "--batch-size" ]]; then
    BATCH_SIZE="${2:?missing batch size}"
fi
batch=$(python3 "$STORE" claim --batch-size "${BATCH_SIZE:-30}")
printf '%s\n' "$batch"
if [[ "$(jq -r .status <<< "$batch")" == empty ]]; then exit 0; fi
cat << 'INSTRUCTIONS'
YOUR TASK: Create memory summaries from THIS BATCH of signals.
Use concise facts up to 80 characters. Start user facts with User and
agent facts with Agent. Skip routine chatter, code output and unanswered
questions. Never invent evidence, add sensitive material or change IDs.
Optional well_refs must be reference objects returned by well reference for
records you read and judged relevant. A reference does not prove a summary.
Pass exactly one JSON object on stdin to summarize-pending.sh --commit.
Use the supplied token and account for each source ID exactly once.
Example:
{"token":"<token>","summaries":[{"id":"mem_001","content":"User prefers local solutions","importance":0.7,"keywords":["local"]}],"skipped":["mem_002"]}
The command saves summaries and acknowledges only this batch. Never edit
the index or delete the queue directly. Retry the same commit if interrupted.
Repeat until empty, then run sync-core.sh.
INSTRUCTIONS
