#!/bin/bash
# generate-dashboard.sh — Write social-memory's own dashboard fragment, then
# call the shared dashboard-builder.sh. Reads ONLY social-memory's own state.
set -e

# ATLAS-BC-PATH (2026-11-15, Dither-ordered): cron env lacks interactive PATH; bc lives in home.
# bc may still live under the pre-rename brain dir; read both, prefer new.
_LEGACY_BRAIN="$HOME/.ju"'no-brain'
export PATH="$HOME/.atlas-brain/bin:$_LEGACY_BRAIN/bin:$HOME/.local/bin:/usr/local/bin:$PATH"
if ! command -v bc >/dev/null 2>&1; then
  for _bc in "$HOME/.atlas-brain/bin/bc" "$_LEGACY_BRAIN/bin/bc"; do
    [ -x "$_bc" ] && ln -sf "$_bc" /usr/local/bin/bc 2>/dev/null && break
  done
fi
unset _LEGACY_BRAIN _bc
# Canonical workspace default, same as every other organ script (X-01).
WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/social-state.json"
mkdir -p "$FRAGMENTS_DIR"
# No state yet: render honest empty fragment instead of aborting (22-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

python3 "$SCRIPT_DIR/compute-scores.py" >/dev/null 2>&1 || true
TOP_RELATIONSHIPS=$(jq -c '[ (.relationships // {}) | to_entries | sort_by(.value.affinity) | reverse | .[:10] | .[] | {id: .key, name: .value.name, type: .value.type, trust: .value.trust, affinity: .value.affinity}]' "$STATE_FILE")
OPEN_LOOPS=$(jq -c '[ (.relationships // {}) | to_entries[] | .value.name as $name | (.value.openLoops // [])[] | select(.status=="open") | {name: $name, description}] | .[:8]' "$STATE_FILE")
SPE=$(jq -c '[.recentSPE // [] | .[-6:] | .[] | {id, expected, outcome, spe}]' "$STATE_FILE")
# Measured totals over ALL relationships (the list below is only the top 10;
# counting it understated relationships/humans/agents).
COUNTS=$(jq -c '{relationships: ((.relationships // {}) | length), humans: ([(.relationships // {})[] | select(.type=="human")] | length), agents: ([(.relationships // {})[] | select(.type=="ai_agent")] | length), openLoops: ([(.relationships // {})[] | (.openLoops // [])[] | select(.status=="open")] | length), speRecorded: ((.recentSPE // []) | length), interactions: ([(.relationships // {})[] | (.interactionCount // 0)] | add // 0)}' "$STATE_FILE")

HTML=$(cat << 'HTMLEOF'
        <div class="card">
            <div class="stats-3">
                <div class="stat"><div class="stat-val-sm" id="relCount">0</div><div class="stat-label">Relationships</div></div>
                <div class="stat"><div class="stat-val-sm" id="humanCount">0</div><div class="stat-label">Humans</div></div>
                <div class="stat"><div class="stat-val-sm" id="agentCount">0</div><div class="stat-label">AI Agents</div></div>
            </div>
        </div>
        <div class="card"><div class="card-title">Relationships — real scores (trust bar, affinity value)</div><div id="relList"></div></div>
        <div class="card"><div class="card-title">Open Loops</div><div id="loopList"></div></div>
        <div class="card"><div class="card-title">Social Prediction Errors (SPE)</div><div id="speList"></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  // Stored-XSS guard: every state-derived string is escaped before it
  // reaches innerHTML (text and attribute contexts alike).
  const esc = (v) => String(v == null ? '' : v).replace(/[&<>"']/g,
    (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const num = (v, d) => { const n = Number(v); return Number.isFinite(n) ? n : d; };
  const s = state.social;
  const c = s.counts || {};
  document.getElementById('relCount').textContent = c.relationships ?? (s.relationships || []).length;
  document.getElementById('humanCount').textContent = c.humans ?? (s.relationships || []).filter(r => r.type === 'human').length;
  document.getElementById('agentCount').textContent = c.agents ?? (s.relationships || []).filter(r => r.type === 'ai_agent').length;

  const relEl = document.getElementById('relList');
  if (s.relationships && s.relationships.length) {
    s.relationships.forEach(r => {
      relEl.innerHTML += `<div class="dim"><span class="dim-icon">${r.type === 'ai_agent' ? '🤖' : '🧑'}</span><span class="dim-name">${esc(r.name)}</span><div class="dim-bar"><div class="dim-fill" style="width:${Math.round(num(r.trust,0.5)*100)}%;background:#10b981"></div></div><span class="dim-val">${num(r.trust,0.5).toFixed(2)}</span></div>`;
    });
  } else {
    relEl.innerHTML = '<div class="empty">Relationships recorded: 0.</div>';
  }

  const loopEl = document.getElementById('loopList');
  if (s.openLoops && s.openLoops.length) {
    s.openLoops.forEach(l => { loopEl.innerHTML += `<div class="flag-item"><strong>${esc(l.name)}</strong> — ${esc(l.description)}</div>`; });
  } else {
    loopEl.innerHTML = '<div class="empty">Open loops: 0.</div>';
  }

  const sp = document.getElementById('speList');
  if (s.recentSPE && s.recentSPE.length) {
    s.recentSPE.slice().reverse().forEach(e => {
      const spe = num(e.spe, 0);
      const cls = spe >= 0 ? 'badge-chunked' : 'badge-critical';
      const sign = spe >= 0 ? '+' : '';
      sp.innerHTML += `<div class="list-item"><div class="badge ${cls}">SPE ${sign}${spe.toFixed(2)}</div><div class="list-text">${esc(e.id)}</div><div class="list-sub">expected ${num(e.expected,0).toFixed(2)} → outcome ${num(e.outcome,0).toFixed(2)}</div></div>`;
    });
  } else {
    sp.innerHTML = '<div class="empty">SPE records: 0 of ' + ((s.counts || {}).interactions || 0) + ' interaction(s) counted.</div>';
  }
})();
SCRIPTEOF
)

DATA_JSON=$(jq -n --argjson relationships "$TOP_RELATIONSHIPS" --argjson openLoops "$OPEN_LOOPS" --argjson recentSPE "$SPE" --argjson counts "$COUNTS" \
  --arg lastUpdated "$(jq -r '(.lastUpdated // "") | if . == "never" then "" else . end' "$STATE_FILE")" --arg lastConsultedAt "$(jq -r '(.lastConsultedAt // "") | if . == "never" then "" else . end' "$STATE_FILE")" \
  '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/social-state.json", relationships: $relationships, openLoops: $openLoops, recentSPE: $recentSPE, counts: $counts, lastUpdated: $lastUpdated, lastConsultedAt: $lastConsultedAt} | with_entries(select(.value != ""))')

echo "$HTML" > /tmp/social_frag_html.$$
echo "$SCRIPT" > /tmp/social_frag_script.$$
jq -n --arg id "social" --argjson order 85 --arg label "Social" --arg icon "🫂" \
  --rawfile html /tmp/social_frag_html.$$ --rawfile script /tmp/social_frag_script.$$ --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/social.json"
rm -f /tmp/social_frag_html.$$ /tmp/social_frag_script.$$

"$SCRIPT_DIR/dashboard-builder.sh" --focus social
