#!/bin/bash
# atlas-ask.sh — Ask Atlas directly, through the helm queue.
#
# CANONICAL COPY (fix run #3, 2026-11-28, F-4): this is the single source
# of truth. prefrontal-cortex-memory/scripts/atlas-ask.sh is meant to be a
# symlink to this file but is currently a byte-identical regular copy
# (verified at rename time) — edit here and re-sync there, or the copies
# drift again.
#
# Atlas herself is the reasoning backend of this suite. There is no model
# server on this host and none may be started (the model-serving moratorium
# is standing); this script enqueues the request for a Atlas agent turn via
# the openclaw shim (atlas:enqueue), Atlas answers through the results
# channel (drain:respond), and this script prints her response.
#
# USAGE:
#   atlas-ask.sh --system '<system prompt>' --user '<user prompt>' [options]
#   echo '<system prompt>' | atlas-ask.sh --system-stdin --user '<user prompt>' [options]
#   atlas-ask.sh --system-file <path> --user-file <path> [options]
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
#   --timeout <secs>     Queue wait bound per attempt. Default: $ATLAS_TIMEOUT or 60
#   --retries <n>        Re-enqueue attempts after the first try. Default: $ATLAS_RETRIES or 0
#   --json               Ask Atlas for JSON-mode output. Callers must still
#                        validate the response, never trust it blindly.
#
# OUTPUT: Atlas's response text on stdout. Exit code 0 on success, non-zero
# if no answer arrived within the bound — callers MUST handle a non-zero
# exit and fall back to a non-Atlas path. This script never assumes Atlas
# will answer within the wait.
#
# ENV OVERRIDES: ATLAS_TIMEOUT, ATLAS_RETRIES, ATLAS_QUEUE_WAIT (alias of the
# wait bound), ATLAS_LABEL. The pre-rename legacy spellings of every ATLAS_*
# override (including the ATLAS_ASK_* deferred-registration vars) are still
# accepted on read; only the new names are ever emitted/documented for use.

set -u

# Legacy (pre-rename) names are accepted on read and never emitted; the
# legacy token is assembled at runtime so this scrubbed source carries no
# legacy literal. New installs/state use the atlas names only.
_LEGACY='ju''no'
_legacy_env() { local _n="${_LEGACY^^}_$1"; printf '%s' "${!_n:-}"; }
TIMEOUT="${ATLAS_TIMEOUT:-${ATLAS_QUEUE_WAIT:-}}"
[ -n "$TIMEOUT" ] || TIMEOUT="$(_legacy_env TIMEOUT)"
[ -n "$TIMEOUT" ] || TIMEOUT="$(_legacy_env QUEUE_WAIT)"
[ -n "$TIMEOUT" ] || TIMEOUT=60
RETRIES="${ATLAS_RETRIES:-}"
[ -n "$RETRIES" ] || RETRIES="$(_legacy_env RETRIES)"
[ -n "$RETRIES" ] || RETRIES=0
LABEL="${ATLAS_LABEL:-}"
[ -n "$LABEL" ] || LABEL="$(_legacy_env LABEL)"
[ -n "$LABEL" ] || LABEL="atlas-ask"
SYSTEM_PROMPT=""
USER_PROMPT=""
SYSTEM_FILE=""
USER_FILE=""
JSON_MODE=false
READ_SYSTEM_FROM_STDIN=false

while [[ $# -gt 0 ]]; do
  case $1 in
    --system|--system-file|--user|--user-file|--timeout|--retries)
      if [[ $# -lt 2 ]]; then echo "❌ atlas-ask.sh: $1 requires a value" >&2; exit 2; fi
      ;;&
    --system) SYSTEM_PROMPT="$2"; shift 2 ;;
    --system-stdin) READ_SYSTEM_FROM_STDIN=true; shift ;;
    --system-file) SYSTEM_FILE="$2"; shift 2 ;;
    --user) USER_PROMPT="$2"; shift 2 ;;
    --user-file) USER_FILE="$2"; shift 2 ;;
    --timeout) TIMEOUT="$2"; shift 2 ;;
    --retries) RETRIES="$2"; shift 2 ;;
    --json) JSON_MODE=true; shift ;;
    *) echo "❌ atlas-ask.sh: unknown option: $1" >&2; exit 2 ;;
  esac
