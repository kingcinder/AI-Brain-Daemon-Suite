#!/bin/bash
# get-neuromod.sh — Shared reader for the global neuromodulator vector.
#
# Usage:
#   get-neuromod.sh --json              # full vector (modulators + composites)
#   get-neuromod.sh --get <modulator>   # single 0-1 value (e.g. dopamine)
#   get-neuromod.sh --composite <name>  # composite value (arousal/valence/stressIndex)
#
# Neutral-by-default: an absent file or field returns the baseline (0.5;
# sleepPressure 0), never an error — readers can call this unconditionally.
#
# --get/--composite are read-only: shared lock (only if the lock file
# already exists — a read never creates dirs/files), bounded wait, and a
# lock timeout falls back to the baseline instead of wedging the caller
# (gate scoring calls this 5x per signal). --json stamps lastConsultedAt,
# so it takes the exclusive lock, also bounded; on timeout it returns the
# current file unstamped rather than blocking.

set -euo pipefail

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
STATE_FILE="$WORKSPACE/memory/neuromod-state.json"
LOCK_TIMEOUT="${THALAMUS_LOCK_TIMEOUT:-10}"
[[ "$LOCK_TIMEOUT" =~ ^[0-9]+(\.[0-9]+)?$ ]] || LOCK_TIMEOUT=10

# Parse strictly before any lock.
MODE=""; ARG=""
case "${1:-}" in
    --get|--composite)
        [[ $# -eq 2 && -n "$2" ]] || { echo "Usage: get-neuromod.sh --json | --get <modulator> | --composite <name>" >&2; exit 2; }
        MODE="$1"; ARG="$2" ;;
    --json)
        [[ $# -eq 1 ]] || { echo "Usage: get-neuromod.sh --json | --get <modulator> | --composite <name>" >&2; exit 2; }
        MODE="$1" ;;
    *)
        echo "Usage: get-neuromod.sh --json | --get <modulator> | --composite <name>" >&2
        exit 2 ;;
esac

BASELINE="0.5"
[[ "$ARG" = "sleepPressure" ]] && BASELINE="0"

if [[ "$MODE" = "--json" ]]; then
    if [[ -f "$STATE_FILE" ]]; then
        # Full-state read = consultation: stamp lastConsultedAt (best-effort,
        # never blocks the read). Added 2026-11-13, full-integration order.
        if [[ -d "$(dirname "$STATE_FILE")" ]]; then
            exec 200>"$STATE_FILE.lock"
            if flock -w "$LOCK_TIMEOUT" 200; then
                { jq --arg now "$(date -u +%Y-%m-%dT%H:%M:%SZ)" '.lastConsultedAt = $now' "$STATE_FILE" > "$STATE_FILE.tmp.$$" && mv "$STATE_FILE.tmp.$$" "$STATE_FILE"; } 2>/dev/null || true
                flock -u 200
            fi
            exec 200>&-
        fi
        cat "$STATE_FILE"
    else
        printf '%s' '{"version":1,"modulators":{},"composites":{"arousal":0.5,"valence":0.5,"stressIndex":0.5},"missingSources":[]}'
    fi
    exit 0
fi

# Read-only modes: shared lock if it exists; timeout -> baseline.
if [[ -f "$STATE_FILE.lock" ]]; then
    exec 200<"$STATE_FILE.lock"
    if ! flock -s -w "$LOCK_TIMEOUT" 200; then
        if [[ "$MODE" = "--get" ]]; then echo "$BASELINE"; else echo "0.5"; fi
        exit 0
    fi
fi

if [[ "$MODE" = "--get" ]]; then
    if [[ -f "$STATE_FILE" ]]; then
        jq -r --arg m "$ARG" --argjson base "$BASELINE" \
          'if (.modulators[$m].value | type) == "number" then .modulators[$m].value else $base end' \
          "$STATE_FILE" 2>/dev/null || echo "$BASELINE"
    else
        echo "$BASELINE"
    fi
else
    if [[ -f "$STATE_FILE" ]]; then
        jq -r --arg n "$ARG" 'if (.composites[$n] | type) == "number" then .composites[$n] else 0.5 end' "$STATE_FILE" 2>/dev/null || echo "0.5"
    else
        echo "0.5"
    fi
fi
exit 0
