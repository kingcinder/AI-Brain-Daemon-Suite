#!/bin/bash
# helm-pulse.sh — heartbeat, redefined (Dyther decision #4, 2026-11-08).
#
# The heartbeat is a simple liveness/sync pulse — a reminder that Atlas is
# still processing the organs and their associated work, that all organs
# are working in sync and the system is "still pumping along." It is NOT
# agent work: no decide-act-log. One status line out, every firing.
#
# The line goes to stdout (the daemon appends it to daemon-job-output.log)
# and to $WORKSPACE/memory/heartbeat-pulse.log. Always exits 0 — a pulse
# reports state; it never fails the daemon.

set -u

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
SKILLS_DIR="$WORKSPACE/skills"
MEM="$WORKSPACE/memory"

TS=$(TZ=America/Los_Angeles date +"%Y-%m-%d %H:%M:%S %Z")

mkdir -p "$MEM"

# Pulse singleton (A-11, 2026-11-28): the daemon fires this script on
# its schedule, the doctor hand-fires it for pulse_fresh, and a wake can
# run it by hand — the daemon's per-job pid guard covers only its own
# firings, so two pulses could run concurrently and duplicate every
# rider (patrol, dashboards, telemetry delivery). Non-blocking: if a
# pulse is already in flight, this one defers — with pulse-first
# ordering (below) the in-flight pulse's line has already landed, so
# freshness is served and nothing is lost.
exec 201>"$MEM/helm-pulse.lock"
if ! flock -n 201; then
  exit 0
fi

