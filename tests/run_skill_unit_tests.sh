#!/bin/bash
# run_skill_unit_tests.sh — unit suite: every tests/test_*.sh, every
# tests/test_*.py, and tests/memory-well/run-tests.sh (unittest discover).
#
# Explicitly EXCLUDED (reported at startup, never silently):
#   tests/run_phase{1..10}_harness.sh  — phase acceptance harnesses
#   tests/pfc_decide_harness.sh        — decide harness
#   tests/check_skill_provenance.sh    — provenance checker
#   tests/memory-well/run_acceptance_battery.py — metadata report; answer
#     acceptance is BLOCKED by design and it exits 2 (fail-closed), so it
#     is not a unit gate. Run it explicitly with --allow-blocked-acceptance
#     for a report-only structural pass.
#
# Env: UNIT_TEST_TIMEOUT per-test seconds (default 300, positive integer).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
# Snapshot pushes cannot carry file modes, so a clean checkout lands with
# most .sh at 100644 and tests that invoke scripts directly die with
# Permission denied (remote CI red while the chmodded live tree is green).
# Restore exec bits for this checkout before running anything; later CI
# steps in the same workspace inherit them.
find . \( -name '*.sh' -o -name '*.py' \) -not -path './.git/*' -exec chmod +x {} + 2>/dev/null || true
chmod +x bin/* skills/memory-well/bin/* 2>/dev/null || true
# Test subprocesses exchange Unicode over stdout/stderr. Windows Python defaults
# to the active OEM code page (often cp1252), which cannot encode those values.
export PYTHONIOENCODING="${PYTHONIOENCODING:-utf-8}"
export PYTHONUTF8="${PYTHONUTF8:-1}"
# Hermetic-ish: ambient workspace/stub vars must not leak into tests that
# forget to pin them (they would touch live state or false-pass).
unset WORKSPACE BRAIN_WORKSPACE OPENCLAW_WORKSPACE AGENT_STUB_ATLAS SPAWN_PROVIDER
TIMEOUT_SEC="${UNIT_TEST_TIMEOUT:-300}"
case "$TIMEOUT_SEC" in
  ''|*[!0-9]*|0) echo "FAIL: UNIT_TEST_TIMEOUT must be a positive integer (got '$TIMEOUT_SEC')" >&2; exit 2 ;;
esac
if command -v timeout >/dev/null 2>&1; then
  run_timed() { timeout --kill-after=10 "$TIMEOUT_SEC" "$@"; }
else
  echo "WARNING: timeout(1) not found; running WITHOUT per-test timeout" >&2
  run_timed() { "$@"; }
fi
echo "Excluded from unit suite (run separately): run_phase{1..10}_harness.sh pfc_decide_harness.sh check_skill_provenance.sh memory-well/run_acceptance_battery.py"
FAIL=0; PASS=0
UT_OUT="$(mktemp)"
UT_ERR="$(mktemp)"
trap 'rm -f "$UT_OUT" "$UT_ERR"' EXIT
run_one() { # $1=label, rest=command
  local name="$1"; shift
  if run_timed "$@" >"$UT_OUT" 2>"$UT_ERR"; then
    echo "PASS $name"; PASS=$((PASS+1))
  else
    local rc=$?
    echo "FAIL $name (exit $rc$([ "$rc" -eq 124 ] && echo ', timed out'))"
    # Surface the failing test as a CI annotation (visible without log access).
    _detail=$(cat "$UT_OUT" "$UT_ERR" 2>/dev/null | grep -E "FAIL|Error|assert|Traceback" | head -5 | tr '\n' '|' | cut -c1-400)
    echo "::error title=unit test failed::$name exit $rc $_detail"
    if [ -s "$UT_OUT" ]; then
      echo "--- $name stdout ---" >&2
      cat "$UT_OUT" >&2
    fi
    if [ -s "$UT_ERR" ]; then
      echo "--- $name stderr ---" >&2
      cat "$UT_ERR" >&2
    fi
    FAIL=$((FAIL+1))
  fi
}
shopt -s nullglob
TESTS_SH=("$ROOT"/tests/test_*.sh)
TESTS_PY=("$ROOT"/tests/test_*.py)
shopt -u nullglob
if [ "${#TESTS_SH[@]}" -eq 0 ] && [ "${#TESTS_PY[@]}" -eq 0 ]; then
  echo "FAIL: no unit tests discovered under $ROOT/tests" >&2
  exit 1
fi
for t in "${TESTS_SH[@]}"; do
  run_one "$(basename "$t")" bash "$t"
done
for t in "${TESTS_PY[@]}"; do
  run_one "$(basename "$t")" python3 "$t"
done
run_one "memory-well/run-tests.sh" bash "$ROOT/tests/memory-well/run-tests.sh"
echo "Skill unit tests: $PASS passed, $FAIL failed"
# Minimum-pass floor: a discovery break that runs ~nothing must not read
# as green (70 suites at the 2026-12-18 pen-test).
MIN_PASS="${UNIT_TEST_MIN_PASS:-60}"
if [ "$PASS" -lt "$MIN_PASS" ]; then
  echo "FAIL: only $PASS unit suites passed, floor is $MIN_PASS — discovery shrank" >&2
  exit 1
fi
[ "$FAIL" -eq 0 ] && exit 0 || exit 1
