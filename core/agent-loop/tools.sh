#!/bin/bash
# tools.sh — Allowlisted tool registry for the internal agentic loop.
#
# The agent loop (agent-loop.sh) can ONLY execute tools declared here. This
# is a fixed, curated allowlist of suite operations — Atlas proposes a
# tool name + JSON args, the registry maps name → a fixed command with
# jq-extracted arguments. Nothing is ever eval'd; an unknown tool name is a
# rejected call, never an arbitrary command.
#
# USAGE (source this from the loop driver):
#   agent_tool_run <name> '<json-args>'
#     → executes the tool, prints its output to stdout, exit 0 on success
#       (output is captured/truncated by the caller)
#   agent_tool_list
#     → prints the tool descriptions for the system prompt
#   agent_tool_reject <name> '<reason>'
#     → prints a tool-error payload (used for unknown/blocked tools)
#
# ENV: WORKSPACE, AGENT_ROOT (suite root — resolved by the caller)

set -euo pipefail

# Canonical workspace chain (split-brain fix): BRAIN_WORKSPACE > WORKSPACE > default.
# Without this, unset WORKSPACE silently read /memory/... and returned empty.
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE

# Documented allowlist of tools the agent loop may expose (consumed by
# callers/evals via this constant; shellcheck can't see the cross-file use).
# shellcheck disable=SC2034
AGENT_TOOL_NAMES="get_goals get_lessons get_conflict_state get_heartbeat get_verification_report list_memory_state record_goal_outcome run_suite_script read_working_memory write_working_memory get_metacognition get_emotional_state get_social_context"

# Stored-state numerics are data, never code: validate before any
# interpreter/JSON use; invalid reads fall back to 0 (fail closed).
_is_num() { [[ ${1:-} =~ ^-?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][-+]?[0-9]+)?$ ]]; }
_num_or_zero() { if _is_num "${1:-}"; then printf '%s' "$1"; else printf '0'; fi; }

agent_tool_descriptions() {
  cat << 'TOOLS'
IMPORTANT: There is NO bash, shell, or command-line access. You cannot run arbitrary commands. Use ONLY these tools:

- get_goals                args: {}            List active PFC goals (description, priority, status)
- get_lessons              args: {}            Retrieve resolved error-pattern lessons from acc-error memory
- get_conflict_state       args: {}            Read anterior-cingulate conflict load + active conflicts
- get_heartbeat            args: {}            Read daemon heartbeat state (last beat, beat count, chosen action)
- get_verification_report  args: {}            Most recent verification sweep: totals + failing modules
- list_memory_state        args: {}            List memory/*.json state files with sizes (what exists)
- record_goal_outcome      args: {"goal":"<desc>","outcome":"success|failure"}  Record a goal outcome to PFC state
- run_suite_script         args: {"script":"<name>.sh","args":["--flag","value"]}  Run a suite script by NAME (e.g. "encode-pipeline.sh", "sync-state.sh"). The tool auto-discovers the full path under skills/*/scripts/. Just pass the script filename, not the full path.
- read_working_memory      args: {}            Read the working-memory scratch pad (cross-call reasoning context within a task)
- write_working_memory     args: {"content":"<text>"}  Write/update the working-memory scratch pad (persists across tool calls within a task)
- get_metacognition        args: {}            Assess current reasoning confidence based on conflict load, executive load, and recent errors
- get_emotional_state      args: {}            Read interoceptive state: gut signal, cognitive load, friction, self-coherence from insula
- get_social_context       args: {}            Read social relationship summaries: trust levels, recent interactions, communication style

Rules: call at most one tool per turn. Never invent tools. Never use "bash" or "shell" — those are not tools. Finish with an {"answer":...} only when the task is done.
TOOLS
}

