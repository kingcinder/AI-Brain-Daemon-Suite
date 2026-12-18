#!/bin/bash
# test_helm_identity_auth.sh — C2/C17: helm auth, signed drops, kill-switch,
# envelope caps/immune allowlist, juno!=atlas, agent-loop tool role.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WS=$(mktemp -d)
trap 'case "$WS" in /tmp/*|/private/tmp/*) rm -rf -- "$WS";; *) echo "REFUSING rm -rf outside /tmp: $WS" >&2;; esac' EXIT
mkdir -p "$WS/memory"
PASS=0; FAIL=0
pass() { echo "  ✅ $1"; PASS=$((PASS+1)); }
fail() { echo "  ❌ $1"; FAIL=$((FAIL+1)); }
OC="$ROOT/bin/openclaw"
export BRAIN_WORKSPACE="$WS" WORKSPACE="$WS"
# Isolate the canonical kill-switch from the operator's real ~/.atlas-brain.
export AIBRAIN_KILL_SWITCH_FILE="$WS/.atlas-brain/KILL_SWITCH"
mkdir -p "$WS/.atlas-brain"

# health is exempt and bootstraps a 0600 token
"$OC" health >/dev/null 2>&1
[ -f "$WS/memory/.helm-token" ] && pass "token bootstrapped" || fail "no token file"
MODE=$(stat -c %a "$WS/memory/.helm-token" 2>/dev/null || stat -f %Lp "$WS/memory/.helm-token")
[ "$MODE" = "600" ] && pass "token mode 0600" || fail "token mode $MODE"
"$OC" --version >/dev/null 2>&1 && pass "version exempt" || fail "version blocked"

# unauthenticated verbs refused (exit 7), nothing enqueued
printf '%s' '{"system":"s","user":"u"}' | env -u HELM_QUEUE_TOKEN "$OC" atlas:enqueue >/dev/null 2>&1
[ $? -eq 7 ] && pass "enqueue without token refused" || fail "enqueue without token not refused"
HELM_QUEUE_TOKEN=wrong "$OC" drain:next >/dev/null 2>&1
[ $? -eq 7 ] && pass "drain with wrong token refused" || fail "drain wrong token not refused"

export HELM_QUEUE_TOKEN="$(cat "$WS/memory/.helm-token")"
ID=$(printf '%s' '{"system":"s","user":"hello"}' | "$OC" atlas:enqueue)
[ -n "$ID" ] && pass "authenticated enqueue ($ID)" || fail "authenticated enqueue failed"
"$OC" atlas:result "$ID" >/dev/null 2>&1; [ $? -eq 3 ] && pass "pending=3" || fail "pending not 3"
"$OC" atlas:result t9999999999-deadbeef >/dev/null 2>&1; [ $? -eq 4 ] && pass "unknown=4" || fail "unknown not 4"
"$OC" atlas:result '../escape' >/dev/null 2>&1; [ $? -eq 2 ] && pass "traversal id rejected" || fail "traversal id accepted"

# respond: terminal + type checks
printf 'answer' | "$OC" drain:respond "$ID" >/dev/null 2>&1 && pass "respond ok" || fail "respond failed"
printf 'again' | "$OC" drain:respond "$ID" >/dev/null 2>&1; [ $? -eq 4 ] && pass "second respond terminal-refused" || fail "second respond accepted"
"$OC" drain:ack "$ID" ok >/dev/null 2>&1; [ $? -eq 4 ] && pass "ack after terminal refused" || fail "ack after terminal accepted"
OUT=$("$OC" atlas:result "$ID"); [ "$OUT" = "answer" ] && pass "result readable" || fail "result=$OUT"

# sign/verify round-trip; tamper fails
SIGNED=$(printf '%s' "{\"id\":\"$ID\",\"response\":\"x\"}" | "$OC" helm:sign-result)
printf '%s' "$SIGNED" | "$OC" helm:verify-result >/dev/null 2>&1 && pass "sig verifies" || fail "sig verify failed"
printf '%s' "$SIGNED" | sed 's/"x"/"y"/' | "$OC" helm:verify-result >/dev/null 2>&1
[ $? -eq 7 ] && pass "tampered sig refused" || fail "tampered sig accepted"

# oversized task refused
python3 -c "print('x'*70000)" > "$WS/big.txt"
"$OC" sessions:spawn --task "$(cat "$WS/big.txt")" >/dev/null 2>&1
[ $? -eq 2 ] && pass "oversized task refused" || fail "oversized task accepted"

# kill-switch blocks mutation, allows inspection
touch "$WS/memory/KILL_SWITCH"
printf '%s' '{"user":"u"}' | "$OC" atlas:enqueue >/dev/null 2>&1
[ $? -eq 6 ] && pass "kill-switch blocks enqueue" || fail "kill-switch enqueue not blocked"
"$OC" health >/dev/null 2>&1; "$OC" drain:next >/dev/null 2>&1 && pass "kill-switch allows drain:next" || fail "drain:next blocked by kill-switch"
rm -f "$WS/memory/KILL_SWITCH"
# canonical location (~/.atlas-brain) is honored too, not just legacy
touch "$AIBRAIN_KILL_SWITCH_FILE"
printf '%s' '{"user":"u"}' | "$OC" atlas:enqueue >/dev/null 2>&1
[ $? -eq 6 ] && pass "canonical kill-switch blocks enqueue" || fail "canonical kill-switch enqueue not blocked"
rm -f "$AIBRAIN_KILL_SWITCH_FILE"

# envelope: juno origin distinct, caps enforced, immune exact allowlist
mk() { python3 -c "import json,sys; d={'signal_id':'s1','origin':sys.argv[1],'source_id':sys.argv[2],'ts':'2026-12-18T00:00:00Z','type':sys.argv[3],'urgency':'routine','destination':'brain-signals','provenance':{'evidence':['t']},'payload_ref':sys.argv[4]}; print(json.dumps(d))" "$1" "$2" "$3" "$4" > "$WS/env.json"; }
mk juno juno signal ref1
python3 "$ROOT/core/gate/envelope.py" validate "$WS/env.json" >/dev/null 2>&1 && pass "juno origin valid+distinct" || fail "juno origin rejected"
mk atlas "bad source" signal ref1
python3 "$ROOT/core/gate/envelope.py" validate "$WS/env.json" >/dev/null 2>&1; [ $? -eq 3 ] && pass "source_id charset cap" || fail "bad source_id accepted"
mk atlas atlas signal "$(printf 'x%.0s' $(seq 1 300))"
python3 "$ROOT/core/gate/envelope.py" validate "$WS/env.json" >/dev/null 2>&1; [ $? -eq 3 ] && pass "payload_ref length cap" || fail "long payload_ref accepted"

# identity rewrites gone; tool role present
grep -q 'source="atlas"' "$ROOT/skills/thalamus-memory/scripts/gate.sh" && fail "thalamus juno rewrite remains" || pass "thalamus rewrite removed"
SPAWN_PROVIDER=juno bash "$ROOT/core/spawn/spawn-provider.sh" --task x >/dev/null 2>&1
[ $? -eq 5 ] && pass "provider juno refused" || fail "provider juno aliased"
grep -q '"role": "tool"' "$ROOT/core/agent-loop/agent-loop.sh" && pass "agent-loop tool role" || fail "tool role missing"
grep -q 'unverified-state' "$ROOT/skills/prefrontal-cortex-memory/scripts/sync-state.sh" && pass "STATE fencing present" || fail "STATE fencing missing"

echo "helm-identity: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
