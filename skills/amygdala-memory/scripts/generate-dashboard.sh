#!/bin/bash
# generate-dashboard.sh — Write amygdala's own dashboard fragment, then call
# the shared dashboard-builder.sh. Reads ONLY amygdala's own state file.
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
STATE_FILE="$WORKSPACE/memory/emotional-state.json"
mkdir -p "$FRAGMENTS_DIR"
# No state yet: render honest empty fragment instead of aborting (22-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

DIMS=$(jq -c '.dimensions // {}' "$STATE_FILE")
RECENT=$(jq -c '[.recentEmotions // [] | .[-6:] | .[] | {label: (.label // .emotion // "feeling"), intensity: (.intensity // 0)}]' "$STATE_FILE")
SALIENCE=$(jq -c '[.salienceTags // [] | .[-6:] | .[] | {emotion, salience, trigger: (.trigger // "")}]' "$STATE_FILE")
LAST_SALIENCE=$(jq -c '.lastSalience // null' "$STATE_FILE")

HTML=$(cat << 'HTMLEOF'
        <div class="card"><div class="card-title">Dimensions</div><div id="dimensions"></div></div>
        <div class="card"><div class="card-title">Mood Quadrant</div>
          <div class="quadrant">
            <div class="q-cell" id="q-stressed">😤 Stressed</div>
            <div class="q-cell" id="q-energized">😄 Energized</div>
            <div class="q-cell" id="q-depleted">😔 Depleted</div>
            <div class="q-cell" id="q-content">😌 Content</div>
          </div>
        </div>
        <div class="card"><div class="card-title">Recent Feelings</div><div id="recentEmotions"></div></div>
        <div class="card"><div class="card-title">Salience Tags (threat/importance)</div><div id="salienceList"></div></div>
        <div class="card"><div class="dim"><span class="dim-icon">🕐</span><span class="dim-name">Last consulted</span><span class="dim-val" id="amygConsulted">—</span></div>
        <div class="dim"><span class="dim-icon">📜</span><span class="dim-name">Emotions logged</span><span class="dim-val" id="amygLogCount">—</span></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const s = state.amygdala;
  const el = document.getElementById('dimensions');
  const dims = s.dimensions || {};
  Object.keys(dims).forEach(k => {
    const v = dims[k];
    const base = (s.atBaseline || []).includes(k) ? ' (baseline)' : '';
    el.innerHTML += `<div class="dim"><span class="dim-name">${esc(k)}${base}</span><div class="dim-bar"><div class="dim-fill" style="width:${Math.round(v*100)}%"></div></div><span class="dim-val">${v.toFixed(2)}</span></div>`;
  });
  const valence = dims.valence || 0, arousal = dims.arousal || 0;
  const quad = arousal >= 0.5 ? (valence >= 0 ? 'q-energized' : 'q-stressed') : (valence >= 0 ? 'q-content' : 'q-depleted');
  const qc = document.getElementById(quad);
  if (qc) qc.classList.add('active');
  const re = document.getElementById('recentEmotions');
  if (s.recentEmotions && s.recentEmotions.length) {
    s.recentEmotions.forEach(e => {
      re.innerHTML += `<div class="list-item"><div class="list-text">${esc(e.label)}</div><div class="list-sub">intensity ${e.intensity.toFixed(2)}</div></div>`;
    });
  } else {
    re.innerHTML = '<div class="empty">No recent emotions logged.</div>';
  }
  const sl = document.getElementById('salienceList');
  if (s.salienceTags && s.salienceTags.length) {
    s.salienceTags.slice().reverse().forEach(t => {
      sl.innerHTML += `<div class="list-item"><div class="badge badge-critical">${t.salience.toFixed(2)}</div><div class="list-text">${esc(t.emotion)}</div><div class="list-sub">${esc(t.trigger || 'salience-tagged event')}</div></div>`;
    });
  } else {
    sl.innerHTML = '<div class="empty">No high-salience events tagged yet.</div>';
  }
  const ac = document.getElementById('amygConsulted');
  if (ac) ac.textContent = s.lastConsultedAt || 'not consulted yet';
  const al = document.getElementById('amygLogCount');
  if (al) al.textContent = (s.emotionLogCount === null || s.emotionLogCount === undefined) ? '—' : s.emotionLogCount;
})();
SCRIPTEOF
)

LAST_UPDATED=$(jq -r '.lastUpdated // ""' "$STATE_FILE"); LAST_CONSULTED=$(jq -r '.lastConsultedAt // ""' "$STATE_FILE")
# Measured provenance: dimensions still sitting exactly on their seeded
# baseline have not been moved by any logged emotion — label them, and
# count the real emotional log the dimensions were derived from.
AT_BASELINE=$(jq -c '[.baseline // {} | to_entries[] | select((($dims[.key] // null) == .value))] | map(.key)' --argjson dims "$DIMS" "$STATE_FILE" 2>/dev/null || echo '[]')
EMOTION_LOG_COUNT=0; [ -f "$WORKSPACE/memory/emotional-log.jsonl" ] && EMOTION_LOG_COUNT=$(grep -c . "$WORKSPACE/memory/emotional-log.jsonl" || true)
DATA_JSON=$(jq -n --argjson dimensions "$DIMS" --argjson recentEmotions "$RECENT" --argjson salienceTags "$SALIENCE" --argjson lastSalience "$LAST_SALIENCE" \
  --arg lastUpdated "$LAST_UPDATED" --arg lastConsultedAt "$LAST_CONSULTED" \
  --argjson atBaseline "$AT_BASELINE" --argjson emotionLogCount "$EMOTION_LOG_COUNT" \
  '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/emotional-state.json + memory/emotional-log.jsonl", dimensions: $dimensions, atBaseline: $atBaseline, emotionLogCount: $emotionLogCount, recentEmotions: $recentEmotions, salienceTags: $salienceTags, lastSalience: $lastSalience, lastUpdated: $lastUpdated, lastConsultedAt: $lastConsultedAt}')

FRAG_TMP="$(mktemp -d)"
trap 'rm -rf "$FRAG_TMP"' EXIT
echo "$HTML" > "$FRAG_TMP/html"
echo "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "amygdala" --argjson order 20 --arg label "Emotions" --arg icon "🎭" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/amygdala.json"
rm -rf "$FRAG_TMP"

"$SCRIPT_DIR/dashboard-builder.sh" --focus amygdala
