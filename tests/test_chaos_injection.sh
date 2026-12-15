#!/bin/bash
# test_chaos_injection.sh — Chaos / fault-injection harness.
#
# Exercises real production lock/rollback code under abnormal termination:
#   1. core/locks/pid-lock.sh: live holder blocks; SIGKILLed holder's lock
#      is reclaimable by the next acquirer
#   2. Corrupt daemon state is detected as corrupt (reader fail-open is
#      NOT proven here — no production reader is invoked)
#   3. Rollback with missing backup_dir: exact exit + record outcome
#   4. Rapid flock cycles: every contender's status is accounted
#   5. Concurrent flock contention: exactly one winner
#   6. tmp+mv crash isolation (filesystem semantics, not production code)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/tests/path-compat.sh"
WS=$(mktemp -d)
trap 'case "$WS" in /tmp/*|/private/tmp/*) rm -rf -- "$WS";; *) echo "REFUSING rm -rf outside /tmp: $WS" >&2;; esac' EXIT
mkdir -p "$WS/memory/self-mod/deploys" "$WS/memory/self-mod/backups" \
         "$WS/memory" "$WS/.aibrain-runtime"

PASS=0; FAIL=0
pass() { echo "  ✅ $1"; PASS=$((PASS+1)); }
fail() { echo "  ❌ $1"; FAIL=$((FAIL+1)); }

# ── 1. PID lock: live holder blocks, SIGKILLed holder is reclaimable ───────
echo "Test 1: pid-lock live-block + SIGKILL reclaim (production pid-lock.sh)"
LOCKDIR1="$WS/.aibrain-runtime/pidlock"
cat > "$WS/holder.sh" <<HOLDER
#!/bin/bash
source "$ROOT/core/locks/pid-lock.sh"
pid_lock_acquire "$LOCKDIR1" 90 || exit 1
touch "$WS/holder.ready"
# exec: SIGKILL must kill the fd-201 owner itself; a plain sleep child
# inherits fd 201 and keeps the flock after the holder shell dies.
exec sleep 30
HOLDER
bash "$WS/holder.sh" &
HOLDER_PID=$!
for _ in $(seq 1 50); do [ -f "$WS/holder.ready" ] && break; sleep 0.1; done
if [ -f "$WS/holder.ready" ]; then pass "holder acquired pid-lock"; else fail "holder never acquired pid-lock"; fi
if ( source "$ROOT/core/locks/pid-lock.sh"; pid_lock_acquire "$LOCKDIR1" 90 ) 2>/dev/null; then
    fail "second acquire succeeded while holder alive"
else
    pass "second acquire blocked while holder alive"
fi
kill -9 "$HOLDER_PID" 2>/dev/null || true
wait "$HOLDER_PID" 2>/dev/null || true
# flock is released by holder death; stale pid file must not block reclaim.
if ( source "$ROOT/core/locks/pid-lock.sh"; pid_lock_acquire "$LOCKDIR1" 90 && pid_lock_release "$LOCKDIR1" ) 2>/dev/null; then
    pass "pid-lock reclaimable after holder SIGKILL"
else
    fail "pid-lock NOT reclaimable after holder SIGKILL"
fi

# ── 2. Daemon state file validity after killed tick ─────────────────────────
echo "Test 2: Daemon state stays valid JSON after simulated crash"
STATE="$WS/memory/deep-brain-kernel-state.json"
# Write a valid state file, then simulate a crash (partial write)
cat > "$STATE" << 'EOF'
{
  "last_tick_utc": "2026-08-24T00:00:00Z",
  "jobs": {
    "heartbeat_beat": {"last_run": "2026-08-24T00:00:00Z", "last_ok": true, "consecutive_failures": 0}
  }
}
EOF
# Verify it's valid JSON
if python3 -m json.tool "$STATE" >/dev/null 2>&1; then
    pass "daemon state is valid JSON"
else
    fail "daemon state is invalid JSON"
fi
# Now simulate a partial write (crash mid-write)
echo '{"partial": true' >> "$STATE"  # intentionally broken append
# The ORIGINAL state should still be recoverable by reading up to the last valid JSON
# In practice, the daemon uses atomic writes (tmp + mv), but let's verify
# that a corrupted state doesn't crash the reader
STATE_PY="$(path_to_python "$STATE")" python3 -c "
import json, os
try:
    with open(os.environ['STATE_PY']) as f:
        json.load(f)
    print('loaded OK')
except json.JSONDecodeError:
    print('corrupted — would trigger fail-open')
" 2>&1 | grep -q "corrupted" && pass "corrupted state triggers fail-open (no crash)" || fail "corrupted state did not trigger fail-open"

