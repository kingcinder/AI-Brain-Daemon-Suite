#!/bin/bash
# test_thalamus_gate.sh — Unit tests for the thalamus signaling infrastructure.
#
# Tests:
#  1. publish.sh emits valid JSON to brain-signals.jsonl
#  2. subscribe.sh correctly filters and watermarks
#  3. gate.sh scores signals across all five dimensions
#  4. route-signals.sh produces correct routing table
#  5. signal-daemon.sh processes signals end-to-end
#  6. attention-filter.sh standalone scoring
#  7. digest-bound signal_id dedup (.signal-effects): envelope resubmit /
#     --stdin / bus scan score once, duplicate appends nothing to the
#     bus; same id + different payload conflicts; invalid ids rejected
#  8. malformed retryAfter does not re-score forever; poison bus line
#     quarantined, cursor advances; effect records retained; legacy
#     .scored-signal-ids entries require reconciliation
#
# Run: bash tests/test_thalamus_gate.sh
# Requires: jq, bc (both in the Suite's existing dependency set)

set -euo pipefail

PASS=0
FAIL=0
TEST_WORKSPACE=$(mktemp -d)
trap 'rm -rf "$TEST_WORKSPACE"' EXIT

export WORKSPACE="$TEST_WORKSPACE"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

python3 "$ROOT/tests/test_signal_bus.py"

# Setup test workspace
mkdir -p "$TEST_WORKSPACE/memory" "$TEST_WORKSPACE/memory/.signal-checkpoints"

# ── Utility ─────────────────────────────────────────────────────────────
pass() { PASS=$((PASS + 1)); echo "  ✅ $1"; }
fail() { FAIL=$((FAIL + 1)); echo "  ❌ $1"; }

# ── Test 1: publish.sh emits valid JSON ─────────────────────────────────
echo "Test 1: publish.sh emits valid JSON signal"

"$ROOT/core/signaling/publish.sh" \
    --type "emotional" \
    --source "amygdala-memory" \
    --signal "positive_state" \
    --intensity 0.7 \
    --payload '{"emotion":"joy"}'

SIGNAL_LOG="$TEST_WORKSPACE/memory/brain-signals.jsonl"
if [[ -f "$SIGNAL_LOG" ]]; then
    LINE_COUNT=$(wc -l < "$SIGNAL_LOG")
    if [[ "$LINE_COUNT" -ge 1 ]]; then
        LAST=$(tail -1 "$SIGNAL_LOG")
        SOURCE=$(echo "$LAST" | jq -r '.source')
        SIGNAL=$(echo "$LAST" | jq -r '.signal')
        INTENSITY=$(echo "$LAST" | jq -r '.intensity')
        if [[ "$SOURCE" = "amygdala-memory" && "$SIGNAL" = "positive_state" && "$INTENSITY" = "0.7" ]]; then
            pass "Signal emitted correctly by publish.sh"
        else
            fail "Signal has wrong values: source=$SOURCE signal=$SIGNAL intensity=$INTENSITY"
        fi
    else
        fail "Signal log has zero lines"
    fi
else
    fail "Signal log not created"
fi

# ── Test 2: publish.sh without required args fails ──────────────────────
echo "Test 2: publish.sh rejects missing required args"

if "$ROOT/core/signaling/publish.sh" --type "test" 2>/dev/null; then
    fail "publish.sh should exit non-zero without --source and --signal"
else
    pass "publish.sh correctly rejects missing args"
fi

# ── Test 3: subscribe.sh polling and watermarking ───────────────────────
echo "Test 3: subscribe.sh polls and watermarks correctly"

# Publish another signal
"$ROOT/core/signaling/publish.sh" \
    --type "correction" \
    --source "acc-error-memory" \
    --signal "critical_pattern" \
    --intensity 0.9

