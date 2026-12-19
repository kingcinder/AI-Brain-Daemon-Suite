#!/usr/bin/env bash
# immune-patrol.sh — the T cells. Read-only census of every harness aspect,
# run inside each heartbeat cycle (order of operations step 2, after the pulse
# is read and before any drain or repair). Writes one verdict block to stdout
# and appends it to the patrol log. Changes nothing. Ever.
# Atlas Moneta, 2026-11-24.
set -u
WS="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE="$WS" BRAIN_WORKSPACE="$WS" OPENCLAW_WORKSPACE="$WS"
NOW=$(date '+%Y-%m-%d %H:%M:%S %Z')
now_epoch=$(date +%s)
warn=0
line() { echo "- $1"; }
age_check() { # file, label, bar_seconds
  local f="$1" label="$2" bar="$3"
  if [ ! -f "$f" ]; then line "$label: MISSING ($f) — WARNING"; warn=1; return; fi
  local m age
  m=$(stat -c %Y "$f"); age=$(( now_epoch - m ))
  if [ "$age" -gt "$bar" ]; then line "$label: STALE age=${age}s bar=${bar}s — WARNING"; warn=1
  else line "$label: fresh age=${age}s"; fi
}
echo "## Immune patrol — $NOW"
# 1. Processes
if pgrep -f 'brain-daemon|aibrain' >/dev/null 2>&1; then line "daemon process: present ($(pgrep -f 'brain-daemon|aibrain' | tr '\n' ' '))"
else line "daemon process: ABSENT — WARNING"; warn=1; fi
if pgrep -f 'helm-keeper' >/dev/null 2>&1; then line "keeper process: present"
else line "keeper process: ABSENT — WARNING"; warn=1; fi
# 2. Supervision (system scope; user units checked as files only)
u=atlas-harness.service
st=$(systemctl is-active "$u" 2>/dev/null || echo unknown)
line "systemd $u: $st"
[ "$st" = "active" ] || warn=1
# 3. Pulse freshness (bar: 2h while cadence is cold; tightens to 2 cycles once revived)
age_check "$WS/memory/heartbeat-pulse.log" "pulse log" 7200
# 4. Organ state freshness (bar: 26h flags the frozen weekend plainly)
age_check "$WS/memory/emotional-state.json" "amygdala state" 93600
age_check "$WS/INSULA_STATE.md" "insula state" 93600
age_check "$WS/memory/named-emotions.json" "named emotions" 93600
# 4b. Every organ's state face — the full-body sweep (added 2026-11-24 20:1x,
# Dither: the immune system should verify every organ). Bar 26h each.
declare -A ORGAN_STATE=(
  [acc-error]="acc-state.json" [anterior-cingulate]="conflict-state.json"
  [basal-ganglia]="habit-state.json" [cerebellum]="cerebellum-state.json"
  [claustrum]="claustrum-state.json" [glymphatic]="glymphatic-state.json"
  [heartbeat]="heartbeat-state.json" [hippocampus]="index.json"
  [hypothalamus]="hypothalamus-state.json" [neuromod]="neuromod-state.json"
  [prefrontal-cortex]="pfc-state.json" [social]="social-state.json"
  [thalamus]="thalamus-state.json" [verification]="verification-state.json"
  [vta]="reward-state.json" [womb]="womb-state.json"
)
for organ in "${!ORGAN_STATE[@]}"; do
  age_check "$WS/memory/${ORGAN_STATE[$organ]}" "organ $organ" 93600
done
# 4c. The spinal cord: the openclaw shim must be findable the way the
# daemon looks for it — on the harness PATH, not just on disk.
if PATH="$HOME/.atlas-brain/bin:$HOME/.local/bin:/usr/local/bin:$PATH" command -v openclaw >/dev/null 2>&1; then
  line "spinal cord (openclaw shim): present on harness PATH"
