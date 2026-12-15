#!/bin/bash
# Unit test: echo-loop-check.py flags the 2026-11-27 voice-call failure
# modes and leaves clean turns alone.
#   - ECHO: an assistant turn that mostly re-says the user's last turn.
#   - SELF-REPEAT: near-duplicate assistant turns inside the window.
#   - DISPUTE-UNCHECKED: assistant replies after a history dispute with
#     no recorded lookup; a recorded lookup clears CHECK_FIRST.
#   - SENTINEL: a unique nonsense string planted in the turns must not
#     appear in ANY output (derived features + digests only).
set -euo pipefail
TMP=$(mktemp -d)
trap 'case "$TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$TMP";; *) echo "REFUSING rm -rf outside /tmp: $TMP" >&2;; esac' EXIT
mkdir -p "$TMP/memory"
SUITE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="$SUITE_ROOT/skills/insula-memory/scripts/echo-loop-check.py"
SENTINEL="zqxjkvb sentinel phrase never stored"

run_check() { # $1 = turns file; prints check-mode JSON
  ECHO_LOOP_OUT_DIR="$TMP/memory" WORKSPACE="$TMP" \
    python3 "$SCRIPT" check < "$1"
}

# --- case 1: echo + self-repeat + dispute-unchecked ---
cat > "$TMP/case1.jsonl" <<EOF
{"role": "user", "content": "the update will restart automatically on the twenty seventh at three thirty eight in the afternoon"}
{"role": "assistant", "content": "the update will restart automatically on the twenty seventh at three thirty eight in the afternoon"}
{"role": "assistant", "content": "the update will restart automatically on the twenty seventh at three thirty eight in the afternoon"}
{"role": "user", "content": "you told me you brought them up first on tuesday, look it up"}
{"role": "assistant", "content": "no, that is not what happened, i am quite sure of my account of this $SENTINEL"}
EOF
OUT=$(run_check "$TMP/case1.jsonl")
echo "$OUT" | python3 -c "
import json, sys
d = json.load(sys.stdin)
kinds = [f['kind'] for f in d['flags']]
assert 'echo' in kinds, kinds
assert 'self-repeat' in kinds, kinds
assert 'check-first-raised' in kinds, kinds
assert 'dispute-unchecked' in kinds, kinds
assert d['checkFirstActive'] is True
print('case1 PASS: echo, self-repeat, dispute-unchecked all flagged')
"

# --- case 2: a recorded lookup clears CHECK_FIRST ---
cat > "$TMP/case2.jsonl" <<EOF
{"role": "user", "content": "you said that on tuesday, that's not true"}
{"kind": "lookup", "afterTurn": 0}
{"role": "assistant", "content": "i checked the transcript and you are right about the order of those turns"}
EOF
OUT=$(run_check "$TMP/case2.jsonl")
echo "$OUT" | python3 -c "
import json, sys
d = json.load(sys.stdin)
kinds = [f['kind'] for f in d['flags']]
assert 'check-first-raised' in kinds, kinds
assert 'check-first-cleared' in kinds, kinds
assert 'dispute-unchecked' not in kinds, kinds
assert d['checkFirstActive'] is False
print('case2 PASS: recorded lookup clears CHECK_FIRST, no unchecked flag')
"

# --- case 3: clean control turns flag nothing ---
cat > "$TMP/case3.jsonl" <<EOF
{"role": "user", "content": "what is the weather like in bellingham this weekend"}
{"role": "assistant", "content": "rain on saturday, clearing sunday, highs near fifty two degrees"}
{"role": "user", "content": "and what about monday"}
{"role": "assistant", "content": "monday looks dry with some morning fog burning off by noon"}
EOF
OUT=$(run_check "$TMP/case3.jsonl")
echo "$OUT" | python3 -c "
import json, sys
d = json.load(sys.stdin)
assert d['flags'] == [], d['flags']
assert d['checkFirstActive'] is False
print('case3 PASS: clean control turns unflagged')
"

# --- case 4: feed mode over a fake transcript store + sentinel sweep ---
mkdir -p "$TMP/transcripts/corpus"
cp "$TMP/case1.jsonl" "$TMP/transcripts/corpus/raw.jsonl"
python3 - "$TMP" <<'PY'
import json, sys
tmp = sys.argv[1]
turns = [json.loads(l) for l in open(tmp + "/case1.jsonl")]
with open(tmp + "/transcripts/corpus/atlas-conversation.jsonl", "w") as fh:
    for t in turns:
        fh.write(json.dumps({"type": "message", "message": t,
                             "timestamp": "2026-11-27T23:00:00Z"}) + "\n")
PY
ECHO_LOOP_OUT_DIR="$TMP/memory" WORKSPACE="$TMP" \
  python3 "$SCRIPT" feed > "$TMP/feed-out.json"
python3 -c "
import json
d = json.load(open('$TMP/feed-out.json'))
kinds = [f['kind'] for f in d['flags']]
assert 'echo' in kinds and 'dispute-unchecked' in kinds, kinds
print('case4 PASS: feed mode flags the planted failure modes live')
"
# a recorded lookup, then a second feed with one more assistant turn:
# the carried CHECK_FIRST must clear, not flag the new turn unchecked.
ECHO_LOOP_OUT_DIR="$TMP/memory" WORKSPACE="$TMP" \
  python3 "$SCRIPT" record-lookup "transcript search tuesday dispute" >/dev/null
printf '%s\n' '{"type": "message", "message": {"role": "assistant", "content": "i checked the record and corrected my account of tuesday accordingly"}, "timestamp": "2026-11-27T23:05:00Z"}' \
  >> "$TMP/transcripts/corpus/atlas-conversation.jsonl"
ECHO_LOOP_OUT_DIR="$TMP/memory" WORKSPACE="$TMP" \
  python3 "$SCRIPT" feed > "$TMP/feed-out2.json"
python3 -c "
import json
d = json.load(open('$TMP/feed-out2.json'))
kinds = [f['kind'] for f in d['flags']]
assert 'dispute-unchecked' not in kinds, kinds
assert 'check-first-cleared' in kinds, kinds
assert d['checkFirstActive'] is False
print('case4b PASS: lookup recorded between feeds clears the carried flag')
"

# --- sentinel: no raw text anywhere under the output dir ---
set +e
grep -rqi "zqxjkvb" "$TMP/memory" "$TMP/feed-out.json" "$TMP/feed-out2.json"
grep_rc=$?
set -e
if [ "$grep_rc" -eq 0 ]; then
  echo "FAIL: sentinel raw text leaked into an output file"
  exit 1
elif [ "$grep_rc" -ne 1 ]; then
  echo "FAIL: sentinel grep errored (rc=$grep_rc); absence not proven"
  exit 1
fi
echo "sentinel PASS: no raw transcript text in any output"
echo "ALL ECHO-LOOP TESTS PASS"
