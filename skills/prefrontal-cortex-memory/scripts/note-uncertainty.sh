#!/bin/bash
# note-uncertainty.sh — PFC consumer for insula interoceptive_discrepancy signals.
#
# The insula publishes interoceptive_discrepancy when its composite prediction
# error is notable (Craig's predictive-coding model; Critchley's extension to
# decision confidence). This consumer records that uncertainty as a PFC-side
# confidence input so the next decide.sh run dampens decision scores — the
# body's "something's off" signal lowers executive confidence.
#
# Usage: note-uncertainty.sh --value <0-1>
# Dispatched by route-signals.sh from insula-memory|interoceptive_discrepancy.

set -euo pipefail

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
# Recall-only pathway; does not count as a new observation.
if [ "${1:-}" = "--recall" ]; then
    shift
    MEMBRANE="$(cd "$(dirname "$0")/../.." && pwd)/mnemonic-membrane/scripts/recall_response.py"
    mkdir -p "$WORKSPACE/run"
    exec 201>"$WORKSPACE/run/mnemonic-pfc-recall.lock"
    flock 201
    exec python3 "$MEMBRANE" --workspace "$WORKSPACE" pfc "$@"
fi

STATE_FILE="$WORKSPACE/memory/pfc-uncertainty.json"

VALUE="0.0"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --value) VALUE="$2"; shift 2 ;;
        *) shift ;;
    esac
done

# Clamp to [0,1]
if [[ "$VALUE" =~ ^[0-9]*\.?[0-9]+$ ]]; then
    VALUE=$(awk -v v="$VALUE" 'BEGIN { if (v>1) v=1; if (v<0) v=0; print v }')
else
    VALUE="0.0"
fi

NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
mkdir -p "$(dirname "$STATE_FILE")"

# Serialize read-modify-write (concurrent note-uncertainty / decide runs).
exec 200>"$STATE_FILE.lock"
flock 200

tmp="$STATE_FILE.tmp.$$"
jq -n --argjson discrepancy "$VALUE" --arg now "$NOW" \
  '{interoceptiveDiscrepancy: $discrepancy, lastUpdated: $now}' > "$tmp" && mv "$tmp" "$STATE_FILE"

# Explicit receipt after the state write, while the recipient lock is held.
if [[ -n "${THALAMUS_RECEIPT_ID:-}" ]]; then
    python3 "${THALAMUS_RECEIPT_HELPER:?}" ack "${THALAMUS_RECEIPT_DIR:?}" "$THALAMUS_RECEIPT_ID" "prefrontal-cortex-memory" "$(jq -nc --argjson value "$VALUE" '{interoceptiveDiscrepancy:$value}')"
fi

echo "🧭 PFC uncertainty noted: interoceptive discrepancy $VALUE — decision scores will be dampened."
