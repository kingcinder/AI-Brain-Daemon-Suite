#!/bin/bash
# run-runtime-tests.sh — gate core/runtime/tests (the Python self-mod
# successor: immutable rejection, rollback, approval gating). These 89
# tests were referenced by no workflow, manifest, or runner, so a
# regression merged green on every gate while the shell pipeline was
# gated. Stdlib-only; no torch/pytest needed.
#
# Minimum-pass floor: exiting 0 is not enough — unittest must report at
# least MIN_TESTS tests ran, so an emptied/renamed suite cannot skip to
# green. Raise the floor when adding tests; lowering it is a deliberate,
# reviewable act.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
MIN_TESTS="${RUNTIME_TEST_MIN:-89}"
OUT="$(mktemp)"
trap 'rm -f "$OUT"' EXIT
if ! python3 -m unittest core.runtime.tests.test_contract core.runtime.tests.test_self_mod 2>"$OUT"; then
  cat "$OUT" >&2
  echo "run-runtime-tests: FAIL (unittest exited non-zero)" >&2
  exit 1
fi
cat "$OUT" >&2
RAN="$(sed -n 's/^Ran \([0-9][0-9]*\) tests\{0,1\} in.*/\1/p' "$OUT" | tail -1)"
if [ -z "$RAN" ] || [ "$RAN" -lt "$MIN_TESTS" ]; then
  echo "run-runtime-tests: FAIL (ran ${RAN:-unknown} tests, floor is $MIN_TESTS — suite shrank or discovery broke)" >&2
  exit 1
fi
echo "run-runtime-tests: $RAN tests ran (floor $MIN_TESTS), all passed"
