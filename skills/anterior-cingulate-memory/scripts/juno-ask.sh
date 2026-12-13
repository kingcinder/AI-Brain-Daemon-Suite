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
#   --timeout <secs>     Queue wait bound per attempt. Default: $JUNO_TIMEOUT or 60
#   --retries <n>        Re-enqueue attempts after the first try. Default: $JUNO_RETRIES or 0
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
    --system|--system-file|--user|--user-file|--timeout|--retries)
      if [[ $# -lt 2 ]]; then echo "❌ juno-ask.sh: $1 requires a value" >&2; exit 2; fi
      ;;&
    --system) SYSTEM_PROMPT="$2"; shift 2 ;;
    --system-stdin) READ_SYSTEM_FROM_STDIN=true; shift ;;
    --system-file) SYSTEM_FILE="$2"; shift 2 ;;
    --user) USER_PROMPT="$2"; shift 2 ;;
    --user-file) USER_FILE="$2"; shift 2 ;;
    --timeout) TIMEOUT="$2"; shift 2 ;;
    --retries) RETRIES="$2"; shift 2 ;;
    --json) JSON_MODE=true; shift ;;
    *) echo "❌ juno-ask.sh: unknown option: $1" >&2; exit 2 ;;
  esac
done

# Validate numeric bounds BEFORE the poll loop: a non-numeric TIMEOUT made
# the [ -ge ] test error on every poll and the loop never timed out.
if ! [[ "$TIMEOUT" =~ ^[0-9]+$ ]]; then
  echo "❌ juno-ask.sh: --timeout must be a non-negative integer (got: $TIMEOUT)" >&2; exit 2
fi
if ! [[ "$RETRIES" =~ ^[0-9]+$ ]]; then
  echo "❌ juno-ask.sh: --retries must be a non-negative integer (got: $RETRIES)" >&2; exit 2
fi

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
# results channel, and this script prints her response. The wait is
# BOUNDED by --timeout / JUNO_QUEUE_WAIT (default 60s): on timeout, or if
# the queue is unavailable, the script exits 1 and the caller's existing
# fallback engages — a job never hangs waiting for a drain.
OC_BIN="$(command -v openclaw 2>/dev/null || echo "$HOME/.local/bin/openclaw")"
WS_DIR="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"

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
while [ "$ATTEMPT" -le "$RETRIES" ]; do
  QID=$(printf '%s' "$REQ_JSON" | WORKSPACE="$WS_DIR" BRAIN_WORKSPACE="$WS_DIR" "$OC_BIN" juno:enqueue 2>/dev/null)
  if [ -n "$QID" ]; then
    register_placed_ask || true
    # C-12: real elapsed-time accounting. Each juno:result poll itself
    # takes time (it re-reads the queue/results files, slower under
    # load), so the old fixed "+3s per poll" counter under-counted the
    # true wait — a nominal 120s bound was really "40 polls" of
    # unbounded length. Measure against the wall clock instead.
    START_TS=$(date +%s)
    TIMED_OUT=false
    while :; do
      OUT=$(WORKSPACE="$WS_DIR" BRAIN_WORKSPACE="$WS_DIR" "$OC_BIN" juno:result "$QID" 2>/dev/null)
      QRC=$?
      if [ "$QRC" -eq 0 ]; then
        printf '%s' "$OUT"
        exit 0
      fi
      [ "$QRC" -eq 4 ] && break
      if [ $(( $(date +%s) - START_TS )) -ge "$TIMEOUT" ]; then
        TIMED_OUT=true
        break
      fi
      sleep 3
    done
    # Grace re-check: one final poll before declaring timeout, so an
    # answer whose merge landed right at the boundary is not lost (the
    # recurring "answer landed N seconds late" failure shape).
    if [ "$TIMED_OUT" = true ]; then
      if OUT=$(WORKSPACE="$WS_DIR" BRAIN_WORKSPACE="$WS_DIR" "$OC_BIN" juno:result "$QID" 2>/dev/null); then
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