else line "spinal cord (openclaw shim): NOT FOUND on harness PATH — WARNING"; warn=1; fi
# 4d. Spawn queue depth (unacked entries are undrained Atlas turns)
# Helm queue auth (docs/helm-queue-auth.md): load the 0600 token file into
# HELM_QUEUE_TOKEN; bootstrap it via the exempt health verb if absent.
if [ -z "${HELM_QUEUE_TOKEN:-}" ]; then
  _helm_ws="$WS"
  if [ ! -f "$_helm_ws/memory/.helm-token" ]; then
    WORKSPACE="$_helm_ws" BRAIN_WORKSPACE="$_helm_ws" ~/.local/bin/openclaw health >/dev/null 2>&1 || true
  fi
  if [ -f "$_helm_ws/memory/.helm-token" ]; then
    HELM_QUEUE_TOKEN="$(cat "$_helm_ws/memory/.helm-token" 2>/dev/null || true)"
    export HELM_QUEUE_TOKEN
  fi
  unset _helm_ws
fi
qd=$(~/.local/bin/openclaw drain:next --limit 200 2>/dev/null | grep -c '' || echo '?')
line "spawn queue unacked: $qd"
# 5. Backlogs (existence + age; growth judged across patrols in IMMUNE_STATE.md)
# pending-held/pending-clean added 2026-11-28 (fixall, audit D-09): the
# immune filter's own output queues (627 held-for-review + 247 clean items)
# sat frozen and unwatched since 2026-11-25 while this section watched only
# the two front-door files. Same treatment: size + mtime every patrol, so a
# frozen queue is visible on the face.
for f in pending-memories.json pending-emotions.json pending-held.json pending-clean.json; do
  if [ -f "$WS/memory/$f" ]; then line "backlog $f: $(stat -c %s "$WS/memory/$f") bytes, mtime $(stat -c %y "$WS/memory/$f" | cut -d. -f1)"
  else line "backlog $f: absent"; fi
done
# 6. Organs enumerated
n=$(ls "$WS/skills" | wc -l); line "skill directories enumerated: $n (23 organs incl. subconscious + turn-boundary = 24 expected)"
[ "$n" -ge 24 ] || { line "skill enumeration: $n < 24 expected (23 organs + turn-boundary) — WARNING"; warn=1; }
for d in "$WS"/skills/*/; do [ -f "$d/capability-manifest.json" ] || line "capability manifest missing: $(basename "$d") — WARNING"; [ -f "$d/capability-manifest.json" ] || warn=1; done
# 6b. The heart itself, patrolled like anything else (Dither, 2026-11-24)
age_check "$WS/memory/heartbeat-state.json" "heart (heartbeat organ state)" 93600
# 6c. The measured station: every dashboard fragment parameter must be
# measured — no unmeasured/default/never/0.00-placeholder values, and neither
# the fragment nor its data-as-of timestamp may be stale (>15min). One
# WARNING aspect per violating organ ("dashboard fragment <organ>"), so
# stations-update accumulates one cell per patrol cycle in that organ:
# 1 yellow-green, 2 orange, 3 red/jam. Scanner absence is itself a warning:
# an unmeasured dashboard is never read as a healthy one.
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MEASURED_CHECK="$SCRIPT_DIR/dashboard-measured-check.py"
[ -f "$MEASURED_CHECK" ] || MEASURED_CHECK="$WS/skills/immune-system-memory/scripts/dashboard-measured-check.py"
if [ -f "$MEASURED_CHECK" ]; then
  frag_out=$(BRAIN_WORKSPACE="$WS" python3 "$MEASURED_CHECK" --format patrol 2>&1); frag_rc=$?
  printf '%s\n' "$frag_out"
  [ "$frag_rc" -eq 0 ] || warn=1
else
  line "dashboard fragment immune-system: measured-check scanner MISSING ($MEASURED_CHECK) — WARNING"; warn=1
fi
imax=$(jq -r '[.organCells[]?] | max // 0' "$WS/memory/immune-stations.json" 2>/dev/null || echo 0)
case "$imax" in
  0) line "immune escalation: 🟢 clear (0 cells)" ;;
  1) line "immune escalation: 🟡🟢 YELLOW-GREEN (1 cell) — visible, fix soon" ;;
  2) line "immune escalation: 🟠 ORANGE (2 cells) — FIX IT BEFORE RED"; line "immune escalation: 🟠 ORANGE repeats every patrol/signal/job until cells drop" ;;
  *) line "immune escalation: 🔴 RED ($imax cells) — HAXX BLOCKED from non-immune-fix work until repaired" ;;
esac
if [ "$warn" -eq 0 ]; then echo "VERDICT: all aspects at bar."; exit 0; else echo "VERDICT: WARNINGS OPEN — see IMMUNE_STATE.md for diagnoses."; exit 1; fi
