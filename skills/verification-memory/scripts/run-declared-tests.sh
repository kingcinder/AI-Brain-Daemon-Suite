#!/bin/bash
# run-declared-tests.sh — Verification region: run every test each module
# declared in its capability-manifest.json (the suite's proprioception).
#
# Discovery is manifest-driven: this script walks skills/*/capability-manifest.json
# + core/*/capability-manifest.json (the same set validate-manifest.sh
# --all checks), parses each `tests` entry {path, kind}, and runs every declared
# test against the suite root. No per-region wiring — add a test to any module's
# manifest and it becomes part of the next verification pass automatically.
#
# Usage:
#   run-declared-tests.sh [--module <name>] [--list] [--quiet] [--timeout N]
#
# Options:
#   --module <name>   Run only one module's declared tests
#   --list            Print what the manifests declare, run nothing
#   --quiet           Suppress per-test output (summary only)
#   --timeout N       Per-test timeout in seconds (default 300)
#
# Env:
#   WORKSPACE   Defaults to $HOME/workspace/harness
#   SUITE_ROOT  Defaults to the repo root (three dirs up from this script)
#
# Exit code: 0 if every declared test passed, 1 otherwise (CI/daemon gate).

set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
SUITE_ROOT="${SUITE_ROOT:-$(cd "$SKILL_DIR/../.." && pwd)}"
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
# Children must see the same roots this runner resolved (P5-18).
export SUITE_ROOT WORKSPACE
STATE_FILE="$WORKSPACE/memory/verification-state.json"
REPORT_LOG="$WORKSPACE/memory/verification-report.jsonl"
delivery_id="${VERIFICATION_DELIVERY_ID:-}"
receipt_helper="${THALAMUS_RECEIPT_HELPER:-}"
receipt_dir="${THALAMUS_RECEIPT_DIR:-}"
# Test children never inherit the caller's recipient authority.
unset VERIFICATION_DELIVERY_ID THALAMUS_RECEIPT_HELPER THALAMUS_RECEIPT_DIR THALAMUS_RECEIPT_ID
PUBLISH_SH="$SUITE_ROOT/core/signaling/publish.sh"

MODULE_FILTER=""
LIST_ONLY=0
QUIET=0
TIMEOUT_SEC=300

usage() { echo "Usage: $0 [--module <name>] [--list] [--quiet] [--timeout N]" >&2; exit 2; }
while [[ $# -gt 0 ]]; do
    case "$1" in
        --module) [ $# -ge 2 ] || usage; MODULE_FILTER="$2"; shift 2 ;;
        --list) LIST_ONLY=1; shift ;;
        --quiet) QUIET=1; shift ;;
        --timeout) [ $# -ge 2 ] || usage; TIMEOUT_SEC="$2"; shift 2 ;;
        *) echo "run-declared-tests: unknown argument: $1" >&2; usage ;;
    esac
done
case "$TIMEOUT_SEC" in
    ''|*[!0-9]*|0) echo "run-declared-tests: --timeout must be a positive integer (got '$TIMEOUT_SEC')" >&2; exit 2 ;;
esac

# ── 1. Discover manifests ────────────────────────────────────────────────
MANIFESTS=()
for f in "$SUITE_ROOT"/skills/*/capability-manifest.json; do
    [ -f "$f" ] && MANIFESTS+=("$f")
done
for f in "$SUITE_ROOT"/core/*/capability-manifest.json; do
    [ -f "$f" ] && MANIFESTS+=("$f")
done

# Corrupt manifests must shrink nothing silently: count and fail (P5-17).
DISCOVERY_ERRORS=0
for f in "${MANIFESTS[@]}"; do
    if ! jq -e '.module and (.tests | type == "array" or . == null)' "$f" >/dev/null 2>&1; then
        echo "FAIL  corrupt or module-less manifest: $f" >&2
        DISCOVERY_ERRORS=$((DISCOVERY_ERRORS + 1))
    fi
done

