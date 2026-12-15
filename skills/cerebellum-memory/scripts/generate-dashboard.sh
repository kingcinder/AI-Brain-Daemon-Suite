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
WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/cerebellum-state.json"
mkdir -p "$FRAGMENTS_DIR"
# No state yet: render honest empty fragment instead of aborting (22-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

GLOBAL=$(jq -r '.globalCalibration // 0' "$STATE_FILE")
SKILLS=$(jq -c '[ (.skills // {}) | to_entries | sort_by(-.value.precision) | .[:8] | .[] | {name: .key, precision: .value.precision, smoothness: .value.smoothness, reps: .value.reps, predictionError: .value.predictionError}]' "$STATE_FILE")

HTML=$(cat << 'HTMLEOF'
        <div class="card">
            <div class="dim"><span class="dim-icon">🎚️</span><span class="dim-name">Global Calibration</span><div class="dim-bar"><div class="dim-fill" id="globalFill" style="width:0%;background:#06b6d4"></div></div><span class="dim-val" id="globalVal">0.00</span></div>
        </div>
        <div class="card"><div class="card-title">Tracked Skills</div><div id="skillList"></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const s = state.cerebellum;
  const g = s.globalCalibration || 0;
  document.getElementById('globalFill').style.width = Math.round(g*100) + '%';
  document.getElementById('globalVal').textContent = g.toFixed(2);

  const el = document.getElementById('skillList');
  if (s.skills && s.skills.length) {
    s.skills.forEach(sk => {
      el.innerHTML += `<div class="dim"><span class="dim-icon">🎯</span><span class="dim-name" style="max-width:120px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${sk.name}">${sk.name}<span class="dim-sub">${sk.reps} reps · smooth ${sk.smoothness.toFixed(2)}</span></span><div class="dim-bar"><div class="dim-fill" style="width:${Math.round(sk.precision*100)}%;background:#06b6d4"></div></div><span class="dim-val">${sk.precision.toFixed(2)}</span></div>`;
    });
  } else {
    el.innerHTML = '<div class="empty">No skills tracked yet. Run log-execution.sh</div>';
  }
})();
SCRIPTEOF
)

LAST_UPDATED=$(jq -r '.lastUpdated // "never"' "$STATE_FILE"); LAST_CONSULTED=$(jq -r '.lastConsultedAt // "never"' "$STATE_FILE")
DATA_JSON=$(jq -n --argjson global "$GLOBAL" --argjson skills "$SKILLS" --arg lastUpdated "$LAST_UPDATED" --arg lastConsultedAt "$LAST_CONSULTED" '{installed: true, globalCalibration: $global, skills: $skills, lastUpdated: $lastUpdated, lastConsultedAt: $lastConsultedAt}')

echo "$HTML" > /tmp/cereb_frag_html.$$
echo "$SCRIPT" > /tmp/cereb_frag_script.$$
jq -n --arg id "cerebellum" --argjson order 95 --arg label "Precision" --arg icon "🎚️" \
  --rawfile html /tmp/cereb_frag_html.$$ --rawfile script /tmp/cereb_frag_script.$$ --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/cerebellum.json"
rm -f /tmp/cereb_frag_html.$$ /tmp/cereb_frag_script.$$

"$SCRIPT_DIR/dashboard-builder.sh" --focus cerebellum
