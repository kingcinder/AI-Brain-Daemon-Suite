#!/bin/bash
# install.sh — Set up heartbeat-memory for OpenClaw
# Usage: ./install.sh [--with-cron] [--wake-hour H] [--sleep-hour H]

set -e

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"

# Helm queue auth (docs/helm-queue-auth.md): load the 0600 token file into
# HELM_QUEUE_TOKEN; bootstrap it via the exempt health verb if absent.
if [ -z "${HELM_QUEUE_TOKEN:-}" ]; then
  _helm_ws="$WORKSPACE"
  if [ ! -f "$_helm_ws/memory/.helm-token" ]; then
    WORKSPACE="$_helm_ws" BRAIN_WORKSPACE="$_helm_ws" "$(command -v openclaw 2>/dev/null || echo "$HOME/.local/bin/openclaw")" health >/dev/null 2>&1 || true
  fi
  if [ -f "$_helm_ws/memory/.helm-token" ]; then
    HELM_QUEUE_TOKEN="$(cat "$_helm_ws/memory/.helm-token" 2>/dev/null || true)"
    export HELM_QUEUE_TOKEN
  fi
  unset _helm_ws
fi
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
SKILL_DIR="$(cd "$(dirname "$0")" && pwd)"
WAKE_HOUR=7
SLEEP_HOUR=23
WITH_CRON=false

while [[ $# -gt 0 ]]; do
  case $1 in
    --with-cron) WITH_CRON=true; shift ;;
    --wake-hour) WAKE_HOUR="$2"; shift 2 ;;
    --sleep-hour) SLEEP_HOUR="$2"; shift 2 ;;
    *) shift ;;
  esac
done

for _h in "$WAKE_HOUR" "$SLEEP_HOUR"; do
  case "$_h" in ''|*[!0-9]*) echo "❌ wake/sleep hour must be an integer 0-23: $_h" >&2; exit 1 ;; esac
  [ "$_h" -le 23 ] || { echo "❌ wake/sleep hour must be 0-23: $_h" >&2; exit 1; }
done

echo "💓 Installing heartbeat-memory..."
echo ""

mkdir -p "$WORKSPACE/memory"

STATE_FILE="$WORKSPACE/memory/heartbeat-state.json"
if [ ! -f "$STATE_FILE" ]; then
  echo "Creating initial heartbeat state..."
  python3 - "$STATE_FILE" "$WAKE_HOUR" "$SLEEP_HOUR" <<'PYEOF'
import json, sys
state_file, wake_hour, sleep_hour = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
state = {
    'version': '1.0',
    'lastUpdated': '',
    'lastBeat': None,
    'beatCount': 0,
    'lastChosenAction': None,
    'lastChosenAt': None,
    'actionHistory': [],
    'circadian': {'wakeHour': wake_hour, 'sleepHour': sleep_hour},
    'options': {
        'project_work':       {'weight': 1.0, 'lastDone': None, 'cooldownMinutes': 0,   'label': 'Work on an unfinished project you asked for'},
        'own_projects':       {'weight': 0.8, 'lastDone': None, 'cooldownMinutes': 0,   'label': 'Work on a self-directed project'},
        'social_media':       {'weight': 0.6, 'lastDone': None, 'cooldownMinutes': 120, 'label': 'Check AI social media (e.g. Moltbook)'},
        'social_interaction': {'weight': 0.6, 'lastDone': None, 'cooldownMinutes': 90,  'label': 'Reach out to / respond to another known AI agent'},
        'dreaming':           {'weight': 0.5, 'lastDone': None, 'cooldownMinutes': 240, 'label': 'Dream: consolidate and integrate recent learnings'},
        'idle':               {'weight': 0.2, 'lastDone': None, 'cooldownMinutes': 0,   'label': 'Stay quiet, nothing urgent'}
    },
    'projects': []
}
with open(state_file, 'w') as f:
    json.dump(state, f, indent=2)
PYEOF
  echo "✅ Created $STATE_FILE"
else
  echo "✅ State file already exists"
fi

chmod +x "$SKILL_DIR/scripts/"*.sh
echo "✅ Scripts are executable"

"$SKILL_DIR/scripts/sync-state.sh"

if [ "$WITH_CRON" = true ]; then
  echo ""
  echo "Setting up OpenClaw cron job..."
  if ! command -v openclaw &> /dev/null; then
    echo "⚠️  'openclaw' not in PATH. Add this cron job manually:"
    echo ""
    echo "openclaw cron add --name heartbeat --cron '7,37 * * * *' --session isolated --agent-turn '💓 Run heartbeat: $SKILL_DIR/scripts/beat.sh, then act on whatever it tells you to, then run $SKILL_DIR/scripts/log-action.sh when done.'"
  else
    echo "   Creating heartbeat..."
    openclaw cron add --name heartbeat \
      --cron '7,37 * * * *' \
      --session isolated \
      --agent-turn "💓 Run heartbeat: $SKILL_DIR/scripts/beat.sh. Read what it tells you to consider doing, decide whether to act (skip if mid-task or it doesn't make sense right now), then run $SKILL_DIR/scripts/log-action.sh --action <id> --note \"...\" once you've actually done something or decided to skip." \
      2>/dev/null && echo "   ✅ Created" || echo "   ⏭️  Already exists"
  fi
  echo ""
  echo "   (Offset :07/:37 to avoid colliding with the other brain-suite skills'"
  echo "    cron slots, which sit at :00/:05/:10/:15/:20/:30/:45.)"
fi

echo ""
echo "┌──────────────────────────────────────────────────────┐"
echo "│  💓 Pulse — autonomous initiative, on a 30-min timer  │"
echo "└──────────────────────────────────────────────────────┘"
echo ""
echo "Usage:"
echo "  $SKILL_DIR/scripts/beat.sh                 # decide what to do right now"
echo "  $SKILL_DIR/scripts/projects.sh add --title \"...\" --type unfinished"
echo "  $SKILL_DIR/scripts/get-state.sh"
echo ""
[ "$WITH_CRON" != true ] && echo "TIP: ./install.sh --with-cron to wire up the 30-minute timer"
echo "Done! 💓"
