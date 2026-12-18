#!/bin/bash

# BC-PATH: cron env lacks interactive PATH; bc lives in ~/.local/bin.
export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"
# Legacy-home fallback (dual-read): only if bc is not already found.
if ! command -v bc >/dev/null 2>&1; then
  _legacy_bin="$HOME/.jun"'o-brain/bin'
  if [ -x "$_legacy_bin/bc" ]; then PATH="$_legacy_bin:$PATH"; export PATH; fi
  unset _legacy_bin
fi
# generate-dashboard.sh — Write verification-memory's own dashboard fragment,
# then call the shared dashboard-builder.sh. Reads ONLY its own state file.
set -u

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/verification-state.json"
mkdir -p "$FRAGMENTS_DIR"

# No state yet: render honest empty fragment instead of aborting (22-organ dashboard).
[ -f "$STATE_FILE" ] || { STATE_FILE="$(mktemp)"; echo '{}' > "$STATE_FILE"; }

LAST_RUN=$(jq -r '(.lastRun // "") | if . == "never" then "" else . end' "$STATE_FILE")
SKIPPED=$(jq -r '.totals.skipped // 0' "$STATE_FILE")
CI_UNIT=$(jq -c 'if (.ciGate.skillUnitTests | type) == "object" then .ciGate.skillUnitTests else {samples: 0, value: "unmeasured · 0 samples"} end' "$STATE_FILE")
TOTAL=$(jq -r '.totals.tests // 0' "$STATE_FILE")
PASSED=$(jq -r '.totals.passed // 0' "$STATE_FILE")
FAILED=$(jq -r '.totals.failed // 0' "$STATE_FILE")
FAILURES=$(jq -c '[.lastFailure[]?]' "$STATE_FILE" 2>/dev/null || echo "[]")

