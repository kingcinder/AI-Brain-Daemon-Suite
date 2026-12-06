#!/bin/bash
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# Test subprocesses exchange Unicode over stdout/stderr. Windows Python defaults
# to the active OEM code page (often cp1252), which cannot encode those values.
export PYTHONIOENCODING="${PYTHONIOENCODING:-utf-8}"
export PYTHONUTF8="${PYTHONUTF8:-1}"
FAIL=0; PASS=0
UT_OUT="$(mktemp)"
UT_ERR="$(mktemp)"
trap 'rm -f "$UT_OUT" "$UT_ERR"' EXIT
for t in "$ROOT"/tests/test_*.sh; do
  name=$(basename "$t")
  if bash "$t" >"$UT_OUT" 2>"$UT_ERR"; then
    echo "PASS $name"; PASS=$((PASS+1))
  else
    echo "FAIL $name"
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
done
echo "Skill unit tests: $PASS passed, $FAIL failed"
exit $FAIL
