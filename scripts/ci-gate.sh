#!/bin/bash
# ci-gate.sh — One-command local replay of the Verification Gate CI workflow.
#
# Mirrors .github/workflows/verification.yml step-for-step with the exact CI
# environment, so "a green local run is a green CI run" is literally one
# command:
#
#   1. core/schema/validate-manifest.sh --all
#   2. deep-brain-kernel.py --check   (WORKSPACE=<checkout>,
#                                      DEEP_BRAIN_KERNEL_SKIP_ATLAS_CHECK=1 —
#                                      shim presence is a host concern, not a
#                                      gate concern, on runners and desktops
#                                      alike)
#   3. tests/run_skill_unit_tests.sh
#   4. skills/verification-memory/scripts/run-declared-tests.sh --quiet
#        (isolated scratch WORKSPACE, mirroring CI's
#         runner.temp/verification-workspace — the sweep writes verification
#         state, appends to the report ledger, and publishes signals, none of
#         which may touch the live brain's ~/workspace/harness)
#
# Fails fast on the first red step, exactly like a failing CI job; exit 0
# means the same four commands just went green in the same order CI runs them.
#
# Usage:
#   scripts/ci-gate.sh [--suite-root PATH]
# Env:
#   SUITE_ROOT or --suite-root — repo root to gate; defaults to the parent of
#       this script's directory.
#   SKIP_CI_GATE_PREFLIGHT=1    — skip the jq/python prerequisite check.
#   PYTHON3_BIN                 — optional explicit Python 3 executable. Useful
#       on Windows where Git Bash may resolve python3 to the Store app alias.

set -euo pipefail

# Suite files and fixtures are UTF-8. Keep Windows Python's default file and
# console encodings aligned with that contract during every gate step.
export PYTHONUTF8="${PYTHONUTF8:-1}"
export PYTHONIOENCODING="${PYTHONIOENCODING:-utf-8}"

SUITE_ROOT="${SUITE_ROOT:-}"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --suite-root) SUITE_ROOT="$2"; shift 2 ;;
    *) shift ;;
  esac
done
if [ -z "$SUITE_ROOT" ]; then
  SUITE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
fi
cd "$SUITE_ROOT"

[ -f "core/schema/validate-manifest.sh" ] || {
  echo "ci-gate: cannot find core/schema/validate-manifest.sh under $SUITE_ROOT — wrong suite root? Pass --suite-root PATH." >&2
  exit 2
}

# Keep all gate scratch files together so the compatibility shim and isolated
# verification workspace are removed on success, failure, or interruption.
CI_GATE_TMP="$(mktemp -d "${TMPDIR:-/tmp}/aibrain-ci-gate.XXXXXX")"
trap 'case "$CI_GATE_TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$CI_GATE_TMP";; *) echo "REFUSING rm -rf outside /tmp: $CI_GATE_TMP" >&2;; esac' INT TERM EXIT

# On Windows, Git Bash can find the Microsoft Store's python3 execution alias
# before an installed python.exe. Probe candidates by actually starting Python
# instead of trusting command -v, then add a temporary python3 shim when only
# the portable `python` command works. Every child test continues to use the
# same python3 command it uses in CI.
is_windows_store_alias() {
  local candidate_path="${1//\\//}"
  candidate_path="${candidate_path,,}"
  [[ "$candidate_path" == *"/microsoft/windowsapps/"* ]]
}

PYTHON3_BIN="${PYTHON3_BIN:-}"
if [ -n "$PYTHON3_BIN" ]; then
  if is_windows_store_alias "$PYTHON3_BIN"; then
    echo "ci-gate: PYTHON3_BIN points to the Microsoft Store execution alias: $PYTHON3_BIN" >&2
    exit 2
  fi
  if ! "$PYTHON3_BIN" -c 'import sys; raise SystemExit(sys.version_info.major != 3)' >/dev/null 2>&1; then
    echo "ci-gate: PYTHON3_BIN does not launch Python 3: $PYTHON3_BIN" >&2
    exit 2
  fi
else
  for candidate in python3 python; do
    candidate_path="$(command -v "$candidate" 2>/dev/null || true)"
    if [ -z "$candidate_path" ] || is_windows_store_alias "$candidate_path"; then
      continue
    fi
    if "$candidate_path" -c 'import sys; raise SystemExit(sys.version_info.major != 3)' >/dev/null 2>&1; then
      PYTHON3_BIN="$candidate_path"
      break
    fi
  done
fi
if [ -z "$PYTHON3_BIN" ]; then
  echo "ci-gate: missing a working Python 3 interpreter (tried python3 and python)" >&2
  exit 2
fi

