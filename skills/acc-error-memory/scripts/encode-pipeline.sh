#!/bin/bash
# ACC Encode Pipeline — Preprocess exchanges for error analysis
# Run this before the cron agent analyzes errors
#
# Usage:
#   encode-pipeline.sh                 # Normal incremental run
#   encode-pipeline.sh --no-spawn      # Just preprocess, don't spawn agent
#   encode-pipeline.sh --full          # Process all history
#   encode-pipeline.sh --pidfile FILE  # Where to record this run's PGID
#                                      # (default: memory/.errors-pipeline.pgid;
#                                      #  env override: PIPELINE_PGID_FILE)
#
# Singleton: flock on memory/.errors-pipeline.lock — a second concurrent
# launch prints a skip line and exits 0 immediately (C-07).

set -e

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE
SKILL_DIR="$(dirname "$0")/.."
PENDING_FILE="$WORKSPACE/memory/pending-errors.json"
CALIBRATION_STATE="$WORKSPACE/memory/calibration-state.json"

echo "⚡ ACC Encode Pipeline"
echo "====================="

# --- C-07: singleton guard ---
# Only one errors pipeline may run at a time. Overlapping launches (a
# second drain run, a daemon-scheduled round) used to re-ask every
# candidate from the top and race on pending-errors.json. A launch that
# cannot take the lock exits immediately; the running pipeline's asks
# are the ones the drain answers. The lock is held for the whole run
# (fd 9 stays open until the script exits).
LOCK_FILE="$WORKSPACE/memory/.errors-pipeline.lock"
mkdir -p "$WORKSPACE/memory"
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
    echo "⚠ ACC Encode Pipeline: another errors pipeline is already running (lock: $LOCK_FILE) — skipping this launch."
    exit 0
fi

# ── F-C10 (fix run #5, Wave 2): argument parsing, C-11 PGID capture, and
# the F-C5 exit traps are installed IMMEDIATELY after the singleton lock,
# before the run-counter / calibration python3 invocations below — so
# memory/.errors-pipeline.pgid exists from the start of every run that
# holds the lock, on fast/no-op paths too, and the EXIT handler below
# logs PIPELINE_EXIT on every exit path from here on.
# Parse arguments
EXTRA_ARGS=""
PGID_FILE="${PIPELINE_PGID_FILE:-$WORKSPACE/memory/.errors-pipeline.pgid}"
while [[ $# -gt 0 ]]; do
    case $1 in
        --no-spawn) shift ;;
        --full) EXTRA_ARGS="--full"; shift ;;
        --pidfile) PGID_FILE="$2"; shift 2 ;;
        *) shift ;;
    esac
done

