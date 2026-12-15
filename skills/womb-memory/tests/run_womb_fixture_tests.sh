#!/usr/bin/env bash
set -euo pipefail

test_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture_dir="$(mktemp -d)"
trap 'case "$fixture_dir" in /tmp/*|/private/tmp/*) rm -rf -- "$fixture_dir";; *) echo "REFUSING rm -rf outside /tmp: $fixture_dir" >&2;; esac' EXIT

# The archived corpus spike requires a separate deployment data set.
if ! "${WOMB_TEST_PYTHON:-python3}" -c 'import pytest' 2>/dev/null; then
  echo "SKIP: pytest not available for ${WOMB_TEST_PYTHON:-python3}; womb fixture tests not run"
  exit 0
fi
"${WOMB_TEST_PYTHON:-python3}" -m pytest -q --basetemp "$fixture_dir/pytest" "$test_dir"/test_womb_*.py