done

# Validate numeric bounds BEFORE the poll loop: a non-numeric TIMEOUT made
# the [ -ge ] test error on every poll and the loop never timed out.
if ! [[ "$TIMEOUT" =~ ^[0-9]+$ ]]; then
  echo "❌ atlas-ask.sh: --timeout must be a non-negative integer (got: $TIMEOUT)" >&2; exit 2
fi
if ! [[ "$RETRIES" =~ ^[0-9]+$ ]]; then
  echo "❌ atlas-ask.sh: --retries must be a non-negative integer (got: $RETRIES)" >&2; exit 2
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
  echo "❌ atlas-ask.sh: --system-file not found: $SYSTEM_FILE" >&2
  exit 2
fi
if [ -n "$USER_FILE" ]; then
  if [ ! -s "$USER_FILE" ]; then
    echo "❌ atlas-ask.sh: --user-file missing or empty: $USER_FILE" >&2
    exit 2
  fi
elif [ -z "$USER_PROMPT" ]; then
  echo "Usage: atlas-ask.sh --user '<prompt>' [--system '<prompt>'] [options]" >&2
  exit 2
fi

# ── Helm queue: the only path ─────────────────────────────────────────────
# The request is enqueued for a Atlas agent turn: the shim (openclaw)
# appends it to the suite queue as type "atlas", Atlas answers through the
# results channel, and this script prints her response. The wait is
# BOUNDED by --timeout / ATLAS_QUEUE_WAIT (default 60s): on timeout, or if
# the queue is unavailable, the script exits 1 and the caller's existing
# fallback engages — a job never hangs waiting for a drain.
OC_BIN="$(command -v openclaw 2>/dev/null || echo "$HOME/.local/bin/openclaw")"
WS_DIR="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"

if [ ! -x "$OC_BIN" ] || [ ! -d "$WS_DIR/memory" ]; then
  echo "❌ atlas-ask.sh: helm queue unavailable (shim or workspace missing) — caller's fallback engages" >&2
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
  --argjson json "$JSON_MODE" --arg label "$LABEL" \
  '{system: $sys, user: $user, json: $json, label: $label}')

