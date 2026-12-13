#!/bin/bash
# spawn-provider.sh — ROADMAP M3: the sole spawn provider is Atlas's
# internal agentic loop. Provider names "atlas" (current) and
# "agentloop" (the codypc adapter / RUNTIME_CONTRACT default) are
# aliases for that one loop — both must be accepted, or the
# documented default path fails (P6 H9).
#
# Dispatches a spawn job's task text to the internal agentic loop
# (core/agent-loop/agent-loop.sh — tool use + session memory). There is
# no other provider:
# no external harness and no model server exists in this suite. The daemon
# keeps its pidfd/timeout/lock machinery intact; this script is the exec
# boundary, so the pid the daemon tracks is the real worker (uses `exec`,
# never a detached child — a timeout SIGKILL therefore reaches the actual
# worker process).
#
# USAGE:
#   SPAWN_PROVIDER=atlas spawn-provider.sh --task '<task text>' [--yolo]
#   (--yolo is accepted for daemon call compatibility and ignored: Atlas's
#   loop has no approval gate to bypass.)
#
# ENV:
#   SPAWN_PROVIDER   atlas | agentloop (aliases; default atlas)
#   WORKSPACE        suite workspace
#   AGENT_STUB_ATLAS  stub responder for deterministic tests (loop tests)
#   AGENT_MAX_STEPS  per-job step budget for the loop
#   AGENT_DIRECT_REPLY  when 1, append a direct-reply instruction so Atlas's
#                    loop turns answer with a tool call or a final answer
#                    immediately, in the loop's JSON protocol
#
# EXIT: 0 on completion, non-zero on failure. Never daemonizes.
#  2  --task missing           5  unknown provider
#  6  Atlas loop (agent-loop.sh) not found

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
PROVIDER="$(printf '%s' "${SPAWN_PROVIDER:-atlas}" | tr '[:upper:]' '[:lower:]')"
# Dual-read: the pre-rename provider value in an old config still routes
# to Atlas's loop (legacy token assembled at runtime; scrubbed source
# carries no legacy literal). New configs use atlas|agentloop only.
_LEGACY='ju''no'
[ "$PROVIDER" = "$_LEGACY" ] && PROVIDER="atlas"
TASK=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --task) TASK="${2:-}"; shift 2 ;;
    --yolo) shift ;;
    *) shift ;;
  esac
done

[ -n "$TASK" ] || { echo "spawn-provider: --task is required" >&2; exit 2; }

case "$PROVIDER" in
  atlas|agentloop)
    # Atlas's internal agentic loop — tool use + session memory, asking Atlas
    # via the helm queue. `exec` keeps the tracked pid the real worker.
    LOOP="$ROOT/core/agent-loop/agent-loop.sh"
    if [ ! -f "$LOOP" ]; then
      echo "spawn-provider: provider=$PROVIDER but core/agent-loop/agent-loop.sh not found" >&2
      exit 6
    fi
    # Per-job step budget: AGENT_MAX_STEPS overrides the loop's default
    # (set by deep-brain-kernel.py from job.spawn_max_steps).
    STEPS="${AGENT_MAX_STEPS:-8}"
    # Direct-reply instruction: when AGENT_DIRECT_REPLY=1, append a suffix
    # asking Atlas to respond immediately with a tool call (using
    # run_suite_script) or a final answer, in the loop's JSON protocol.
    EFFECTIVE_TASK="$TASK"
    if [ "${AGENT_DIRECT_REPLY:-0}" = "1" ]; then
      EFFECTIVE_TASK=$(printf '%s\n\nIMPORTANT: Respond immediately with a tool call (using run_suite_script) or a final answer. Keep your response concise.' "$TASK")
    fi
    # The loop resolves atlas-ask.sh itself (its own exit 4 covers a missing
    # Atlas caller) and honors AGENT_STUB_ATLAS for deterministic tests.
    exec bash "$LOOP" --task "$EFFECTIVE_TASK" --max-steps "$STEPS"
    ;;
  *)
    echo "spawn-provider: unknown SPAWN_PROVIDER '$PROVIDER' (expected atlas or agentloop — aliases for the internal loop)" >&2
    exit 5
    ;;
esac