# Subscribe without advancing
RESULT=$("$ROOT/core/signaling/subscribe.sh" --subscriber "test-sub" 2>/dev/null || true)
if echo "$RESULT" | jq -e '.signal == "positive_state" or .signal == "critical_pattern"' > /dev/null 2>&1; then
    pass "subscribe.sh returns matching signals"
else
    fail "subscribe.sh returned unexpected results: $RESULT"
fi

# Advance watermark, then check nothing new
"$ROOT/core/signaling/subscribe.sh" --subscriber "test-sub" --advance > /dev/null 2>&1
RESULT2=$("$ROOT/core/signaling/subscribe.sh" --subscriber "test-sub" 2>/dev/null || true)
if [[ -z "$RESULT2" ]]; then
    pass "subscribe.sh watermark prevents re-reading"
else
    fail "subscribe.sh should return nothing after advancing watermark"
fi

# ── Test 4: route-signals.sh returns valid routing table ────────────────
echo "Test 4: route-signals.sh returns valid routing table"

ROUTES=$("$ROOT/core/signaling/route-signals.sh" 2>/dev/null || true)
ROUTE_COUNT=$(echo "$ROUTES" | wc -l)
if [[ "$ROUTE_COUNT" -ge 5 ]]; then
    # Check for a known route
    if echo "$ROUTES" | grep -q "amygdala-memory.*positive_state.*vta-memory"; then
        pass "route-signals.sh contains expected amygdala→vta route"
    else
        fail "route-signals.sh missing expected amygdala→vta route"
    fi
    # Verification region (proprioception): inbound + outbound routes
    if echo "$ROUTES" | grep -q "verification-memory.*tests_passed.*vta-memory" && \
       echo "$ROUTES" | grep -q "verification-memory.*test_failure.*acc-error-memory" && \
       echo "$ROUTES" | grep -q "prefrontal-cortex-memory.*goal_promoted.*verification-memory"; then
        pass "route-signals.sh contains verification-memory inbound + outbound routes"
    else
        fail "route-signals.sh missing verification-memory routes"
    fi
else
    fail "route-signals.sh has too few routes ($ROUTE_COUNT)"
fi

# ── Test 5: attention-filter.sh standalone scoring ─────────────────────
echo "Test 5: attention-filter.sh scores signals"

# Create a minimal PFC state with an active goal
mkdir -p "$TEST_WORKSPACE/memory"
cat > "$TEST_WORKSPACE/memory/pfc-state.json" << 'EOF'
{"goals": [{"description": "ship the brain suite", "status": "active", "priority": 0.8}]}
EOF

# Create executive load state
cat > "$TEST_WORKSPACE/memory/executive-load.json" << 'EOF'
{"E": 0.4, "band": "desired"}
EOF

# Pipe a signal into attention-filter
echo '{"source":"amygdala-memory","signal":"positive_state","intensity":0.7}' | \
    "$ROOT/skills/thalamus-memory/scripts/attention-filter.sh" > "$TEST_WORKSPACE/filter-result.json" 2>/dev/null

if [[ -f "$TEST_WORKSPACE/filter-result.json" ]]; then
    ACTION=$(jq -r '.action' "$TEST_WORKSPACE/filter-result.json")
    SCORE=$(jq -r '.gateScore' "$TEST_WORKSPACE/filter-result.json")
    GOALREL=$(jq -r '.dimensions.goalRelevance' "$TEST_WORKSPACE/filter-result.json")
    if [[ -n "$ACTION" && -n "$SCORE" ]]; then
        pass "attention-filter.sh returns valid scored result (action=$ACTION score=$SCORE)"
    else
        fail "attention-filter.sh result missing action or score"
    fi
else
    fail "attention-filter.sh produced no output"
fi

# ── Test 6: gate.sh --status works ─────────────────────────────────────
echo "Test 6: gate.sh --status displays state"

# Initialize thalamus state
"$ROOT/skills/thalamus-memory/scripts/gate.sh" --process > /dev/null 2>&1 || true