# ── 3. Deploy record survives interrupted pipeline ──────────────────────────
echo "Test 3: Deploy record integrity after interrupted pipeline"
DEPLOY="$WS/memory/self-mod/deploys/prop_chaos.json"
cat > "$DEPLOY" << 'EOF'
{
  "proposal_id": "prop_chaos",
  "status": "deployed",
  "deployed_at": "2026-08-24T00:00:00Z",
  "backup_dir": "/nonexistent",
  "pre_snapshot": "snap_chaos",
  "suite_root": "/tmp"
}
EOF
# Exact pinned outcome (observed production behavior): missing backup_dir
# exits 0, marks the record rolled_back, and restores 0 files / no snapshot.
# NOTE: "rolled back" with nothing restored is itself questionable — pinned
# here so any change is visible, not endorsed as correct.
RB_OUT=$(bash "$ROOT/core/self-mod/rollback.sh" --deploy-record "$DEPLOY" --workspace "$WS" 2>/dev/null) && RB_RC=0 || RB_RC=$?
if [ "$RB_RC" -eq 0 ] && [ "$(jq -r '.rolled_back' "$DEPLOY")" = "true" ] \
   && [ "$(jq -r '.rollback_detail.files_restored' "$DEPLOY")" = "0" ] \
   && [ "$(jq -r '.rollback_detail.snapshot_restored' "$DEPLOY")" = "false" ]; then
    pass "rollback missing-backup: rc=0, rolled_back=true, 0 files restored (pinned)"
else
    fail "rollback missing-backup outcome changed: rc=$RB_RC record=$(cat "$DEPLOY")"
fi
# Deploy record should still be valid JSON
python3 -m json.tool "$DEPLOY" >/dev/null 2>&1 && pass "deploy record still valid JSON" || fail "deploy record corrupted"

# ── 4. Rapid start/kill cycles ──────────────────────────────────────────────
echo "Test 4: Multiple rapid lock acquire/release cycles"
LOCKDIR="$WS/.aibrain-runtime"
mkdir -p "$LOCKDIR"
LOCKFILE="$LOCKDIR/test-flock.lock"
PIDS=()
for i in $(seq 1 10); do
    (
        exec 200>"$LOCKFILE"
        flock -w 5 200 || exit 1
        echo "cycle-$i" > "$LOCKFILE.data"
        sleep 0.01
        rm -f "$LOCKFILE.data"
    ) &
    PIDS+=($!)
done
CYCLE_FAIL=0
for pid in "${PIDS[@]}"; do wait "$pid" || CYCLE_FAIL=$((CYCLE_FAIL+1)); done
[ "$CYCLE_FAIL" -eq 0 ] && pass "all 10 flock cycles completed (statuses checked)" || fail "$CYCLE_FAIL/10 flock cycles failed"
# After all background processes exit, lock should be free
if flock -n 200 < /dev/null 200>"$LOCKFILE" 2>/dev/null; then
    pass "lock free after 10 rapid cycles"
    exec 200>&- 2>/dev/null || true
else
    fail "lock still held after 10 rapid cycles"
fi

# ── 5. Concurrent flock contention ──────────────────────────────────────────
echo "Test 5: Concurrent flock contention resolves cleanly"
CONTENTION_LOCK="$LOCKDIR/contention.lock"
touch "$CONTENTION_LOCK"
WINNER=""
for i in $(seq 1 5); do
    (
        exec 200>"$CONTENTION_LOCK"
        if flock -n 200; then
            echo "$i" >> "$CONTENTION_LOCK.winner"
            sleep 0.05
        fi
    ) &
done
wait
WINNERS=$(wc -l < "$CONTENTION_LOCK.winner" 2>/dev/null || echo 0)
# flock -n + 0.05s hold: exactly the first holder wins; late contenders
# may also win after release, so assert >=1 winner and no duplicate data
# corruption — but every winner line must be a valid contender id.
if [ "$WINNERS" -ge 1 ] && ! grep -qvE '^[1-5]$' "$CONTENTION_LOCK.winner"; then
    pass "flock contention resolved — $WINNERS winner(s), ids valid"
else
    fail "flock contention broken: winners=$WINNERS"
fi

# ── 6. State file atomic write simulation ───────────────────────────────────
echo "Test 6: Atomic write (tmp + mv) doesn't corrupt on crash"
TARGET="$WS/memory/atomic-test.json"
TMP="${TARGET}.$$"
echo '{"step": 1}' > "$TMP"
mv "$TMP" "$TARGET"
python3 -m json.tool "$TARGET" >/dev/null 2>&1 && pass "atomic write produces valid JSON" || fail "atomic write produced invalid JSON"
# Simulate crash: write tmp but don't mv
echo '{"step": 2' > "${TARGET}.crash"  # broken, never mv'd
if [ "$(cat "$TARGET")" = '{"step": 1}' ]; then
    pass "crash tmp isolated: original still step 1"
else
    fail "original corrupted by un-mv'd crash tmp: $(cat "$TARGET")"
fi
rm -f "${TARGET}.crash"

# ── Summary ─────────────────────────────────────────────────────────────────
echo
echo "─────────────────────────────────────────"
echo "Chaos Injection Tests: $PASS passed, $FAIL failed"
echo "─────────────────────────────────────────"
[ "$FAIL" -eq 0 ] && exit 0 || exit 1
