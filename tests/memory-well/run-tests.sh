#!/usr/bin/env bash
set -euo pipefail

TEST_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="${PYTHON3_BIN:-python3}"
"$PYTHON" -m unittest discover -s "$TEST_DIR" -p 'test_*.py' -v
