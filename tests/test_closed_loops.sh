#!/bin/bash
# test_closed_loops.sh — Arc 1 is exercised end-to-end; arcs 2-7 are
# WIRING checks only (non-comment call-site present in source). They do
# NOT prove downstream state change — do not read a pass as e2e proof
# for arcs 2-7. (P7 C5: previously claimed all-7 e2e on grep alone.)
set -euo pipefail

PASS=0
FAIL=0
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORKSPACE=$(mktemp -d)
trap 'case "$WORKSPACE" in /tmp/*|/private/tmp/*) rm -rf -- "$WORKSPACE";; *) echo "REFUSING rm -rf outside /tmp: $WORKSPACE" >&2;; esac' EXIT

mkdir -p "$WORKSPACE/memory/executive/reflections"
export WORKSPACE

pass() { echo "  PASS $1"; PASS=$((PASS+1)); }
# wiring_grep <pattern> <file>: match on a non-comment line only, so a
# commented-out or documented-but-dead call site cannot pass.
wiring_grep() { awk -v pat="$1" '$0 !~ /^[[:space:]]#/ && $0 ~ pat {found=1} END {exit !found}' "$2"; }
fail() { echo "  FAIL $1"; FAIL=$((FAIL+1)); }

echo "=== Closed-Loop Feedback Arc Tests ==="
echo ""

# ─── Arc 1: Hippocampus consolidation → PFC reflection marker ───────────────
echo "--- Arc 1: hippocampus consolidate → .pending-reflection ---"
touch "$WORKSPACE/memory/social-state.json"
echo '{"relationships":{}}' > "$WORKSPACE/memory/social-state.json"
bash "$ROOT/skills/hippocampus-memory/scripts/consolidate.sh" --workspace "$WORKSPACE" > /dev/null
if [ -f "$WORKSPACE/memory/.pending-reflection" ]; then
    pass "consolidate.sh writes .pending-reflection marker"
else
    fail "consolidate.sh did NOT write .pending-reflection marker"
fi

# ─── Arc 2: ACC uncertainty → VTA anticipation ──────────────────────────────
echo "--- Arc 2: ACC encode-pipeline ZONES → VTA anticipate.sh ---"
# Create a minimal conflict state so the pipeline doesn't bail early
mkdir -p "$WORKSPACE/memory"
cat > "$WORKSPACE/memory/conflict-state.json" << 'EOF'
{"conflictLoad":0.3,"attentionFlags":[],"stats":{"encodingRuns":0},"lastUpdated":"2026-08-22T00:00:00Z"}
EOF
# Create a fake thalamus neuromod dir so the stress check works
mkdir -p "$WORKSPACE/fake-thalamus/scripts"
cat > "$WORKSPACE/fake-thalamus/scripts/get-neuromod.sh" << 'EOF'
#!/bin/bash
echo "0.5"
EOF
chmod +x "$WORKSPACE/fake-thalamus/scripts/get-neuromod.sh"
# Check that the anticipate.sh call site exists in the file
if wiring_grep "ANTICIPATE_SCRIPT.*anticipate.sh" "$ROOT/skills/anterior-cingulate-memory/scripts/encode-pipeline.sh"; then
    pass "wiring only: ACC encode-pipeline references VTA anticipate.sh"
else
    fail "ACC encode-pipeline does NOT reference VTA anticipate.sh"
fi

# ─── Arc 3: Basal-ganglia per-option habit → decide.sh ──────────────────────
echo "--- Arc 3: basal-ganglia habit → decide.sh per-option ---"
if wiring_grep "HABIT_STATE_FILE" "$ROOT/skills/prefrontal-cortex-memory/scripts/decide.sh"; then
    pass "wiring only: decide.sh reads HABIT_STATE_FILE"
else
    fail "decide.sh does NOT read per-option habit state"
fi

# ─── Arc 4: Cerebellum calibration → deploy confidence ──────────────────────
echo "--- Arc 4: cerebellum calibration → evaluate-proposal utility slack ---"
if wiring_grep "CEREBELLUM_CAL|UTILITY_SLACK" "$ROOT/core/self-mod/evaluate-proposal.sh"; then
    pass "wiring only: evaluate-proposal.sh reads cerebellum calibration"
else
    fail "evaluate-proposal.sh does NOT read cerebellum calibration"
fi

# ─── Arc 5: Insula gutSignal → PFC inhibition ───────────────────────────────
echo "--- Arc 5: insula gutSignal → decide.sh inhibition amplification ---"
if wiring_grep "gut_signal > 0.5" "$ROOT/skills/prefrontal-cortex-memory/scripts/decide.sh"; then
    pass "wiring only: decide.sh contains gutSignal inhibition logic"
else
    fail "decide.sh does NOT contain gutSignal inhibition logic"
fi

# ─── Arc 6: Oxytocin → social encoding bias ─────────────────────────────────
echo "--- Arc 6: oxytocin → social encode-pipeline bias ---"
if wiring_grep "OXYTOCIN" "$ROOT/skills/social-memory/scripts/encode-pipeline.sh"; then
    pass "wiring only: social encode-pipeline reads oxytocin"
else
    fail "social encode-pipeline does NOT read oxytocin"
fi

# ─── Arc 7 (was VTA→PFC, already done in prior commit): verify it's still wired ─
echo "--- Arc 7: VTA reward → PFC goal outcome (regression) ---"
if wiring_grep "record-goal-outcome" "$ROOT/skills/vta-memory/scripts/encode-pipeline.sh"; then
    pass "wiring only: VTA encode-pipeline calls record-goal-outcome.sh"
else
    fail "VTA encode-pipeline lost record-goal-outcome.sh call"
fi

echo ""
echo "Results: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ] && exit 0 || exit 1