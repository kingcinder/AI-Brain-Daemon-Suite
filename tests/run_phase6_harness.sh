#!/bin/bash
# run_phase6_harness.sh — ROADMAP M3 spawn-provider regression, Atlas-direct.
# Covers:
#   * spawn-provider.sh has exactly ONE provider: atlas (the default). It
#     dispatches to Atlas's internal agentic loop (core/agent-loop), which
#     asks Atlas through the helm queue via atlas-ask.sh. The fixture runs a
#     FAKE ATLAS DRAINER against the temp workspace queue that answers atlas
#     tasks with {"answer":"FAKE_ATLAS_OK::..."} — Atlas's seat, stubbed.
#   * --yolo is accepted and ignored (Atlas's loop has no approval gate).
#   * The loop's AGENT_STUB_ATLAS seam works through the provider.
#   * Provider failure is honest: no drainer answer within the wait, an
#     unknown provider, and a missing Atlas loop all exit non-zero (so the
#     daemon records a job failure, not a silent skip).
#   * Daemon integration: run_spawn executes the shim for the atlas provider
#     and records success/failure outcomes (DaemonState) + the spawn audit
#     records provider=atlas; the job gets a stable Atlas session file.
#
# Uses an isolated temp WORKSPACE and temp PATH. Does not touch the real
# project tree and never calls a real Atlas turn (the drainer is the stub).
#
# Usage: bash tests/run_phase6_harness.sh

set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FAILURES=0
PASSES=0

pass() { echo "  PASS: $1"; PASSES=$((PASSES + 1)); }
fail() { echo "  FAIL: $1"; echo "::error title=harness failed::run_phase6_harness.sh $1"; FAILURES=$((FAILURES + 1)); }
section() { echo ""; echo "=== $1 ==="; }

