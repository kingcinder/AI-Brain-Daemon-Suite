#!/bin/bash
# semaphore.sh — Hardware-calibrated concurrency + KV cache caps (V4.0 Immutable Core).
#
# Rules:
#   - Max 1 concurrent background inference call (total contexts ≤ 2)
#   - Background tasks hard-capped at 2048 tokens KV cache
#   - Non-inference operations exempt
#
# Usage:
#   semaphore_acquire_inference [lock-dir]   # blocks/fails if slot taken
#   semaphore_release_inference [lock-dir]
#   semaphore_check_kv_cap <requested-tokens>  # 0 if ok, 1 if over cap
#   semaphore_status [lock-dir]
#
# Defaults:
#   SEM_DIR=$_SEM_WS/memory/locks/inference-semaphore
#   MAX_BACKGROUND_INFERENCE=1
#   MAX_TOTAL_CONTEXTS=2
#   KV_CACHE_TOKEN_CAP=2048

# Only set shell options when executed, never when sourced into a caller.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then set -euo pipefail; fi

# Namespaced: sourcing must never reassign the caller's WORKSPACE
# (a test EXIT trap rm -rf "$WORKSPACE" deleted the live tree when
# BRAIN_WORKSPACE pointed at it). Explicit WORKSPACE wins over BRAIN_*.
_SEM_WS="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
MAX_BACKGROUND_INFERENCE="${MAX_BACKGROUND_INFERENCE:-1}"
MAX_TOTAL_CONTEXTS="${MAX_TOTAL_CONTEXTS:-2}"
KV_CACHE_TOKEN_CAP="${KV_CACHE_TOKEN_CAP:-2048}"
# Stored counts / env caps are data, never arithmetic code: validate as
# bounded unsigned integers before $(( )), [ -gt ], or jq --argjson.
_sem_is_uint() { [[ ${1:-} =~ ^[0-9]{1,9}$ ]]; }
_sem_is_uint "$MAX_BACKGROUND_INFERENCE" || MAX_BACKGROUND_INFERENCE=1
_sem_is_uint "$MAX_TOTAL_CONTEXTS" || MAX_TOTAL_CONTEXTS=2
_sem_is_uint "$KV_CACHE_TOKEN_CAP" || KV_CACHE_TOKEN_CAP=2048

_sem_dir() {
  echo "${1:-${SEM_DIR:-$_SEM_WS/memory/locks/inference-semaphore}}"
}

semaphore_acquire_inference() {
  local dir
  dir=$(_sem_dir "${1:-}")
  mkdir -p "$dir"
  local slot="$dir/bg-inference.lock"
  touch "$slot"
  exec 230>"$slot"
  if ! flock -n 230; then
    echo "semaphore: background inference slot busy (max=${MAX_BACKGROUND_INFERENCE})" >&2
    exec 230>&-
    return 1
  fi
  # Crash-drift reconciliation: a holder that died without running release
  # (kill -9, OOM, reboot) leaves contexts.count permanently inflated, so the
  # budget eventually blocks all inference. We hold the flock now, so if the
  # recorded previous holder is no longer alive its count is stale — reset it.
  local prev_holder=""
  if [ -f "$dir/holder.pid" ]; then
    prev_holder=$(cat "$dir/holder.pid" 2>/dev/null || true)
  fi
  if [ -n "$prev_holder" ] && { ! _sem_is_uint "$prev_holder" || ! kill -0 "$prev_holder" 2>/dev/null; }; then
    echo "semaphore: stale holder pid $prev_holder (crashed?) — resetting contexts.count" >&2
    rm -f "$dir/contexts.count"
  fi
  echo $$ > "$dir/holder.pid"
  date +%s > "$dir/holder.since"
  echo "inference" > "$dir/holder.kind"
  # Track context count (primary + this background = 2 max by policy)
  local contexts=1
  if [ -f "$dir/contexts.count" ]; then
    contexts=$(cat "$dir/contexts.count")
  fi
  # Corrupt count fails closed: treat as at-cap so acquire is refused
  # rather than evaluating or silently resetting the budget.
  _sem_is_uint "$contexts" || contexts="$MAX_TOTAL_CONTEXTS"
  contexts=$((10#$contexts + 1))
  if [ "$contexts" -gt "$MAX_TOTAL_CONTEXTS" ]; then
    echo "semaphore: total contexts would exceed $MAX_TOTAL_CONTEXTS" >&2
    rm -f "$dir/holder.pid" "$dir/holder.since" "$dir/holder.kind"
    exec 230>&-
    return 1
  fi
  echo "$contexts" > "$dir/contexts.count"
  return 0
}

semaphore_release_inference() {
  local dir
  dir=$(_sem_dir "${1:-}")
  if [ -f "$dir/contexts.count" ]; then
    local contexts
    contexts=$(cat "$dir/contexts.count")
    if _sem_is_uint "$contexts" && [ "$contexts" -gt 0 ]; then
      echo $((10#$contexts - 1)) > "$dir/contexts.count"
    elif ! _sem_is_uint "$contexts"; then
      echo 0 > "$dir/contexts.count"
    fi
  fi
  rm -f "$dir/holder.pid" "$dir/holder.since" "$dir/holder.kind" 2>/dev/null || true
  exec 230>&- 2>/dev/null || true
  return 0
}

semaphore_check_kv_cap() {
  local requested="${1:?requested tokens required}"
  if ! _sem_is_uint "$requested"; then
    echo "semaphore: requested tokens must be integer" >&2
    return 2
  fi
  if [ "$requested" -gt "$KV_CACHE_TOKEN_CAP" ]; then
    echo "semaphore: requested $requested tokens exceeds KV cap $KV_CACHE_TOKEN_CAP" >&2
    return 1
  fi
  return 0
}

semaphore_status() {
  local dir
  dir=$(_sem_dir "${1:-}")
  mkdir -p "$dir"
  local busy=false
  local holder_pid=""
  [ -f "$dir/holder.pid" ] && holder_pid=$(cat "$dir/holder.pid" 2>/dev/null || true)
  if _sem_is_uint "$holder_pid" && kill -0 "$holder_pid" 2>/dev/null; then
    busy=true
  fi
  local contexts=0
  [ -f "$dir/contexts.count" ] && contexts=$(cat "$dir/contexts.count")
  _sem_is_uint "$contexts" || contexts=0
  jq -nc \
    --argjson busy "$busy" \
    --argjson contexts "$contexts" \
    --argjson max_inf "$MAX_BACKGROUND_INFERENCE" \
    --argjson max_ctx "$MAX_TOTAL_CONTEXTS" \
    --argjson kv_cap "$KV_CACHE_TOKEN_CAP" \
    '{
      background_inference_busy: $busy,
      contexts: $contexts,
      max_background_inference: $max_inf,
      max_total_contexts: $max_ctx,
      kv_cache_token_cap: $kv_cap
    }'
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  cmd="${1:-}"
  shift || true
  case "$cmd" in
    acquire)  semaphore_acquire_inference "$@" ;;
    release)  semaphore_release_inference "$@" ;;
    check-kv) semaphore_check_kv_cap "$@" ;;
    status)   semaphore_status "$@" ;;
    *)
      echo "Usage: $0 {acquire|release|check-kv|status} ..." >&2
      exit 2
      ;;
  esac
fi
