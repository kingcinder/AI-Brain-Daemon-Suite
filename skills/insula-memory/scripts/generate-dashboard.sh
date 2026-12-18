#!/bin/bash
# generate-dashboard.sh — Write insula's own dashboard fragment, then call
# the shared dashboard-builder.sh. Reads ONLY insula's own state file.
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
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/interoceptive-state.json"
mkdir -p "$FRAGMENTS_DIR"
# No state yet: render honest empty fragment instead of aborting (22-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

CHANNELS=$(jq -c '.channels // {}' "$STATE_FILE")
# Canonical recentSignals schema is {label, intensity, source, timestamp}
# (update-state.sh writer; sync-state.sh/get-state.sh readers). The dashboard
# previously read {channel, value}, so every real signal rendered as
# "signal 0.00". Map label->channel, intensity->value; keep the old keys as
# fallback only.
SIGNALS=$(jq -c '[.recentSignals // [] | .[-6:] | .[] | {channel: (.label // .channel // "signal"), value: (.intensity // .value // 0), source: (.source // ""), timestamp: (.timestamp // "")}]' "$STATE_FILE")
COUNTS=$(jq -c '{channels: ((.channels // {}) | length), signalsLogged: (.stats.totalSignalsLogged // ((.recentSignals // []) | length)), recentSignals: ((.recentSignals // []) | length), discrepancies: ((.recentDiscrepancies // []) | length)}' "$STATE_FILE")
DISC=$(jq -c '[.recentDiscrepancies // [] | .[-6:] | .[] | {channel, predicted, actual, error}]' "$STATE_FILE")
IPE=$(jq -c 'if (.composite.interoceptiveDiscrepancy | type) == "number" then .composite.interoceptiveDiscrepancy else {samples: ((.recentDiscrepancies // []) | length), value: ("unmeasured · " + (((.recentDiscrepancies // []) | length) | tostring) + " discrepancy samples")} end' "$STATE_FILE")

HTML=$(cat << 'HTMLEOF'
        <div class="card"><div class="card-title">Interoceptive Channels</div><div id="insulaChannels"></div><div class="list-sub" id="insulaCounts"></div></div>
        <div class="card"><div class="card-title">Recent Signals</div><div id="recentSignals"></div></div>
        <div class="card"><div class="card-title">Interoceptive Prediction Errors</div><div id="insulaDisc"></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const num = v => Number(v) || 0;
  const s = state.insula;
  const el = document.getElementById('insulaChannels');
  const ch = s.channels || {};
  Object.keys(ch).forEach(k => {
    const v = ch[k];
    el.innerHTML += `<div class="dim"><span class="dim-name">${esc(k)}</span><div class="dim-bar"><div class="dim-fill" style="width:${Math.min(100, Math.max(0, Math.round(num(v)*100)))}%"></div></div><span class="dim-val">${num(v).toFixed(2)}</span></div>`;
  });
  const rs = document.getElementById('recentSignals');
  if (s.recentSignals && s.recentSignals.length) {
    s.recentSignals.forEach(sig => {
      rs.innerHTML += `<div class="list-item"><div class="list-text">${esc(sig.channel)}</div><div class="list-sub">${num(sig.value).toFixed(2)}${sig.source ? ' · ' + esc(sig.source) : ''}</div></div>`;
    });
  } else {
    rs.innerHTML = '<div class="empty">Recent signals: 0 of ' + ((s.counts || {}).signalsLogged || 0) + ' logged.</div>';
  }
  const disc = document.getElementById('insulaDisc');
  const ipe = (typeof s.interoceptiveDiscrepancy === 'number') ? s.interoceptiveDiscrepancy : null;
  if (s.recentDiscrepancies && s.recentDiscrepancies.length) {
    disc.innerHTML = ipe === null ? '<div class="list-sub">Composite error: ' + ((s.interoceptiveDiscrepancy && s.interoceptiveDiscrepancy.value) || 'unmeasured · 0 discrepancy samples') + '</div>' : `<div class="dim"><span class="dim-name">Composite error<span class="dim-sub">|actual − predicted| mean</span></span><div class="dim-bar"><div class="dim-fill" style="width:${Math.min(100, Math.max(0, Math.round(num(ipe)*100)))}%;background:#14b8a6"></div></div><span class="dim-val">${num(ipe).toFixed(3)}</span></div>`;
    s.recentDiscrepancies.slice().reverse().forEach(d => {
      disc.innerHTML += `<div class="list-item"><div class="list-text">${esc(d.channel)}</div><div class="list-sub">pred ${num(d.predicted).toFixed(2)} → actual ${num(d.actual).toFixed(2)} · err ${num(d.error).toFixed(3)}</div></div>`;
    });
  } else {
    disc.innerHTML = '<div class="empty">Discrepancies recorded: 0.</div>';
  }
  const cnt = document.getElementById('insulaCounts');
  if (cnt && s.counts) cnt.textContent = s.counts.channels + ' channels · ' + s.counts.signalsLogged + ' signal(s) logged · ' + s.counts.discrepancies + ' discrepancy record(s)';
})();
SCRIPTEOF
)

# Absent consultation is omitted, not rendered as the placeholder "never".
LAST_UPDATED=$(jq -r '(.lastUpdated // "") | if . == "never" then "" else . end' "$STATE_FILE")
LAST_CONSULTED=$(jq -r '(.lastConsultedAt // "") | if . == "never" then "" else . end' "$STATE_FILE")
DATA_JSON=$(jq -n --argjson channels "$CHANNELS" --argjson recentSignals "$SIGNALS" --argjson recentDiscrepancies "$DISC" --argjson interoceptiveDiscrepancy "$IPE" --argjson counts "$COUNTS" \
  --arg lastUpdated "$LAST_UPDATED" --arg lastConsultedAt "$LAST_CONSULTED" \
  '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/interoceptive-state.json", channels: $channels, recentSignals: $recentSignals, recentDiscrepancies: $recentDiscrepancies, interoceptiveDiscrepancy: $interoceptiveDiscrepancy, counts: $counts, lastUpdated: $lastUpdated, lastConsultedAt: $lastConsultedAt} | with_entries(select(.value != ""))')

FRAG_TMP="$(mktemp -d)"
trap 'rm -rf "$FRAG_TMP"' EXIT
echo "$HTML" > "$FRAG_TMP/html"
echo "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "insula" --argjson order 70 --arg label "Sense" --arg icon "🌡️" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/insula.json"
rm -rf "$FRAG_TMP"

"$SCRIPT_DIR/dashboard-builder.sh" --focus insula
