#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'case "$TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$TMP";; *) echo "REFUSING rm -rf outside /tmp: $TMP" >&2;; esac' EXIT
ALIAS_DIR="$TMP/Microsoft/WindowsApps"
FAKE_BIN="$TMP/bin"
MARKER="$TMP/store-alias-was-launched"
BASH_BIN="$(command -v bash)"
mkdir -p "$ALIAS_DIR" "$FAKE_BIN"

cat > "$ALIAS_DIR/python3" <<'SH'
#!/bin/sh
printf launched > "$WINDOWS_STORE_ALIAS_MARKER"
exit 0
SH
cat > "$FAKE_BIN/python" <<'SH'
#!/bin/sh
exit 0
SH
cat > "$FAKE_BIN/bash" <<'SH'
#!/bin/sh
exit 0
SH
cat > "$FAKE_BIN/jq" <<'SH'
#!/bin/sh
exit 0
SH
chmod +x "$ALIAS_DIR/python3" "$FAKE_BIN/python" "$FAKE_BIN/bash" "$FAKE_BIN/jq"

OUTPUT="$(WINDOWS_STORE_ALIAS_MARKER="$MARKER" \
  PATH="$ALIAS_DIR:$FAKE_BIN:$PATH" \
  "$BASH_BIN" "$ROOT/scripts/ci-gate.sh" --suite-root "$ROOT")"

if [ -e "$MARKER" ]; then
  echo "ci-gate invoked the Microsoft Store Python alias" >&2
  exit 1
fi
# Assert the gate's success line without coupling to its step count
# (five -> seven in the C8 gate expansion broke this grep silently).
grep -Eq "all [a-z]+ steps green" <<< "$OUTPUT"

if OUTPUT="$(WINDOWS_STORE_ALIAS_MARKER="$MARKER" \
  PYTHON3_BIN="$ALIAS_DIR/python3" PATH="$ALIAS_DIR:$FAKE_BIN:$PATH" \
  "$BASH_BIN" "$ROOT/scripts/ci-gate.sh" --suite-root "$ROOT" 2>&1)"; then
  echo "ci-gate accepted an explicit Microsoft Store Python alias" >&2
  exit 1
fi
grep -q "PYTHON3_BIN points to the Microsoft Store execution alias" <<< "$OUTPUT"
if [ -e "$MARKER" ]; then
  echo "ci-gate invoked the explicitly rejected Python alias" >&2
  exit 1
fi
echo "PASS ci-gate skips Windows Store Python alias and uses working fallback"
