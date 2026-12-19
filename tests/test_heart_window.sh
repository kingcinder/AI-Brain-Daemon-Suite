#!/bin/bash
# test_heart_window.sh — heart-window organ (23rd): thought ledger append,
# heart.json snapshot schema, dashboard fragment, daemon job, and the
# read-auth-gated, read-only GET /__heart endpoint.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WS="$(mktemp -d)"
SERVER_PID=""
cleanup() {
  [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true
  case "$WS" in /tmp/*|/private/tmp/*) rm -rf -- "$WS";; *) echo "REFUSING rm -rf outside /tmp: $WS" >&2;; esac
}
trap cleanup EXIT
export WORKSPACE="$WS" BRAIN_WORKSPACE="$WS"
mkdir -p "$WS/memory/dashboard-fragments" "$WS/memory/self-mod/proposals" \
         "$WS/memory/provenance" "$WS/skills"
for d in "$ROOT"/skills/*/; do mkdir -p "$WS/skills/$(basename "$d")"; done

NOW_EPOCH="$(date +%s)"
printf '{"epoch":%s,"queue_depth":2,"deadletter_count":0,"kill_switch":false}\n' \
  "$NOW_EPOCH" > "$WS/memory/helm-health.json"
cat > "$WS/memory/heartbeat-state.json" <<'EOF'
{"beatCount":42,"lastBeat":"2026-12-19T10:00:00Z","lastChosenAction":"reflect"}
EOF
echo '{"dimensions":{"valence":0.72,"arousal":0.31}}' > "$WS/memory/emotional-state.json"
echo '{"channels":{"gutSignal":0.42,"cognitiveLoad":0.77}}' > "$WS/memory/interoceptive-state.json"
echo '{"head_seq":1234,"lastUpdated":"2026-12-19T10:00:00Z"}' > "$WS/memory/memory-well-state.json"
cat > "$WS/memory/daemon-job-history.jsonl" <<'EOF'
{"job":"heartbeat_beat","ts":"2026-12-19T10:07:00Z","success":true}
{"job":"heart_window","ts":"2026-12-19T10:15:00Z","success":true}
EOF
cat > "$WS/memory/provenance/events.jsonl" <<'EOF'
{"ts":"2026-12-19T09:00:00Z","event":"autonomy.gate.deploy_allowed","actor":"run-pipeline","detail":{"mode":"steward_mode"}}
EOF
echo '{"id":"p1","module":"heart-window","status":"ranked"}' \
  > "$WS/memory/self-mod/proposals/p1.json"
echo '{"ts":"2026-12-19T09:30:00Z","job":"sub-self-1","status":"done","success":true}' \
  > "$WS/memory/spawn-results.jsonl"
touch "$WS/memory/spawn-queue.jsonl"

# ── Thought ledger: positional, stdin, clamping, schema ─────────────────
bash "$ROOT/bin/thought-append.sh" \
  'First <script>alert(1)</script> thought' 'Record it' 0.8 \
  heart-window,amygdala-memory >/dev/null
echo 'A stdin thought' | bash "$ROOT/skills/heart-window/scripts/thought-append.sh" \
  '' '' 7 heart-window >/dev/null
python3 - "$WS" <<'PY'
import json, sys
ws = sys.argv[1]
entries = [json.loads(l) for l in open(ws + "/memory/thought-ledger.jsonl")]
assert len(entries) == 2, entries
assert set(entries[0]) == {"timestamp", "session", "thought", "decision",
                           "salience", "organs"}, entries[0]
assert entries[0]["decision"] == "Record it"
assert entries[0]["organs"] == ["heart-window", "amygdala-memory"]
assert entries[1]["thought"] == "A stdin thought"
assert entries[1]["salience"] == 1.0, "salience clamped to 1"
print("ledger append ok")
PY

# Rotation: a tiny cap rotates the old ledger aside, append still lands.
THOUGHT_LEDGER_MAX_BYTES=10 bash "$ROOT/bin/thought-append.sh" \
  'After rotation' '' 0.5 heart-window >/dev/null
ls "$WS"/memory/thought-ledger.*.jsonl >/dev/null
[ "$(wc -l < "$WS/memory/thought-ledger.jsonl")" = "1" ]

# ── Snapshot: heart.json schema ──────────────────────────────────────────
bash "$ROOT/skills/heart-window/scripts/heart-window.sh" >/dev/null
python3 - "$WS" <<'PY'
import json, sys
heart = json.load(open(sys.argv[1] + "/memory/heart.json"))
assert heart["schema"] == 1 and heart["organ"] == "heart-window"
assert heart["organ_count"] == 23, heart["organ_count"]
assert heart["skill_dir_count"] == 24, heart["skill_dir_count"]
assert len(heart["organs"]) == 23
assert any(o["id"] == "heart-window" for o in heart["organs"])
assert heart["pulse"]["beat_count"] == 42
assert heart["pulse"]["helm"]["queue_depth"] == 2
assert heart["pulse"]["waveform"], "tick waveform present"
assert heart["affect"]["amygdala"]["valence"] == 0.72
assert heart["affect"]["insula"]["gutSignal"] == 0.42
assert heart["affect"]["neuromod"] is None, "absent source is null, not fake"
assert heart["gate"]["kill_switch"]["engaged"] is False
assert heart["gate"]["verdicts"][0]["event"] == "autonomy.gate.deploy_allowed"
assert heart["self_mod"]["queue_depth"] == 1
assert heart["memory_well"]["depth"] == 1234
assert heart["thought_ledger"]["total"] == 1
assert heart["thought_ledger"]["recent"][0]["thought"] == "After rotation"
assert heart["subconscious"] == heart["thought_ledger"]["recent"]
assert heart["thought_ledger"]["organ_firing"]["heart-window"] == 1
assert heart["salience"]["latest"] == 0.5
assert heart["sub_selves"]["spawn_results_total"] == 1
assert isinstance(heart["degraded"]["flags"], list)
assert heart["history"], "history point appended for graphing"
assert "not capturable" in heart["honest_limit"]
print("heart.json schema ok")
PY

# ── Subconscious: rolling window of exactly the last twelve turns ──────
for i in $(seq 1 15); do
  HEART_WINDOW_NO_REFRESH=1 bash "$ROOT/bin/thought-append.sh" \
    "turn $i" '' 0.5 heart-window >/dev/null
done
bash "$ROOT/skills/heart-window/scripts/heart-window.sh" >/dev/null
python3 - "$WS" <<'PYEOF'
import json, sys
heart = json.load(open(sys.argv[1] + "/memory/heart.json"))
sub = heart["subconscious"]
assert len(sub) == 12, len(sub)
assert [e["thought"] for e in sub] == ["turn %d" % i for i in range(4, 16)], sub
assert heart["thought_ledger"]["recent"] == sub
assert heart["thought_ledger"]["total"] == 16, heart["thought_ledger"]["total"]
print("subconscious rolling twelve ok")
PYEOF

# ── Fragment: measured-safe, escaped, tab present ────────────────────────
bash "$ROOT/skills/heart-window/scripts/generate-dashboard.sh" >/dev/null
python3 "$ROOT/skills/immune-system-memory/scripts/dashboard-measured-check.py" \
  --workspace "$WS" --expected heart_window --format text >/dev/null
python3 - "$WS" <<'PY'
import json, sys
frag = json.load(open(sys.argv[1] + "/memory/dashboard-fragments/heart_window.json"))
assert frag["id"] == "heart_window" and frag["label"] == "Heart Window"
def walk(v):
    assert v is not None, "null in fragment data"
    assert not (isinstance(v, float) and v == 0.0), "0.0 placeholder"
    if isinstance(v, dict):
        for item in v.values(): walk(item)
    elif isinstance(v, list):
        for item in v: walk(item)
walk(frag["data"])
assert "Subconscious — last twelve turns" in frag["html"]
assert "subconscious" in frag["html"] and "hwWave" in frag["html"]
assert len(frag["data"]["subconscious"]) == 12
assert "__heart" in frag["script"] and "esc(" in frag["script"]
print("fragment ok")
PY
grep -q 'data-tab="heart_window"' "$WS/brain-dashboard.html"
if grep -q '<script>alert(1)</script>' "$WS/brain-dashboard.html"; then
  echo "FAIL: unescaped thought reached dashboard HTML" >&2; exit 1
fi

# ── Daemon job: present, minutes globally unique, --check green ─────────
python3 - "$ROOT" <<'PY'
import re, sys
text = open(sys.argv[1] + "/brain-daemon.sh").read()
jobs = re.findall(r"^([a-z_]+)\|direct\|[^|]*\|([0-9,]+)\|([^|\n]+?)(?:\|[0-9,*]+)?$",
                  text, re.M)
assert any(j[0] == "heart_window" and
           j[2] == "heart-window/scripts/heart-window.sh" for j in jobs), jobs
minutes = [m for _, mins, _ in jobs for m in mins.split(",")]
assert len(minutes) == len(set(minutes)), "minute collision in JOBS table"
assert len(jobs) == 33, len(jobs)
print("daemon job table ok: 33 jobs, minutes unique")
PY
CHECK_WS="$WS/check"
mkdir -p "$CHECK_WS/skills" "$WS/bin" "$WS/home"
python3 - "$ROOT" "$CHECK_WS" <<'PY'
import os, re, shutil, sys
root, ws = sys.argv[1], sys.argv[2]
text = open(root + "/brain-daemon.sh").read()
for target in re.findall(r"^[a-z_]+\|direct\|[^|]*\|[0-9,]+\|([^|\n]+?)(?:\|[0-9,*]+)?$",
                         text, re.M):
    dest = os.path.join(ws, "skills", target)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copy(os.path.join(root, "skills", target), dest)
    os.chmod(dest, 0o755)
PY
printf '#!/bin/sh\nexit 0\n' > "$WS/bin/openclaw"; chmod +x "$WS/bin/openclaw"
env -i PATH="$WS/bin:$PATH" HOME="$WS/home" WORKSPACE="$CHECK_WS" \
  BRAIN_WORKSPACE="$CHECK_WS" bash "$ROOT/brain-daemon.sh" --check >/dev/null

# ── /__heart: auth-gated, serves heart data, strictly read-only ─────────
PORT="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1]); s.close()')"
READ_TOKEN_VALUE="$(python3 -c 'import uuid; print(uuid.uuid4())')"
WORKSPACE="$WS" SUITE_ROOT="$ROOT" DASHBOARD_HOST=127.0.0.1 \
  DASHBOARD_PORT="$PORT" DASHBOARD_READ_TOKEN="$READ_TOKEN_VALUE" \
  DASHBOARD_REGEN_TOKEN="$(python3 -c 'import uuid; print(uuid.uuid4())')" \
  python3 "$ROOT/scripts/dashboard-server.py" >/dev/null 2>&1 &
SERVER_PID=$!
for _ in $(seq 1 50); do
  curl -s -o /dev/null --max-time 2 "http://127.0.0.1:$PORT/__heart" && break
  sleep 0.2
done
UNAUTH="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "http://127.0.0.1:$PORT/__heart")"
[ "$UNAUTH" = "403" ] || { echo "FAIL: unauth /__heart = $UNAUTH, want 403" >&2; exit 1; }
HEART_JSON="$(curl -s --max-time 5 -H "X-Dashboard-Token: $READ_TOKEN_VALUE" \
  "http://127.0.0.1:$PORT/__heart")"
printf '%s' "$HEART_JSON" | python3 -c '
import json, sys
d = json.load(sys.stdin)
assert d["organ"] == "heart-window" and d["organ_count"] == 23, d
assert d["thought_ledger"]["recent"][-1]["thought"] == "turn 15"
assert len(d["subconscious"]) == 12
assert d["subconscious"][0]["thought"] == "turn 4"
assert d["served_at"]
print("/__heart serves heart data")'
BEFORE="$(wc -l < "$WS/memory/thought-ledger.jsonl")"
POST_CODE="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 -X POST \
  -H "X-Dashboard-Token: $READ_TOKEN_VALUE" "http://127.0.0.1:$PORT/__heart")"
[ "$POST_CODE" = "405" ] || { echo "FAIL: POST /__heart = $POST_CODE, want 405" >&2; exit 1; }
[ "$(wc -l < "$WS/memory/thought-ledger.jsonl")" = "$BEFORE" ] || {
  echo "FAIL: POST /__heart wrote to the ledger" >&2; exit 1; }
kill "$SERVER_PID" 2>/dev/null || true
SERVER_PID=""

echo "PASS: heart-window organ (ledger, snapshot, fragment, daemon job, /__heart)"
