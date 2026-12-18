#!/bin/bash
# Unit test: quick-check.sh performance-loop breaker.
# Two volume corrections in one session must raise the STOP-AND-ASK
# directive; a confirmation cue must clear it; a non-performance
# correction must not touch the counter.
set -euo pipefail
TMP=$(mktemp -d)
trap 'case "$TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$TMP";; *) echo "REFUSING rm -rf outside /tmp: $TMP" >&2;; esac' EXIT
mkdir -p "$TMP/memory"
echo '{"activePatterns": {}}' > "$TMP/memory/acc-state.json"
SUITE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT_DIR="$SUITE_ROOT/skills/acc-error-memory"
QC="$SCRIPT_DIR/scripts/quick-check.sh"
export WORKSPACE="$TMP" SESSION_ID="test-session"
bash "$QC" --user "You're whispering it" >/dev/null
OUT=$(bash "$QC" --user "You're still whispering it")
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
bash "$QC" --user "That's it, exactly like that" >/dev/null
python3 - "$TMP" <<'PY'
import json, sys
s = json.load(open(sys.argv[1] + "/memory/performance-loop-state.json"))
sess = s["sessions"]["test-session"]
assert sess["directive"] is None, sess
assert sess["dimensions"] == {}, sess
print("state ok after confirmation reset")
PY
# quick-check exit code IS the signal level (0 none/1 low/2 medium/3 high),
# not success/failure: this correction is a high signal, so pin rc=3 exact
# instead of masking with || true.
bash "$QC" --user "No, that's the wrong file entirely" >/dev/null && QC_RC=0 || QC_RC=$?
[ "$QC_RC" -eq 3 ] || { echo "FAIL: expected high-signal rc=3, got $QC_RC"; exit 1; }
python3 - "$TMP" <<'PY'
import json, sys
s = json.load(open(sys.argv[1] + "/memory/performance-loop-state.json"))
sess = s["sessions"]["test-session"]
assert sess["dimensions"] == {}, sess
assert sess["directive"] is None, sess
print("PASS: breaker fires at two misses, clears on confirmation, ignores non-performance corrections")
PY
