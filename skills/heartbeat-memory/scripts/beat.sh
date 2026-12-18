#!/bin/bash
# beat.sh — The heartbeat tick. Decides what the agent should consider doing
# right now, given circadian phase, option cooldowns, and (if installed)
# the prefrontal cortex's executive arbitration over current brain state.
#
# This script DECIDES; it does not execute. It prints a directive for the
# calling agent-turn to act on, and records the decision so log-action.sh
# can later confirm what actually happened.
#
# Usage: beat.sh [--dry-run]

set -e

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
STATE_FILE="$WORKSPACE/memory/heartbeat-state.json"

# Beat singleton (A-11, 2026-11-28): the daemon fires this script
# hourly, the doctor runs it as the heartbeat organ's queue pass, and it
# can be run by hand — three callers, no shared guard. A second beat
# must not run a parallel decide/ask pipeline against the same queue
# (the state flock below only serializes state writes; a queued second
# beat still ran a full duplicate pipeline after the first finished).
# Non-blocking: if a beat is already in progress, this firing skips —
# the in-flight beat does the work for both.
mkdir -p "$WORKSPACE/memory"
exec 201>"$WORKSPACE/memory/beat.lock"
if ! flock -n 201; then
    echo "⏭️ Beat already in progress — skipping this firing."
    exit 0
fi

exec 200>"$STATE_FILE.lock"
flock 200
PFC_DECIDE="$WORKSPACE/skills/prefrontal-cortex-memory/scripts/decide.sh"
DRY_RUN=false
[ "$1" = "--dry-run" ] && DRY_RUN=true

if [ ! -f "$STATE_FILE" ]; then
    echo "❌ No heartbeat state found at $STATE_FILE"
    exit 1
fi

# Single ISO-8601 UTC format everywhere (log-action lastDone is UTC-Z;
# the old "...T10:00:00 PST" was unparseable, so cooldowns never applied).
NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
HOUR=$(TZ=America/Los_Angeles date +"%H" | sed 's/^0//')
[ -z "$HOUR" ] && HOUR=0

WAKE_HOUR=$(jq -r '.circadian.wakeHour // 7' "$STATE_FILE")
SLEEP_HOUR=$(jq -r '.circadian.sleepHour // 23' "$STATE_FILE")

# ── Circadian phase ──────────────────────────────────────────────────────────
PHASE=$(python3 - "$HOUR" "$WAKE_HOUR" "$SLEEP_HOUR" <<'PYEOF'
import sys
def hour(v, default):
    try:
        h = int(float(v))
    except Exception:
        return default
    return h if 0 <= h <= 23 else default
hour_v, wake, sleep = hour(sys.argv[1], 12), hour(sys.argv[2], 7), hour(sys.argv[3], 23)
def in_range(h, start, end):
    if start <= end:
        return start <= h < end
    return h >= start or h < end  # wraps past midnight
if in_range(hour_v, wake, (wake + 2) % 24):
    print('waking')
elif in_range(hour_v, sleep, (sleep + 1) % 24) or in_range(hour_v, (sleep + 1) % 24, wake):
    print('asleep')
elif in_range(hour_v, (sleep - 2) % 24, sleep):
    print('winding_down')
else:
    print('active')
PYEOF
)

echo "💓 Heartbeat — $(TZ=America/Los_Angeles date +"%H:%M %Z") (phase: $PHASE)"

# ── Build candidate option list ──────────────────────────────────────────────
HAS_UNFINISHED=$(jq '[(.projects // [])[] | select(.type == "unfinished" and .status == "active")] | length > 0' "$STATE_FILE")
HAS_OWN=$(jq '[(.projects // [])[] | select(.type == "own" and .status == "active")] | length > 0' "$STATE_FILE")