export WORKSPACE
WORKSPACE=$(mktemp -d) || exit 1
WS="$WORKSPACE"
# Pin BRAIN_WORKSPACE to the fixture too (Gated-Ingress Refactor
# 2026-11-20): the agent-loop's atlas-ask resolves BRAIN_WORKSPACE
# before WORKSPACE, so an ambient BRAIN_WORKSPACE (the daemon's env
# sets it to the real tree) leaked into the fixture, the ask landed
# in the real queue, the fake drainer never saw it, and the loop
# burned its full wait — the failure that made the self-mod evaluate
# reject prop_8b37ab72c3f0829b on a phantom regression.
export BRAIN_WORKSPACE="$WORKSPACE"
export OPENCLAW_WORKSPACE="$WS" PHASE6_ROOT="$WS"
cleanup() {
  if declare -F stop_drainer >/dev/null; then stop_drainer; fi
  case "$WS" in /tmp/*|/private/tmp/*) rm -rf -- "$WS";; *) echo "REFUSING rm -rf outside /tmp: $WS" >&2;; esac
}
trap cleanup EXIT
trap 'exit 130' INT TERM
mkdir -p "$WS/memory" "$WS/bin"

source "$ROOT/tests/path-compat.sh"
SHIM="$ROOT/core/spawn/spawn-provider.sh"
export PATH="$(path_to_posix "$WS/bin"):$PATH"

# Keep this harness self-contained: the deployment OpenClaw shim is a host
# dependency, so tests provide the queue verbs locally instead of assuming it
# is installed on the machine running CI.
cat > "$WS/bin/openclaw" <<'EOF'
#!/bin/bash
set -euo pipefail
WS="${WORKSPACE:-${BRAIN_WORKSPACE:?BRAIN_WORKSPACE required}}"
[[ "$WS" == "${PHASE6_ROOT:?}" && "${WORKSPACE:-}" == "$PHASE6_ROOT" && "${BRAIN_WORKSPACE:-}" == "$PHASE6_ROOT" && "$0" == "$WS/bin/openclaw" ]] || exit 2
MEM="$WS/memory"
mkdir -p "$MEM/atlas-results"
case "${1:-}" in
  atlas:enqueue)
    id="fixture-$(date +%s%N)-$$"
    req=$(cat)
    printf '%s\n' "$req" | jq -c --arg id "$id" '. + {id:$id,type:"atlas"}' >> "$MEM/spawn-queue.jsonl"
    printf '%s\n' "$id"
    ;;
  atlas:result)
    [[ "$2" =~ ^fixture-[0-9]+-[0-9]+$ ]] || exit 2
    if [ -f "$MEM/atlas-results/$2.txt" ]; then
      cat "$MEM/atlas-results/$2.txt"
      printf '%s\n' "$2" >> "$WS/read-ids"
      exit 0
    fi
    exit 1
    ;;
  drain:next)
    [ ! -f "$MEM/spawn-queue.jsonl" ] || jq -c 'select(.type == "atlas")' "$MEM/spawn-queue.jsonl"
    ;;
  drain:respond)
    [[ "$2" =~ ^fixture-[0-9]+-[0-9]+$ ]] || exit 2
    reply="$MEM/atlas-results/$2.txt"
    tmp=$(mktemp "$reply.tmp.XXXXXX")
    trap 'rm -f -- "$tmp"' EXIT
    cat > "$tmp"
    mv -f -- "$tmp" "$reply"
    ;;
  *) echo "unsupported fixture openclaw verb: ${1:-}" >&2; exit 2 ;;
esac
EOF
chmod +x "$WS/bin/openclaw"

# ── Fixture: fake Atlas drainer (helm queue contract) ───────────────────────
# Stands in for Atlas's drain: polls the temp workspace queue via the real
# openclaw shim and answers "atlas" tasks with a loop-protocol answer JSON.
# Contract: this fixture starts one drainer only. It does not test concurrent
# claims or establish multi-drainer/exactly-once behavior.
section "fixture"
cat > "$WS/bin/fake-drainer.sh" << 'EOF'
#!/bin/bash
WS="$1"
while [ -f "$WS/drainer.on" ]; do
  OC="$WS/bin/openclaw"
  BRAIN_WORKSPACE="$WS" WORKSPACE="$WS" "$OC" drain:next --limit 5 2>/dev/null | while IFS= read -r line; do
    id=$(printf '%s' "$line" | jq -r 'select(.type=="atlas") | .id // empty' 2>/dev/null)
    # A published reply is terminal. The fixture queue keeps its history.
    [ -z "$id" ] && continue
    [ -f "$WS/memory/atlas-results/$id.txt" ] && continue
    printf '%s' '{"answer":"FAKE_ATLAS_OK"}' | BRAIN_WORKSPACE="$WS" WORKSPACE="$WS" "$OC" drain:respond "$id" >/dev/null 2>&1
  done
  sleep 0.3
done
EOF
chmod +x "$WS/bin/fake-drainer.sh"
DRAINER_PID=""
start_drainer() {
  touch "$WS/drainer.on"
  setsid bash "$WS/bin/fake-drainer.sh" "$WS" &
  DRAINER_PID=$!
}
stop_drainer() {
  rm -f "$WS/drainer.on"
  if [ -n "${DRAINER_PID:-}" ]; then
    local pid="$DRAINER_PID"
    kill -TERM -- "-$pid" 2>/dev/null || true
    for _ in 1 2 3 4; do
      kill -0 -- "-$pid" 2>/dev/null || break
      sleep 0.05
    done
    if kill -0 -- "-$pid" 2>/dev/null; then
      kill -KILL -- "-$pid" 2>/dev/null || true
    fi
    wait "$pid" 2>/dev/null || true
    DRAINER_PID=""
  fi
}
pass "fixture: fake Atlas drainer ready (answers atlas queue tasks)"

# Each positive case must read the one new request, even with old queue history.
begin_request() {
  : > "$WS/read-ids"
  previous=0
  if [ -f "$WS/memory/spawn-queue.jsonl" ]; then
    previous=$(wc -l < "$WS/memory/spawn-queue.jsonl")
  fi
  start_drainer
}
check_request() {
  local id
  id=$(jq -ser --argjson previous "$previous" '
    select(length == ($previous + 1)) | last | select(.type == "atlas") | .id
  ' "$WS/memory/spawn-queue.jsonl") || return 1
  [[ "$id" =~ ^fixture-[0-9]+-[0-9]+$ && "$(cat "$WS/read-ids")" == "$id" ]] &&
    jq -se '. == [{"answer":"FAKE_ATLAS_OK"}]' "$WS/memory/atlas-results/$id.txt" >/dev/null
}

# ── 1. Shim: atlas provider through the loop ─────────────────────────────────
section "shim-atlas"
begin_request
OUT=$(bash "$SHIM" --task "encode today" 2>"$WS/default.err")
RC=$?
stop_drainer
if [ $RC -eq 0 ] && echo "$OUT" | grep -q "FAKE_ATLAS_OK" && [[ "$OUT" == FAKE_ATLAS_OK ]] && check_request; then
  pass "default provider (atlas) dispatches through Atlas's loop and returns her answer"
else
  fail "default provider ($OUT)"
fi
if jq -e 'select(.type == "atlas")' "$WS/memory/spawn-queue.jsonl" >/dev/null 2>&1; then
  pass "queue records carry type \"atlas\""
else
  fail "queue record type"
fi

begin_request
OUT=$(SPAWN_PROVIDER=atlas bash "$SHIM" --task "yolo task" --yolo 2>"$WS/yolo.err")
RC=$?
stop_drainer
if [ $RC -eq 0 ] && echo "$OUT" | grep -q "FAKE_ATLAS_OK" && [[ "$OUT" == FAKE_ATLAS_OK ]] && check_request; then
  pass "SPAWN_PROVIDER=atlas works and --yolo is accepted (ignored — no gate to bypass)"
else
  fail "explicit atlas provider / --yolo ($OUT)"
fi

# ── 2. Shim: AGENT_STUB_ATLAS seam through the provider ──────────────────────
section "shim-stub"
cat > "$WS/bin/stub-atlas.sh" << 'EOF'
#!/bin/bash
echo '{"answer":"STUB_ATLAS_OK"}'
EOF
chmod +x "$WS/bin/stub-atlas.sh"
OUT=$(AGENT_STUB_ATLAS="$WS/bin/stub-atlas.sh" bash "$SHIM" --task "stub task" 2>"$WS/stub.err")
if [ $? -eq 0 ] && echo "$OUT" | grep -q "STUB_ATLAS_OK" && [[ "$OUT" == STUB_ATLAS_OK ]]; then
  pass "AGENT_STUB_ATLAS seam answers through the provider's loop"
else
  fail "AGENT_STUB_ATLAS seam ($OUT)"
fi

# ── 3. Shim: honest failure paths ───────────────────────────────────────────
section "shim-failures"
ATLAS_TIMEOUT=6 bash "$SHIM" --task "t" >/dev/null 2>&1
if [ $? -ne 0 ]; then
  pass "atlas provider with no drainer answer within the wait exits non-zero (recorded failure)"
else
  fail "atlas provider with no answer exited 0"
fi
SPAWN_PROVIDER=bogus bash "$SHIM" --task "t" >/dev/null 2>&1
if [ $? -eq 5 ]; then
  pass "unknown provider exits 5 (atlas is the only provider)"
else
  fail "unknown provider exit code"
fi
bash "$SHIM" >/dev/null 2>&1
if [ $? -eq 2 ]; then
  pass "missing --task exits 2"
else
  fail "missing --task exit code"
fi
mkdir -p "$WS/fakeroot/core/spawn"
cp "$SHIM" "$WS/fakeroot/core/spawn/spawn-provider.sh"
bash "$WS/fakeroot/core/spawn/spawn-provider.sh" --task "t" >/dev/null 2>&1
if [ $? -eq 6 ]; then
  pass "atlas loop missing exits 6"
else
  fail "loop-missing exit code"
fi

# ── 4. atlas-ask.sh direct round-trip ────────────────────────────────────────
section "atlas-ask"
begin_request
OUT=$(WORKSPACE="$WS" BRAIN_WORKSPACE="$WS" bash "$ROOT/skills/prefrontal-cortex-memory/scripts/atlas-ask.sh" --user "hello atlas" --timeout 30 2>"$WS/direct.err")
RC=$?
stop_drainer
if [ $RC -eq 0 ] && echo "$OUT" | grep -q "FAKE_ATLAS_OK" &&
   printf '%s' "$OUT" | jq -se '. == [{"answer":"FAKE_ATLAS_OK"}]' >/dev/null && check_request; then
  pass "atlas-ask.sh round-trips through the shim's atlas: verbs (drainer answers)"
else
  fail "atlas-ask round-trip (rc=$RC, chars=${#OUT}): $OUT"
fi

# ── 5. Daemon integration: run_spawn with the atlas provider ─────────────────
section "daemon-integration"
run_spawn_case() {
  # $1 = label; $2 = spawn_timeout
  python3 - "$ROOT/deep-brain-kernel.py" "$1" "$2" "$WS" << 'PY'
import asyncio, importlib.util, json, logging, os, sys
logging.disable(logging.CRITICAL)  # keep daemon log lines out of the captured JSON
spec = importlib.util.spec_from_file_location("dbk", sys.argv[1])
dbk = importlib.util.module_from_spec(spec)
sys.modules["dbk"] = dbk
spec.loader.exec_module(dbk)
label, spawn_timeout, ws = sys.argv[2], float(sys.argv[3]), sys.argv[4]
os.environ["WORKSPACE"] = ws
dbk.SPAWN_PROVIDER = "atlas"
state = dbk.DaemonState(dbk.DAEMON_STATE_FILE)
job = dbk.Job(label, "spawn", "*", "0", "Run the integration task", days="*")
# vram_limit=101 (never blocks), psi_threshold=999 (never blocks)
asyncio.run(dbk.run_spawn(job, vram_limit=101.0, spawn_timeout=spawn_timeout,
                          psi_threshold=999.0, enable_yolo=False, daemon_state=state))
stats = state.job_stats.get(label, {})
result = {"success": stats.get("success", 0), "failure": stats.get("failure", 0),
          "last_error": stats.get("last_error")}
print(json.dumps(result))
PY
}

start_drainer
INJ=$(run_spawn_case "p6_atlas" 120)
stop_drainer
if echo "$INJ" | jq -e '.success==1 and .failure==0' >/dev/null; then
  pass "run_spawn (atlas) records success outcome"
else
  fail "run_spawn atlas outcome ($INJ)"
fi
if grep -q '"provider": "atlas"' "$WS/memory/aibrain-spawn-audit.jsonl"; then
  pass "spawn audit records provider=atlas"
else
  fail "spawn audit provider=atlas"
fi
if [ -f "$WS/memory/agent-sessions/p6_atlas.jsonl" ]; then
  pass "run_spawn gives the job a stable Atlas session file (AGENT_SESSION_ID=job name)"
else
  fail "stable session file missing"
fi

INJ=$(ATLAS_TIMEOUT=6 run_spawn_case "p6_dead" 60)
if echo "$INJ" | jq -e '.failure>=1 and .success==0' >/dev/null; then
  pass "run_spawn (atlas, no drainer answer) records failure outcome"
else
  fail "run_spawn atlas dead outcome ($INJ)"
fi

# ── 6. Config surface ───────────────────────────────────────────────────────
section "config"
DEFAULT_PROVIDER=$(python3 - "$ROOT/deep-brain-kernel.py" << 'PY' 2>/dev/null
import importlib.util, sys
spec = importlib.util.spec_from_file_location("dbk", sys.argv[1])
dbk = importlib.util.module_from_spec(spec)
sys.modules["dbk"] = dbk
spec.loader.exec_module(dbk)
print(dbk.SPAWN_PROVIDER)
PY
)
if [ "$DEFAULT_PROVIDER" = "atlas" ]; then
  pass "SPAWN_PROVIDER defaults to atlas"
else
  fail "SPAWN_PROVIDER default (got $DEFAULT_PROVIDER)"
fi

# ── 7. Adversarial timeout and cleanup fixtures ─────────────────────────────
section "phase6-deadline-fixtures"
if python3 -I "$ROOT/tests/test_phase6_fixture.py" -v >"$WS/phase6-fixture-tests.log" 2>&1; then
  cat "$WS/phase6-fixture-tests.log"
  pass "bounded fixture publication, timeout, and cleanup tests"
else
  cat "$WS/phase6-fixture-tests.log"
  fail "bounded fixture publication, timeout, and cleanup tests"
fi

# ── Summary ─────────────────────────────────────────────────────────────────
echo ""
echo "========================================="
echo "Phase 6 harness: $PASSES passed, $FAILURES failed"
echo "========================================="
# Minimum-pass floor: FAILURES==0 with ~no assertions run (every section
# short-circuited/skipped) must not read as green.
if [ "$PASSES" -lt 12 ]; then
  echo "FAIL: only $PASSES passes, floor is 12 — harness sections did not run" >&2
  exit 1
fi
if [ "$FAILURES" -gt 0 ]; then
  exit 1
fi
exit 0
