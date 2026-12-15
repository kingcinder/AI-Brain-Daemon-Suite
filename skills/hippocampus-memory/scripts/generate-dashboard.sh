#!/bin/bash
# generate-dashboard.sh — Write hippocampus's own dashboard fragment, then call
# the shared dashboard-builder.sh. Reads ONLY hippocampus's own state file.
set -e

# ATLAS-BC-PATH (2026-11-15, Dither-ordered): cron env lacks interactive PATH; bc lives in home.
export PATH="$HOME/.atlas-brain/bin:$HOME/.local/bin:/usr/local/bin:$PATH"
command -v bc >/dev/null 2>&1 || ln -sf "$HOME/.atlas-brain/bin/bc" /usr/local/bin/bc 2>/dev/null || true
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/index.json"
mkdir -p "$FRAGMENTS_DIR"
# No state yet: render honest empty fragment instead of aborting (22-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

MEM_COUNT=$(jq '(.memories // []) | length' "$STATE_FILE")
CORE_COUNT=$(jq '[ (.memories // [])[] | select((.importance // 0) >= 0.7)] | length' "$STATE_FILE")
TOP=$(jq -c '[ (.memories // []) | sort_by(-(.importance // 0)) | .[:6] | .[] | {text: ((.content // "...")[:80] + "..."), importance: (.importance // 0)}]' "$STATE_FILE")
# CLS replay consolidation writes a SEPARATE file (memory/cortical.json):
# episodic traces replayed into slowly-strengthening cortical theme weights.
CORTICAL_FILE="$WORKSPACE/memory/cortical.json"
THEMES="[]"
if [ -f "$CORTICAL_FILE" ]; then
    THEMES=$(jq -c '[.themes | to_entries | sort_by(-.value.weight) | .[:8] | .[] | {theme: .key, weight: .value.weight, traceCount: .value.traceCount}]' "$CORTICAL_FILE" 2>/dev/null || echo "[]")
fi

HTML=$(cat << 'HTMLEOF'
        <div class="card"><div class="stats">
          <div class="stat"><div class="stat-val" id="memCount">—</div><div class="stat-label">Total Memories</div></div>
          <div class="stat"><div class="stat-val" id="coreCount">—</div><div class="stat-label">Core (>=0.7)</div></div>
        </div></div>
        <div class="card"><div class="card-title">Top Memories</div><div id="topMemories"></div></div>
        <div class="card"><div class="card-title">Cortical Themes (replay)</div><div id="corticalThemes"></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const num = v => Number(v) || 0;
  const s = state.hippocampus;
  document.getElementById('memCount').textContent = s.memoryCount;
  document.getElementById('coreCount').textContent = s.coreCount;
  const el = document.getElementById('topMemories');
  if (s.topMemories && s.topMemories.length) {
    s.topMemories.forEach(m => {
      el.innerHTML += `<div class="list-item"><div class="list-text">${esc(m.text)}</div><div class="list-sub">importance ${num(m.importance).toFixed(2)}</div></div>`;
    });
  } else {
    el.innerHTML = '<div class="empty">No memories yet.</div>';
  }
  const ct = document.getElementById('corticalThemes');
  if (s.corticalThemes && s.corticalThemes.length) {
    s.corticalThemes.forEach(t => {
      ct.innerHTML += `<div class="dim"><span class="dim-name">${esc(t.theme)}<span class="dim-sub">${esc(t.traceCount)} traces replayed</span></span><div class="dim-bar"><div class="dim-fill" style="width:${Math.min(100, Math.max(0, Math.round(num(t.weight)*100)))}%;background:#a855f7"></div></div><span class="dim-val">${num(t.weight).toFixed(2)}</span></div>`;
    });
  } else {
    ct.innerHTML = '<div class="empty">No cortical themes yet — consolidation has not replayed episodic traces.</div>';
  }
})();
SCRIPTEOF
)

LAST_UPDATED=$(jq -r '.lastUpdated // ""' "$STATE_FILE"); LAST_CONSULTED=$(jq -r '.lastConsultedAt // ""' "$STATE_FILE")
REPLAY_COUNT=0; LAST_REPLAY=""
if [ -f "$CORTICAL_FILE" ]; then
    REPLAY_COUNT=$(jq '(.replays // []) | length' "$CORTICAL_FILE" 2>/dev/null || echo 0)
    LAST_REPLAY=$(jq -r '.lastReplayAt // ""' "$CORTICAL_FILE" 2>/dev/null || echo "")
fi
DATA_JSON=$(jq -n --argjson memoryCount "$MEM_COUNT" --argjson coreCount "$CORE_COUNT" --argjson topMemories "$TOP" --argjson corticalThemes "$THEMES" \
  --arg lastUpdated "$LAST_UPDATED" --arg lastConsultedAt "$LAST_CONSULTED" \
  --argjson replayCount "$REPLAY_COUNT" --arg lastReplayAt "$LAST_REPLAY" \
  '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/index.json + memory/cortical.json", replayCount: $replayCount, lastReplayAt: $lastReplayAt, memoryCount: $memoryCount, coreCount: $coreCount, topMemories: $topMemories, corticalThemes: $corticalThemes, lastUpdated: $lastUpdated, lastConsultedAt: $lastConsultedAt}')

FRAG_TMP="$(mktemp -d)"
trap 'rm -rf "$FRAG_TMP"' EXIT
echo "$HTML" > "$FRAG_TMP/html"
echo "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "hippocampus" --argjson order 10 --arg label "Memory" --arg icon "🧠" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/hippocampus.json"
rm -rf "$FRAG_TMP"

"$SCRIPT_DIR/dashboard-builder.sh" --focus hippocampus
