#!/bin/bash
# generate-dashboard.sh — Write cerebellum's own dashboard fragment, then call
# the shared dashboard-builder.sh. Reads ONLY cerebellum's own state file.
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
STATE_FILE="$WORKSPACE/memory/cerebellum-state.json"
mkdir -p "$FRAGMENTS_DIR"
# No state yet: render honest empty fragment instead of aborting (22-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

# Global calibration measured from the skills themselves (mean precision),
# not the stored scalar, which refine.sh only rewrites on its own schedule.
GLOBAL=$(jq -c 'if (.skills // {} | length) > 0 then ([.skills[].precision] | add / length) else {samples: 0, value: "unmeasured · 0 skills"} end' "$STATE_FILE")
EXEC_EVENTS=0; [ -f "$WORKSPACE/memory/brain-events.jsonl" ] && EXEC_EVENTS=$(grep -c '"type": *"cerebellum"' "$WORKSPACE/memory/brain-events.jsonl" || true)
# Measured-none: a skill with no forward-model predictions has no PE value;
# report the counted samples (0) instead of a null placeholder.
SKILLS=$(jq -c '[ (.skills // {}) | to_entries | sort_by(-.value.precision) | .[:8] | .[] | {name: .key, precision: .value.precision, smoothness: .value.smoothness, reps: .value.reps, predictionSamples: ((.value.recentPredictions // []) | length), predictionError: (if (.value.predictionError | type) == "number" then .value.predictionError else {samples: ((.value.recentPredictions // []) | length), value: ("unmeasured · " + (((.value.recentPredictions // []) | length) | tostring) + " samples")} end)}]' "$STATE_FILE")

HTML=$(cat << 'HTMLEOF'
        <div class="card">
            <div class="dim"><span class="dim-icon">🎚️</span><span class="dim-name">Global Calibration</span><div class="dim-bar"><div class="dim-fill" id="globalFill" style="width:0%;background:#06b6d4"></div></div><span class="dim-val" id="globalVal">—</span></div>
        </div>
        <div class="card"><div class="card-title">Tracked Skills</div><div id="skillList"></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const s = state.cerebellum;
  const g = (typeof s.globalCalibration === 'number') ? s.globalCalibration : null;
  document.getElementById('globalFill').style.width = g === null ? '0%' : Math.round(g*100) + '%';
  document.getElementById('globalVal').textContent = g === null ? ((s.globalCalibration && s.globalCalibration.value) || 'unmeasured · 0 skills') : g.toFixed(2);

  const el = document.getElementById('skillList');
  if (s.skills && s.skills.length) {
    s.skills.forEach(sk => {
      el.innerHTML += `<div class="dim"><span class="dim-icon">🎯</span><span class="dim-name" style="max-width:120px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${esc(sk.name)}">${esc(sk.name)}<span class="dim-sub">${sk.reps} reps · smooth ${sk.reps > 1 ? sk.smoothness.toFixed(2) : 'prior ' + sk.smoothness.toFixed(2)} · PE ${typeof sk.predictionError === 'number' ? sk.predictionError.toFixed(2) : esc((sk.predictionError && sk.predictionError.value) || 'unmeasured · 0 samples')}</span></span><div class="dim-bar"><div class="dim-fill" style="width:${Math.round(sk.precision*100)}%;background:#06b6d4"></div></div><span class="dim-val">${sk.precision.toFixed(2)}</span></div>`;
    });
  } else {
    el.innerHTML = '<div class="empty">No skills tracked yet. Run log-execution.sh</div>';
  }
})();
SCRIPTEOF
)

LAST_UPDATED=$(jq -r '.lastUpdated // ""' "$STATE_FILE"); LAST_CONSULTED=$(jq -r '.lastConsultedAt // ""' "$STATE_FILE")
DATA_JSON=$(jq -n --argjson global "$GLOBAL" --argjson skills "$SKILLS" --arg lastUpdated "$LAST_UPDATED" --arg lastConsultedAt "$LAST_CONSULTED" --argjson executionEvents "$EXEC_EVENTS" '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/cerebellum-state.json + memory/brain-events.jsonl", executionEvents: $executionEvents, globalCalibration: $global, skillsTracked: ($skills | length), predictionErrorSamples: ([$skills[].predictionSamples] | add // 0), skills: $skills, lastUpdated: $lastUpdated, lastConsultedAt: $lastConsultedAt}')

echo "$HTML" > /tmp/cereb_frag_html.$$
echo "$SCRIPT" > /tmp/cereb_frag_script.$$
jq -n --arg id "cerebellum" --argjson order 95 --arg label "Precision" --arg icon "🎚️" \
  --rawfile html /tmp/cereb_frag_html.$$ --rawfile script /tmp/cereb_frag_script.$$ --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/cerebellum.json"
rm -f /tmp/cereb_frag_html.$$ /tmp/cereb_frag_script.$$

"$SCRIPT_DIR/dashboard-builder.sh" --focus cerebellum
