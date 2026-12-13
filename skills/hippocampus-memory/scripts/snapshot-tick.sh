#!/bin/bash
# snapshot-tick.sh — Daemon entry: daily brain-state preservation snapshot.
#
# Memory must be recoverable: this runs core/snapshot/snapshot.sh create once a
# day (JOBS table: brain_snapshot, 23:03 UTC, direct) against every JSON state
# file in $WORKSPACE/memory, so the brain's memory + executive + decision state
# has a last-known-good restore point that predates any bad day — the same
# snapshot machinery the self-mod pipeline uses for baseline divergence.
#
# The divergence-check defaults (pfc-state, executive-load, decision-queue) are
# always included even when they don't exist yet (snapshot.sh records "missing"
# hashes rather than failing). Retention: the most recent SNAPSHOT_KEEP (14)
# snapshots are kept; older ones are pruned so the store can't grow unbounded.
#
# Usage:
#   snapshot-tick.sh            # snapshot everything + prune
#   snapshot-tick.sh --keep N   # override retention (default 14)
#
# Env:
#   WORKSPACE        Defaults to $HOME/workspace/harness
#   SNAPSHOT_KEEP    Retention count (default 14)
#
# Exit code: 0 on success, 1 if the snapshot itself fails (a prune hiccup is
# non-fatal — the daemon records a success only if the snapshot landed).

set -euo pipefail

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
KEEP="${SNAPSHOT_KEEP:-14}"
while [[ $# -gt 0 ]]; do
    case "$1" in
        --keep) [ $# -ge 2 ] || { echo "snapshot-tick: --keep needs a number" >&2; exit 1; }; KEEP="$2"; shift 2 ;;
        *) echo "snapshot-tick: unknown argument: $1" >&2; exit 1 ;;
    esac
done
case "$KEEP" in ''|*[!0-9]*) echo "snapshot-tick: keep must be a positive integer: $KEEP" >&2; exit 1 ;; esac
[ "$KEEP" -ge 1 ] || { echo "snapshot-tick: keep must be >= 1" >&2; exit 1; }
# Honor SNAPSHOT_ROOT exactly like snapshot.sh does, so the ledger + prune
# always target the same root the snapshots are actually written to.
SNAP_ROOT="${SNAPSHOT_ROOT:-$WORKSPACE/memory/snapshots}"

# Resolve the snapshot engine from the deployed workspace or the repo, exactly
# like monitor-tick.sh / proposal-cycle-tick.sh do for their core targets.
if [ -x "$WORKSPACE/core/snapshot/snapshot.sh" ]; then
    SNAP="$WORKSPACE/core/snapshot/snapshot.sh"
elif [ -x "$SCRIPT_DIR/../../../core/snapshot/snapshot.sh" ]; then
    SUITE_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
    SNAP="$SUITE_ROOT/core/snapshot/snapshot.sh"
else
    echo "snapshot-tick: core/snapshot/snapshot.sh not found" >&2
    exit 1
fi

mkdir -p "$WORKSPACE/memory"

# ── 1. Build the file list: every memory JSON state file + divergence defaults ──
STATE_FILES=()
for f in "$WORKSPACE"/memory/*.json; do
    [ -f "$f" ] && STATE_FILES+=("$f")
done
# Always include the divergence-check trio even if absent (recorded as missing).
STATE_FILES+=(
    "$WORKSPACE/memory/pfc-state.json"
    "$WORKSPACE/memory/executive-load.json"
    "$WORKSPACE/memory/decision-queue.json"
)

# Dedupe while preserving order, then CSV-join (snapshot.sh takes --files CSV).
DEDUPED=()
declare -A SEEN
for f in "${STATE_FILES[@]}"; do
    if [ -z "${SEEN[$f]+_}" ]; then
        SEEN["$f"]=1
        DEDUPED+=("$f")
    fi
done
# snapshot.sh takes a CSV file list with no escaping: a comma/newline in a
# filename would silently split into wrong paths — fail loudly instead.
for f in "${DEDUPED[@]}"; do
    case "$f" in *,*|*$'\n'*) echo "snapshot-tick: filename contains comma/newline, cannot pass via CSV: $f" >&2; exit 1 ;; esac
done
FILES_CSV=$(printf '%s,' "${DEDUPED[@]}" | sed 's/,$//')

# ── 2. Create the snapshot ──────────────────────────────────────────────────
SNAP_OUT=$(WORKSPACE="$WORKSPACE" SNAPSHOT_ROOT="$SNAP_ROOT" bash "$SNAP" create --label daily --files "$FILES_CSV" 2>&1) || {
    echo "snapshot-tick: snapshot create failed: $SNAP_OUT" >&2
    exit 1
}
SNAP_ID=$(printf '%s' "$SNAP_OUT" | jq -r '.snapshot_id // empty')
[ -n "$SNAP_ID" ] || {
    echo "snapshot-tick: snapshot create returned no id: $SNAP_OUT" >&2
    exit 1
}

# ── 3. Append a one-line ledger for observability ───────────────────────────
LEDGER="$SNAP_ROOT/index.jsonl"
mkdir -p "$SNAP_ROOT"
printf '%s\n' "$(printf '%s' "$SNAP_OUT" | jq -c '{snapshot_id, created_at, files: (.files|length), executive_load, goals_hash, inhibitions_hash}')" >> "$LEDGER"

# ── 4. Prune to the most recent KEEP snapshots (non-fatal) ─────────────────
# Only snapshot-shaped directories (<UTC ts>-<label>-<pid>, as snapshot.sh
# names them) are ever pruned — never the ledger, the last-known-good
# marker, or any other file/dir that happens to live in SNAP_ROOT.
# Names are handled as array entries, never word-split.
if [ -d "$SNAP_ROOT" ]; then
    mapfile -t SNAP_DIRS < <(find "$SNAP_ROOT" -mindepth 1 -maxdepth 1 -type d \
        -regextype posix-extended \
        -regex '.*/[0-9]{8}T[0-9]{6}Z-.+-[0-9]+' \
        -printf '%T@ %f\n' 2>/dev/null | sort -rn | cut -d' ' -f2-)
    if [ "${#SNAP_DIRS[@]}" -gt "$KEEP" ]; then
        for d in "${SNAP_DIRS[@]:$KEEP}"; do
            case "$d" in */*|.|..) continue ;; esac
            rm -rf -- "${SNAP_ROOT:?}/$d" 2>/dev/null || true
        done
    fi
fi

echo "snapshot-tick: brain snapshot $SNAP_ID saved ($(printf '%s' "$SNAP_OUT" | jq -r '.files|length') files, keep=$KEEP)"
exit 0
