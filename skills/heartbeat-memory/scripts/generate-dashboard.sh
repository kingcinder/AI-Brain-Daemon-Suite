#!/bin/bash
# generate-dashboard.sh — Write heartbeat's own dashboard fragment, then call
# the shared dashboard-builder.sh. Reads ONLY heartbeat's own state file.
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/heartbeat-state.json"
mkdir -p "$FRAGMENTS_DIR"
# No state yet: render honest empty fragment instead of aborting (22-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

BEAT_COUNT=$(jq -r '.beatCount // 0' "$STATE_FILE")
LAST_ACTION=$(jq -r '.lastChosenAction // "—"' "$STATE_FILE")
LAST_BEAT=$(jq -r '.lastBeat // ""' "$STATE_FILE")
# Measured cross-checks: confirmed action history vs decided beats, the
# helm pulse log tail, daemon liveness, and tracked goals on disk.
HISTORY_COUNT=$(jq '(.actionHistory // []) | length' "$STATE_FILE")
GOALS_ON_DISK=$(ls -d "$(dirname "$WORKSPACE")"/goals/*/GOAL.md 2>/dev/null | wc -l)
DAEMON_ALIVE=false; pgrep -f "brain-daemon.sh" >/dev/null 2>&1 && DAEMON_ALIVE=true
LAST_PULSE=""; [ -f "$WORKSPACE/memory/heartbeat-pulse.log" ] && LAST_PULSE=$(tail -1 "$WORKSPACE/memory/heartbeat-pulse.log")
RECENT_ACTIONS=$(jq -c '[ (.actionHistory // [])[:6][] | {action, note, skipped, timestamp}]' "$STATE_FILE")
TOP_PROJECTS=$(jq -c '[ (.projects // [])[] | select(.status=="active") | {id, title, type, note}]' "$STATE_FILE")
OPTIONS=$(jq -c '[ (.options // {}) | to_entries[] | {id: .key, label: .value.label, weight: .value.weight}]' "$STATE_FILE")

HTML=$(cat << 'HTMLEOF'
        <div class="card">
            <div class="stats-3">
                <div class="stat"><div class="stat-val-sm" id="beatCount">—</div><div class="stat-label">Beats</div></div>
                <div class="stat"><div class="stat-val-sm" id="lastAction">—</div><div class="stat-label">Last Action</div></div>
                <div class="stat"><div class="stat-val-sm" id="activeProjects">—</div><div class="stat-label">Active Projects</div></div>
            </div>
            <div class="list-sub" id="lastBeatTime" style="text-align:center; margin-top:8px;"></div>
        </div>
        <div class="card"><div class="card-title">Active Projects</div><div id="projectList"></div></div>
        <div class="card"><div class="card-title">Recent Beats</div><div id="actionList"></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const s = state.heartbeat;
  document.getElementById('beatCount').textContent = (s.beatCount === null || s.beatCount === undefined) ? '—' : s.beatCount;
  document.getElementById('lastAction').textContent = s.lastAction || '—';
  document.getElementById('activeProjects').textContent = (s.projects || []).length;
  document.getElementById('lastBeatTime').textContent = 'Last beat: ' + (s.lastBeat || 'none recorded') + ' · confirmed actions ' + (s.historyCount ?? '—') + ' · daemon ' + (s.daemonAlive ? 'alive' : 'not running') + ' · goals on disk ' + (s.goalsOnDisk ?? '—');

  const projEl = document.getElementById('projectList');
  if (s.projects && s.projects.length) {
    s.projects.forEach(p => {
      projEl.innerHTML += `<div class="list-item"><span class="badge">${esc(p.type)}</span><span class="list-text">${esc(p.title)}${p.note ? ' — ' + esc(p.note) : ''}</span></div>`;
    });
  } else {
    projEl.innerHTML = '<div class="empty">No active projects registered</div>';
  }

  const actEl = document.getElementById('actionList');
  if (s.recentActions && s.recentActions.length) {
    s.recentActions.forEach(a => {
      const badge = a.skipped ? '<span class="badge">skipped</span>' : `<span class="badge badge-chunked">${esc(a.action)}</span>`;
      actEl.innerHTML += `<div class="list-item">${badge}<span class="list-text">${esc(a.note || '')}</span></div>`;
    });
  } else {
    actEl.innerHTML = '<div class="empty">No beats logged yet</div>';
  }
})();
SCRIPTEOF
)

DATA_JSON=$(jq -n \
  --argjson beatCount "$BEAT_COUNT" --arg lastAction "$LAST_ACTION" --arg lastBeat "$LAST_BEAT" \
  --argjson projects "$TOP_PROJECTS" --argjson recentActions "$RECENT_ACTIONS" --argjson options "$OPTIONS" \
  --arg lastUpdated "$(jq -r '.lastUpdated // ""' "$STATE_FILE")" --arg lastConsultedAt "$(jq -r '.lastConsultedAt // ""' "$STATE_FILE")" \
  --argjson historyCount "$HISTORY_COUNT" --argjson goalsOnDisk "$GOALS_ON_DISK" --argjson daemonAlive "$DAEMON_ALIVE" --arg lastPulse "$LAST_PULSE" \
  '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/heartbeat-state.json + memory/heartbeat-pulse.log + goals/*/GOAL.md + daemon process", historyCount: $historyCount, goalsOnDisk: $goalsOnDisk, daemonAlive: $daemonAlive, lastPulse: $lastPulse, beatCount: $beatCount, lastAction: $lastAction, lastBeat: $lastBeat, projects: $projects, recentActions: $recentActions, options: $options, lastUpdated: $lastUpdated, lastConsultedAt: $lastConsultedAt}')

FRAG_TMP="$(mktemp -d)"
trap 'rm -rf "$FRAG_TMP"' EXIT
echo "$HTML" > "$FRAG_TMP/html"
echo "$SCRIPT" > "$FRAG_TMP/script"
jq -n \
  --arg id "heartbeat" --argjson order 75 --arg label "Pulse" --arg icon "💓" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" \
  --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/heartbeat.json"
"$SCRIPT_DIR/dashboard-builder.sh" --focus heartbeat
