#!/bin/bash
# install.sh — Set up cerebellum-memory for OpenClaw
# Usage: ./install.sh [--with-cron]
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
SKILL_DIR="$(cd "$(dirname "$0")" && pwd)"
WITH_CRON=false
[ "$1" = "--with-cron" ] && WITH_CRON=true

echo "🎚️ Installing cerebellum-memory..."
echo ""
mkdir -p "$WORKSPACE/memory"

STATE_FILE="$WORKSPACE/memory/cerebellum-state.json"
if [ ! -f "$STATE_FILE" ]; then
  cat > "$STATE_FILE" << 'EOF'
{
  "version": "1.0",
  "lastUpdated": "",
  "globalCalibration": 0.5,
  "skills": {}
}
EOF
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
    echo "openclaw cron add --name cerebellum-refine --cron '0 */8 * * *' --session isolated --agent-turn '🎚️ Run $SKILL_DIR/scripts/refine.sh'"
  else
    openclaw cron add --name cerebellum-refine --cron '0 */8 * * *' --session isolated \
      --agent-turn "🎚️ Run $SKILL_DIR/scripts/refine.sh and report results" \
      2>/dev/null && echo "   ✅ Created" || echo "   ⏭️  Already exists"
  fi
fi

echo ""
echo "┌──────────────────────────────────────────────────────────┐"
echo "│  🎚️ Precision & smoothness of HOW things get executed   │"
echo "└──────────────────────────────────────────────────────────┘"
echo ""
echo "Usage:"
echo "  $SKILL_DIR/scripts/log-execution.sh --skill \"writing-code\" --quality 0.8"
echo "  $SKILL_DIR/scripts/get-calibration.sh"
echo ""
echo "Done! 🎚️"