if [ "$LIST_ONLY" -eq 1 ]; then
    # Read-only: no mkdir, no state. Honors --module. Missing declared
    # files and an empty/unknown-module result exit 1, never 0.
    echo "Declared tests (manifest-driven discovery):"
    echo "--------------------------------------------"
    declare -A LISTED=()
    LISTED_COUNT=0; MISSING_COUNT=0
    for f in "${MANIFESTS[@]}"; do
        mod=$(jq -r '.module // "unknown"' "$f" 2>/dev/null) || continue
        if [ -n "$MODULE_FILTER" ] && [ "$mod" != "$MODULE_FILTER" ]; then
            continue
        fi
        while IFS=$'\t' read -r path kind; do
            [ -z "$path" ] && continue
            if [ -z "${LISTED[$path]+_}" ]; then
                LISTED["$path"]=1
                LISTED_COUNT=$((LISTED_COUNT + 1))
                if [ -f "$SUITE_ROOT/$path" ]; then
                    printf '%s\t%s\t%s\n' "$mod" "$path" "${kind:-unit}"
                else
                    MISSING_COUNT=$((MISSING_COUNT + 1))
                    printf '%s\t%s\t%s\tMISSING\n' "$mod" "$path" "${kind:-unit}"
                fi
            fi
        done < <(jq -r '.tests[]? | [.path, (.kind // "unit")] | @tsv' "$f" 2>/dev/null)
    done
    if [ "$LISTED_COUNT" -eq 0 ]; then
        echo "verification: no declared tests found (module filter: '${MODULE_FILTER:-all}')" >&2
        exit 1
    fi
    [ "$DISCOVERY_ERRORS" -eq 0 ] && [ "$MISSING_COUNT" -eq 0 ] && exit 0 || exit 1
fi

mkdir -p "$WORKSPACE/memory"

# ── 2. Build the test plan (dedupe by path) ──────────────────────────────
declare -A PLAN     # path -> "kind"
declare -A OWNER    # path -> module that declared it (first)
declare -a ORDER=()
for f in "${MANIFESTS[@]}"; do
    mod=$(jq -r '.module // "unknown"' "$f" 2>/dev/null)
    if [ -n "$MODULE_FILTER" ] && [ "$mod" != "$MODULE_FILTER" ]; then
        continue
    fi
    while IFS=$'\t' read -r path kind; do
        [ -z "$path" ] && continue
        # Dedupe by path in BOTH modes: skills/executive-function and
        # core/executive (module core-executive) declare the same phase2/5/6
        # harnesses — without this, a targeted run would execute them twice.
        # Targeted mode only processes the filtered module's manifests
        # anyway, so dedupe loses nothing.
        if [ -z "${PLAN[$path]+_}" ]; then
            ORDER+=("$path")
            PLAN["$path"]="${kind:-unit}"
            OWNER["$path"]="$mod"
        fi
    done < <(jq -r '.tests[]? | [.path, (.kind // "unit")] | @tsv' "$f" 2>/dev/null)
done

# Minimum-plan floor for full sweeps: 56 declared tests at the 2026-12-18
# pen-test. A manifest-discovery break that shrinks the plan must red the
# gate, not pass a smaller sweep. Module-filtered runs are exempt.
# DECLARED_TEST_MIN lowers the floor for fixture/small suites only; it is
# validated fail-closed — a malformed value (abc, 0, -5, overflow-length)
# previously made the -lt test error/false and silently bypassed the floor.
if [ -z "$MODULE_FILTER" ]; then
    PLAN_MIN="${DECLARED_TEST_MIN:-50}"
    if ! [[ "$PLAN_MIN" =~ ^[0-9]{1,9}$ ]] || [ "$PLAN_MIN" -eq 0 ]; then
        echo "run-declared-tests: DECLARED_TEST_MIN must be a positive integer (got '$PLAN_MIN')" >&2
        exit 2
    fi
    if [ "${#ORDER[@]}" -lt "$PLAN_MIN" ]; then
        echo "verification: declared plan has ${#ORDER[@]} test(s), floor is $PLAN_MIN — discovery shrank" >&2
        exit 1
    fi
fi
if [ "${#ORDER[@]}" -eq 0 ]; then
    # Fail closed: a typo'd --module, corrupt manifests, or a wrong
    # SUITE_ROOT must never read as a green sweep (P5-17).
    echo "verification: no declared tests found (module filter: '${MODULE_FILTER:-all}')" >&2
    exit 1
fi
if [ "$DISCOVERY_ERRORS" -gt 0 ]; then
    echo "verification: $DISCOVERY_ERRORS corrupt manifest(s); sweep is incomplete" >&2
    exit 1
fi