STATUS_OUT=$("$ROOT/skills/thalamus-memory/scripts/gate.sh" --status 2>/dev/null || true)
if echo "$STATUS_OUT" | grep -q "Thalamus Attention Gate"; then
    pass "gate.sh --status displays human-readable state"
else
    fail "gate.sh --status output missing expected header"
fi

# ── Test 7: gate.sh --process handles signals ───────────────────────────
echo "Test 7: gate.sh --process processes signals"

# Publish a signal that should be routed (amygdala → vta)
"$ROOT/core/signaling/publish.sh" \
    --type "emotional" \
    --source "amygdala-memory" \
    --signal "positive_state" \
    --intensity 0.8

# Run gate in process mode
"$ROOT/skills/thalamus-memory/scripts/gate.sh" --process > /dev/null 2>&1 || true

# Check stats were updated
if [[ -f "$TEST_WORKSPACE/memory/thalamus-state.json" ]]; then
    TOTAL=$(jq -r '.stats.totalSignalsProcessed // 0' "$TEST_WORKSPACE/memory/thalamus-state.json" 2>/dev/null || echo "0")
    if [[ "${TOTAL:-0}" -ge 1 ]]; then
        pass "gate.sh --process updates signal processing stats (total=$TOTAL)"
    else
        fail "gate.sh --process did not update stats (total=$TOTAL)"
    fi
else
    fail "thalamus-state.json not created by gate.sh"
fi

# ── Test 8: signal-daemon.sh --once processes end-to-end ────────────────
echo "Test 8: signal-daemon.sh --once processes end-to-end"

# Run the signal daemon once
"$ROOT/core/signaling/signal-daemon.sh" --once > /dev/null 2>&1 || true

# Should not crash, should advance checkpoint
if [[ -f "$TEST_WORKSPACE/memory/.signal-checkpoints/signal-daemon" ]]; then
    pass "signal-daemon.sh --once advances checkpoint"
else
    fail "signal-daemon.sh --once did not create checkpoint"
fi

# ── Test 9: thalamus decay.sh manages suppressed queue ──────────────────
echo "Test 9: thalamus decay.sh manages suppressed queue"

# Manually add a suppressed signal to the state
cat > "$TEST_WORKSPACE/memory/thalamus-state.json" << 'EOF'
{
  "version": "1.0",
  "lastUpdated": "",
  "attentionFocus": [],
  "suppressedQueue": [
    {"signal":{"source":"test","signal":"old_signal"},"suppressedAt":"2020-01-01T00:00:00Z","retryAfter":"2020-01-01T01:00:00Z","reason":"test"},
    {"signal":{"source":"test","signal":"future_signal"},"suppressedAt":"2099-01-01T00:00:00Z","retryAfter":"2099-01-02T00:00:00Z","reason":"test"}
  ],
  "stats": {"totalSignalsProcessed":0,"amplified":0,"passed":0,"attenuated":0,"suppressed":2,"dispatchedToTargets":0},
  "gateSensitivity": 0.5,
  "lastGateRun": ""
}
EOF

"$ROOT/skills/thalamus-memory/scripts/decay.sh" > /dev/null 2>&1 || true

REMAINING=$(jq -r '.suppressedQueue | length // 0' "$TEST_WORKSPACE/memory/thalamus-state.json" 2>/dev/null || echo "0")
if [[ "${REMAINING:-0}" -eq 1 ]]; then
    pass "thalamus decay.sh removes expired suppressed signals"
else
    fail "thalamus decay.sh should leave 1 signal, got $REMAINING"
fi

# The retry contract: the expired signal is re-injected into the signal bus
# (re-scored on the next gate run), not silently dropped.
REINJECTED=$(grep -c 'thalamus_retry' "$TEST_WORKSPACE/memory/brain-signals.jsonl" 2>/dev/null || echo "0")
if [[ "${REINJECTED:-0}" -ge 1 ]]; then
    pass "thalamus decay.sh re-injects expired signals into the signal bus"
