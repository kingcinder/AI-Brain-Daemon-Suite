#!/bin/bash
# evaluate-proposal.sh — Sandbox + regression evaluation for one proposal.
#
# 1. check-target
# 2. Copy suite tree to temp sandbox suite
# 3. apply-patch into sandbox suite
# 4. Run gates: regression sweep (verification-memory declared-test sweep,
#    phase1 fallback) + daemon job-table check (deep-brain-kernel.py --check)
# 5. Score utility from measured metrics
# 6. Compare to baseline metrics for rollback thresholds
# 6b. Route stale proposals to manual review before automatic acceptance
#
# Usage:
#   evaluate-proposal.sh --proposal PATH.json [--suite-root PATH] [--timeout SEC]
# Env: WORKSPACE (for provenance / baseline metrics)
#
# Trust chain (C1/C4) — proposer code executes here, pre-approval: the
# declared-test sweep runs the proposer's modified module scripts, and a
# new_module proposal ships its own declared tests. Every such execution
# goes through run_isolated below:
#   * env -i with a fixed PATH and sandbox HOME/TMPDIR/WORKSPACE — no
#     inherited secrets, tokens, or caller env (incl. test-trap vars);
#   * an outer timeout and ulimit caps (CPU, file size, processes,
#     open files, no core dumps);
#   * when available, a user+network+pid namespace (unshare -r -n -p -f):
#     no network, and the process tree dies with the namespace.
# A new_module proposal's proposer-authored tests are REFUSED here
# (deferred to manual review) when namespace isolation is unavailable —
# running brand-new proposer code with only env/timeout/ulimit between
# it and the host is not isolation enough for pre-approval execution.
# RESIDUAL (documented, not solved here): even in namespace mode the
# filesystem is shared and the uid maps back to the daemon uid, so
# proposer code that writes live paths by absolute path can still reach
# them; env -i/timeout/ulimit bound secrets and resources, they do not
# contain writes. True containment needs a separate uid / container /
# read-only bind of the live tree. What this layer does guarantee: no
# inherited environment, no network (namespace mode), bounded runtime,
# and — via the snapshot + stamp binding below — code that mutates its
# own proposal during the sweep cannot get the mutated bytes stamped
# or deployed.

set -euo pipefail

# Temporary workspaces are allocated at different stages of evaluation.
# Register cleanup before any path can exit after one has been created.
BWS=""
SB=""
EVAL_SNAPSHOT=""
cleanup() {
  local status=$?
  trap - EXIT
  [ -z "$SB" ] || rm -rf -- "$SB" || true
  [ -z "$BWS" ] || rm -rf -- "$BWS" || true
  [ -z "$EVAL_SNAPSHOT" ] || rm -f -- "$EVAL_SNAPSHOT" || true
  exit "$status"
}
trap cleanup EXIT

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SELF_DIR/../.." && pwd)"
SUITE_ROOT="$ROOT"
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
PROPOSAL=""
TIMEOUT="${SANDBOX_TIMEOUT:-180}"
THRESH="${EVALUATE_THRESHOLDS_PATH:-$SELF_DIR/thresholds.json}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --proposal) PROPOSAL="$2"; shift 2 ;;
    --suite-root) SUITE_ROOT="$2"; shift 2 ;;
    --timeout) TIMEOUT="$2"; shift 2 ;;
    --workspace) WORKSPACE="$2"; shift 2 ;;
    *) shift ;;
  esac
done

# Per-test timeout floor for the regression sweep (also used when measuring the
# baseline): honor the sandbox budget but never go below the verification
# region's own 300s default — a tight SANDBOX_TIMEOUT must not kill a
# legitimately-running harness and falsely reject a good proposal. Computed
# AFTER arg parsing so an explicit --timeout is honored.
GATE_TIMEOUT="$TIMEOUT"
if ! [ "$GATE_TIMEOUT" -ge 300 ] 2>/dev/null; then
  GATE_TIMEOUT=300
fi
# GNU coreutils timeout(1) is not guaranteed on macOS; run-declared-tests.sh has
# its own per-test timeout fallback, so skip the outer wrapper when absent.
if command -v timeout >/dev/null 2>&1; then
  HAVE_TIMEOUT=1
else
  HAVE_TIMEOUT=0
fi

# ── Isolation for proposer-influenced execution (C1) ────────────────────────
# Probe the exact namespace form run_isolated will use; a host where
# unprivileged user namespaces are disabled (or macOS, no unshare at
# all) falls back to env/timeout/ulimit only, and new_module proposals
# are deferred rather than executed in that mode (see header).
ISOLATION_MODE="env-timeout-ulimit"
if command -v unshare >/dev/null 2>&1 \
   && unshare -r -n -p -f --kill-child true 2>/dev/null; then
  ISOLATION_MODE="namespace-user-net-pid"
fi
# Outer wall-clock cap for a full sweep: the per-test GATE_TIMEOUT floor
# is 300s and a healthy full sweep runs ~160s, so the outer cap must
# clear both without letting a pathological sweep run unbounded (the
# candidate sweep previously had no outer timeout at all).
SWEEP_OUTER_TIMEOUT=$((GATE_TIMEOUT + 600))
[ "$SWEEP_OUTER_TIMEOUT" -ge 900 ] || SWEEP_OUTER_TIMEOUT=900