CANDIDATES=$(python3 - "$STATE_FILE" "$NOW" "$PHASE" "$HAS_UNFINISHED" "$HAS_OWN" <<'PYEOF'
import json, re, sys
from datetime import datetime, timezone
state = json.load(open(sys.argv[1]))
opts = state.get('options', {}) if isinstance(state, dict) else {}
now_str, phase = sys.argv[2], sys.argv[3]
has_unfinished, has_own = sys.argv[4] == 'true', sys.argv[5] == 'true'

def parse_ts(ts):
    if not isinstance(ts, str) or not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
    except ValueError:
        # Legacy beat stamps: "2026-12-13T10:00:00 PST" (America/Los_Angeles).
        m = re.match(r'^(.*T\d{2}:\d{2}:\d{2})\s+[A-Z]{2,5}$', ts)
        if not m:
            return None
        try:
            from zoneinfo import ZoneInfo
            dt = datetime.fromisoformat(m.group(1)).replace(tzinfo=ZoneInfo('America/Los_Angeles'))
        except Exception:
            return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

NOW = parse_ts(now_str) or datetime.now(timezone.utc)
def minutes_since(ts):
    then = parse_ts(ts)
    return float('inf') if then is None else (NOW - then).total_seconds() / 60

def num(v, default):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else default

candidates = []
for opt_id, cfg in opts.items():
    if not isinstance(cfg, dict):
        continue
    if opt_id == 'project_work' and not has_unfinished:
        continue
    if opt_id == 'own_projects' and not has_own:
        continue
    if phase == 'asleep' and opt_id != 'dreaming':
        continue
    if minutes_since(cfg.get('lastDone')) < num(cfg.get('cooldownMinutes'), 0):
        continue
    weight = max(0.0, num(cfg.get('weight'), 0.5))
    if phase == 'winding_down' and opt_id in ('dreaming', 'social_media'):
        weight *= 1.3
    if phase == 'active' and opt_id in ('project_work', 'own_projects'):
        weight *= 1.2
    if phase == 'waking' and opt_id == 'idle':
        weight *= 1.5
    candidates.append({'id': opt_id, 'label': cfg.get('label', opt_id), 'weight': round(weight, 3)})
print(json.dumps(candidates))
PYEOF
)

CANDIDATE_COUNT=$(echo "$CANDIDATES" | jq 'length')
if [ "$CANDIDATE_COUNT" -eq 0 ]; then
    echo "Nothing eligible right now (cooldowns / quiet hours). Skipping this beat."
    [ "$DRY_RUN" = false ] && jq --arg now "$NOW" '.lastBeat = $now | .beatCount = ((.beatCount // 0) + 1) | .lastUpdated = $now' "$STATE_FILE" > "$STATE_FILE.tmp" && mv "$STATE_FILE.tmp" "$STATE_FILE"
    # Face render (F3 fix 2026-12-03): beat.sh is the organ's scheduled round;
    # it must render HEARTBEAT_STATE.md itself — previously only log-action.sh
    # did, so the face froze 2026-11-28 while the state JSON kept advancing.
    [ "$DRY_RUN" = false ] && WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/sync-state.sh" 2>/dev/null || true
    exit 0
fi

echo "Candidates: $(echo "$CANDIDATES" | jq -r '[.[].id] | join(", ")')"

# ── Delegate to prefrontal cortex if installed, else weighted-random ─────────
CHOSEN_ID=""; REASONING=""

if [ -x "$PFC_DECIDE" ]; then
    PFC_RESULT=$("$PFC_DECIDE" --context heartbeat --options "$CANDIDATES" 2>/dev/null || echo "")
    CHOSEN_ID=$(echo "$PFC_RESULT" | jq -r '.chosen // empty' 2>/dev/null || echo "")
    REASONING=$(echo "$PFC_RESULT" | jq -r '.reasoning // empty' 2>/dev/null || echo "")
fi

if [ -n "$CHOSEN_ID" ] && ! echo "$CANDIDATES" | jq -e --arg id "$CHOSEN_ID" 'any(.[]; .id == $id)' >/dev/null; then
    CHOSEN_ID=""; REASONING=""
fi

if [ -z "$CHOSEN_ID" ]; then
    # Fallback: weighted-random pick (no executive arbitration installed/available)
    CHOSEN_ID=$(echo "$CANDIDATES" | python3 -c "
import json, random, sys
candidates = json.load(sys.stdin)
weights = [max(0.0, c.get('weight') or 0) for c in candidates]
if sum(weights) <= 0:
    weights = [1.0] * len(candidates)
chosen = random.choices(candidates, weights=weights, k=1)[0]
print(chosen['id'])
")
    REASONING="No prefrontal-cortex-memory installed — picked by weighted chance among eligible options."
fi

CHOSEN_LABEL=$(echo "$CANDIDATES" | jq -r --arg id "$CHOSEN_ID" '.[] | select(.id == $id) | .label')

echo ""
echo "👉 Chosen: $CHOSEN_ID — $CHOSEN_LABEL"
echo "   Why: $REASONING"
echo ""
echo "Next: act on this if it makes sense, then run:"
echo "  $SCRIPT_DIR/log-action.sh --action $CHOSEN_ID --note \"what you actually did\""

if [ "$DRY_RUN" = false ]; then
    jq --arg now "$NOW" --arg action "$CHOSEN_ID" \
      '.lastBeat = $now | .beatCount = ((.beatCount // 0) + 1) | .lastChosenAction = $action | .lastChosenAt = $now | .lastUpdated = $now' \
      "$STATE_FILE" > "$STATE_FILE.tmp" && mv "$STATE_FILE.tmp" "$STATE_FILE"
    "$SCRIPT_DIR/log-event.sh" beat phase="$PHASE" chosen="$CHOSEN_ID" 2>/dev/null || true
    # Face render (F3 fix 2026-12-03): see the no-candidates branch above.
    WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/sync-state.sh" 2>/dev/null || true
fi