else
    fail "thalamus decay.sh should re-inject the expired signal (got $REINJECTED retry lines)"
fi

# ── Test 10: envelope dedup — resubmit appends nothing, scores once ────
echo "Test 10: envelope signal_id dedup (resubmit + bus scan)"

GATE="$ROOT/skills/thalamus-memory/scripts/gate.sh"
WS2="$TEST_WORKSPACE/gate-dedup"
mkdir -p "$WS2/memory"
DEDUP_ID="dedup-test-$$-1"
mk_envelope() {
    jq -nc --arg id "$1" '{signal_id:$id, origin:"organ", source_id:"test-gate",
        ts:"2026-12-12T00:00:00Z", type:"signal", urgency:"routine",
        destination:"brain-signals", provenance:{evidence:["test"]},
        payload_ref:"test"}'
}
gate_total() { jq -r '.stats.totalSignalsProcessed // 0' "$1/memory/thalamus-state.json" 2>/dev/null || echo 0; }

OUT1=$(mk_envelope "$DEDUP_ID" | WORKSPACE="$WS2" "$GATE" --envelope 2>/dev/null)
BUS_LINES=$(wc -l < "$WS2/memory/brain-signals.jsonl")
OUT2=$(mk_envelope "$DEDUP_ID" | WORKSPACE="$WS2" "$GATE" --envelope 2>/dev/null)
BUS_LINES2=$(wc -l < "$WS2/memory/brain-signals.jsonl")
WORKSPACE="$WS2" "$GATE" --process > /dev/null 2>&1
OUT_CONFLICT=$(mk_envelope "$DEDUP_ID" | jq -c '.payload_ref="different"' \
    | WORKSPACE="$WS2" "$GATE" --envelope 2>/dev/null) || OUT_CONFLICT=""
BUS_LINES3=$(wc -l < "$WS2/memory/brain-signals.jsonl")
EFFECTS=$(find "$WS2/memory/.signal-effects" -name '*.json' 2>/dev/null | wc -l)
if echo "$OUT1" | jq -e '.ingress.routed == ["brain-signals"]' > /dev/null \
   && echo "$OUT2" | jq -e '.duplicate == true and .scored == false' > /dev/null \
   && [[ "$BUS_LINES" -eq 1 && "$BUS_LINES2" -eq 1 && "$BUS_LINES3" -eq 1 ]] \
   && [[ ! -e "$WS2/memory/.scored-signal-ids" && "$EFFECTS" -ge 1 ]] \
   && [[ "$(gate_total "$WS2")" -eq 1 ]]; then
    pass "duplicate envelope: no bus append, no re-score; conflict rejected; effects record, no scored set"
else
    fail "envelope dedup broken: out2=$OUT2 conflict=$OUT_CONFLICT bus=$BUS_LINES->$BUS_LINES2->$BUS_LINES3 effects=$EFFECTS total=$(gate_total "$WS2")"
fi

# ── Test 11: signal_id newline poisoning rejected before ingress ───────
echo "Test 11: invalid signal_id rejected (newline poisoning)"

VICTIM_ID="victim-$$"
set +e
mk_envelope "$(printf 'bad\n%s' "$VICTIM_ID")" | WORKSPACE="$WS2" "$GATE" --envelope > /dev/null 2>&1
RC11=$?
set -e
if [[ "$RC11" -eq 3 && "$(wc -l < "$WS2/memory/brain-signals.jsonl")" -eq 1 ]] \
     && [[ ! -e "$WS2/memory/.scored-signal-ids" ]]; then
    pass "newline signal_id rejected exit 3; bus unpoisoned, no scored set"
else
    fail "newline signal_id handling broken: rc=$RC11"
fi

# ── Test 12: --stdin routes through the same dedup/validation ──────────
echo "Test 12: --stdin dedup + validation"