# ── 3. Run the plan ──────────────────────────────────────────────────────
TOTAL=0; PASSED=0; FAILED=0
FAILED_PATHS=()
declare -A MOD_TESTS=() MOD_PASSED=() MOD_FAILED=()   # per-module breakdown for the ledger
NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# timeout(1) is GNU coreutils; not guaranteed on macOS (listed in requires.os).
# Fall back to a plain run when it's absent — applied in BOTH quiet and
# verbose modes so the region never fails with rc=127 on systems without it.
# Every test child gets a scratch WORKSPACE/BRAIN_WORKSPACE under /tmp:
# inheriting the daemon's BRAIN_WORKSPACE (live tree) let a sourced script
# flip a test's WORKSPACE to the live tree, whose EXIT trap then rm -rf'd it.
run_one() {
    local scratch rc output
    scratch=$(mktemp -d "${TMPDIR:-/tmp}/aibrain-test.XXXXXX")
    mkdir -p "$scratch/memory"
    if [ "$QUIET" -eq 1 ]; then
        output=$(mktemp)
        if command -v timeout >/dev/null 2>&1; then
            env -u WORKSPACE -u OPENCLAW_WORKSPACE BRAIN_WORKSPACE="$scratch" \
                timeout --kill-after=10 "$TIMEOUT_SEC" bash "$1" >"$output" 2>&1
        else
            env -u WORKSPACE -u OPENCLAW_WORKSPACE BRAIN_WORKSPACE="$scratch" \
                bash "$1" >"$output" 2>&1
        fi
        rc=$?
        if [ "$rc" -ne 0 ]; then
            echo "--- failing test output: $1 ---" >&2
            cat "$output" >&2
            echo "--- end failing test output: $1 ---" >&2
        fi
        rm -f "$output"
    else
        if command -v timeout >/dev/null 2>&1; then
            env -u WORKSPACE -u OPENCLAW_WORKSPACE BRAIN_WORKSPACE="$scratch" \
                timeout --kill-after=10 "$TIMEOUT_SEC" bash "$1"
        else
            env -u WORKSPACE -u OPENCLAW_WORKSPACE BRAIN_WORKSPACE="$scratch" \
                bash "$1"
        fi
        rc=$?
    fi
    case "$scratch" in /tmp/*) rm -rf -- "$scratch";; *) echo "REFUSING rm -rf outside /tmp: $scratch" >&2;; esac
    return "$rc"
}

for path in "${ORDER[@]}"; do
    kind="${PLAN[$path]}"
    owner="${OWNER[$path]}"
    test_file="$SUITE_ROOT/$path"
    TOTAL=$((TOTAL + 1))

    case "$path" in
        /*|*../*|*/..|..)
            FAILED=$((FAILED + 1))
            MOD_TESTS["$owner"]=$(( ${MOD_TESTS["$owner"]:-0} + 1 ))
            MOD_FAILED["$owner"]=$(( ${MOD_FAILED["$owner"]:-0} + 1 ))
            FAILED_PATHS+=("$owner:$path (escapes-suite-root)")
            echo "FAIL  $owner  $path  (declared path escapes suite root)" >&2
            continue ;;
    esac
    if [ ! -f "$test_file" ]; then
        FAILED=$((FAILED + 1))
        MOD_TESTS["$owner"]=$(( ${MOD_TESTS["$owner"]:-0} + 1 ))
        MOD_FAILED["$owner"]=$(( ${MOD_FAILED["$owner"]:-0} + 1 ))
        FAILED_PATHS+=("$owner:$path (missing)")
        echo "FAIL  $owner  $path  (declared test file missing at $test_file)" >&2
        continue
    fi

    start=$(date +%s)
    run_one "$test_file"
    rc=$?
    end=$(date +%s)
    dur=$((end - start))

    if [ "$rc" -eq 0 ]; then
        PASSED=$((PASSED + 1))
        MOD_TESTS["$owner"]=$(( ${MOD_TESTS["$owner"]:-0} + 1 ))
        MOD_PASSED["$owner"]=$(( ${MOD_PASSED["$owner"]:-0} + 1 ))
        [ "$QUIET" -eq 0 ] && echo "PASS  $owner  $path  (${dur}s)"
    else
        FAILED=$((FAILED + 1))
        MOD_TESTS["$owner"]=$(( ${MOD_TESTS["$owner"]:-0} + 1 ))
        MOD_FAILED["$owner"]=$(( ${MOD_FAILED["$owner"]:-0} + 1 ))
        FAILED_PATHS+=("$owner:$path (exit $rc)")
        echo "FAIL  $owner  $path  (exit $rc, ${dur}s)" >&2
    fi
done

# ── 4. Record state + report ledger ──────────────────────────────────────
echo "verification: $TOTAL declared test(s) — $PASSED passed, $FAILED failed"

# Payload keys use gate.sh's resolvable placeholder names (type/pattern/
# mitigation/description) so routes can surface WHICH module broke. Values are
# kept single-token (gate.sh word-splits arg templates), so pattern is the
# owner:path portion of the first failure — no spaces.
if [ -x "$PUBLISH_SH" ]; then
    if [ "$FAILED" -eq 0 ]; then
        "$PUBLISH_SH" --type verification --source verification-memory \
            --signal tests_passed --intensity 0.6 \
            --payload "{\"type\":\"tests_passed\",\"pattern\":\"all_declared_tests_green\",\"description\":\"${TOTAL}_tests_passed\"}" >/dev/null 2>&1 || true
    else
        first="${FAILED_PATHS[0]}"
        first_safe=$(printf '%s' "$first" | cut -d' ' -f1 | tr -c 'A-Za-z0-9_./:-' '_')  # drop "(exit N)"; no JSON injection via path
        "$PUBLISH_SH" --type verification --source verification-memory \
            --signal test_failure --intensity 0.8 \
            --payload "{\"type\":\"test_failure\",\"pattern\":\"$first_safe\",\"description\":\"${FAILED}_declared_tests_failed\"}" >/dev/null 2>&1 || true
    fi
