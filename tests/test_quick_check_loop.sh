#!/bin/bash
# Unit test: quick-check.sh performance-loop breaker.
# Two volume corrections in one session must raise the STOP-AND-ASK
# directive; a confirmation cue must clear it; a non-performance
# correction must not touch the counter.
set -u
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/memory"
echo '{"activePatterns": {}}' > "$TMP/memory/acc-state.json"
SUITE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT_DIR="$SUITE_ROOT/skills/acc-error-memory"
QC="$SCRIPT_DIR/scripts/quick-check.sh"
export WORKSPACE="$TMP" SESSION_ID="test-session"
bash "$QC" --user "You're whispering it" >/dev/null 2>&1 || true
OUT=$(bash "$QC" --user "You're still whispering it" 2>/dev/null || true)
echo "$OUT" | grep -q '"directiveActive": true' || {
  echo "FAIL: second volume miss did not activate the directive"; echo "$OUT"; exit 1; }
python3 - "$TMP" <<'PY'
import json, sys
s = json.load(open(sys.argv[1] + "/memory/performance-loop-state.json"))
sess = s["sessions"]["test-session"]
assert sess["directive"] and sess["directive"]["dimension"] == "volume", sess
assert sess["dimensions"]["volume"]["count"] == 2, sess
print("state ok after two misses")
PY
bash "$QC" --user "That's it, exactly like that" >/dev/null 2>&1 || true
python3 - "$TMP" <<'PY'
import json, sys
s = json.load(open(sys.argv[1] + "/memory/performance-loop-state.json"))
sess = s["sessions"]["test-session"]
assert sess["directive"] is None, sess
assert sess["dimensions"] == {}, sess
print("state ok after confirmation reset")
PY
bash "$QC" --user "No, that's the wrong file entirely" >/dev/null 2>&1 || true
python3 - "$TMP" <<'PY'
import json, sys
s = json.load(open(sys.argv[1] + "/memory/performance-loop-state.json"))
sess = s["sessions"]["test-session"]
assert sess["dimensions"] == {}, sess
print("PASS: breaker fires at two misses, clears on confirmation, ignores non-performance corrections")
PY