# --- C-11: publish our own process-group id (+ NF-3 owner tag) ---
# The drain terminates the pipeline's process GROUP at the slice cap.
# PGID arithmetic improvised in the caller's shell has already misfired
# (wrong PGID → missed kill → orphaned pipeline). The pipeline records
# its own PGID where the drain can read it: $PGID_FILE (default
# memory/.errors-pipeline.pgid). Consumers must check the file's mtime
# is from their launch and that the group is alive before signalling.
#
# NF-3 (fix run 2, 2026-11-28): the file now records
# "<pgid> <owner> <start_epoch>" — owner is "daemon" when the
# brain-daemon launched this run (its JOBS encoders share the daemon's
# process group / sit under it in the tree), "external" otherwise
# (drain or manual; PIPELINE_OWNER overrides). Consumers take the
# FIRST field as the PGID — identical to the pre-tag bare-number
# format — and must never terminate a group whose owner tag is not
# their own launch. (The conflicts pipeline's file is the one with two
# live writer classes; this file is tagged identically so consumers
# have one contract for both.)
SELF_PGID=$(ps -o pgid= -p $$ | tr -d ' ')
PIPELINE_OWNER="${PIPELINE_OWNER:-}"
if [ -z "$PIPELINE_OWNER" ]; then
    PIPELINE_OWNER="external"
    # Daemon detection: a process counts as the brain-daemon only when
    # some argv element's basename is exactly brain-daemon.sh. A raw
    # cmdline substring match false-positives on any shell whose
    # command line merely mentions the daemon (observed in fix-run
    # testing).
    _is_daemon_pid() {
        local _a
        while IFS= read -r -d '' _a; do
            if [ "${_a##*/}" = "brain-daemon.sh" ]; then return 0; fi
        done < "/proc/$1/cmdline" 2>/dev/null
        return 1
    }
    # Path 1: daemon-launched runs share the daemon's process group —
    # our PGID is then the daemon's PID.
    for _dpid in $(pgrep -x bash 2>/dev/null || true); do
        if [ "$SELF_PGID" = "$_dpid" ] && _is_daemon_pid "$_dpid"; then
            PIPELINE_OWNER="daemon"
        fi
    done
    # Path 2: the daemon sits in our ancestry.
    _pid=$$
    for _i in 1 2 3 4 5 6 7 8; do
        if _is_daemon_pid "$_pid"; then PIPELINE_OWNER="daemon"; break; fi
        _ppid=$(awk '{print $4}' "/proc/$_pid/stat" 2>/dev/null) || break
        if [ -z "$_ppid" ] || [ "$_ppid" -le 0 ] 2>/dev/null; then break; fi
        _pid=$_ppid
    done
    unset -f _is_daemon_pid
fi
if [ -n "$SELF_PGID" ]; then
    echo "$SELF_PGID $PIPELINE_OWNER $(date +%s)" > "$PGID_FILE"
    echo "Process group: $SELF_PGID (owner: $PIPELINE_OWNER; recorded in $PGID_FILE)"
fi

# ── F-C5 (fix run 2026-11-29-1732, Branch C): clear our PGID file on exit ──
# Same stale-file defect as the conflicts pipeline (audit stream C §5.1):
# the file is written at launch and never cleared, so a dead group reads
# as a live owner to any later audit or drain guard. Remove the file on
# every exit path — but only if it still names OUR process group, so a
# successor pipeline's file is never deleted under it. TERM is trapped to
# a clean exit so a SIGTERM (environment replacement, or the drain's slice-
# cap termination of this group) still runs the EXIT cleanup. SIGKILL
# cannot be trapped and remains the one uncovered path — the drain's
# kill -0 liveness check is the backstop there.
clear_pgid_file() {
    [ -n "${SELF_PGID:-}" ] || return 0
    [ -f "$PGID_FILE" ] || return 0
    local _pgid
    _pgid=$(awk '{print $1}' "$PGID_FILE" 2>/dev/null || true)
    if [ "$_pgid" = "$SELF_PGID" ]; then rm -f "$PGID_FILE"; fi
}
# ── F-C9 (fix run #5, Wave 2): truthful finish line on EVERY exit path ──
# Mirrors the conflicts pipeline's _pipeline_exit: capture $? first and
# return it, so `set -e` cannot corrupt the exit code inside the handler.
# TERM still traps to exit 143 (next line), so a SIGTERM logs
# PIPELINE_EXIT=143 through this handler. The singleton-skip exit happens
# before this trap is installed and stays finish-line-free.
_pipeline_exit() { local _code=$?; echo "⚡ encode-pipeline: exit ${_code} (PIPELINE_EXIT=${_code}) pgid=${SELF_PGID:-unknown}" >&2; clear_pgid_file; return "$_code"; }
trap _pipeline_exit EXIT
trap 'exit 143' TERM

# --- Run counter & calibration check ---
RUN_COUNT=0
CAL_INTERVAL=10
if [ -f "$CALIBRATION_STATE" ]; then
    # Corrupt/non-dict calibration state resets to defaults instead of
    # crashing before the reset logic below can run. Values via argv only.
    read -r RUN_COUNT CAL_INTERVAL <<< "$(python3 - "$CALIBRATION_STATE" << 'PY'