# run_isolated <cwd> <workspace> <timeout-sec> <cmd...>
# Runs cmd with cwd=<cwd> (the suite root under test), a scrubbed
# environment pointing WORKSPACE/BRAIN_WORKSPACE/HOME/TMPDIR inside
# <workspace>, resource caps, an outer timeout, and namespace isolation
# when probed available. The only extra env ever conveyed is via
# ISOLATED_EXTRA_ENV, set by this script itself (job-table gate flag) —
# never inherited from the caller.
ISOLATED_EXTRA_ENV=()
# Isolated PATH: fixed system dirs plus the directories of the operator's
# resolved bc/jq/python3. Declared tests legitimately need those tools, and
# on CI python3 (with pytest/torch for womb fixtures) lives in a
# hosted-toolcache dir outside the system PATH — stripping it made the
# candidate sweep fail on missing tools, not on the proposal. Only dirs of
# tools resolved by this trusted process are added, never caller PATH
# wholesale, and never a relative entry.
ISOLATED_PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
for _tool in bc jq python3; do
  _resolved=$(command -v "$_tool" 2>/dev/null || true)
  case "$_resolved" in
    /*/*)
      _dir=${_resolved%/*}
      case ":$ISOLATED_PATH:" in
        *":$_dir:"*) ;;
        *) ISOLATED_PATH="$_dir:$ISOLATED_PATH" ;;
      esac
      ;;
  esac
done
unset _tool _resolved _dir
run_isolated() {
  local cwd="$1" ws="$2" tmo="$3"
  shift 3
  mkdir -p "$ws/home" "$ws/tmp"
  local -a prefix=()
  if [ "$ISOLATION_MODE" = "namespace-user-net-pid" ]; then
    prefix+=(unshare -r -n -p -f --kill-child)
  fi
  if [ "$HAVE_TIMEOUT" -eq 1 ]; then
    prefix+=(timeout --signal=TERM --kill-after=10 "$tmo")
  fi
  (
    cd "$cwd" && "${prefix[@]}" \
      env -i \
        PATH="$ISOLATED_PATH" \
        HOME="$ws/home" \
        TMPDIR="$ws/tmp" \
        WORKSPACE="$ws" \
        BRAIN_WORKSPACE="$ws" \
        SUITE_ROOT="$cwd" \
        LANG="C.UTF-8" \
        LC_ALL="C.UTF-8" \
        TERM="dumb" \
        SANDBOX="1" \
        EVALUATE_ISOLATION="$ISOLATION_MODE" \
        "${ISOLATED_EXTRA_ENV[@]}" \
        bash -c '
          # Loopback only: a fresh net namespace has lo down, which
          # would break hermetic tests that bind/connect localhost;
          # external network stays unreachable either way.
          ip link set lo up 2>/dev/null || true
          ulimit -c 0 2>/dev/null || true
          ulimit -t "$1" 2>/dev/null || true
          ulimit -f 262144 2>/dev/null || true
          ulimit -n 1024 2>/dev/null || true
          ulimit -u 2048 2>/dev/null || true
          shift
          exec "$@"
        ' evaluate-isolated $((tmo + 60)) "$@"
  )
}

# Stored-state numerics are data, never code: validate at read, pass via
# argv, and fail closed (reject) on a non-numeric baseline/threshold value
# instead of splicing it into python3 -c.
_is_num() { [[ ${1:-} =~ ^-?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][-+]?[0-9]+)?$ ]]; }
_is_uint() { [[ ${1:-} =~ ^[0-9]{1,19}$ ]]; }

[ -f "$PROPOSAL" ] || { echo "evaluate requires --proposal" >&2; exit 2; }
PID=$(jq -r '.proposal_id // empty' "$PROPOSAL")
# proposal_id becomes a path component (backups/<id>/, deploys/<id>.json,
# proposals/<id>.json) — validate with the shared pathguard definition
# before any filesystem use.
valid_pid() {
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 -c \
    'import pathguard, sys; sys.exit(0 if pathguard.valid_proposal_id(sys.argv[1]) else 1)' "$1"
}
if ! valid_pid "$PID"; then
  echo '{"accepted":false,"stage":"proposal-id","reason":"invalid_proposal_id"}'
  exit 1
fi

# Snapshot the evaluated bytes (C4): everything below — check-target,
# age gate, apply-patch, target lists — reads this private copy, never
# the handed file again. Proposer code running in the sweep therefore
# cannot mutate the proposal mid-evaluation and have the mutated bytes
# stamped (the stamp below binds EVALUATED_HASH, and the store record
# must hash to the same value or nothing is stamped). The snapshot path
# is never passed to isolated execution (env -i, no argv mention).
proposal_hash() {
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 -c \
    'import json,pathguard,sys; print(pathguard.proposal_content_hash(json.load(open(sys.argv[1]))))' "$1"
}
EVAL_SNAPSHOT=$(mktemp "${TMPDIR:-/tmp}/aibrain-eval-proposal.XXXXXX")
cp -- "$PROPOSAL" "$EVAL_SNAPSHOT"
chmod 400 "$EVAL_SNAPSHOT" 2>/dev/null || true
PROPOSAL="$EVAL_SNAPSHOT"
EVALUATED_HASH=$(proposal_hash "$PROPOSAL")

# New-module proposer tests require namespace isolation (C1): a
# new_module proposal's declared tests are proposer-authored code that
# has never run anywhere; executing them pre-approval under only
# env/timeout/ulimit is refused and deferred to manual review instead.
# Existing-module proposals still evaluate in fallback mode (their
# declared tests are the live grader invoking modified module code —
# residual documented in the header).
if [ "$(jq -r '.new_module == true' "$PROPOSAL" 2>/dev/null)" = "true" ] \
   && [ "$ISOLATION_MODE" != "namespace-user-net-pid" ]; then
  jq -nc --arg pid "$PID" --arg iso "$ISOLATION_MODE" --arg h "$EVALUATED_HASH" \
    '{proposal_id:$pid, accepted:false, stage:"isolation",
      reason:"new_module_proposer_tests_require_namespace_isolation",
      route:"manual-review", isolation:$iso, content_hash:$h}'
  exit 0
fi

# Per-proposal evaluate flock (C11): parallel evaluations of the same
# proposal raced on status/scores/graduation/baseline (torn JSON,
# accepted<->rejected flips, evaluate mutating state during a locked
# deploy). Serialize same-proposal evaluations on fd 9 for the whole
# run; distinct proposals still evaluate concurrently, and the shared
# state files below take a short state lock around each write.
# (Not the deploy rwlock read side: deploy holds the write lock while
# calling evaluate, so taking the read side here would self-deadlock.)
mkdir -p "$WORKSPACE/memory/self-mod/locks"
exec 9>>"$WORKSPACE/memory/self-mod/locks/evaluate-${PID}.lock"
if ! flock -w 900 9; then
  echo '{"accepted":false,"stage":"evaluate-lock","reason":"evaluate_lock_timeout"}'
  exit 1
fi

CHECK_JSON=$(bash "$SELF_DIR/check-target.sh" --suite-root "$SUITE_ROOT" --proposal "$PROPOSAL" 2>/dev/null) || {
  # Checklist / target gate failure resets review-frequency clean streak
  WORKSPACE="$WORKSPACE" bash "$SELF_DIR/graduation-tracker.sh" record-failure \
    --proposal-id "$PID" --reason "check-target-failed" >/dev/null 2>&1 || true
  echo "$CHECK_JSON" | jq -c --arg pid "$PID" '{proposal_id:$pid, accepted:false, stage:"check-target", check:.}' 2>/dev/null \
    || jq -nc --arg pid "$PID" '{proposal_id:$pid, accepted:false, stage:"check-target"}'
  exit 1
}

# Step 6b: proposal age is measured from created_at (proposal-store's UTC
# ISO-8601 field). The window comes from autonomy.window_days in thresholds.json.
# Missing, malformed, future, or timezone-naive timestamps and invalid config
# fail closed to manual review.
AGE_RESULT=$(python3 - "$PROPOSAL" "$THRESH" <<'PY'
import json, sys
from datetime import datetime, timezone, timedelta
try:
    with open(sys.argv[2], encoding="utf-8") as thresholds_file:
        window_days = json.load(thresholds_file)["autonomy"]["window_days"]
    if isinstance(window_days, bool) or not isinstance(window_days, int) or window_days <= 0:
        raise ValueError("autonomy.window_days must be a positive integer")
except Exception:
    print(json.dumps({"route": "manual-review", "reason": "autonomy_window_days_missing_invalid_or_unreadable"}))
    sys.exit(0)
try:
    value = json.load(open(sys.argv[1], encoding="utf-8")).get("created_at")
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing created_at")
    created = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if created.tzinfo is None:
        raise ValueError("created_at has no timezone")
    age = datetime.now(timezone.utc) - created.astimezone(timezone.utc)
    route = "manual-review" if age < timedelta(0) or age >= timedelta(days=window_days) else "evaluate"
except Exception:
    route = "manual-review"
print(json.dumps({"route": route, "reason": f"created_at_missing_invalid_or_at_least_{window_days}_days_old"}))
PY
)
AGE_ROUTE=$(echo "$AGE_RESULT" | jq -r '.route')
if [ "$AGE_ROUTE" = "manual-review" ]; then
  AGE_REASON=$(echo "$AGE_RESULT" | jq -r '.reason')
  jq -nc --arg pid "$PID" --arg reason "$AGE_REASON" \
    '{proposal_id:$pid, accepted:false, stage:"age-gate", reason:$reason, route:"manual-review"}'
  exit 0
fi

# Baseline metrics (from workspace if present)
# Spec: latency increase is relative to a measured baseline latency (seconds).
# If latency_sec is missing, measure a baseline regression run once (no patch)
# and persist it so latency_checked stays true thereafter.
BASE_TS=0.7
BASE_LAT_SEC=""
BASE_MEM=1.0
BASELINE_METRICS="$WORKSPACE/memory/self-mod/baseline-metrics.json"
mkdir -p "$WORKSPACE/memory/self-mod"
BASELINE_METHOD=""
if [ -f "$BASELINE_METRICS" ]; then
  BASE_TS=$(jq -r '.task_success // 0.7' "$BASELINE_METRICS")
  BASE_LAT_SEC=$(jq -r '.latency_sec // .baseline_latency_sec // empty' "$BASELINE_METRICS")
  BASE_MEM=$(jq -r '.memory_kv_norm // 1.0' "$BASELINE_METRICS")
  BASELINE_METHOD=$(jq -r '.method // ""' "$BASELINE_METRICS")
  # Type-check every numeric baseline field before any use. A crafted or
  # corrupt baseline must reject, never reach an interpreter as code.
  if ! _is_num "$BASE_TS" || ! _is_num "$BASE_MEM" \
      || { [ -n "$BASE_LAT_SEC" ] && [ "$BASE_LAT_SEC" != "null" ] && ! _is_num "$BASE_LAT_SEC"; }; then
    echo '{"accepted":false,"stage":"baseline-metrics","reason":"non_numeric_baseline_metrics"}'
    exit 1
  fi
fi
# The regression gate is now the verification-memory declared-test sweep (or the
# phase1 harness on installs without the verification region). Baseline latency
# must be measured with the SAME workload as the candidate, or the latency rule
# compares apples to oranges — so re-measure when missing OR when the stored
# method is stale (e.g. a phase1-based baseline persisted before this upgrade).
SWEEP_SH="$SUITE_ROOT/skills/verification-memory/scripts/run-declared-tests.sh"
GATE_METHOD="phase1"
[ -f "$SWEEP_SH" ] && GATE_METHOD="verification-sweep"
if [ -z "$BASE_LAT_SEC" ] || [ "$BASE_LAT_SEC" = "null" ] || [ "$BASELINE_METHOD" != "$GATE_METHOD" ]; then
  echo "evaluate-proposal: measuring latency baseline ($GATE_METHOD)..." >&2
  BWS=$(mktemp -d "${TMPDIR:-/tmp}/aibrain-baseline.XXXXXX")
  B0=$(date +%s%N)
  if [ -f "$SWEEP_SH" ]; then
    # Sweep isolated (run_isolated: env -i, sandbox WORKSPACE/HOME,
    # timeout, ulimit, namespace when available): it publishes signals
    # and writes verification state that must never land in the live
    # brain. Outer timeout 600 keeps a pathological baseline from
    # stalling evaluation; a timeout here only inflates the baseline
    # (fail-safe for the latency rule).
    set +e
    run_isolated "$SUITE_ROOT" "$BWS" 600 \
      bash "$SWEEP_SH" --quiet --timeout "$GATE_TIMEOUT" >"$BWS/baseline_sweep.out" 2>&1
    set -e
  elif [ -f "$SUITE_ROOT/tests/run_phase1_harness.sh" ]; then
    set +e
    run_isolated "$SUITE_ROOT" "$BWS" 90 \
      bash tests/run_phase1_harness.sh >"$BWS/baseline_harness.out" 2>&1
    set -e
  else
    sleep 0.05
  fi
  B1=$(date +%s%N)
  rm -rf "$BWS"
  _is_uint "$B0" && _is_uint "$B1" || { echo '{"accepted":false,"stage":"baseline-metrics","reason":"invalid_baseline_clock"}'; exit 1; }
  BASE_LAT_SEC=$(python3 -c 'import sys; print(round((int(sys.argv[2])-int(sys.argv[1]))/1e9, 4))' "$B0" "$B1")
  # Never store zero
  python3 -c 'import sys; sys.exit(0 if float(sys.argv[1])>0.01 else 1)' "$BASE_LAT_SEC" || BASE_LAT_SEC=0.05
  # Transactional baseline publish (C11): write a same-dir temp, then
  # rename under the shared state lock so parallel evaluations cannot
  # tear baseline-metrics.json. Numerics were _is_num-validated at read
  # (or are defaults / clock-derived) and reach python via argv only.
  _BASE_TMP=$(mktemp "$WORKSPACE/memory/self-mod/.baseline.XXXXXX")
  jq -nc --argjson ts "$BASE_TS" --argjson lat "$BASE_LAT_SEC" --argjson mem "$BASE_MEM" --arg m "$GATE_METHOD" \
    '{task_success:$ts, latency_sec:$lat, memory_kv_norm:$mem, method:$m, source:"evaluate-proposal-measured", measured_at:(now|todateiso8601)}' \
    > "$_BASE_TMP" 2>/dev/null || \
  python3 -c 'import json,sys,time; json.dump({"task_success":float(sys.argv[1]),"latency_sec":float(sys.argv[2]),"memory_kv_norm":float(sys.argv[3]),"method":sys.argv[4],"source":"evaluate-proposal-measured","measured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}, open(sys.argv[5],"w"), indent=2)' \
    "$BASE_TS" "$BASE_LAT_SEC" "$BASE_MEM" "$GATE_METHOD" "$_BASE_TMP"
  ( flock -w 30 8 || exit 1; mv -f "$_BASE_TMP" "$BASELINE_METRICS" ) \
    8>>"$WORKSPACE/memory/self-mod/.state.lock"
  echo "evaluate-proposal: baseline latency_sec=$BASE_LAT_SEC (method=$GATE_METHOD)" >&2
fi
BASE_U=$(bash "$ROOT/core/utility/score-utility.sh" \
  --task-success "$BASE_TS" --resource-cost 0.2 --error-rate 0.0 --regression-penalty 0.0 | jq -r .U)
_is_num "$BASE_U" || { echo '{"accepted":false,"stage":"utility","reason":"non_numeric_baseline_utility"}'; exit 1; }

# Sandbox suite copy (skills + core scripts under evaluation — not full .git)
SB=$(mktemp -d "${TMPDIR:-/tmp}/aibrain-eval.XXXXXX")

mkdir -p "$SB/suite"
# Lightweight copy: skills + core + tests (enough to apply patch + run harnesses)
for d in skills core tests; do
  if [ -d "$SUITE_ROOT/$d" ]; then
    # Preserve modes/timestamps/symlinks, but ownership preservation must
    # not kill evaluation: on filesystems that refuse chown (mapped-uid
    # mounts, suite owned by another user) plain `cp -a` copies everything
    # and still exits nonzero, which set -e turned into a hard failure
    # before any gate ran. GNU cp can skip ownership; BSD cp rejects the
    # flag immediately (copying nothing), so fall back to plain cp -a there.
    cp -a --no-preserve=ownership "$SUITE_ROOT/$d" "$SB/suite/" 2>/dev/null \
      || cp -a "$SUITE_ROOT/$d" "$SB/suite/"
  fi
done
# Root-level files the declared-test sweep reads (audited 2026-12-18 against
# every capability-manifest tests entry): deep-brain-kernel.py (phase
# harnesses + job-table gate), README.md (tests/test_organ_roster.sh),
# brain-daemon.sh (tests/test_immune_system.sh). Omitting any of these caps
# the sandbox sweep below green and rejects every proposal, however healthy
# the suite is. Keep this list in sync when a declared test starts reading
# another root-level file.
for f in deep-brain-kernel.py README.md brain-daemon.sh; do
  if [ -f "$SUITE_ROOT/$f" ]; then
    cp -a "$SUITE_ROOT/$f" "$SB/suite/" 2>/dev/null || true
  fi
done

APPLY=$(bash "$SELF_DIR/apply-patch.sh" --suite-root "$SB/suite" --proposal "$PROPOSAL") || {
  jq -nc --arg pid "$PID" --arg err "$APPLY" \
    '{proposal_id:$pid, accepted:false, stage:"apply-patch", error:$err}'
  exit 1
}

# Regression gate: run the verification region's manifest-driven sweep — every
# test each module declared in its capability-manifest.json — inside the sandbox
# suite, so a proposal that breaks ANY declared test is rejected before deploy.
# Falls back to the phase1 harness (older installs / minimal test fixtures),
# then to bash -n syntax checks of the applied targets.
#
# The sweep runs with an isolated WORKSPACE so sandbox state and signals never
# clobber the live brain's verification memory or signal log.
VERIFY_SH="$SB/suite/skills/verification-memory/scripts/run-declared-tests.sh"
REG_RC=0
REG_OUT=""
START=$(date +%s%N)
set +e
if [ -f "$VERIFY_SH" ]; then
  echo "evaluate-proposal: regression gate: verification-memory declared-test sweep (isolation=$ISOLATION_MODE)" >&2
  REG_OUT=$(run_isolated "$SB/suite" "$SB/ws" "$SWEEP_OUTER_TIMEOUT" \
    bash "$VERIFY_SH" --quiet --timeout "$GATE_TIMEOUT" 2>&1)
  REG_RC=$?
elif [ -f "$SB/suite/tests/run_phase1_harness.sh" ]; then
  # Fallback: phase1 harness (pre-verification-region installs / minimal fixtures)
  echo "evaluate-proposal: regression gate: phase1 harness (fallback, isolation=$ISOLATION_MODE)" >&2
  REG_OUT=$(run_isolated "$SB/suite" "$SB/ws" "$GATE_TIMEOUT" \
    bash tests/run_phase1_harness.sh 2>&1)
  REG_RC=$?
else
  # Last resort: syntax-check applied targets
  echo "evaluate-proposal: regression gate: bash -n syntax check (no harness)" >&2
  REG_OUT="no verification region or phase1 harness; bash -n targets"
  while IFS= read -r t; do
    [ -z "$t" ] && continue
    if [ -f "$SB/suite/$t" ] && [[ "$t" == *.sh ]]; then
      bash -n "$SB/suite/$t" 2>>"$SB/bashn.err"
      REG_RC=$((REG_RC + $?))
    fi
  done < <(jq -r '(.target_paths // .targets // [])[]?' "$PROPOSAL")
  [ -f "$SB/bashn.err" ] && REG_OUT=$(cat "$SB/bashn.err")
fi
set -e
END=$(date +%s%N)
_is_uint "$START" && _is_uint "$END" || { echo '{"accepted":false,"stage":"timing","reason":"invalid_clock"}'; exit 1; }
ELAPSED_NS=$((10#$END - 10#$START))
ELAPSED_SEC=$(python3 -c 'import sys; print(round(int(sys.argv[1])/1e9, 4))' "$ELAPSED_NS")

# Phase 3.4: Cross-skill regression — when a proposal targets a specific
# skill, also run the tests of skills that import or source from that skill
# (detected via cross-references in scripts). This catches cascading
# breakage that a single-module sweep would miss.
CROSS_REF_SKILLS=()
for target_t in $(jq -r '(.target_paths // .targets // [])[]?' "$PROPOSAL" 2>/dev/null); do
  skill_name=$(echo "$target_t" | sed -n 's|^skills/\([^/]*\)/.*|\1|p')
  [ -z "$skill_name" ] && continue
  # Find other skills that reference this skill's scripts (use word-boundary
  # matching to avoid false positives — e.g. "social" shouldn't match "unsocial")
  while IFS= read -r ref_file; do
    ref_skill=$(echo "$ref_file" | sed -n 's|.*/skills/\([^/]*\)/.*|\1|p')
    if [ -n "$ref_skill" ] && [ "$ref_skill" != "$skill_name" ]; then
      CROSS_REF_SKILLS+=("$ref_skill")
    fi
  done < <(grep -rl "${skill_name}-memory\|${skill_name}/" "$SB/suite/skills/" --include='*.sh' 2>/dev/null | head -10)
