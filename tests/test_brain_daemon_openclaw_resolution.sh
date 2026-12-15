#!/bin/bash
# Regression: --check and spawn jobs must find the supported user shim when
# systemd or an SSH shell supplies a PATH that omits ~/.local/bin.

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TEST_HOME="$(mktemp -d "${TMPDIR:-/tmp}/brain-daemon-openclaw.XXXXXX")"
trap 'case "$TEST_HOME" in /tmp/*|/private/tmp/*) rm -rf -- "$TEST_HOME";; *) echo "REFUSING rm -rf outside /tmp: $TEST_HOME" >&2;; esac' EXIT

mkdir -p "$TEST_HOME/.local/bin"
cat > "$TEST_HOME/.local/bin/openclaw" <<'SHIM'
#!/bin/sh
exit 0
SHIM
chmod +x "$TEST_HOME/.local/bin/openclaw"

OUTPUT_FILE="$TEST_HOME/check-output.txt"
set +e
env HOME="$TEST_HOME" WORKSPACE="$ROOT" PATH="/usr/bin:/bin" bash "$ROOT/brain-daemon.sh" --check >"$OUTPUT_FILE" 2>&1
STATUS=$?
set -e
OUTPUT="$(cat "$OUTPUT_FILE")"
EXPECTED="openclaw: found ($TEST_HOME/.local/bin/openclaw)"
if ! printf '%s\n' "$OUTPUT" | grep -Fq "$EXPECTED"; then
  printf '%s\n' "$OUTPUT" >&2
  echo "FAIL: --check did not resolve the user shim outside PATH (exit $STATUS)" >&2
  exit 1
fi

echo "PASS: --check resolves ~/.local/bin/openclaw outside PATH"