import json, sys
try:
    with open(sys.argv[1]) as f:
        d = json.load(f)
    if not isinstance(d, dict):
        raise ValueError("not a dict")
    rc, iv = int(d.get('runCount', 0)), int(d.get('calibrationInterval', 10))
except Exception:
    rc, iv = 0, 10
print(rc, iv if iv >= 1 else 10)
PY
)"
fi
[[ "$RUN_COUNT" =~ ^[0-9]+$ ]] || RUN_COUNT=0
[[ "$CAL_INTERVAL" =~ ^[0-9]+$ ]] && [ "$CAL_INTERVAL" -ge 1 ] || CAL_INTERVAL=10
RUN_COUNT=$((RUN_COUNT + 1))
# Update runCount in state file
python3 - "$CALIBRATION_STATE" "$RUN_COUNT" << 'PY'
import json, os, sys
path, run_count = sys.argv[1], int(sys.argv[2])
try:
    with open(path) as f:
        d = json.load(f)
    if not isinstance(d, dict):
        raise ValueError("not a dict")
except Exception:
    d = {'runCount': 0, 'calibrationInterval': 10, 'lastCalibration': None,
         'stats': {'calibrationRuns': 0, 'samplesAnalyzed': 0, 'regexMisses': 0, 'patternsAdded': 0}}
d['runCount'] = run_count
tmp = path + '.tmp.' + str(os.getpid())
with open(tmp, 'w') as f:
    json.dump(d, f, indent=2)
    f.write('\n')
os.replace(tmp, path)
PY
IS_CALIBRATION=false
if [ $((RUN_COUNT % CAL_INTERVAL)) -eq 0 ]; then
    IS_CALIBRATION=true
    echo "🔬 CALIBRATION RUN (#$RUN_COUNT)"
fi
echo "Run #$RUN_COUNT (calibration every $CAL_INTERVAL runs)"
echo ""

# C-08 helper: replace the canonical pending file atomically, so a
# concurrent reader only ever sees a complete previous or next version.
atomic_replace_pending() {
    local content="$1"
    local tmp="$PENDING_FILE.tmp.$$"
    printf '%s\n' "$content" > "$tmp" && mv "$tmp" "$PENDING_FILE"
}

# Step 1: Preprocess — extraction writes to a STAGING file (C-08); the
# canonical pending-errors.json keeps its previous complete contents
# until the atomic rename hands over the new raw set.
echo ""
echo "Step 1: Extracting exchanges..."
STAGING_FILE="$WORKSPACE/memory/pending-errors.staging.json"
"$SKILL_DIR/scripts/preprocess-errors.sh" --output "$STAGING_FILE" $EXTRA_ARGS
mv "$STAGING_FILE" "$PENDING_FILE"

# Step 2: Check results
if [ ! -f "$PENDING_FILE" ]; then
    echo "No pending exchanges file created"
    exit 0
fi

TOTAL_COUNT=$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' "$PENDING_FILE")
echo ""
echo "Step 2: Found $TOTAL_COUNT total exchanges"

if [ "$TOTAL_COUNT" -eq 0 ]; then
    echo "Nothing to analyze"
    rm -f "$PENDING_FILE"
    exit 0
fi

# Step 2.5: Calibration (if this is a calibration run)
if [ "$IS_CALIBRATION" = true ]; then
    echo ""
    echo "Step 2.5: 🔬 Running pattern calibration..."
    CALIB_ERRORS="$WORKSPACE/memory/calibration-errors.json"
    # C-01 (calibration door): remove any stale calibration-errors.json
    # BEFORE calibrating — otherwise a failed/killed calibration would
    # leave a previous run's confirmed set to be picked up as this run's.
    rm -f "$CALIB_ERRORS"
    # Calibration outputs confirmed errors to calibration-errors.json
    "$SKILL_DIR/scripts/calibrate-patterns.sh" "$PENDING_FILE" 0.15 || echo "Calibration failed (non-fatal)"

    # Use calibration results directly (skip regex + Atlas screening)
    if [ -f "$CALIB_ERRORS" ]; then
        COUNT=$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' "$CALIB_ERRORS")
        if [ "$COUNT" -gt 0 ]; then
            cp "$CALIB_ERRORS" "$PENDING_FILE.tmp.$$" && mv "$PENDING_FILE.tmp.$$" "$PENDING_FILE"
            echo ""
            echo "Step 3: Using $COUNT errors from calibration (skipping regex+Atlas screening)"
            echo ""
            echo "Pending file: $PENDING_FILE"
            echo ""
            echo "Ready for cron agent to analyze."
            exit 0
        fi
    fi
    echo "No errors from calibration — nothing to analyze"
    rm -f "$PENDING_FILE"
    exit 0
