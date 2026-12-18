#!/usr/bin/env bash
set -euo pipefail

test_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture_dir="$(mktemp -d)"
trap 'case "$fixture_dir" in /tmp/*|/private/tmp/*) rm -rf -- "$fixture_dir";; *) echo "REFUSING rm -rf outside /tmp: $fixture_dir" >&2;; esac' EXIT

# No skip-to-green: this runner is a declared verification test, so a
# missing pytest must RED the sweep, not vanish 27 test files behind a
# SKIP line and exit 0. Local runs without pytest may opt out explicitly
# with WOMB_ALLOW_SKIP=1 (loud, never the default, never set in CI).
if ! "${WOMB_TEST_PYTHON:-python3}" -c 'import pytest' 2>/dev/null; then
  if [ "${WOMB_ALLOW_SKIP:-0}" = "1" ]; then
    echo "SKIP (WOMB_ALLOW_SKIP=1): pytest not available; womb fixture tests NOT run" >&2
    exit 0
  fi
  echo "FAIL: pytest not available for ${WOMB_TEST_PYTHON:-python3}; womb fixture tests cannot run (set WOMB_ALLOW_SKIP=1 to opt out locally)" >&2
  exit 1
fi
# Minimum collected floor: an emptied glob or broken collection must not
# read as a pass. ~203 test functions at the 2026-12-18 pen-test; floor
# leaves headroom for deliberate removals while catching vacuity.
MIN_COLLECTED="${WOMB_MIN_COLLECTED:-150}"
COLLECTED="$("${WOMB_TEST_PYTHON:-python3}" -m pytest --collect-only -q -p no:cacheprovider "$test_dir"/test_womb_*.py 2>/dev/null | grep -c '::' || true)"
if [ "$COLLECTED" -lt "$MIN_COLLECTED" ]; then
  echo "FAIL: womb fixture collection found $COLLECTED tests, floor is $MIN_COLLECTED" >&2
  exit 1
fi
echo "womb fixture tests: $COLLECTED collected (floor $MIN_COLLECTED)"
"${WOMB_TEST_PYTHON:-python3}" -m pytest -q -p no:cacheprovider --basetemp "$fixture_dir/pytest" "$test_dir"/test_womb_*.py
