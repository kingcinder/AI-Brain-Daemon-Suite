#!/bin/bash
# generate-dashboard.sh — Write PFC's own dashboard fragment, then call the
# shared dashboard-builder.sh. Reads ONLY PFC's own state file (its decide.sh
# cross-reads siblings for arbitration, but the dashboard tab does not).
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
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/pfc-state.json"
mkdir -p "$FRAGMENTS_DIR"
# No state yet: render honest empty fragment instead of aborting (23-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

LOAD=$(jq -c '.executiveLoad // null' "$STATE_FILE")
# Measured load: executive-load.json is the fresher instrument; use its E
# when its timestamp is newer than the PFC state's, not only when load is 0.
if [ -f "$WORKSPACE/memory/executive-load.json" ]; then
  _PFC_TS=$(jq -r '.lastUpdated // ""' "$STATE_FILE"); _EL_TS=$(jq -r '.timestamp // ""' "$WORKSPACE/memory/executive-load.json")
  if [ "$LOAD" = "null" ] || [[ "$_EL_TS" > "$_PFC_TS" ]]; then LOAD=$(jq -c '.E // null' "$WORKSPACE/memory/executive-load.json"); fi
fi
# Measured-none: no load instrument reading is samples=0, never null/0.00.
[ "$LOAD" = "null" ] && LOAD='{"samples": 0, "value": "unmeasured · 0 samples"}'
COUNTS=$(jq -c '{goalsTotal: ((.goals // []) | length), goalsActive: ([(.goals // [])[] | select(.status=="active")] | length), inhibitions: ((.inhibitions // []) | length), decisionsLogged: ((.decisionLog // []) | length)}' "$STATE_FILE")
GOALS=$(jq -c '[ (.goals // [])[] | select(.status=="active") | {description, priority}]' "$STATE_FILE")
if [ "$GOALS" = "[]" ]; then GOALS=$(python3 -c "
import glob,json,os
print(json.dumps([{'description':open(p).readline().lstrip('# ').strip(),'priority':0.5} for p in sorted(glob.glob(os.path.join(os.path.dirname(os.environ.get('WORKSPACE','')),'goals','*','GOAL.md')))]))" 2>/dev/null || echo '[]'); fi
INHIBITIONS=$(jq -c '[ (.inhibitions // [])[] | {pattern, reason}]' "$STATE_FILE")
DECISIONS=$(jq -c '[ (.decisionLog // [])[:6][] | {context, chosen, reasoning}]' "$STATE_FILE")

HTML=$(cat << 'HTMLEOF'
        <div class="card">
            <div class="card-title">Executive Load</div>
            <div class="dim"><span class="dim-icon">🧭</span><span class="dim-name">Load</span><div class="dim-bar"><div class="dim-fill" id="loadFill" style="width:0%;background:#a855f7"></div></div><span class="dim-val" id="loadVal">—</span></div>
            <div class="list-sub" id="pfcCounts"></div>
        </div>
        <div class="card"><div class="card-title">Active Goals</div><div id="goalList"></div></div>
        <div class="card"><div class="card-title">Inhibitions</div><div id="inhibitionList" class="tags"></div></div>
        <div class="card"><div class="card-title">Recent Decisions</div><div id="decisionList"></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  // Stored-XSS guard: every state-derived string is escaped before it
  // reaches innerHTML (text and attribute contexts alike).
  const esc = (v) => String(v == null ? '' : v).replace(/[&<>"']/g,
    (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const num = (v, d) => { const n = Number(v); return Number.isFinite(n) ? n : d; };
  const s = state.prefrontal;
  const load = (typeof s.executiveLoad === 'number') ? s.executiveLoad : null;
  document.getElementById('loadFill').style.width = Math.round((load || 0)*100) + '%';
  document.getElementById('loadVal').textContent = load === null ? 'unmeasured · 0 samples' : load.toFixed(2);

  const goalEl = document.getElementById('goalList');
  if (s.goals && s.goals.length) {
    s.goals.sort((a,b) => (b.priority||0) - (a.priority||0)).forEach(g => {
      goalEl.innerHTML += `<div class="list-item"><span class="badge">${Math.round(num(g.priority,0.5)*100)}%</span><span class="list-text">${esc(g.description)}</span></div>`;
    });
  } else {
    goalEl.innerHTML = '<div class="empty">Active goals: 0 of ' + ((s.counts || {}).goalsTotal || 0) + ' recorded.</div>';
  }

  const inhEl = document.getElementById('inhibitionList');
  if (s.inhibitions && s.inhibitions.length) {
    s.inhibitions.forEach(i => { inhEl.innerHTML += `<span class="sup-tag" title="${esc(i.reason||'')}">🚫 ${esc(i.pattern)}</span>`; });
  } else {
    inhEl.innerHTML = '<div class="empty">Inhibitions recorded: 0.</div>';
  }

  const decEl = document.getElementById('decisionList');
  if (s.decisions && s.decisions.length) {
    s.decisions.forEach(d => {
      decEl.innerHTML += `<div class="list-item"><span class="badge">${esc(d.context||'general')}</span><div><span class="list-text">chose <strong>${esc(d.chosen||'—')}</strong></span><div class="list-sub">${esc(d.reasoning||'')}</div></div></div>`;
    });
  } else {
    decEl.innerHTML = '<div class="empty">Decisions logged: 0.</div>';
  }
  const cnt = document.getElementById('pfcCounts');
  if (cnt && s.counts) cnt.textContent = s.counts.goalsActive + '/' + s.counts.goalsTotal + ' goals active · ' + s.counts.inhibitions + ' inhibition(s) · ' + s.counts.decisionsLogged + ' decision(s) logged';
})();
SCRIPTEOF
)

DATA_JSON=$(jq -n --argjson load "$LOAD" --argjson goals "$GOALS" --argjson inhibitions "$INHIBITIONS" --argjson decisions "$DECISIONS" --argjson counts "$COUNTS" \
  --arg lastUpdated "$(jq -r '(.lastUpdated // "") | if . == "never" then "" else . end' "$STATE_FILE")" --arg lastConsultedAt "$(jq -r '(.lastConsultedAt // "") | if . == "never" then "" else . end' "$STATE_FILE")" \
  '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/pfc-state.json + memory/executive-load.json", executiveLoad: $load, executiveLoadSamples: (if ($load | type) == "number" then 1 else 0 end), goals: $goals, inhibitions: $inhibitions, decisions: $decisions, counts: $counts, lastUpdated: $lastUpdated, lastConsultedAt: $lastConsultedAt} | with_entries(select(.value != ""))')

echo "$HTML" > /tmp/pfc_frag_html.$$
echo "$SCRIPT" > /tmp/pfc_frag_script.$$
jq -n --arg id "prefrontal" --argjson order 15 --arg label "Executive" --arg icon "🧭" \
  --rawfile html /tmp/pfc_frag_html.$$ --rawfile script /tmp/pfc_frag_script.$$ --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/prefrontal.json"
rm -f /tmp/pfc_frag_html.$$ /tmp/pfc_frag_script.$$

"$SCRIPT_DIR/dashboard-builder.sh" --focus prefrontal
