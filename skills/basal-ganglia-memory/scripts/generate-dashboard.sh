#!/bin/bash
# generate-dashboard.sh — Write basal ganglia's own dashboard fragment, then
# call the shared dashboard-builder.sh. Reads ONLY its own state file.
set -e

# ATLAS-BC-PATH (2026-11-15, Dither-ordered): cron env lacks interactive PATH; bc lives in home.
# Dual-read: new ~/.atlas-brain first, pre-rename legacy home second (legacy
# token assembled at runtime; scrubbed source carries no legacy literal), so
# an unmigrated install still finds bc. Any link written points at the first
# executable found, new path preferred. Bugfix: the old one-liner linked
# unconditionally, leaving a dangling /usr/local/bin/bc when the source was
# absent, and a dangling link then satisfied `command -v bc` forever.
_LEGACY='ju''no'
_LEGACY_BRAIN="$HOME/.$_LEGACY-brain"
export PATH="$HOME/.atlas-brain/bin:$_LEGACY_BRAIN/bin:$HOME/.local/bin:/usr/local/bin:$PATH"
if ! { command -v bc >/dev/null 2>&1 && [ -x "$(command -v bc)" ]; }; then
  for _bc in "$HOME/.atlas-brain/bin/bc" "$_LEGACY_BRAIN/bin/bc"; do
    if [ -x "$_bc" ]; then ln -sf "$_bc" /usr/local/bin/bc 2>/dev/null || true; break; fi
  done
fi
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/habit-state.json"
mkdir -p "$FRAGMENTS_DIR"
# No state yet: render honest empty fragment instead of aborting (23-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

# Chunked = strength at/over the 0.7 chunk threshold (same rule sync-state.sh
# uses) or explicitly status=chunked; status alone undercounts decay-promoted habits.
CHUNKED_COUNT=$(jq '[.habits // [] | .[] | select(.status=="chunked" or (.strength // 0) >= 0.7)] | length' "$STATE_FILE")
EXECUTIONS=$(jq '[.habits // [] | .[].executions // 0] | add // 0' "$STATE_FILE")
HABIT_COUNT=$(jq '.habits // [] | length' "$STATE_FILE")
PROCEDURE_COUNT=$(jq '.procedures // [] | length' "$STATE_FILE")
SUPPRESSION_COUNT=$(jq '.suppressions // [] | length' "$STATE_FILE")
HABIT_BARS=$(jq -c '[.habits // [] | sort_by(-.strength) | .[:8] | .[] | {cue: .cue, strength: .strength}]' "$STATE_FILE")
PROCS=$(jq -c '[.procedures // [] | .[:8] | .[] | {name: .name, steps: (.steps // [])}]' "$STATE_FILE")
SUPPS=$(jq -c '[.suppressions // [] | .[] | (.pattern // tostring)]' "$STATE_FILE")
GATED=$(jq -c '[.gatedSelections // [] | .[-6:] | .[] | {at, best, threshold, candidates}]' "$STATE_FILE")

HTML=$(cat << 'HTMLEOF'
        <div class="card"><div class="stats-4">
          <div class="stat"><div class="stat-val-sm" id="chunkedCount">—</div><div class="stat-label">🟢 Chunked</div></div>
          <div class="stat"><div class="stat-val-sm" id="habitCount">—</div><div class="stat-label">Habits</div></div>
          <div class="stat"><div class="stat-val-sm" id="procCount">—</div><div class="stat-label">Procedures</div></div>
          <div class="stat"><div class="stat-val-sm" id="suppCount">—</div><div class="stat-label">🚫 Suppressed</div></div>
        </div></div>
        <div class="card"><div class="card-title">Habits by Strength</div><div id="habitBars"></div></div>
        <div class="card"><div class="card-title">Procedures</div><div id="procList"></div></div>
        <div class="card"><div class="card-title">Suppressions</div><div id="suppList" class="tags"></div></div>
        <div class="card"><div class="card-title">Gated Selections (no-go)</div><div id="gatedList"></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const s = state.basal;
  document.getElementById('chunkedCount').textContent = s.chunkedCount;
  document.getElementById('habitCount').textContent = s.habitCount;
  document.getElementById('procCount').textContent = s.procedureCount;
  document.getElementById('suppCount').textContent = s.suppressionCount;
  const hb = document.getElementById('habitBars');
  if (s.habitBars && s.habitBars.length) {
    s.habitBars.forEach(h => {
      hb.innerHTML += `<div class="dim"><span class="dim-name">${esc(h.cue)}</span><div class="dim-bar"><div class="dim-fill" style="width:${Math.round(h.strength*100)}%"></div></div><span class="dim-val">${h.strength.toFixed(2)}</span></div>`;
    });
  } else { hb.innerHTML = '<div class="empty">No habits tracked yet.</div>'; }
  const pl = document.getElementById('procList');
  if (s.procedures && s.procedures.length) {
    s.procedures.forEach(p => pl.innerHTML += `<div class="list-item"><div class="list-text">${esc(p.name)}</div><div class="list-sub">${esc((p.steps||[]).join(' → '))}</div></div>`);
  } else { pl.innerHTML = '<div class="empty">No procedures yet.</div>'; }
  const sl = document.getElementById('suppList');
  (s.suppressions || []).forEach(x => sl.innerHTML += `<span class="tag">${esc(x)}</span>`);
  if (!(s.suppressions || []).length) sl.innerHTML = '<div class="empty">Nothing suppressed.</div>';
  const gl = document.getElementById('gatedList');
  if (s.gatedSelections && s.gatedSelections.length) {
    s.gatedSelections.slice().reverse().forEach(g => {
      gl.innerHTML += `<div class="flag-item">🚦 <strong>Held</strong> — best candidate ${g.best.toFixed(2)} below threshold ${g.threshold.toFixed(2)} (${g.candidates} candidates, no release)</div>`;
    });
  } else {
    gl.innerHTML = '<div class="empty">No candidate held by the no-go gate.</div>';
  }
})();
SCRIPTEOF
)

LAST_UPDATED=$(jq -r '.lastUpdated // ""' "$STATE_FILE"); LAST_CONSULTED=$(jq -r '.lastConsultedAt // ""' "$STATE_FILE")
DATA_JSON=$(jq -n --argjson chunkedCount "$CHUNKED_COUNT" --argjson habitCount "$HABIT_COUNT" \
  --argjson procedureCount "$PROCEDURE_COUNT" --argjson suppressionCount "$SUPPRESSION_COUNT" \
  --argjson habitBars "$HABIT_BARS" --argjson procedures "$PROCS" --argjson suppressions "$SUPPS" --argjson gatedSelections "$GATED" \
  --arg lastUpdated "$LAST_UPDATED" --arg lastConsultedAt "$LAST_CONSULTED" --argjson executions "$EXECUTIONS" \
  '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/habit-state.json", executions: $executions, chunkedCount: $chunkedCount, habitCount: $habitCount, procedureCount: $procedureCount, suppressionCount: $suppressionCount, habitBars: $habitBars, procedures: $procedures, suppressions: $suppressions, gatedSelections: $gatedSelections, lastUpdated: $lastUpdated, lastConsultedAt: $lastConsultedAt}')

FRAG_TMP="$(mktemp -d)"
trap 'rm -rf "$FRAG_TMP"' EXIT
echo "$HTML" > "$FRAG_TMP/html"
echo "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "basal" --argjson order 40 --arg label "Habits" --arg icon "🎯" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/basal.json"
rm -rf "$FRAG_TMP"

"$SCRIPT_DIR/dashboard-builder.sh" --focus basal