# Preserve native python3 when it works. Otherwise, make the working Python 3
# available under the name expected by this repository's shell checks.
NATIVE_PYTHON3="$(command -v python3 2>/dev/null || true)"
if [ -z "$NATIVE_PYTHON3" ] || is_windows_store_alias "$NATIVE_PYTHON3" \
  || [ "$NATIVE_PYTHON3" != "$PYTHON3_BIN" ]; then
  mkdir -p "$CI_GATE_TMP/bin"
  printf '#!/bin/sh\nexec "%s" "$@"\n' "$PYTHON3_BIN" > "$CI_GATE_TMP/bin/python3"
  chmod +x "$CI_GATE_TMP/bin/python3"
  PATH="$CI_GATE_TMP/bin:$PATH"
  export PATH
fi

if [ "${SKIP_CI_GATE_PREFLIGHT:-0}" != "1" ]; then
  for bin in bash jq; do
    command -v "$bin" >/dev/null 2>&1 || {
      echo "ci-gate: missing prerequisite '$bin' (the CI workflow installs jq via apt)" >&2
      exit 2
    }
  done
fi

SWEEP_WS="$CI_GATE_TMP/workspace"
mkdir -p "$SWEEP_WS"

fail() { # name rc
  echo "ci-gate: GATE RED at '$1' (exit $2) — see output above; the CI job would fail here too." >&2
  exit "$2"
}

step() { # name command...
  local name="$1"; shift
  echo
  echo "── ci-gate: $name"
  "$@" || fail "$name" "$?"
}

step "1/7 validate manifests" bash core/schema/validate-manifest.sh --all
step "2/7 daemon job table (deep-brain-kernel.py --check)" env \
  WORKSPACE="$SUITE_ROOT" \
  DEEP_BRAIN_KERNEL_SKIP_ATLAS_CHECK=1 \
  "$PYTHON3_BIN" deep-brain-kernel.py --check
step "3/7 skill unit tests" bash tests/run_skill_unit_tests.sh
step "4/7 core runtime tests (min-pass floor)" bash scripts/run-runtime-tests.sh
step "5/7 verification sweep" env \
  WORKSPACE="$SWEEP_WS" \
  bash skills/verification-memory/scripts/run-declared-tests.sh --quiet
# 6/7 secret scan + 7/7 static analysis. Both are hard gates in CI
# (pinned binaries); locally a missing binary must NOT silently read as
# green — it reds the gate unless explicitly opted out with
# CI_GATE_ALLOW_MISSING_TOOLS=1 (loud, never set in CI).
step "6/7 secret scan (gitleaks, HEAD tree)" bash -c '
  if ! command -v gitleaks >/dev/null 2>&1; then
    if [ "${CI_GATE_ALLOW_MISSING_TOOLS:-0}" = "1" ]; then
      echo "WARNING: gitleaks not installed — secret scan NOT run (CI_GATE_ALLOW_MISSING_TOOLS=1)" >&2
      exit 0
    fi
    echo "ci-gate: gitleaks not installed; CI runs it as a hard gate. Install gitleaks or set CI_GATE_ALLOW_MISSING_TOOLS=1 to opt out locally." >&2
    exit 1
  fi
  gitleaks detect --no-git --source . --redact --no-banner
'
step "7/7 shellcheck (core surface)" bash -c '
  if ! command -v shellcheck >/dev/null 2>&1; then
    if [ "${CI_GATE_ALLOW_MISSING_TOOLS:-0}" = "1" ]; then
      echo "WARNING: shellcheck not installed — static analysis NOT run (CI_GATE_ALLOW_MISSING_TOOLS=1)" >&2
      exit 0
    fi
    echo "ci-gate: shellcheck not installed; CI pins 0.11.0 as a hard gate. Install shellcheck or set CI_GATE_ALLOW_MISSING_TOOLS=1 to opt out locally." >&2
    exit 1
  fi
  shellcheck --version | head -2
  failures=0
  check() {
    out=$(shellcheck -S warning "$@" 2>&1); rc=$?
    if [ "$rc" -gt 1 ]; then
      echo "shellcheck crashed (rc=$rc) on: $*" >&2; echo "$out" >&2
      failures=$((failures + 1))
    elif [ "$rc" -eq 1 ]; then
      echo "$out"; failures=$((failures + 1))
    fi
  }
  while IFS= read -r -d "" f; do check "$f"; done < <(
    find core scripts bin -name "*.sh" -print0
    find skills -path "*/scripts/*.sh" -print0
    printf "%s\0" install.sh uninstall.sh
  )
  # brain-daemon.sh: SC2097/SC2098 excluded for the intentional
  # WORKSPACE="$WORKSPACE" env-prefix idiom (mirrors verification.yml).
  out=$(shellcheck -S warning -e SC2097,SC2098 brain-daemon.sh 2>&1); rc=$?
  if [ "$rc" -ne 0 ]; then echo "$out" >&2; failures=$((failures + 1)); fi
  if [ "$failures" -gt 0 ]; then
    echo "shellcheck: $failures file(s) with findings or crashes" >&2
    exit 1
  fi
  echo "shellcheck: core surface clean"
'

echo
echo "✅ ci-gate: all seven steps green — this is a green CI run."