STDIN_ID="stdin-test-$$-1"
STDIN_SIG=$(jq -nc --arg id "$STDIN_ID" '{signal_id:$id, source:"test-gate", signal:"stdin_probe", intensity:0.5}')
echo "$STDIN_SIG" | WORKSPACE="$WS2" "$GATE" --stdin > /dev/null 2>&1
TOTAL_AFTER_STDIN=$(gate_total "$WS2")
OUT_DUP=$(echo "$STDIN_SIG" | WORKSPACE="$WS2" "$GATE" --stdin 2>/dev/null)
OUT_XDUP=$(jq -nc --arg id "$DEDUP_ID" '{signal_id:$id, source:"test-gate", signal:"stdin_probe", intensity:0.5}' \
    | WORKSPACE="$WS2" "$GATE" --stdin 2>/dev/null) || OUT_XDUP=""
LONG_ID=$(printf 'a%.0s' $(seq 1 129))
if echo "$OUT_DUP" | jq -e '.duplicate == true and .scored == false' > /dev/null \
   && [[ -z "$OUT_XDUP" ]] \
   && [[ "$(gate_total "$WS2")" -eq "$TOTAL_AFTER_STDIN" ]]; then
    pass "--stdin identical duplicate tagged; cross-path same-id/different-payload conflicts, not re-scored"
else
    fail "--stdin dedup broken: dup=$OUT_DUP xdup=$OUT_XDUP total=$(gate_total "$WS2")"
fi
for BAD in '{"signal_id":123,"source":"t","signal":"x"}' \
           '{"signal_id":null,"source":"t","signal":"x"}' \
           '{"signal_id":"a-1","envelope":{"signal_id":"b-2"},"source":"t","signal":"x"}' \
           '["not","object"]'; do
    if echo "$BAD" | WORKSPACE="$WS2" "$GATE" --stdin > /dev/null 2>&1; then
        fail "--stdin invalid signal shape accepted: $BAD"
    else
        pass "--stdin invalid signal shape rejected"
    fi
done
if jq -nc --arg id "$LONG_ID" '{signal_id:$id, source:"t", signal:"x", intensity:0.5}' \
     | WORKSPACE="$WS2" "$GATE" --stdin > /dev/null 2>&1; then
    fail "--stdin overlong signal_id should be rejected"
else
    pass "--stdin overlong signal_id rejected"
fi

# ── Test 13: malformed retryAfter does not re-score forever ────────────
echo "Test 13: malformed retryAfter dropped after one retry"

WS3="$TEST_WORKSPACE/gate-retry"
mkdir -p "$WS3/memory"
jq -n '{version:"1.0", lastUpdated:"", attentionFocus:[],
    suppressedQueue:[{signal:{source:"test",signal:"garbage_retry"}, intensity:0.5,
        suppressedAt:"2020-01-01T00:00:00Z", retryAfter:"garbage", reason:"test",
        raw:"{\"source\":\"test\",\"signal\":\"garbage_retry\",\"intensity\":0.5}"}],
    stats:{totalSignalsProcessed:0,amplified:0,passed:0,attenuated:0,suppressed:1,dispatchedToTargets:0},
    gateSensitivity:0.5, lastGateRun:""}' > "$WS3/memory/thalamus-state.json"
WORKSPACE="$WS3" "$GATE" --process > /dev/null 2>&1
TOTAL_R1=$(gate_total "$WS3")
WORKSPACE="$WS3" "$GATE" --process > /dev/null 2>&1
if ! jq -e '[.suppressedQueue[]? | select(.retryAfter == "garbage")] | length > 0' \
        "$WS3/memory/thalamus-state.json" > /dev/null \
   && [[ "$(gate_total "$WS3")" -eq "$TOTAL_R1" ]]; then
    pass "malformed retryAfter entry dropped; no re-score loop"
else
    fail "malformed retryAfter still looping: total $TOTAL_R1 -> $(gate_total "$WS3")"