agent_tool_run() {
  local name="$1" args="$2"
  local jq_extract
  case "$name" in
    get_goals)
      if [ -f "${WORKSPACE:-}/memory/pfc-state.json" ]; then
        jq -c '{active: [.goals[]? | select(.status=="active") | {description, priority, status}]}' "$WORKSPACE/memory/pfc-state.json" 2>/dev/null \
          || echo '{"error":"pfc-state unreadable"}'
      else
        echo '{"goals":[],"note":"no pfc-state.json yet"}'
      fi
      ;;
    get_lessons)
      if [ -x "$AGENT_ROOT/skills/acc-error-memory/scripts/get-lessons.sh" ]; then
        WORKSPACE="${WORKSPACE:-}" bash "$AGENT_ROOT/skills/acc-error-memory/scripts/get-lessons.sh" --json 2>/dev/null \
          || echo '{"lessons":[],"note":"no lessons yet"}'
      else
        echo '{"lessons":[],"note":"get-lessons.sh not found"}'
      fi
      ;;
    get_conflict_state)
      if [ -f "${WORKSPACE:-}/memory/conflict-state.json" ]; then
        jq -c '{conflictLoad, active: (.activeConflicts | length), flags: (.attentionFlags | length)}' "$WORKSPACE/memory/conflict-state.json" 2>/dev/null \
          || echo '{"error":"conflict-state unreadable"}'
      else
        echo '{"conflictLoad":0,"active":0,"flags":0,"note":"no conflict-state.json yet"}'
      fi
      ;;
    get_heartbeat)
      if [ -f "${WORKSPACE:-}/memory/heartbeat-state.json" ]; then
        jq -c '{lastBeat, beatCount, lastChosenAction, lastChosenAt}' "$WORKSPACE/memory/heartbeat-state.json" 2>/dev/null \
          || echo '{"error":"heartbeat-state unreadable"}'
      else
        echo '{"heartbeat":"none"}'
      fi
      ;;
    get_verification_report)
      local report="${WORKSPACE:-}/memory/verification-report.jsonl"
      if [ -f "$report" ]; then
        tail -1 "$report" 2>/dev/null | jq -c '{ts, filter, totals, failures}' 2>/dev/null \
          || echo '{"note":"no sweep recorded yet"}'
      else
        echo '{"note":"no verification report yet"}'
      fi
      ;;
    list_memory_state)
      if [ -d "${WORKSPACE:-}/memory" ]; then
        find "$WORKSPACE/memory" -maxdepth 1 -name '*.json' -printf '%f %s bytes\n' 2>/dev/null | sort || true
      else
        echo '{"note":"no memory dir yet"}'
      fi
      ;;
    record_goal_outcome)
      # args: {"goal":"<desc>","outcome":"success|failure"}
      jq_extract=$(printf '%s' "$args" | jq -r '{goal: (.goal // ""), outcome: (.outcome // "success")}' 2>/dev/null) || {
        echo '{"error":"bad args"}'; return 0; }
      local goal outcome
      goal=$(printf '%s' "$jq_extract" | jq -r '.goal')
      outcome=$(printf '%s' "$jq_extract" | jq -r '.outcome')
      if [ -z "$goal" ] || { [ "$outcome" != "success" ] && [ "$outcome" != "failure" ]; }; then
        echo '{"error":"record_goal_outcome requires goal + outcome in {success,failure}"}'
        return 0
      fi
      if [ -x "$AGENT_ROOT/core/executive/record-goal-outcome.sh" ]; then
        # The recorder's CLI contract is: outcome --goal-description <desc>
        # --outcome success|failure. The old --goal/--outcome shape made the
        # tool fail on every call (usage exit).
        WORKSPACE="${WORKSPACE:-}" bash "$AGENT_ROOT/core/executive/record-goal-outcome.sh" \
          outcome --goal-description "$goal" --outcome "$outcome" 2>/dev/null && echo "{\"recorded\":\"$outcome\",\"goal\":$(printf '%s' "$goal" | jq -Rs .)}" \
          || echo '{"error":"record-goal-outcome failed"}'
      else
        echo '{"error":"record-goal-outcome.sh not found"}'
      fi
      ;;
    run_suite_script)
      # args: {"script":"skills/<skill>/scripts/<name>.sh", "args":["--flag","value"]}
      # Security: only scripts under skills/*/scripts/ with basenames in the allowlist.
      local script_path script_args
      script_path=$(printf '%s' "$args" | jq -r '.script // ""' 2>/dev/null || echo "")
      [ -z "$script_path" ] && { echo '{"tool_error":"run_suite_script","reason":"script path required"}'; return 0; }

      # Reject path traversal
      case "$script_path" in
        *..*|*//*) echo '{"tool_error":"run_suite_script","reason":"invalid path"}'; return 0 ;;
      esac

      # Resolve relative to WORKSPACE if not absolute
      local resolved ws
      ws="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
      if [[ "$script_path" = /* ]]; then
        resolved="$script_path"
      elif [[ "$script_path" == */* ]]; then
        resolved="$ws/$script_path"
      else
        # Bare name (e.g. "encode-pipeline.sh") — search skills/*/scripts/
        resolved=$(find "$ws/skills" -path "*/scripts/$script_path" -type f -print -quit 2>/dev/null)
        if [ -z "$resolved" ]; then
          echo "{\"tool_error\":\"run_suite_script\",\"reason\":\"script '$script_path' not found under skills/*/scripts/\"}"; return 0
        fi
      fi

      # Must live under skills/*/scripts/ (deployed workspace layout)
      if [[ "$resolved" != */skills/*/scripts/* ]]; then
        echo '{"tool_error":"run_suite_script","reason":"path must be under skills/<skill>/scripts/"}'; return 0
      fi

      # Allowlist check on basename
      local bname
      bname=$(basename "$resolved")
      case "$bname" in
        encode-pipeline.sh|preprocess-*.sh|sync-state.sh|sync-core.sh|update-watermark.sh|update-state.sh|consolidate.sh|reflect.sh|summarize-pending.sh|log-event.sh|load-*.sh|analyze-day.sh|refine.sh) ;;
        *) echo "{\"tool_error\":\"run_suite_script\",\"reason\":\"script '$bname' not in allowlist\"}"; return 0 ;;
      esac

      if [ ! -f "$resolved" ]; then
        echo "{\"tool_error\":\"run_suite_script\",\"reason\":\"script not found: $bname\"}"; return 0
      fi
      if [ ! -x "$resolved" ]; then
        echo "{\"tool_error\":\"run_suite_script\",\"reason\":\"script not executable: $bname\"}"; return 0
      fi

      # Build args array from JSON (safely: only alphanumeric, dashes, dots, slashes, equals, colons — no shell injection)
      local -a script_args=()
      local argval
      while IFS= read -r argval; do
        [[ -z "$argval" ]] && continue
        # Validate: only safe characters (no spaces, no quotes, no shell metacharacters)
        if [[ "$argval" =~ ^[A-Za-z0-9_./=:-]+$ ]]; then
          script_args+=("$argval")
        fi
      done < <(printf '%s' "$args" | jq -r '.args[]? // empty' 2>/dev/null)

      # Execute: capture output, return as JSON result
      local output
      output=$(WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}" bash "$resolved" "${script_args[@]}" 2>&1 | head -c 2000) || {
        echo "{\"tool_error\":\"run_suite_script\",\"reason\":\"exit code $?\"}"
        return 0
      }
      printf '{"result":%s}' "$(printf '%s' "$output" | jq -Rs . 2>/dev/null || echo '"output captured"')"
      ;;
    read_working_memory)
      local wm="${WORKSPACE:-}/memory/working-memory.json"
      if [ -f "$wm" ]; then
        cat "$wm" 2>/dev/null || echo '{"content":"","note":"read failed"}'
      else
        echo '{"content":"","note":"no working memory yet"}'
      fi
      ;;
    write_working_memory)
      local content
      content=$(printf '%s' "$args" | jq -r '.content // ""' 2>/dev/null || echo "")
      if [ -z "$content" ]; then
        echo '{"error":"write_working_memory requires content field"}'
        return 0
      fi
      local wm="${WORKSPACE:-}/memory/working-memory.json"
      mkdir -p "$(dirname "$wm")"
      printf '{"content":%s,"updatedAt":"%s"}' \
        "$(printf '%s' "$content" | jq -Rs . 2>/dev/null || echo '""')" \
        "$(date -u +'%Y-%m-%dT%H:%M:%SZ')" > "$wm" && echo '{"written":true}' \
        || echo '{"error":"write failed"}'
      ;;
    get_metacognition)
      # Synthesize reasoning confidence from conflict load, executive load,
      # and recent error rate — the ACC's conflict-monitoring + PFC load
      local conflict_load=0 exec_e=0 recent_errors=0 recent_total=0
      if [ -f "${WORKSPACE:-}/memory/conflict-state.json" ]; then
        conflict_load=$(jq -r '.conflictLoad // 0' "${WORKSPACE:-}/memory/conflict-state.json" 2>/dev/null || echo 0)
      fi
      if [ -f "${WORKSPACE:-}/memory/executive-load.json" ]; then
        exec_e=$(jq -r '.E // 0' "${WORKSPACE:-}/memory/executive-load.json" 2>/dev/null || echo 0)
      fi
      if [ -f "${WORKSPACE:-}/memory/deep-brain-kernel-state.json" ]; then
        recent_errors=$(jq -r '[.jobStats[]?.consecutive_failures // 0] | add // 0' "${WORKSPACE:-}/memory/deep-brain-kernel-state.json" 2>/dev/null || echo 0)
        recent_total=$(jq -r '[.jobStats[]? | (.success // 0) + (.failure // 0)] | add // 0' "${WORKSPACE:-}/memory/deep-brain-kernel-state.json" 2>/dev/null || echo 0)
      fi
      conflict_load=$(_num_or_zero "$conflict_load")
      exec_e=$(_num_or_zero "$exec_e")
      recent_errors=$(_num_or_zero "$recent_errors")
      recent_total=$(_num_or_zero "$recent_total")
      # Confidence: high when conflict low, load moderate, errors rare.
      # Values pass via argv, never spliced into the program text.
      local confidence
      confidence=$(python3 -c '
import math, sys
cl, el, er, et_raw = (float(v) for v in sys.argv[1:5])
et = et_raw if et_raw > 0 else 1.0
raw = 1.0 - (cl * 0.3) - (el * 0.2) - ((er / et) * 0.5)
print(max(0.0, min(1.0, round(raw, 3))) if math.isfinite(raw) else 0.5)
' "$conflict_load" "$exec_e" "$recent_errors" "$recent_total" 2>/dev/null || echo "0.5")
      printf '{"confidence":%s,"conflictLoad":%s,"executiveLoad":%s,"recentErrors":%s,"note":"synthesized from ACC conflict + PFC load + error history"}' \
        "$confidence" "$conflict_load" "$exec_e" "$recent_errors"
      ;;
    get_emotional_state)
      # Read insula interoceptive state — the body-prediction-error signal
      if [ -f "${WORKSPACE:-}/memory/interoceptive-state.json" ]; then
        jq -c '{gutSignal: (.gutSignal // 0), cognitiveLoad: (.cognitiveLoad // 0), friction: (.friction // 0), selfCoherence: (.selfCoherence // 0), channels: (.channels // {})}' \
          "${WORKSPACE:-}/memory/interoceptive-state.json" 2>/dev/null \
          || echo '{"error":"interoceptive-state unreadable"}'
      else
        echo '{"gutSignal":0,"cognitiveLoad":0,"friction":0,"selfCoherence":0,"note":"no interoceptive state yet"}'
      fi
      ;;
    get_social_context)
      # Read social-memory relationship summaries — trust, interaction recency
      local soc="${WORKSPACE:-}/memory/social-relationships.json"
      if [ -f "$soc" ]; then
        jq -c '{relationships: [.relationships[]? | {name: (.name // .id // "unknown"), trust: (.trust // 0.5), lastInteraction: (.lastInteraction // .lastContactedAt // "never"), frequency: (.interactionFrequency // .frequency // "unknown")}] | .[0:5]}' \
          "$soc" 2>/dev/null \
          || echo '{"error":"social-relationships unreadable"}'
      else
        echo '{"relationships":[],"note":"no social relationships yet"}'
      fi
      ;;
    *)
      agent_tool_reject "$name" "unknown tool"
      return 0
      ;;
  esac
}

agent_tool_reject() {
  local name="$1" reason="$2"
  printf '{"tool_error":"%s","reason":"%s"}' "$name" "$reason"
}
