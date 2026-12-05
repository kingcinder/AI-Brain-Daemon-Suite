#!/usr/bin/env bash
set -euo pipefail

test_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture_dir="$(mktemp -d)"
trap 'rm -rf -- "$fixture_dir"' EXIT

# The archived corpus spike requires a separate deployment data set.
"${WOMB_TEST_PYTHON:-python3}" -m pytest -q --basetemp "$fixture_dir/pytest" "$test_dir"/test_womb_*.py