done
# Deduplicate
declare -A CR_SEEN
clean_cross=()
for cs in "${CROSS_REF_SKILLS[@]}"; do
  if [ -z "${CR_SEEN[$cs]:-}" ]; then
    CR_SEEN[$cs]=1
    clean_cross+=("$cs")
  fi
done
if [ ${#clean_cross[@]} -gt 0 ]; then
  echo "evaluate-proposal: cross-skill regression check for: ${clean_cross[*]}" >&2
  for cs in "${clean_cross[@]}"; do
    cs_test=$(find "$SB/suite/skills/$cs" -name 'test_*.sh' -o -name 'run_*.sh' 2>/dev/null | head -1)
    if [ -n "$cs_test" ] && [ -f "$cs_test" ]; then
      set +e
      CROSS_OUT=$(run_isolated "$SB/suite" "$SB/ws" "$GATE_TIMEOUT" \
        bash "$cs_test" 2>&1)
      CROSS_RC=$?
      set -e
      if [ "$CROSS_RC" -ne 0 ]; then
        REG_RC=$CROSS_RC
        REG_OUT="$REG_OUT\nCROSS-SKILL FAILURE ($cs): $CROSS_OUT"
        echo "evaluate-proposal: cross-skill regression FAILED for $cs (rc=$CROSS_RC)" >&2
      fi
    fi
  done
fi

# Job-table gate: run deep-brain-kernel.py --check against the PATCHED sandbox
# suite (kernel + skills copies) so a proposal that breaks a daemon job target
# — deletes a script a job references (MISSING), or truncates it to empty
# (EXISTS-BUT-EMPTY; a `content` write on an existing file preserves its mode,
# so emptiness is the vector, not lost exec bit) — is rejected before deploy,
# not just at PR time. Minute collisions can't currently be introduced via
# self-mod (root-level deep-brain-kernel.py fails check-target's manifest
# rule), but this guards that path too. Runs AFTER the elapsed measurement so
# the gate's ~1s overhead never skews the latency rule (candidate vs
# sweep-only baseline). --check is read-only; WORKSPACE=$SB/suite makes
# SKILLS_DIR resolve the patched scripts. Atlas-shim presence is a host concern
# proposal can't fix, so skip it — same semantics as the CI gate.
CK_RC=0
CK_OUT=""
if [ -f "$SB/suite/deep-brain-kernel.py" ]; then
  echo "evaluate-proposal: job-table gate: deep-brain-kernel.py --check" >&2
  set +e
  # WORKSPACE=$SB/suite makes SKILLS_DIR resolve the patched scripts;
  # the skip-atlas flag is conveyed as the one explicit extra env var
  # (set here, never inherited). Timeout bounds the check (~1s healthy).
  ISOLATED_EXTRA_ENV=("DEEP_BRAIN_KERNEL_SKIP_ATLAS_CHECK=1")
  CK_OUT=$(run_isolated "$SB/suite" "$SB/suite" 120 \
    python3 deep-brain-kernel.py --check 2>&1)
  CK_RC=$?
  ISOLATED_EXTRA_ENV=()
  set -e
else
  echo "evaluate-proposal: job-table gate: skipped (no deep-brain-kernel.py in sandbox suite)" >&2
fi

# Combined gate: the sweep OR the job-table check failing rejects the proposal.
REG_FAIL=0
[ "$REG_RC" -ne 0 ] && REG_FAIL=1
[ "$CK_RC" -ne 0 ] && REG_FAIL=1
# Combined rc for downstream records — sweep-first: only fall back to the
# check's rc when the sweep itself was green (a check failure with a green
# sweep is not a sweep rc=0 case).
GATE_RC=$REG_RC
[ "$GATE_RC" -eq 0 ] && [ "$CK_RC" -ne 0 ] && GATE_RC=$CK_RC
# Surface which gate(s) broke (REG_OUT holds the sweep's FAIL lines; CK_OUT the
# --check COLLISION/MISSING/NOT-EXECUTABLE lines)
if [ "$REG_FAIL" -ne 0 ]; then
  echo "evaluate-proposal: gates failed (reg_rc=$REG_RC ck_rc=$CK_RC):" >&2
  if [ "$REG_RC" -ne 0 ] && [ -n "$REG_OUT" ]; then
    echo "$REG_OUT" | tail -20 >&2
  fi
  if [ "$CK_RC" -ne 0 ] && [ -n "$CK_OUT" ]; then
    echo "job-table check problems:" >&2
    echo "$CK_OUT" | grep -E 'COLLISION|MISSING|NOT-EXECUTABLE|EMPTY|problem' | tail -20 >&2
  fi
fi

# Derive post metrics
# task_success: 1.0 if tests pass else 0.0 (binary for harness)
# resource_cost: relative to the measured baseline workload (see RC_COST)
# error_rate: 1 if fail else 0
# regression_penalty: 1 if fail else 0
TS=$( [ "$REG_FAIL" -eq 0 ] && echo 1.0 || echo 0.0 )
# Resource cost, like-for-like (fix 2026-11-19, Atlas): the old absolute
# elapsed/60s cap predated the full verification-sweep gate (~160s), so every
# sweep-gated candidate scored RC=1.0 while baseline U was computed with a
# flat RC=0.2 — no candidate could ever beat baseline U and the graduation
# gate was mathematically unpassable. Now: a candidate that costs the
# baseline workload's own measured time scores the baseline's own 0.2;
# slower costs more, faster costs less. Falls back to the 60s cap when no
# measured baseline latency exists.
if [ -n "${BASE_LAT_SEC:-}" ] && [ "$BASE_LAT_SEC" != "null" ] && _is_num "$BASE_LAT_SEC" \
    && python3 -c 'import sys; sys.exit(0 if float(sys.argv[1])>0 else 1)' "$BASE_LAT_SEC" 2>/dev/null; then
  RC_COST=$(python3 -c 'import sys; print(min(1.0, max(0.0, float(sys.argv[1])/float(sys.argv[2])*0.2)))' "$ELAPSED_SEC" "$BASE_LAT_SEC")
else
  RC_COST=$(python3 -c 'import sys; print(min(1.0, max(0.0, float(sys.argv[1])/60.0)))' "$ELAPSED_SEC")
fi
ER=$( [ "$REG_FAIL" -eq 0 ] && echo 0.0 || echo 1.0 )
RP=$( [ "$REG_FAIL" -eq 0 ] && echo 0.0 || echo 1.0 )

UTIL=$(bash "$ROOT/core/utility/score-utility.sh" \
  --task-success "$TS" --resource-cost "$RC_COST" --error-rate "$ER" --regression-penalty "$RP")
U=$(echo "$UTIL" | jq -r .U)
_is_num "$U" || { echo '{"accepted":false,"stage":"utility","reason":"non_numeric_candidate_utility"}'; exit 1; }

# Rollback threshold checks vs baseline
python3 - "$THRESH" "$BASE_TS" "$TS" "${BASE_LAT_SEC:-}" "$ELAPSED_SEC" "$BASE_MEM" "$REG_FAIL" "$BASE_U" "$U" <<'PY' > "$SB/threshold.json"
import json,sys
th=json.loads(open(sys.argv[1]).read())["rollback"]
base_ts, ts = float(sys.argv[2]), float(sys.argv[3])
base_lat_raw, lat = sys.argv[4], float(sys.argv[5])
base_mem = float(sys.argv[6])
reg_fail = int(sys.argv[7])
base_u, u = float(sys.argv[8]), float(sys.argv[9])
# Only compute latency increase when a measured baseline latency_sec exists.
# Missing baseline → skip latency rule (do not treat unitless 1.0 as 1 second).
lat_increase = 0.0
lat_checked = False
if base_lat_raw not in ("", "null", "None"):
    base_lat = float(base_lat_raw)
    if base_lat > 0:
        lat_increase = (lat / base_lat - 1.0)
        lat_checked = True
mem_increase = 0.0  # offline eval has no sibling KV measure yet (documented deviation)
ts_decrease = base_ts - ts
breaches=[]
if ts_decrease > th["task_success_decrease_max"]:
    breaches.append({"rule":"task_success_decrease","value":ts_decrease,"max":th["task_success_decrease_max"]})
if lat_checked and lat_increase > th["latency_increase_max"]:
    breaches.append({"rule":"latency_increase","value":lat_increase,"max":th["latency_increase_max"]})
if mem_increase > th["memory_kv_increase_max"]:
    breaches.append({"rule":"memory_kv_increase","value":mem_increase,"max":th["memory_kv_increase_max"]})
if th.get("any_regression_failure") and reg_fail:
    breaches.append({"rule":"regression_failure","value":reg_fail})
print(json.dumps({
    "breaches": breaches,
    "rollback_required": len(breaches)>0,
    "metrics": {
        "task_success": ts,
        "latency_sec": lat,
        "latency_increase": lat_increase,
        "latency_checked": lat_checked,
        "memory_kv_increase": mem_increase,
        "task_success_decrease": ts_decrease,
        "regression_failed": bool(reg_fail),
        "baseline_U": base_u,
        "candidate_U": u,
    }
}, indent=2))
PY

THR=$(cat "$SB/threshold.json")
ROLLBACK=$(echo "$THR" | jq -r .rollback_required)

# ── Closed-loop: cerebellum calibration → deploy confidence ───────────────
# When the cerebellum's globalCalibration is low (the agent's execution
# accuracy is "shaky"), relax the strict utility-improvement requirement —
# it's not fair to reject every proposal when the metrics themselves are
# noisy. High calibration keeps the strict gate.
CEREBELLUM_CAL=0.5
CEREB_STATE="$WORKSPACE/memory/cerebellum-state.json"
if [ -f "$CEREB_STATE" ]; then
    CEREBELLUM_CAL=$(jq -r '.globalCalibration // 0.5' "$CEREB_STATE" 2>/dev/null || echo "0.5")
fi
UTILITY_SLACK=0.0
# Only a well-formed calibration in [0,1] may relax the gate; anything
# else (crafted string, negative, >1) grants no slack.
if _is_num "$CEREBELLUM_CAL" && python3 -c 'import sys; v=float(sys.argv[1]); sys.exit(0 if 0 <= v < 0.5 else 1)' "$CEREBELLUM_CAL" 2>/dev/null; then
    # Low calibration: allow utility to be up to 10% below baseline before rejecting
    UTILITY_SLACK=0.10
fi

# Asymmetric graduation
GRAD=$(jq -r '.graduation' "$THRESH")
REQUIRE_IMPROVE=$(echo "$GRAD" | jq -r '.require_utility_improvement // true')
REQUIRE_SB=$(echo "$GRAD" | jq -r '.require_sandbox_success // true')

ACCEPTED=true
REASON=""
if [ "$REQUIRE_SB" = "true" ] && [ "$REG_FAIL" -ne 0 ]; then
  ACCEPTED=false
  if [ "$CK_RC" -ne 0 ] && [ "$REG_RC" -eq 0 ]; then
    # Only the job-table gate broke (sweep was green)
    REASON="job_table_failed"
  else
    REASON="regression_failed"
  fi
fi
if [ "$ROLLBACK" = "true" ]; then
  ACCEPTED=false
  REASON="${REASON:+$REASON;}rollback_threshold_breach"
fi
if [ "$REQUIRE_IMPROVE" = "true" ]; then
  # U must be strictly greater than baseline U (minus cerebellum slack)
  THRESHOLD_U=$(python3 -c 'import sys; print(max(0.0, float(sys.argv[1]) - float(sys.argv[2])))' "$BASE_U" "$UTILITY_SLACK")
  if ! python3 -c 'import sys; sys.exit(0 if float(sys.argv[1]) > float(sys.argv[2]) else 1)' "$U" "$THRESHOLD_U"; then
    ACCEPTED=false
    REASON="${REASON:+$REASON;}utility_not_improved"
  fi
fi

# Optional sandbox-run wrapper for provenance (memory-side command)
# Keep lightweight: already evaluated in SB suite.

# Persist scores onto proposal if in store — bound to the evaluated
# bytes (C4). The stamp hash is EVALUATED_HASH (hash of the snapshot
# actually applied and swept), never a fresh hash of whatever the store
# file contains now. If the store record's content differs from the
# evaluated snapshot — PID aliasing, or proposer code mutating its store
# file during the sweep — nothing is stamped and acceptance is void:
# deploy --skip-eval compares against this stamp, so stamping mutated
# content would ship unevaluated bytes through the canonical pipeline.
STORE_PROPOSAL="$WORKSPACE/memory/self-mod/proposals/${PID}.json"
if [ "$(proposal_hash "$PROPOSAL")" != "$EVALUATED_HASH" ]; then
  ACCEPTED=false
  REASON="${REASON:+$REASON;}evaluated_snapshot_mutated"
elif [ -f "$STORE_PROPOSAL" ] && [ "$(proposal_hash "$STORE_PROPOSAL")" != "$EVALUATED_HASH" ]; then
  ACCEPTED=false
  REASON="${REASON:+$REASON;}store_content_mismatch_not_stamped"
elif [ -f "$STORE_PROPOSAL" ]; then
  _stamp_rc=0
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 - "$STORE_PROPOSAL" "$UTIL" "$THR" "$ACCEPTED" "$REASON" "$GATE_RC" "$EVALUATED_HASH" "$ISOLATION_MODE" <<'PY' || _stamp_rc=$?
import json,sys,os,tempfile,fcntl
from pathlib import Path
import pathguard
p=Path(sys.argv[1]); util=json.loads(sys.argv[2]); thr=json.loads(sys.argv[3])
accepted=sys.argv[4]=="true"; reason=sys.argv[5]; rc=int(sys.argv[6])
chash=sys.argv[7]; isolation=sys.argv[8]
# State lock across the stamp read-modify-write + temp/rename publish:
# truncate-in-place write_text let deploy read torn JSON and parallel
# stamps lose each other (C11). Same .state.lock as the baseline
# publish above (p is proposals/<id>.json, so parents[1] is self-mod/).
_lock_f=open(p.parents[1] / ".state.lock", "a+")
fcntl.flock(_lock_f, fcntl.LOCK_EX)
d=json.loads(p.read_text())
# Re-verify under the lock: the shell-side hash check above is outside
# it, so content swapped in between must not receive the stamp bound
# to the evaluated bytes (C4). Exit 3 = mismatch; nothing is written.
if pathguard.proposal_content_hash(d) != chash:
    fcntl.flock(_lock_f, fcntl.LOCK_UN)
    _lock_f.close()
    sys.exit(3)
# Bind acceptance to the evaluated content: deploy --skip-eval requires
# this stamp (status + content_hash + evaluation.content_hash) to match
# the deployed bytes, so post-evaluation mutation cannot ride it.
d.setdefault("scores",{})
d["scores"]["post_utility"]=util.get("U")
d["scores"]["post_components"]=util.get("components")
d["scores"]["threshold_check"]=thr
d["evaluation"]={"accepted":accepted,"reason":reason,"regression_exit":rc,
                 "content_hash":chash,"isolation":isolation}
d["content_hash"]=chash if accepted else None
d["status"]="accepted" if accepted else "rejected"
_fd,_tmp=tempfile.mkstemp(dir=str(p.parent),prefix=".stamp.",suffix=".tmp")
try:
    with os.fdopen(_fd,"w") as _f:
        _f.write(json.dumps(d,indent=2,sort_keys=True)+"\n")
        _f.flush(); os.fsync(_f.fileno())
    os.replace(_tmp,p)
except BaseException:
    try: os.unlink(_tmp)
    except OSError: pass
    raise
fcntl.flock(_lock_f, fcntl.LOCK_UN)
_lock_f.close()
PY
  if [ "$_stamp_rc" -ne 0 ]; then
    # Fail closed: an unstamped proposal must not report acceptance.
    ACCEPTED=false
    if [ "$_stamp_rc" -eq 3 ]; then
      REASON="${REASON:+$REASON;}store_content_mismatch_not_stamped"
    else
      REASON="${REASON:+$REASON;}stamp_failed"
    fi
  fi
fi

# Review-frequency graduation streak (v3.9/v4.0) — separate from U-vs-baseline acceptance.
# Clean = sandbox/regression passed AND no threshold rollback_required.
# Failure of sandbox, automated tests, or checklist-style threshold breach → reset to 0.
GRAD_JSON='{}'
if [ -x "$SELF_DIR/graduation-tracker.sh" ] || [ -f "$SELF_DIR/graduation-tracker.sh" ]; then
  if [ "$REG_FAIL" -ne 0 ]; then
    GRAD_JSON=$(WORKSPACE="$WORKSPACE" bash "$SELF_DIR/graduation-tracker.sh" record-failure \
      --proposal-id "$PID" --reason "sandbox_or_regression_failure:rc=$GATE_RC" 2>/dev/null || echo '{}')
  elif [ "$ROLLBACK" = "true" ]; then
    GRAD_JSON=$(WORKSPACE="$WORKSPACE" bash "$SELF_DIR/graduation-tracker.sh" record-failure \
      --proposal-id "$PID" --reason "threshold_or_checklist_failure" 2>/dev/null || echo '{}')
  elif [ "$ACCEPTED" = true ]; then
    GRAD_JSON=$(WORKSPACE="$WORKSPACE" bash "$SELF_DIR/graduation-tracker.sh" record-clean \
      --proposal-id "$PID" --note "evaluate_accepted" 2>/dev/null || echo '{}')
  else
    # Rejected for non-clean reasons (e.g. utility_not_improved) still resets streak:
    # not a "clean" proposal under review-frequency rules.
    GRAD_JSON=$(WORKSPACE="$WORKSPACE" bash "$SELF_DIR/graduation-tracker.sh" record-failure \
      --proposal-id "$PID" --reason "not_clean:${REASON:-rejected}" 2>/dev/null || echo '{}')
  fi
  GRAD_JSON=$(echo "$GRAD_JSON" | jq -c . 2>/dev/null || echo '{}')
fi

# Provenance
if [ -f "$ROOT/core/provenance/log-provenance.sh" ]; then
  WORKSPACE="$WORKSPACE" bash "$ROOT/core/provenance/log-provenance.sh" append \
    --proposal-id "$PID" \
    --content "evaluate:$PID:U=$U:rc=$GATE_RC" \
    --parent-hash "null" \
    --proposer "evaluate-proposal" \
    --sandbox-score "$( [ "$REG_FAIL" -eq 0 ] && echo 1 || echo 0 )" \
    --utility-score "$U" \
    --rollback-status "$( [ "$ACCEPTED" = true ] && echo none || echo pending )" \
    >/dev/null 2>&1 || true
fi

jq -nc \
  --arg pid "$PID" \
  --argjson accepted "$ACCEPTED" \
  --arg reason "$REASON" \
  --argjson utility "$UTIL" \
  --argjson threshold "$THR" \
  --argjson reg_rc "$GATE_RC" \
  --argjson elapsed "$ELAPSED_SEC" \
  --arg apply "$APPLY" \
  --arg base_u "$BASE_U" \
  --arg chash "$EVALUATED_HASH" \
  --arg iso "$ISOLATION_MODE" \
  --argjson graduation "$GRAD_JSON" \
  '{
    proposal_id: $pid,
    accepted: $accepted,
    reason: $reason,
    content_hash: $chash,
    isolation: $iso,
    utility: $utility,
    baseline_U: ($base_u|tonumber),
    threshold_check: $threshold,
    regression_exit: $reg_rc,
    elapsed_sec: $elapsed,
    apply: ($apply|fromjson? // $apply),
    review_frequency_graduation: $graduation
  }'
# Exit 0 even if rejected (caller inspects accepted); exit 1 only on hard errors
exit 0
