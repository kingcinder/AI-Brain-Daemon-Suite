#!/bin/bash
# generate-dashboard.sh — Write VTA's own dashboard fragment, then call
# the shared dashboard-builder.sh. Reads ONLY VTA's own state file.
set -e

# BC-PATH: cron env lacks interactive PATH; bc lives in ~/.local/bin.
export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"
# Legacy-home fallback (dual-read): only if bc is not already found.
if ! command -v bc >/dev/null 2>&1; then
  _legacy_bin="$HOME/.jun"'o-brain/bin'
  if [ -x "$_legacy_bin/bc" ]; then PATH="$_legacy_bin:$PATH"; export PATH; fi
  unset _legacy_bin
fi
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/reward-state.json"
mkdir -p "$FRAGMENTS_DIR"
# No state yet: render honest empty fragment instead of aborting (22-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

DRIVE=$(jq -c 'if (.drive | type) == "number" then .drive else {samples: 0, value: "unmeasured · 0 samples"} end' "$STATE_FILE")
SEEKING=$(jq -c '.seeking // []' "$STATE_FILE")
ANTICIPATING=$(jq -c '.anticipating // []' "$STATE_FILE")
REWARDS=$(jq -c '[.recentRewards[-5:] // [] | .[] | {type, source, intensity}]' "$STATE_FILE")
RPE=$(jq -c '[.recentRPE[-5:] // [] | .[] | {type, rpe, expectedBefore, expectedAfter}]' "$STATE_FILE")
COUNTS=$(jq -c '{seeking: ((.seeking // []) | length), anticipating: ((.anticipating // []) | length), rewardsTotal: (.rewardHistory.totalRewards // ((.recentRewards // []) | length)), rewardsRecent: ((.recentRewards // []) | length), rpeRecorded: ((.recentRPE // []) | length)}' "$STATE_FILE")

HTML=$(cat << 'HTMLEOF'
        <div class="card"><div class="drive-meter"><div class="drive-val" id="driveVal">0%</div><div class="drive-label">Drive Level</div><div class="drive-bar"><div class="drive-fill" id="driveFill" style="width:0%"></div></div></div></div>
        <div class="card"><div class="card-title">Seeking</div><div id="vtaSeeking" class="tags"></div></div>
        <div class="card"><div class="card-title">Looking Forward To</div><div id="vtaAnticipating" class="tags"></div></div>
        <div class="card"><div class="card-title">Recent Rewards</div><div id="recentRewards"></div></div>
        <div class="card"><div class="card-title">Reward Prediction Errors (RPE)</div><div id="recentRPE"></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const s = state.vta;
  const pct = Math.round((typeof s.drive === 'number' ? s.drive : 0) * 100);
  document.getElementById('driveVal').textContent = typeof s.drive === 'number' ? pct + '%' : 'unmeasured · 0 samples';
  document.getElementById('driveFill').style.width = pct + '%';
  const sk = document.getElementById('vtaSeeking');
  (s.seeking || []).forEach(x => sk.innerHTML += `<span class="tag">${esc(x)}</span>`);
  if (!(s.seeking || []).length) sk.innerHTML = '<div class="empty">Seeking items: 0.</div>';
  const an = document.getElementById('vtaAnticipating');
  (s.anticipating || []).forEach(x => an.innerHTML += `<span class="tag">${esc(x)}</span>`);
  if (!(s.anticipating || []).length) an.innerHTML = '<div class="empty">Anticipating items: 0.</div>';
  const rw = document.getElementById('recentRewards');
  if (s.recentRewards && s.recentRewards.length) {
    s.recentRewards.slice().reverse().forEach(r => {
      rw.innerHTML += `<div class="list-item"><div class="list-text">${esc(r.type)}</div><div class="list-sub">${esc(r.source || '—')}</div></div>`;
    });
  } else {
    rw.innerHTML = '<div class="empty">Recent rewards: 0 of ' + ((s.counts || {}).rewardsTotal || 0) + ' total.</div>';
  }
  const rp = document.getElementById('recentRPE');
  if (s.recentRPE && s.recentRPE.length) {
    s.recentRPE.slice().reverse().forEach(e => {
      const cls = e.rpe >= 0 ? 'badge-chunked' : 'badge-critical';
      const sign = e.rpe >= 0 ? '+' : '';
      rp.innerHTML += `<div class="list-item"><div class="badge ${cls}">RPE ${sign}${e.rpe.toFixed(2)}</div><div class="list-text">${esc(e.type)}</div><div class="list-sub">expected ${e.expectedBefore.toFixed(2)} → ${e.expectedAfter.toFixed(2)}</div></div>`;
    });
  } else {
    rp.innerHTML = '<div class="empty">RPE records: 0.</div>';
  }
})();
SCRIPTEOF
)

LAST_UPDATED=$(jq -r '(.lastUpdated // "") | if . == "never" then "" else . end' "$STATE_FILE")
LAST_CONSULTED=$(jq -r '(.lastConsultedAt // "") | if . == "never" then "" else . end' "$STATE_FILE")
DATA_JSON=$(jq -n --argjson drive "$DRIVE" --argjson seeking "$SEEKING" --argjson anticipating "$ANTICIPATING" --argjson recentRewards "$REWARDS" --argjson recentRPE "$RPE" --argjson counts "$COUNTS" \
  --arg lastUpdated "$LAST_UPDATED" --arg lastConsultedAt "$LAST_CONSULTED" \
  '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/reward-state.json", drive: $drive, driveSamples: (if ($drive | type) == "number" then 1 else 0 end), seeking: $seeking, anticipating: $anticipating, recentRewards: $recentRewards, recentRPE: $recentRPE, counts: $counts, lastUpdated: $lastUpdated, lastConsultedAt: $lastConsultedAt} | with_entries(select(.value != ""))')

FRAG_TMP="$(mktemp -d)"
trap 'rm -rf "$FRAG_TMP"' EXIT
echo "$HTML" > "$FRAG_TMP/html"
echo "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "vta" --argjson order 30 --arg label "Drive" --arg icon "⭐" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/vta.json"
rm -rf "$FRAG_TMP"

"$SCRIPT_DIR/dashboard-builder.sh" --focus vta
