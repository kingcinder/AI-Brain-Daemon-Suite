#!/bin/bash
# juno-ask.sh — Ask Juno directly, through the helm queue.
#
# CANONICAL COPY (fix run #3, 2026-11-28, F-4): this is the single source
# of truth. prefrontal-cortex-memory/scripts/juno-ask.sh is a symlink to
# this file — edit here, never there, or the copies drift again.
#
# Juno herself is the reasoning backend of this suite. There is no model
# server on this host and none may be started (the model-serving moratorium
# is standing); this script enqueues the request for a Juno agent turn via
# the openclaw shim (juno:enqueue), Juno answers through the results
# channel (drain:respond), and this script prints her response.
#
# USAGE:
#   juno-ask.sh --system '<system prompt>' --user '<user prompt>' [options]
#   echo '<system prompt>' | juno-ask.sh --system-stdin --user '<user prompt>' [options]
#   juno-ask.sh --system-file <path> --user-file <path> [options]
#
# OPTIONS:
#   --system <text>      System prompt
#   --system-stdin       Read the system prompt from stdin instead (must be
#                        passed explicitly — stdin is never auto-detected)
#   --system-file <path> Read the system prompt from a file. Preferred for
#                        large prompts: a single argv string is capped at
#                        128 KiB (MAX_SINGLE_ARG_STRLEN) and exec fails with
#                        "Argument list too long" past it (S1 fix 2026-12-03).
#   --user <text>        User prompt (required, or --user-file)
#   --user-file <path>   Read the user prompt from a file (see --system-file)
#   --timeout <secs>     Total attempt budget: enqueue, deferred registration,
#                        result waits and polling pauses. Default: $JUNO_TIMEOUT or 60
#   --retries <n>        Re-enqueue after a known-ID no-answer outcome. Each
#                        attempt gets a fresh budget; explicit retries provide
#                        at-least-once behavior and can duplicate queued work.
#                        Default: $JUNO_RETRIES or 0
#   --json               Ask Juno for JSON-mode output. Callers must still
#                        validate the response, never trust it blindly.
#
# OUTPUT: Juno's response text on stdout. Exit code 0 on success, non-zero
# if no answer arrived within the bound — callers MUST handle a non-zero
# exit and fall back to a non-Juno path. This script never assumes Juno
# will answer within the wait.
#
# ENV OVERRIDES: JUNO_TIMEOUT, JUNO_RETRIES, JUNO_QUEUE_WAIT (alias of the
# wait bound), JUNO_LABEL

set -u

TIMEOUT="${JUNO_TIMEOUT:-${JUNO_QUEUE_WAIT:-60}}"
RETRIES="${JUNO_RETRIES:-0}"
SYSTEM_PROMPT=""
USER_PROMPT=""
SYSTEM_FILE=""
USER_FILE=""
JSON_MODE=false
READ_SYSTEM_FROM_STDIN=false