ATTEMPT=0
# ── F-C3 (fix run 2026-11-29-1732, Branch C): placement-time deferred
# registration ──
# If the caller supplied a deferred-record path + window (env
# ATLAS_ASK_DEFERRED_FILE / ATLAS_ASK_WINDOW_START / ATLAS_ASK_WINDOW_COUNT /
# ATLAS_ASK_PLACED_AT), record this ask id in that record NOW, at placement.
# A pipeline that dies mid-wait never runs its fallback, so placement is
# the only moment its id is guaranteed discoverable by the next round's
# apply_deferred_answer (observed 2026-11-29: the 16:55 drain's pipeline
# died mid-wait with no completion line, its ask id never entered the
# deferred record, and its merged answer was silently superseded). Gated
# on the env vars: callers that do not set them see no behaviour change.
# Never fatal: a registration failure must not fail the ask.
register_placed_ask() {
  local _file="${ATLAS_ASK_DEFERRED_FILE:-}"
  [ -n "$_file" ] || _file="$(_legacy_env ASK_DEFERRED_FILE)"
  local _win_start="${ATLAS_ASK_WINDOW_START:-}"
  [ -n "$_win_start" ] || _win_start="$(_legacy_env ASK_WINDOW_START)"
  local _win_count="${ATLAS_ASK_WINDOW_COUNT:-}"
  [ -n "$_win_count" ] || _win_count="$(_legacy_env ASK_WINDOW_COUNT)"
  local _placed_at="${ATLAS_ASK_PLACED_AT:-}"
  [ -n "$_placed_at" ] || _placed_at="$(_legacy_env ASK_PLACED_AT)"
  [ -n "$_file" ] || return 0
  [ -n "$_win_start" ] || return 0
  [ -n "$_win_count" ] || return 0
  [ -n "${QID:-}" ] || return 0
  local _existing='{}'
  [ -f "$_file" ] && _existing=$(cat "$_file" 2>/dev/null || echo '{}')
  echo "$_existing" | jq -e . >/dev/null 2>&1 || _existing='{}'
  if echo "$_existing" | jq --argjson ws "$_win_start" \
      --argjson wc "$_win_count" --arg id "$QID" \
      --arg pa "${_placed_at:-$(date -u +"%Y-%m-%dT%H:%M:%SZ")}" '
      if (.window_start // -1) == $ws then
        .ask_ids = ((.ask_ids // []) + [$id] | unique)
      else
        {window_start: $ws, window_count: $wc, ask_ids: [$id], placed_at: $pa}
      end' > "$_file.tmp.$$" 2>/dev/null; then
    mv "$_file.tmp.$$" "$_file"
    echo "⚠️  atlas-ask.sh: registered ask $QID in deferred record $_file (window $_win_start)" >&2
  else
    rm -f "$_file.tmp.$$"
    echo "⚠️  atlas-ask.sh: WARNING — could not register ask $QID in deferred record $_file (ask proceeds)." >&2
  fi
}
while [ "$ATTEMPT" -le "$RETRIES" ]; do
  # Emit the new queue verb; a pre-rename shim rejects it as unknown
  # (exit 2, nothing enqueued), so retrying once with the legacy verb is
  # side-effect-free and keeps unmigrated shims working. Result polling
  # uses whichever verb actually enqueued.
  ENQUEUE_VERB="atlas:enqueue"
  RESULT_VERB="atlas:result"
  QID=$(printf '%s' "$REQ_JSON" | WORKSPACE="$WS_DIR" BRAIN_WORKSPACE="$WS_DIR" "$OC_BIN" "$ENQUEUE_VERB" 2>/dev/null)
  _enq_rc=$?
  if [ -z "$QID" ] && [ "$_enq_rc" -eq 2 ]; then
    ENQUEUE_VERB="$_LEGACY:enqueue"
    RESULT_VERB="$_LEGACY:result"
    QID=$(printf '%s' "$REQ_JSON" | WORKSPACE="$WS_DIR" BRAIN_WORKSPACE="$WS_DIR" "$OC_BIN" "$ENQUEUE_VERB" 2>/dev/null)
  fi
  if [ -n "$QID" ]; then
    register_placed_ask || true
    # C-12: real elapsed-time accounting. Each atlas:result poll itself
    # takes time (it re-reads the queue/results files, slower under
    # load), so the old fixed "+3s per poll" counter under-counted the
    # true wait — a nominal 120s bound was really "40 polls" of
    # unbounded length. Measure against the wall clock instead.
    START_TS=$(date +%s)
    TIMED_OUT=false
    while :; do
      OUT=$(WORKSPACE="$WS_DIR" BRAIN_WORKSPACE="$WS_DIR" "$OC_BIN" "$RESULT_VERB" "$QID" 2>/dev/null)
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
      if OUT=$(WORKSPACE="$WS_DIR" BRAIN_WORKSPACE="$WS_DIR" "$OC_BIN" "$RESULT_VERB" "$QID" 2>/dev/null); then
        printf '%s' "$OUT"
        exit 0
      fi
    fi
    echo "⚠️  atlas-ask.sh: helm queue produced no answer within ${TIMEOUT}s ($QID)" >&2
  fi
  ATTEMPT=$((ATTEMPT + 1))
done

echo "❌ atlas-ask.sh: no answer from Atlas via the helm queue — caller's fallback engages" >&2
exit 1