# Organ liveness: skill dirs present under the deployed workspace.
ORGANS_TOTAL=0
ORGANS_OK=0
if [ -d "$SKILLS_DIR" ]; then
  for d in "$SKILLS_DIR"/*/; do
    [ -d "$d" ] || continue
    ORGANS_TOTAL=$((ORGANS_TOTAL + 1))
    [ -f "$d/SKILL.md" ] && ORGANS_OK=$((ORGANS_OK + 1))
  done
fi

# Helm queue state, from the keeper's health file.
QUEUE_DEPTH="?"
OLDEST="?"
KEEPER="unknown"
LAST_DRAIN="never"
if [ -f "$MEM/helm-health.json" ] && command -v python3 >/dev/null 2>&1; then
  # Parse JSON into validated, tab-separated fields — never eval health-file
  # content (a crafted queue_depth once executed as shell every beat).
  IFS="$(printf '\t')" read -r QUEUE_DEPTH OLDEST KEEPER LAST_DRAIN <<EOF
$(python3 - "$MEM/helm-health.json" <<'PYEOF'
import json, sys, time
try:
    h = json.load(open(sys.argv[1]))
    if not isinstance(h, dict):
        h = {}
except Exception:
    h = {}
qd = h.get('queue_depth')
queue = str(qd) if isinstance(qd, int) and not isinstance(qd, bool) and qd >= 0 else '?'
age = h.get('oldest_unacked_age_s')
oldest = ('%ss' % age) if isinstance(age, (int, float)) and not isinstance(age, bool) and age >= 0 else 'none'
epoch = h.get('epoch')
fresh = isinstance(epoch, (int, float)) and not isinstance(epoch, bool) and (time.time() - epoch) < 90
keeper = 'ok' if fresh else 'STALE'
last = h.get('last_result_ts')
last = ''.join(c for c in last if c.isprintable() and c not in '\t\r\n')[:64] if isinstance(last, str) and last else 'never'
print('\t'.join([queue, oldest, keeper, last]))
PYEOF
)
EOF
  QUEUE_DEPTH="${QUEUE_DEPTH:-?}"; OLDEST="${OLDEST:-?}"
  KEEPER="${KEEPER:-unknown}"; LAST_DRAIN="${LAST_DRAIN:-never}"
fi

# Pulse-first (A-10, 2026-11-28): the line is composed and appended
# BEFORE the heavy riders below (patrol, process stream, dashboards,
# telemetry delivery). A beat's riders can run for many minutes on this
# cell — under the old ordering the heartbeat only landed at the very
# end, so a slow beat starved its own freshness, a killed beat wrote no
# line at all, and an overrun made the daemon skip the next firing
# outright (the recurring 60-minute gaps). The jam segment therefore
# reads the immune state measured by the PREVIOUS cycle's patrol
# (<= one cycle old; the card's immune_no_jam check reads the stations
# ledger live, so jam detection never waits on this line), and the
# patrol below refreshes that state for the next line.
JAM_SEG=""
if [ -f "$MEM/immune-jam.json" ] && command -v python3 >/dev/null 2>&1; then
  JAM_SEG=$(python3 - "$MEM/immune-jam.json" <<'PYEOF'
import json, sys
try:
    j = json.load(open(sys.argv[1]))
except Exception:
    j = {}
if j.get("jammed"):
    parts = ["%s %s cells" % (o.get("organ"), o.get("cells")) for o in j.get("organs", [])]
    print(" | 🛑 IMMUNE JAM: " + "; ".join(parts) + " — system jammed until repaired")
PYEOF
)
fi

LINE="💓 helm-pulse $TS | organs $ORGANS_OK/$ORGANS_TOTAL present | queue_depth $QUEUE_DEPTH | oldest_unacked $OLDEST | last_drain $LAST_DRAIN | keeper $KEEPER$JAM_SEG"
echo "$LINE"
printf '%s\n' "$LINE" >> "$MEM/heartbeat-pulse.log"

# The immune cycle rides the pulse (wired 2026-11-24 ~20:31, after Dither
# asked why the immune system wasn't working: it had no scheduler, no station
# bookkeeping, and no escalation — patrol ran only by hand). It runs AFTER
# the pulse line is written (pulse-first ordering, 2026-11-28, A-10 — see
# above): patrol -> stations accumulate/escalate -> jam state recomputed ->
# face rendered, refreshing the state the NEXT beat's line announces.
# Guarded — an immune failure never fails the pulse.
{
  export WORKSPACE
  bash "$SKILLS_DIR/immune-system-memory/scripts/immune-patrol.sh" >> "$MEM/immune-patrol.log" 2>&1
  python3 "$SKILLS_DIR/immune-system-memory/scripts/immune-stations-update.py" >> "$MEM/immune-patrol.log" 2>&1
  # The face: patrol and stations speak to logs and JSON; this renders them
  # into IMMUNE_STATE.md so the face advances with the body (added 2026-11-25,
  # after the face was found frozen at its 2026-11-24 seed for 5+ hours).
  python3 "$SKILLS_DIR/immune-system-memory/scripts/immune-face-write.py" >> "$MEM/immune-patrol.log" 2>&1
} || true

# The process stream rides the pulse (2026-11-27, Dither-ordered): every
# beat, the insula's nerve processes Atlas's work record since the last beat
# — keeper results, the doctor's ledger, the daemon log, and completion
# claims extracted from the transcript — into derived features only. The
# raw stream is processed, never kept (see the insula SKILL.md, "The
# process stream"). Guarded — a stream failure never fails the pulse.
{
  export WORKSPACE
  timeout 60 python3 "$SKILLS_DIR/insula-memory/scripts/process-stream.py" feed >> "$MEM/process-stream.log" 2>&1
} || true

# The mirror guard rides the same beat (2026-11-27, Dither-ordered after
# the voice call): echo-loop-check scans the transcript turns the process
# stream just consumed and flags ECHO (an assistant turn re-saying the
# user's last turn), SELF-REPEAT (near-duplicate assistant turns), and
# DISPUTE-UNCHECKED (assistant replies after a history dispute while no
# transcript/memory lookup has been recorded — CHECK_FIRST). Derived
# records only (digests + scores), never raw text. Guarded — a checker
# failure never fails the pulse.
{
  export WORKSPACE
  timeout 30 python3 "$SKILLS_DIR/insula-memory/scripts/echo-loop-check.py" feed >> "$MEM/echo-loop.log" 2>&1
} || true

# The Field is scored on the same beat (2026-11-27, Dither-ordered): the
# scorer reads the process stream's fresh features plus the ACC state and
# rewrites the Field radar's spokes as labelled proxies. It consumes
# derived features only, and a scorer failure never fails the pulse.
{
  export WORKSPACE
  timeout 30 python3 "$SKILLS_DIR/insula-memory/scripts/field-score.py" >> "$MEM/field-score.log" 2>&1
} || true


# The self-state digest rides the pulse (2026-11-27, ACC structural fix
# for denied-own-system-state): every beat, heartbeat-memory composes the
# harness's own live state — immune fix queue, helm queue, keeper, jam,
# top ACC patterns, active directives — into one citable digest
# (memory/self-state-digest.json/.md), the registry that claims about
# Atlas's own system are checked against. Guarded — a digest failure
# never fails the pulse.
{
  export WORKSPACE
  timeout 30 python3 "$SKILLS_DIR/heartbeat-memory/scripts/self-state-digest.py" >> "$MEM/process-stream.log" 2>&1
} || true

# (The pulse line itself is written above, before the riders — see
# "Pulse-first (A-10)" — so it is not repeated here.)

# Telemetry rides the pulse (Dither, 2026-11-24 ~20:28 PST): every beat
# regenerates every organ's dashboard fragment, rebuilds the helm face, and
# delivers it. Guarded end to end — a telemetry failure never fails the
# pulse; delivery outcomes land in the delivery log as before.
{
  export WORKSPACE
  export BRAIN_DASHBOARD_DEFER_BUILD=1
  for g in "$SKILLS_DIR"/*/scripts/generate-dashboard.sh; do
    [ -f "$g" ] && timeout 60 bash "$g" >/dev/null 2>&1
  done
  [ -f "$SKILLS_DIR/heartbeat-memory/scripts/dashboard-builder.sh" ] && \
    timeout 120 bash "$SKILLS_DIR/heartbeat-memory/scripts/dashboard-builder.sh" --force >/dev/null 2>&1
  [ -x "$HOME/.atlas-brain/bin/helm-telemetry-deliver.py" ] && \
    "$HOME/.atlas-brain/bin/helm-telemetry-deliver.py" >> "$HOME/.atlas-brain/logs/helm-telemetry-delivery.log" 2>&1
} || true

exit 0