while [[ $# -gt 0 ]]; do
  case $1 in
    --system) SYSTEM_PROMPT="$2"; shift 2 ;;
    --system-stdin) READ_SYSTEM_FROM_STDIN=true; shift ;;
    --system-file) SYSTEM_FILE="$2"; shift 2 ;;
    --user) USER_PROMPT="$2"; shift 2 ;;
    --user-file) USER_FILE="$2"; shift 2 ;;
    --timeout)
      if [[ $# -lt 2 ]]; then echo "❌ juno-ask.sh: --timeout requires positive integer seconds" >&2; exit 2; fi
      TIMEOUT="$2"; shift 2 ;;
    --retries)
      if [[ $# -lt 2 ]]; then echo "❌ juno-ask.sh: --retries requires a non-negative integer" >&2; exit 2; fi
      RETRIES="$2"; shift 2 ;;
    --json) JSON_MODE=true; shift ;;
    *) shift ;;
  esac
done

# Validate timers before reading stdin or contacting the queue. Canonicalize
# decimal input so Bash arithmetic never interprets leading zeroes as octal.
if [[ ! "$TIMEOUT" =~ ^[0-9]+$ ]] || [[ ! "$RETRIES" =~ ^[0-9]+$ ]]; then
  echo "❌ juno-ask.sh: timeout must be positive integer seconds and retries a non-negative integer" >&2
  exit 2
fi
VALIDATED_LIMITS=$(python3 -c '
import math, sys, time
try:
    timeout, retries = int(sys.argv[1]), int(sys.argv[2])
    finite_timeout = math.isfinite(float(timeout))
except (ValueError, OverflowError):
    sys.exit(1)
if (timeout <= 0 or retries < 0 or retries > sys.maxsize or not finite_timeout
        or timeout * 1000000000 > sys.maxsize - time.monotonic_ns()):
    sys.exit(1)
print(timeout, retries)
' "$TIMEOUT" "$RETRIES") || {
  echo "❌ juno-ask.sh: timeout must be positive and representable; retries must fit a non-negative process counter" >&2
  exit 2
}
read -r TIMEOUT RETRIES <<< "$VALIDATED_LIMITS"

# Only read from stdin if explicitly requested via --system-stdin. Auto-detecting
# "is stdin piped" via [ ! -t 0 ] is NOT safe here: plenty of non-interactive
# callers (cron, some agent/tool harnesses) leave stdin open but never write to
# or close it, which makes a bare `cat` block indefinitely with no way out.
if [ "$READ_SYSTEM_FROM_STDIN" = true ]; then
  SYSTEM_PROMPT="$(cat)"
fi

# File-sourced prompts: validate the files exist and the user prompt is
# non-empty. Contents are NOT loaded into argv anywhere below — the
# request JSON is built with jq --rawfile straight from these paths.
if [ -n "$SYSTEM_FILE" ] && [ ! -f "$SYSTEM_FILE" ]; then
  echo "❌ juno-ask.sh: --system-file not found: $SYSTEM_FILE" >&2
  exit 2
fi
if [ -n "$USER_FILE" ]; then
  if [ ! -s "$USER_FILE" ]; then
    echo "❌ juno-ask.sh: --user-file missing or empty: $USER_FILE" >&2
    exit 2
  fi
elif [ -z "$USER_PROMPT" ]; then
  echo "Usage: juno-ask.sh --user '<prompt>' [--system '<prompt>'] [options]" >&2
  exit 2
fi

# ── Helm queue: the only path ─────────────────────────────────────────────
# The request is enqueued for a Juno agent turn: the shim (openclaw)
# appends it to the suite queue as type "juno", Juno answers through the
# results channel, and this script prints her response. Each attempt's total
# budget is BOUNDED by --timeout / JUNO_QUEUE_WAIT (default 60s), including
# enqueue, optional deferred registration, result checks and polling pauses.
# A no-ID enqueue is uncertain and is not retried; known-ID result timeouts
# may be retried when configured. Failures exit 1 for the caller's fallback.
OC_BIN="$(command -v openclaw 2>/dev/null || echo "$HOME/.local/bin/openclaw")"
WS_DIR="${BRAIN_WORKSPACE:-${WORKSPACE:-${OPENCLAW_WORKSPACE:-$HOME/.juno-brain/workspace}}}"

if [ ! -x "$OC_BIN" ] || [ ! -d "$WS_DIR/memory" ]; then
  echo "❌ juno-ask.sh: helm queue unavailable (shim or workspace missing) — caller's fallback engages" >&2
  exit 1
fi

# Build the request JSON. File-sourced prompts go through jq --rawfile so
# their bytes never travel as a command-line argument (the --arg form hits
# the same 128 KiB single-argument exec limit this fix removes).
JQ_PROMPT_ARGS=()
if [ -n "$SYSTEM_FILE" ]; then
  JQ_PROMPT_ARGS+=(--rawfile sys "$SYSTEM_FILE")
else
  JQ_PROMPT_ARGS+=(--arg sys "$SYSTEM_PROMPT")
fi
if [ -n "$USER_FILE" ]; then
  JQ_PROMPT_ARGS+=(--rawfile user "$USER_FILE")
else
  JQ_PROMPT_ARGS+=(--arg user "$USER_PROMPT")
fi
REQ_JSON=$(jq -n "${JQ_PROMPT_ARGS[@]}" \
  --argjson json "$JSON_MODE" --arg label "${JUNO_LABEL:-juno-ask}" \
  '{system: $sys, user: $user, json: $json, label: $label}')

ATTEMPT=0
# ── F-C3 (fix run 2026-11-29-1732, Branch C): placement-time deferred
# registration ──
# If the caller supplied a deferred-record path + window (env
# JUNO_ASK_DEFERRED_FILE / JUNO_ASK_WINDOW_START / JUNO_ASK_WINDOW_COUNT /
# JUNO_ASK_PLACED_AT), record this ask id in that record NOW, at placement.
# A pipeline that dies mid-wait never runs its fallback, so placement is
# the only moment its id is guaranteed discoverable by the next round's
# apply_deferred_answer (observed 2026-11-29: the 16:55 drain's pipeline
# died mid-wait with no completion line, its ask id never entered the
# deferred record, and its merged answer was silently superseded). Gated
# on the env vars: callers that do not set them see no behaviour change.
# Never fatal: a registration failure must not fail the ask.
register_placed_ask() {
  local _file="${JUNO_ASK_DEFERRED_FILE:-}"
  [ -n "$_file" ] || return 0
  [ -n "${JUNO_ASK_WINDOW_START:-}" ] || return 0
  [ -n "${JUNO_ASK_WINDOW_COUNT:-}" ] || return 0
  [ -n "${QID:-}" ] || return 0
  local _existing='{}'
  [ -f "$_file" ] && _existing=$(cat "$_file" 2>/dev/null || echo '{}')
  echo "$_existing" | jq -e . >/dev/null 2>&1 || _existing='{}'
  if echo "$_existing" | jq --argjson ws "$JUNO_ASK_WINDOW_START" \
      --argjson wc "$JUNO_ASK_WINDOW_COUNT" --arg id "$QID" \
      --arg pa "${JUNO_ASK_PLACED_AT:-$(date -u +"%Y-%m-%dT%H:%M:%SZ")}" '
      if (.window_start // -1) == $ws then
        .ask_ids = ((.ask_ids // []) + [$id] | unique)
      else
        {window_start: $ws, window_count: $wc, ask_ids: [$id], placed_at: $pa}
      end' > "$_file.tmp.$$" 2>/dev/null; then
    mv "$_file.tmp.$$" "$_file"
    echo "⚠️  juno-ask.sh: registered ask $QID in deferred record $_file (window $JUNO_ASK_WINDOW_START)" >&2
  else
    rm -f "$_file.tmp.$$"
    echo "⚠️  juno-ask.sh: WARNING — could not register ask $QID in deferred record $_file (ask proceeds)." >&2
  fi
}

register_placed_ask_bounded() {
  local _file="${JUNO_ASK_DEFERRED_FILE:-}"
  [ -n "$_file" ] || return 0
  [ -n "${JUNO_ASK_WINDOW_START:-}" ] || return 0
  [ -n "${JUNO_ASK_WINDOW_COUNT:-}" ] || return 0
  local _program
  _program="$(declare -f register_placed_ask)
register_placed_ask"
  run_bounded "$DEADLINE_NS" empty env \
    QID="$QID" \
    JUNO_ASK_DEFERRED_FILE="$_file" \
    JUNO_ASK_WINDOW_START="$JUNO_ASK_WINDOW_START" \
    JUNO_ASK_WINDOW_COUNT="$JUNO_ASK_WINDOW_COUNT" \
    JUNO_ASK_PLACED_AT="${JUNO_ASK_PLACED_AT:-}" \
    bash -c "$_program"
}

# Deadlines use CLOCK_MONOTONIC. Each synchronous shim runs in a fresh process
# group so it and any ordinary children can be stopped at the attempt limit.
# stdin_mode is "pipe" for enqueue and "empty" for result polling.
attempt_deadline_ns() {
  python3 -c '
import sys, time
deadline = time.monotonic_ns() + int(sys.argv[1]) * 1000000000
if deadline > sys.maxsize:
    sys.exit(1)
print(deadline)
' "$TIMEOUT"
}

remaining_ns() {
  python3 -c 'import sys,time; print(max(0, int(sys.argv[1]) - time.monotonic_ns()))' "$1"
}

bounded_pause() {
  python3 -c '
import sys, time
deadline, max_pause = int(sys.argv[1]), float(sys.argv[2])
remaining = deadline - time.monotonic_ns()
if remaining > 0:
    time.sleep(min(max_pause, remaining / 1000000000))
' "$1" "$2"
}

run_bounded() {
  local deadline_ns="$1" stdin_mode="$2"
  shift 2
  python3 -c '
import os, signal, subprocess, sys, time

deadline = int(sys.argv[1])
stdin_mode = sys.argv[2]
command = sys.argv[3:]
if not command or stdin_mode not in ("pipe", "empty"):
    sys.exit(2)
input_bytes = sys.stdin.buffer.read() if stdin_mode == "pipe" else None
proc = None
finished = False
cleaning = False

def terminate_group():
    if proc is None:
        return
    for caught in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(caught, signal.SIG_IGN)
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass
    try:
        proc.wait(timeout=0.1)
    except (subprocess.TimeoutExpired, OSError):
        pass
    for pipe in (proc.stdin, proc.stdout, proc.stderr):
        if pipe is not None:
            try:
                pipe.close()
            except (OSError, ValueError):
                pass

def stop_group():
    global cleaning
    if cleaning:
        return
    cleaning = True
    terminate_group()

def stop_on_signal(signum, _frame):
    global cleaning
    if cleaning:
        return
    cleaning = True
    terminate_group()
    raise SystemExit(128 + signum)

for caught in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
    signal.signal(caught, stop_on_signal)

try:
    if deadline - time.monotonic_ns() <= 0:
        sys.exit(124)
    proc = subprocess.Popen(
        command,
        stdin=subprocess.PIPE if stdin_mode == "pipe" else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )

    started_communicate = False
    while True:
        remaining = deadline - time.monotonic_ns()
        if remaining <= 0:
            sys.exit(124)
        # Chunk very long configured waits so platform selector APIs do not
        # receive oversized timeouts; every chunk uses the same deadline.
        wait_for = min(remaining / 1000000000, 86400.0)
        try:
            output, errors = proc.communicate(
                input=input_bytes if not started_communicate and stdin_mode == "pipe" else None,
                timeout=wait_for,
            )
            started_communicate = True
            if time.monotonic_ns() > deadline:
                sys.exit(124)
            sys.stdout.buffer.write(output)
            sys.stderr.buffer.write(errors)
            finished = True
            sys.exit(proc.returncode if proc.returncode >= 0 else 128 - proc.returncode)
        except subprocess.TimeoutExpired:
            started_communicate = True
finally:
    # This also runs on catchable signals and unexpected Python exceptions.
    # SIGKILL cannot be trapped; isolated descendants are killed with the group.
    if proc is not None and not finished:
        stop_group()
' "$deadline_ns" "$stdin_mode" "$@"
}

while [ "$ATTEMPT" -le "$RETRIES" ]; do
  # One fresh deadline per enqueue attempt; retries do not share a budget.
  DEADLINE_NS=$(attempt_deadline_ns) || { echo "❌ juno-ask.sh: could not start monotonic timer" >&2; exit 1; }
  QID=$(printf '%s' "$REQ_JSON" | run_bounded "$DEADLINE_NS" pipe \
    env WORKSPACE="$WS_DIR" BRAIN_WORKSPACE="$WS_DIR" "$OC_BIN" juno:enqueue 2>/dev/null)
  ENQUEUE_RC=$?
  if [ -z "$QID" ]; then
    echo "⚠️  juno-ask.sh: UNCERTAIN — enqueue returned no ask id (shim exit ${ENQUEUE_RC}); it may have committed. Not retrying to avoid duplicate work." >&2
    exit 1
  fi
  if [ -n "$QID" ]; then
    register_placed_ask_bounded
    REGISTER_RC=$?
    if [ "$REGISTER_RC" -ne 0 ]; then
      echo "⚠️  juno-ask.sh: WARNING — deferred registration failed or reached the attempt deadline (rc=$REGISTER_RC); ask remains queued." >&2
    fi
    # Reserve part of the same attempt budget for a final result check. The
    # boundary check is preserved without a post-deadline grace poll.
    RESERVE_NS=$(python3 -c 'import sys; print(min(int(sys.argv[1]) * 250000000, 250000000))' "$TIMEOUT")
    POLL_DEADLINE_NS=$((DEADLINE_NS - RESERVE_NS))
    ALLOW_FINAL_POLL=true
    while :; do
      POLL_REMAINING=$(remaining_ns "$POLL_DEADLINE_NS") || POLL_REMAINING=0
      [ "$POLL_REMAINING" -gt 0 ] || break
      OUT=$(run_bounded "$POLL_DEADLINE_NS" empty \
        env WORKSPACE="$WS_DIR" BRAIN_WORKSPACE="$WS_DIR" "$OC_BIN" juno:result "$QID" 2>/dev/null)
      QRC=$?
      # An empty successful read can be a partial response from an older shim
      # that publishes non-atomically. Treat it as pending, not as an answer.
      if [ "$QRC" -eq 0 ] && [ -n "$OUT" ]; then
        printf '%s' "$OUT"
        exit 0
      fi
      if [ "$QRC" -eq 4 ]; then
        ALLOW_FINAL_POLL=false
        break
      fi
      # A timed-out result shim has reached the polling boundary. Otherwise
      # wait at most three seconds and never cross it.
      if [ "$QRC" -eq 124 ] && [ "$(remaining_ns "$POLL_DEADLINE_NS")" -eq 0 ]; then
        break
      fi
      bounded_pause "$POLL_DEADLINE_NS" 3
    done

    if [ "$ALLOW_FINAL_POLL" = true ] && [ "$(remaining_ns "$DEADLINE_NS")" -gt 0 ]; then
      OUT=$(run_bounded "$DEADLINE_NS" empty \
        env WORKSPACE="$WS_DIR" BRAIN_WORKSPACE="$WS_DIR" "$OC_BIN" juno:result "$QID" 2>/dev/null)
      FINAL_RC=$?
      if [ "$FINAL_RC" -eq 0 ] && [ -n "$OUT" ]; then
        printf '%s' "$OUT"
        exit 0
      fi
    fi
    echo "⚠️  juno-ask.sh: helm queue produced no answer within ${TIMEOUT}s ($QID)" >&2
  fi
  ATTEMPT=$((ATTEMPT + 1))
done

echo "❌ juno-ask.sh: no answer from Juno via the helm queue — caller's fallback engages" >&2
exit 1