HTML=$(cat << 'HTMLEOF'
        <style>
          .spark-row { display: flex; align-items: flex-end; gap: 3px; height: 26px; padding: 4px 0; }
          .spark-bar { flex: 1; min-width: 3px; border-radius: 2px 2px 0 0; background: var(--accent); transition: background 0.2s; }
          .spark-bar.green { background: var(--emerald); }
          .spark-bar.amber { background: var(--amber); }
          .spark-bar.red { background: #ef4444; }
          .health-summary { font-size: 0.78rem; color: var(--text-secondary); display: grid; gap: 4px; margin-top: 8px; }
          .health-best { color: var(--emerald); font-weight: 600; }
          .health-worst { color: #f87171; font-weight: 600; }
          .region-row { display: flex; align-items: center; gap: 8px; padding: 8px 0; border-bottom: 1px solid var(--border); }
          .region-row:last-child { border: none; }
          .region-name { flex: 1; font-size: 0.78rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
          .region-rate { width: 46px; text-align: right; font-size: 0.75rem; color: var(--text-secondary); font-variant-numeric: tabular-nums; }
          .auto-hist-row { display: flex; align-items: center; gap: 8px; padding: 7px 0; border-bottom: 1px solid var(--border); font-size: 0.78rem; }
          .auto-hist-row:last-child { border: none; }
          .auto-trans { font-size: 0.68rem; font-weight: 600; letter-spacing: 0.03em; white-space: nowrap; }
          .t-granted { color: var(--emerald); }
          .t-revoked { color: #f87171; }
          .t-steady { color: var(--text-muted); }
          .auto-hist-ev { flex: 1; color: var(--text-secondary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
          .auto-hist-ts { color: var(--text-muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
        </style>
        <div class="card"><div class="stats-3">
          <div class="stat"><div class="stat-val" id="vTotal">0</div><div class="stat-label">Declared Tests</div></div>
          <div class="stat"><div class="stat-val" id="vPassed">0</div><div class="stat-label">Passed</div></div>
          <div class="stat"><div class="stat-val" id="vFailed">0</div><div class="stat-label">Failed</div></div>
        </div></div>
        <div class="card"><div class="card-title">Failures</div><div id="vFailureList"></div><div class="list-sub" id="vCounts"></div></div>
        <div class="card"><div class="card-title">Long-Term Health · Pass Rate Trend</div>
          <div class="spark-row" id="vTrend"></div>
          <div class="health-summary" id="vHealthSummary"></div>
        </div>
        <div class="card"><div class="card-title">Region Health</div><div id="vRegionRows"></div></div>
        <div class="card"><div class="card-title">Autonomy Contract · History</div>
          <div class="health-summary" id="vAutoSummary"></div>
          <div id="vAutoHist"></div>
        </div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const s = state.verification;
  document.getElementById('vTotal').textContent = s.total;
  document.getElementById('vPassed').textContent = s.passed;
  const failedEl = document.getElementById('vFailed');
  failedEl.textContent = s.failed;
  if (s.failed > 0) failedEl.style.color = '#f87171';
  const el = document.getElementById('vFailureList');
  if (s.failures && s.failures.length) {
    s.failures.forEach(f => {
      el.innerHTML += `<div class="list-item"><div class="list-text">${esc(f)}</div></div>`;
    });
  } else {
    el.innerHTML = '<div class="empty">Failures recorded: 0 of ' + (s.total || 0) + ' declared tests.</div>';
  }

  // Long-term health: overall pass-rate sparkline (last N runs)
  const bar = (rate) => {
    const b = document.createElement('div');
    b.className = 'spark-bar ' + (rate >= 0.9 ? 'green' : rate >= 0.7 ? 'amber' : 'red');
    b.style.height = (4 + Math.round((rate || 0) * 18)) + 'px';
    return b;
  };
  const trend = document.getElementById('vTrend');
  if (s.history && s.history.length) {
    s.history.forEach(h => {
      const b = bar(h.pass_rate);
      b.title = `${h.ts} · ${h.passed}/${h.tests} passed (${Math.round((h.pass_rate || 0) * 100)}%)`;
      trend.appendChild(b);
    });
  } else {
    trend.innerHTML = '<div class="empty" style="width:100%">History runs recorded: 0.</div>';
  }

  const hs = document.getElementById('vHealthSummary');
  if (s.healthiest && s.healthiest.module && s.unhealthiest && s.unhealthiest.module) {
    hs.innerHTML =
      `<div>🏆 Healthiest: <span class="health-best">${esc(s.healthiest.module)}</span> · ${Math.round(s.healthiest.pass_rate * 100)}% (${s.healthiest.runs} run${s.healthiest.runs === 1 ? '' : 's'})</div>` +
      `<div>🚨 Unhealthiest: <span class="health-worst">${esc(s.unhealthiest.module)}</span> · ${Math.round(s.unhealthiest.pass_rate * 100)}% (${s.unhealthiest.runs} run${s.unhealthiest.runs === 1 ? '' : 's'})</div>`;
  } else {
    hs.innerHTML = '<div class="empty">Runs recorded: ' + ((s.history || []).length) + ' · modules measured: ' + ((s.modules || []).length) + ' (ranking needs 2+ runs per module).</div>';
  }

  const rows = document.getElementById('vRegionRows');
  if (s.modules && s.modules.length) {
    s.modules.forEach(m => {
      const row = document.createElement('div');
      row.className = 'region-row';
      const spark = (m.history || []).map(h => {
        const b = bar(h.pass_rate);
        b.style.flex = '0 0 3px';
        b.style.height = (4 + Math.round((h.pass_rate || 0) * 14)) + 'px';
        return b.outerHTML;
      }).join('');
      const rate = Math.round(m.pass_rate * 100);
      row.innerHTML = `<span class="region-name" title="${esc(m.module)}: ${rate}% over ${m.runs} run${m.runs === 1 ? '' : 's'}">${esc(m.module)}</span><div class="spark-row" style="flex:0 0 auto;gap:2px;height:18px">${spark}</div><span class="region-rate">${rate}%</span>`;
      rows.appendChild(row);
    });
  } else {
    rows.innerHTML = '<div class="empty">Modules measured: 0.</div>';
  }

  // Autonomy contract history: when and why auto_mode was granted or revoked.
  // Baked from the ledger at build time (state.verification.autonomyHistory),
  // then live-refreshed from /__daemon when served (same source as the status
  // bar's autonomy pill) — so the steward sees the contract's evolution even
  // without regenerating.
  const renderAutoHist = (hist) => {
    const wrap = document.getElementById('vAutoHist');
    if (!wrap) return;
    if (!hist || !hist.length) {
      wrap.innerHTML = '<div class="empty">Autonomy snapshots recorded: 0.</div>';
      return;
    }
    const rowsHtml = hist.slice().reverse().map(e => {
      const auto = e.mode === 'auto_mode';
      const pill = auto ? '🤖 auto' : '🛡 steward';
      const cls = auto ? 'auto' : 'steward';
      const trans = e.transition === 'granted' ? '<span class="auto-trans t-granted">▲ granted</span>'
        : e.transition === 'revoked' ? '<span class="auto-trans t-revoked">▼ revoked</span>'
        : e.transition === 'initial' ? '<span class="auto-trans t-steady">· initial</span>'
        : '<span class="auto-trans t-steady">· steady</span>';
      const ev = e.evidence || {};
      const evTxt = 'streak ' + (ev.clean_streak ?? '—') + '/' + (ev.clean_streak_target ?? '—')
        + ' · unhealthy ' + (ev.unhealthy_jobs ?? '—')
        + ' · rollbacks ' + (ev.auto_rollbacks_in_window ?? '—') + '/' + (ev.max_auto_rollbacks ?? '—');
      const ts = e.ts ? String(e.ts).slice(5, 16).replace('T', ' ') : '';
      return `<div class="auto-hist-row"><span class="autonomy-pill ${cls}">${pill}</span>${trans}<span class="auto-hist-ev" title="${esc(evTxt)}">${esc(evTxt)}</span><span class="auto-hist-ts">${esc(ts)}</span></div>`;
    }).join('');
    wrap.innerHTML = rowsHtml;
  };
  const vc = document.getElementById('vCounts');
  if (vc) vc.textContent = (s.history || []).length + ' history run(s) · ' + (s.modules || []).length + ' module(s) · ' + (s.skipped || 0) + ' skipped' + ((s.ciUnit && s.ciUnit.tests) ? ' · skill-unit ' + s.ciUnit.passed + '/' + s.ciUnit.tests : ' · skill-unit samples: ' + ((s.ciUnit && s.ciUnit.samples) || 0));
  renderAutoHist(s.autonomyHistory || []);
  const sumEl = document.getElementById('vAutoSummary');
  if (sumEl) {
    const latest = (s.autonomyHistory || []).slice(-1)[0];
    sumEl.innerHTML = latest
      ? (latest.mode === 'auto_mode'
        ? `🤖 Auto mode active — pipeline may self-deploy accepted proposals on schedule.`
        : `🛡 Steward mode — human is consulted for direction, exemptions, and incidents.`)
      : '';
  }
  // Live refresh (served mode only; fetch failure is swallowed).
  fetch('/__daemon?t=' + Date.now(), { cache: 'no-store' })
    .then(r => r.json())
    .then(d => { if (d && d.autonomyHistory) renderAutoHist(d.autonomyHistory); })
    .catch(() => {});
})();
SCRIPTEOF
)

HISTORY_JSON=$("$SCRIPT_DIR/query-history.sh" --limit 12 2>/dev/null || echo '{}')

# Autonomy contract history: baked from the append-only ledger written by
# deep-brain-kernel.py --autonomy (one JSON line per computation, tagged
# granted/revoked/steady). jq -s slurps the JSONL into an array. The fragment
# also live-refreshes from /__daemon when served, so this is only the fallback.
AUTOHIST_JSON="[]"
if [ -f "$WORKSPACE/memory/self-mod/autonomy-history.jsonl" ]; then
  AUTOHIST_JSON=$(jq -c -s '.' "$WORKSPACE/memory/self-mod/autonomy-history.jsonl" 2>/dev/null || echo '[]')
fi

DATA_JSON=$(jq -n --argjson total "$TOTAL" --argjson passed "$PASSED" --argjson failed "$FAILED" --argjson skipped "$SKIPPED" --argjson ciUnit "$CI_UNIT" \
  --argjson failures "$FAILURES" --arg lastRun "$LAST_RUN" \
  --argjson history "$(echo "$HISTORY_JSON" | jq -c '.history // []' 2>/dev/null)" \
  --argjson modules "$(echo "$HISTORY_JSON" | jq -c '.modules // []' 2>/dev/null)" \
  --argjson healthiest "$(echo "$HISTORY_JSON" | jq -c '.healthiest // null' 2>/dev/null)" \
  --argjson unhealthiest "$(echo "$HISTORY_JSON" | jq -c '.unhealthiest // null' 2>/dev/null)" \
  --argjson autonomyHistory "$AUTOHIST_JSON" \
  '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/verification-state.json + memory/verification-report.jsonl", total: $total, passed: $passed, failed: $failed, skipped: $skipped, ciUnit: $ciUnit, failures: $failures, lastRun: $lastRun, history: $history, modules: $modules, healthiest: (if ($healthiest | type) == "object" and ($healthiest.module // "") != "" then $healthiest else {samples: ($modules | length), value: ("unmeasured · " + (($modules | length) | tostring) + " module(s), ranked: 0")} end), unhealthiest: (if ($unhealthiest | type) == "object" and ($unhealthiest.module // "") != "" then $unhealthiest else {samples: ($modules | length), value: ("unmeasured · " + (($modules | length) | tostring) + " module(s), ranked: 0")} end), autonomyHistory: $autonomyHistory} | with_entries(select(.value != ""))')

FRAG_TMP="$(mktemp -d)"
trap 'rm -rf "$FRAG_TMP"' EXIT
echo "$HTML" > "$FRAG_TMP/html"
echo "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "verification" --argjson order 96 --arg label "Verification" --arg icon "🩺" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/verification.json"
rm -rf "$FRAG_TMP"

"$SCRIPT_DIR/dashboard-builder.sh" --focus verification 2>/dev/null || true