fi

# State file (atomic write via tmp) — always JSON-valid via jq
if [ "${#FAILED_PATHS[@]}" -gt 0 ]; then
    FAILURES_JSON=$(printf '%s\n' "${FAILED_PATHS[@]}" | jq -R -s -c 'split("\n") | map(select(length > 0))')
else
    FAILURES_JSON="null"
fi
# Inspect only aggregate delivery health. No dispatch or remediation.
review=null
if [[ -d "$WORKSPACE/memory/thalamus-delivery-receipts" || -d "$WORKSPACE/memory/.signal-effects" ]]; then
    helper="$SCRIPT_DIR/../../thalamus-memory/scripts/delivery-receipts.py"
    summary=$(python3 "$helper" status "$WORKSPACE/memory/thalamus-delivery-receipts" 2>/dev/null) || true
    review=$(jq -ce 'select((.unresolved | type) == "array" and (.effects.stale | type) == "number") |
        {unresolved:(.unresolved | length), staleEffects:.effects.stale, unreadableEffects:.effects.unreadable}' \
        <<< "$summary") || review='{"inspectionFailed":true}'
fi
exec 202>"$STATE_FILE.lock" || exit 1
flock -w 10 202 || exit 1
jq -n \
    --argjson review "$review" --arg delivery "$delivery_id" --arg lastRun "$NOW" \
    --arg moduleFilter "${MODULE_FILTER:-all}" \
    --argjson tests "$TOTAL" --argjson passed "$PASSED" --argjson failed "$FAILED" \
    --argjson failures "$FAILURES_JSON" \
    '{schema: 1, lastRun: $lastRun, moduleFilter: $moduleFilter, totals: {tests: $tests, passed: $passed, failed: $failed, skipped: 0}, lastFailure: $failures}
      | if $review != null then .deliveryReview = $review else . end
      | if $delivery != "" then .lastDeliveryId = $delivery else . end' \
    > "$STATE_FILE.tmp" || exit 1
mv "$STATE_FILE.tmp" "$STATE_FILE" || exit 1
ack_failed=0
if [[ -n "$delivery_id" && "$FAILED" -eq 0 && "$TOTAL" -gt 0 ]]; then
    python3 "$receipt_helper" ack "$receipt_dir" "$delivery_id" verification-memory \
        "$(jq -nc --arg module "$MODULE_FILTER" --argjson total "$TOTAL" \
            '{module:$module,outcome:"tests_passed",tests:$total}')" || ack_failed=1
fi
exec 202>&-

# Per-module breakdown (owner -> {tests, passed, failed}) so history queries
# can compute per-region pass-rate trends from the append-only ledger.
MODULES_JSON="{}"
if [ "${#MOD_TESTS[@]}" -gt 0 ]; then
    MODULES_JSON=$(
        for m in "${!MOD_TESTS[@]}"; do
            jq -nc --arg m "$m" \
                --argjson t "${MOD_TESTS["$m"]:-0}" \
                --argjson p "${MOD_PASSED["$m"]:-0}" \
                --argjson f "${MOD_FAILED["$m"]:-0}" \
                '{key: $m, value: {tests: $t, passed: $p, failed: $f}}'
        done | jq -s 'from_entries'
    )
fi

# Append-only report ledger (one compact JSON record per line — true JSONL)
jq -nc --arg ts "$NOW" --arg filter "${MODULE_FILTER:-all}" \
    --argjson tests "$TOTAL" --argjson passed "$PASSED" --argjson failed "$FAILED" \
    --argjson failures "$(printf '%s\n' "${FAILED_PATHS[@]}" | jq -R -s -c 'split("\n") | map(select(length > 0))')" \
    --argjson modules "$MODULES_JSON" \
    '{ts: $ts, filter: $filter, totals: {tests: $tests, passed: $passed, failed: $failed}, failures: $failures, modules: $modules}' \
    >> "$REPORT_LOG" 2>/dev/null || LEDGER_FAILED=1

LEDGER_FAILED="${LEDGER_FAILED:-0}"
# ── 5. Regenerate human-readable state + dashboard fragment ─────────────
[ -x "$SCRIPT_DIR/sync-state.sh" ] && "$SCRIPT_DIR/sync-state.sh" >/dev/null 2>&1 || true

if [ "$FAILED" -gt 0 ] || [ "$LEDGER_FAILED" -ne 0 ]; then
    [ "$LEDGER_FAILED" -ne 0 ] && echo "verification: report ledger append FAILED" >&2
    exit 1
fi
exit "$ack_failed"