fi

# --- Normal run (non-calibration) ---

# Step 3: Pre-filter for cost optimization
echo ""
echo "Step 3: Pre-filtering for error signals..."
FILTERED=$("$SKILL_DIR/scripts/prefilter-exchanges.sh" "$PENDING_FILE")
atomic_replace_pending "$FILTERED"

REGEX_COUNT=$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' "$PENDING_FILE")
echo "Filtered $TOTAL_COUNT exchanges → $REGEX_COUNT candidates ($(( (TOTAL_COUNT - REGEX_COUNT) * 100 / TOTAL_COUNT ))% reduction)"

# Stats (added 2026-11-25): totalScreened counts every exchange the
# screening pass examined. No writer ever incremented it before, so the
# organ reported 0 screened while screening ran every round.
if ! python3 - "$WORKSPACE/memory/acc-state.json" "$TOTAL_COUNT" << 'PY'
import json, os, sys
p, delta = sys.argv[1], int(sys.argv[2])
with open(p) as f:
    s = json.load(f)
s.setdefault('stats', {})['totalScreened'] = s['stats'].get('totalScreened', 0) + delta
tmp = p + '.tmp.' + str(os.getpid())
with open(tmp, 'w') as f:
    json.dump(s, f, indent=2)
os.replace(tmp, p)
PY
then echo "⚠️ stats update (totalScreened) failed" >&2; fi

if [ "$REGEX_COUNT" -eq 0 ]; then
    echo "No error signals detected — nothing to analyze"
    rm -f "$PENDING_FILE"
    exit 0
fi

# Step 4: Atlas screening (Atlas confirms each candidate)
echo ""
echo "Step 4: Atlas screening ($REGEX_COUNT candidates)..."
SCREENED=$("$SKILL_DIR/scripts/atlas-screen.sh" "$PENDING_FILE")
atomic_replace_pending "$SCREENED"

COUNT=$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' "$PENDING_FILE")
echo "Atlas confirmed $REGEX_COUNT → $COUNT errors"

if [ "$COUNT" -eq 0 ]; then
    echo "Atlas rejected all candidates — nothing to analyze"
    rm -f "$PENDING_FILE"
    exit 0
fi

# Stats (added 2026-11-25): totalAnalyzed counts the exchanges Atlas
# confirmed and handed to analysis. Same never-incremented defect as
# totalScreened above.
if ! python3 - "$WORKSPACE/memory/acc-state.json" "$COUNT" << 'PY'
import json, os, sys
p, delta = sys.argv[1], int(sys.argv[2])
with open(p) as f:
    s = json.load(f)
s.setdefault('stats', {})['totalAnalyzed'] = s['stats'].get('totalAnalyzed', 0) + delta
tmp = p + '.tmp.' + str(os.getpid())
with open(tmp, 'w') as f:
    json.dump(s, f, indent=2)
os.replace(tmp, p)
PY
then echo "⚠️ stats update (totalAnalyzed) failed" >&2; fi

echo ""
echo "Step 5: $COUNT exchanges ready for analysis"
echo ""
echo "Pending file: $PENDING_FILE"
echo ""
echo "Ready for cron agent to analyze. Run:"
echo "  cat $PENDING_FILE"