fi

# ── Test 14: poison bus line does not wedge the scan ───────────────────
echo "Test 14: poison bus line quarantined, cursor advances"

WS4="$TEST_WORKSPACE/gate-poison"
mkdir -p "$WS4/memory"
{
    echo '{"source":"test","signal":"before_poison","intensity":0.5}'
    echo 'not json{{{'
    echo '{"envelope":"not-object","signal":"bad_envelope"}'
    echo '{"signal_id":"bad id with spaces","source":"test","signal":"bad_id","intensity":0.5}'
    jq -nc --arg id "after-poison-$$" '{envelope:{signal_id:$id, source_id:"test", type:"after_poison", urgency:"routine", payload_ref:"test"}}'
} > "$WS4/memory/brain-signals.jsonl"
if WORKSPACE="$WS4" "$GATE" --process > /dev/null 2>&1 \
   && [[ "$(gate_total "$WS4")" -eq 2 ]]; then
    WORKSPACE="$WS4" "$GATE" --process > /dev/null 2>&1
    if [[ "$(gate_total "$WS4")" -eq 2 ]]; then
        pass "poison line skipped; signals around it scored once, cursor past it"
    else
        fail "poison line re-processed on second scan: total=$(gate_total "$WS4")"
    fi
else
    fail "gate --process wedged on poison bus line: total=$(gate_total "$WS4")"
fi

# ── Test 15: effect records retained, oldest still dedups ─────────────
echo "Test 15: .signal-effects retention (no bounded scored set)"

WS5="$TEST_WORKSPACE/gate-bound"
mkdir -p "$WS5/memory"
for i in 1 2 3 4; do
    jq -nc --arg id "bound-test-$$-$i" '{signal_id:$id, source:"t", signal:"x", intensity:0.5}' \
        | WORKSPACE="$WS5" "$GATE" --stdin > /dev/null 2>&1
done
EFFECTS5=$(find "$WS5/memory/.signal-effects" -name '*.json' 2>/dev/null | wc -l)
OUT_OLDEST=$(jq -nc --arg id "bound-test-$$-1" '{signal_id:$id, source:"t", signal:"x", intensity:0.5}' \
    | WORKSPACE="$WS5" "$GATE" --stdin 2>/dev/null)
if [[ "$EFFECTS5" -eq 4 && ! -e "$WS5/memory/.scored-signal-ids" ]] \
   && echo "$OUT_OLDEST" | jq -e '.duplicate == true' > /dev/null; then
    pass "4 effect records retained, oldest resubmit still duplicate, no scored set"
else
    fail "effect retention broken: effects=$EFFECTS5 oldest=$OUT_OLDEST"
fi

# ── Test 16: legacy scored-id requires reconciliation ─────────────────
echo "Test 16: legacy .scored-signal-ids entry blocks replay"

WS6="$TEST_WORKSPACE/gate-legacy"
mkdir -p "$WS6/memory"
LEGACY_ID="legacy-test-$$"
printf '%s\n' "$LEGACY_ID" > "$WS6/memory/.scored-signal-ids"
if mk_envelope "$LEGACY_ID" | WORKSPACE="$WS6" "$GATE" --envelope > /dev/null 2>&1; then
    fail "legacy signal_id should require reconciliation"
elif [[ ! -s "$WS6/memory/brain-signals.jsonl" ]] \
     && [[ "$(gate_total "$WS6")" -eq 0 ]]; then
    pass "legacy signal_id refused; nothing appended or scored"
else
    fail "legacy signal_id side effects present"
fi

# ── Summary ─────────────────────────────────────────────────────────────
echo ""
echo "─────────────────────────────────────────"
echo "Thalamus Signaling Tests: $PASS passed, $FAIL failed"
echo "─────────────────────────────────────────"

if [[ $FAIL -gt 0 ]]; then
    exit 1
fi
exit 0
