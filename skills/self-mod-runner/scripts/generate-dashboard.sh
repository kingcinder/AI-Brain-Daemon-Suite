#!/bin/bash
# generate-dashboard.sh — Write self-mod-runner's own dashboard fragment,
# then call the shared dashboard-builder.sh. Reads ONLY self-mod-runner's own
# state (live-metrics.json, graduation-streak.json + dir counts). The fragment
# is ALWAYS written (even with no state yet) so the tab appears; the JS renders
# a "no data yet" state instead.
set -euo pipefail

# Canonical workspace default, same as every other organ script (X-01).
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
SELF_MOD_DIR="$WORKSPACE/memory/self-mod"
PROVENANCE_DIR="$WORKSPACE/memory/provenance"
LIVE_FILE="$SELF_MOD_DIR/live-metrics.json"
STREAK_FILE="$SELF_MOD_DIR/graduation-streak.json"
mkdir -p "$FRAGMENTS_DIR"

# ── Measured-none (fragment always written). An absent metric is
# {samples: 0, value: "unmeasured · 0 samples"}, never null and never a
# fabricated 0.00: live-metrics.json omits latency_norm/memory_kv_norm
# precisely because they are unmeasured.
TASK_SUCCESS='{"samples": 0, "value": "unmeasured · 0 samples"}'
LATENCY='{"samples": 0, "value": "unmeasured · 0 samples"}'
KV='{"samples": 0, "value": "unmeasured · 0 samples"}'
METRICS_MEASURED=0
STREAK=0; STREAK_TARGET=20; LAST_EVENT="events recorded: 0"; REVIEW_MODE="review modes recorded: 0"; LAST_UPDATED=""
PROPOSALS=0; DEPLOYS=0; RUNS=0; PROPOSAL_RECORDS=0; HISTORY=0

if [ -f "$LIVE_FILE" ]; then
    TASK_SUCCESS=$(jq -c 'if (.task_success | type) == "number" then .task_success else {samples: 0, value: "unmeasured · 0 samples"} end' "$LIVE_FILE")
    LATENCY=$(jq -c 'if (.latency_norm | type) == "number" then .latency_norm else {samples: 0, value: "unmeasured · 0 samples"} end' "$LIVE_FILE")
    KV=$(jq -c 'if (.memory_kv_norm | type) == "number" then .memory_kv_norm else {samples: 0, value: "unmeasured · 0 samples"} end' "$LIVE_FILE")
    METRICS_MEASURED=$(jq -r '[.task_success, .latency_norm, .memory_kv_norm] | map(select(type == "number")) | length' "$LIVE_FILE")
fi
if [ -f "$STREAK_FILE" ]; then
    STREAK=$(jq -r '.clean_streak // 0' "$STREAK_FILE")
    STREAK_TARGET=$(jq -r '.clean_streak_target // 20' "$STREAK_FILE")
    LAST_EVENT=$(jq -r '.last_event // "—"' "$STREAK_FILE")
    REVIEW_MODE=$(jq -r '.review_mode // "—"' "$STREAK_FILE")
    LAST_UPDATED=$(jq -r '(.last_updated // "") | if . == "never" then "" else . end' "$STREAK_FILE")
    HISTORY=$(jq -r '(.history // []) | length' "$STREAK_FILE")
fi
[ -d "$SELF_MOD_DIR/proposals" ] && PROPOSALS=$(ls "$SELF_MOD_DIR/proposals" 2>/dev/null | wc -l)
# Proposals are also recorded in the provenance patch ledger; count both
# sources and report the larger measured total (dir can be empty while the
# ledger holds records, and vice versa in fixtures).
if [ -f "$PROVENANCE_DIR/patches.jsonl" ]; then
    PROPOSAL_RECORDS=$(grep -c . "$PROVENANCE_DIR/patches.jsonl" 2>/dev/null || echo 0)
    [ "$PROPOSAL_RECORDS" -gt "$PROPOSALS" ] && PROPOSALS=$PROPOSAL_RECORDS
fi
[ -d "$SELF_MOD_DIR/deploys" ] && DEPLOYS=$(ls "$SELF_MOD_DIR/deploys" 2>/dev/null | wc -l)
[ -d "$SELF_MOD_DIR/pipeline-runs" ] && RUNS=$(ls "$SELF_MOD_DIR/pipeline-runs" 2>/dev/null | wc -l)

HTML=$(cat << 'HTMLEOF'
        <style>
          .prov-row { display: flex; align-items: center; gap: 8px; padding: 7px 0; border-bottom: 1px solid var(--border); font-size: 0.78rem; }
          .prov-row:last-child { border: none; }
          .prov-badge { font-size: 0.68rem; font-weight: 600; letter-spacing: 0.03em; white-space: nowrap; }
          .p-deferred { color: var(--amber); }
          .p-blocked { color: #f87171; }
          .p-allowed { color: var(--emerald); }
          .p-decided { color: var(--accent); }
          .prov-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
          .prov-detail { flex: 1.4; color: var(--text-secondary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
          .prov-actor { color: var(--text-muted); font-size: 0.68rem; white-space: nowrap; }
          .prov-ts { color: var(--text-muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
        </style>
        <div class="card">
            <div class="card-title">Graduation Streak</div>
            <div class="dim"><span class="dim-icon">🏆</span><span class="dim-name">Clean streak</span><div class="dim-bar"><div class="dim-fill" id="smStreakFill" style="width:0%;background:linear-gradient(90deg,#10b981,#a855f7)"></div></div><span class="dim-val" id="smStreakVal">0 / 20</span></div>
            <div class="dim"><span class="dim-icon">🛡️</span><span class="dim-name">Review mode</span><span class="dim-val" id="smReview">—</span></div>
        </div>
        <div class="card"><div class="card-title">Live Metrics</div>
            <div class="dim"><span class="dim-icon">✅</span><span class="dim-name">Task success</span><span class="dim-val" id="smTask">—</span></div>
            <div class="dim"><span class="dim-icon">⏱️</span><span class="dim-name">Latency (norm)</span><span class="dim-val" id="smLatency">—</span></div>
            <div class="dim"><span class="dim-icon">🧠</span><span class="dim-name">KV headroom (norm)</span><span class="dim-val" id="smKv">—</span></div>
            <div class="list-sub" id="smCounts"></div>
        </div>
        <div class="card"><div class="card-title">Pipeline Activity</div><div class="stats-3">
            <div class="stat"><div class="stat-val-sm" id="smProposals">0</div><div class="stat-label">Proposals</div></div>
            <div class="stat"><div class="stat-val-sm" id="smDeploys">0</div><div class="stat-label">Deploys</div></div>
            <div class="stat"><div class="stat-val-sm" id="smRuns">0</div><div class="stat-label">Pipeline Runs</div></div>
        </div></div>
        <div class="card"><div class="card-title">Autonomy Gate · Provenance</div>
          <div class="dim"><span class="dim-icon">🧾</span><span class="dim-name">Audit trail</span><span class="dim-val" id="smProvCount">0</span></div>
          <div id="smProvTimeline"></div>
        </div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  // Stored-XSS guard: every state-derived string is escaped before it
  // reaches innerHTML (text and attribute contexts alike).
  const esc = (v) => String(v == null ? '' : v).replace(/[&<>"']/g,
    (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const num = (v, d) => { const n = Number(v); return Number.isFinite(n) ? n : d; };
  const s = state.self_mod || {};
  const streak = num(s.streak, 0);
  const target = num(s.streakTarget, 20) || 20;
  const fill = document.getElementById('smStreakFill');
  const val = document.getElementById('smStreakVal');
  if (fill) fill.style.width = Math.min(100, Math.round((streak / target) * 100)) + '%';
  if (val) val.textContent = streak + ' / ' + target;
  const rm = document.getElementById('smReview');
  if (rm) rm.textContent = s.reviewMode || '—';
  const fmt = (v) => (typeof v === 'number' && Number.isFinite(v)) ? v.toFixed(2) : ((v && v.value) || 'unmeasured · 0 samples');
  const t = document.getElementById('smTask'); if (t) t.textContent = fmt(s.taskSuccess);
  const l = document.getElementById('smLatency'); if (l) l.textContent = fmt(s.latency);
  const k = document.getElementById('smKv'); if (k) k.textContent = fmt(s.kv);
  const cnt = document.getElementById('smCounts');
  if (cnt) cnt.textContent = (s.metricsMeasured ?? 0) + '/3 live metric(s) measured · ' + (s.proposalRecords || 0) + ' proposal record(s) in ledger · ' + (s.history || 0) + ' streak history record(s)';
  const p = document.getElementById('smProposals'); if (p) p.textContent = s.proposals || 0;
  const d = document.getElementById('smDeploys'); if (d) d.textContent = s.deploys || 0;
  const r = document.getElementById('smRuns'); if (r) r.textContent = s.runs || 0;

  // Autonomy gate provenance: the audit trail of every autonomy-mode decision
  // (autonomy.mode.decided) and every pipeline gate outcome (deferred /
  // deploy_blocked / deploy_allowed), written by log-provenance.sh event to
  // memory/provenance/events.jsonl. Baked at build time (s.provenanceEvents),
  // then live-refreshed from /__daemon when served — same source as the 🩺
  // tab's contract history, rendered here as the gate's operational timeline.
  const provBadge = (ev) => {
    if (ev === 'autonomy.gate.deferred') return '<span class="prov-badge p-deferred">⏸ deferred</span>';
    if (ev === 'autonomy.gate.deploy_blocked') return '<span class="prov-badge p-blocked">🚫 blocked</span>';
    if (ev === 'autonomy.gate.deploy_allowed') return '<span class="prov-badge p-allowed">✅ allowed</span>';
    if (ev === 'autonomy.mode.decided') return '<span class="prov-badge p-decided">⚖️ mode</span>';
    return '<span class="prov-badge" style="color:var(--text-muted)">' + esc(ev) + '</span>';
  };
  const provDetail = (e) => {
    const dt = e.detail || {};
    if (e.event === 'autonomy.mode.decided') {
      const tr = dt.transition === 'granted' ? '▲ granted' : dt.transition === 'revoked' ? '▼ revoked' : (dt.transition || 'steady');
      return (dt.mode || '?').replace('_mode', '') + ' mode · ' + tr;
    }
    if (e.event === 'autonomy.gate.deferred') return 'cycle deferred — ' + (dt.autonomy_mode || '?') + ' + ' + (dt.review_mode || '?');
    if (e.event === 'autonomy.gate.deploy_blocked') return 'queued for human approval — ' + (dt.autonomy_mode || '?') + ' + ' + (dt.review_mode || '?');
    if (e.event === 'autonomy.gate.deploy_allowed') return 'deploy permitted — ' + (dt.autonomy_mode || '?') + ' + ' + (dt.review_mode || '?');
    return JSON.stringify(dt).slice(0, 60);
  };
  const renderProv = (events) => {
    const wrap = document.getElementById('smProvTimeline');
    if (!wrap) return;
    const cnt = document.getElementById('smProvCount');
    if (cnt) cnt.textContent = (events || []).length;
    if (!events || !events.length) {
      wrap.innerHTML = '<div class="empty">Gate decisions recorded: 0.</div>';
      return;
    }
    wrap.innerHTML = events.slice().reverse().map(e => {
      const ts = e.ts ? String(e.ts).slice(5, 16).replace('T', ' ') : '';
      return '<div class="prov-row">' + provBadge(e.event) +
        '<span class="prov-detail" title="' + esc(e.event || '') + '">' + esc(provDetail(e)) + '</span>' +
        '<span class="prov-actor">' + esc(e.actor || '') + '</span>' +
        '<span class="prov-ts">' + esc(ts) + '</span></div>';
    }).join('');
  };
  renderProv(s.provenanceEvents || []);
  // Live refresh (served mode only; fetch failure is swallowed).
  fetch('/__daemon?t=' + Date.now(), { cache: 'no-store' })
    .then(r => r.json())
    .then(d => { if (d && d.provenanceEvents) renderProv(d.provenanceEvents); })
    .catch(() => {});
})();
SCRIPTEOF
)

# Guarded: a malformed (non-numeric) field in a present state file must never
# abort the always-write guarantee — fall back to a minimal fragment.
# Autonomy gate provenance: bake the last 12 autonomy.* audit events from
# memory/provenance/events.jsonl (written by log-provenance.sh event — every
# mode.decided computation plus each deferred / deploy_blocked / deploy_allowed
# gate outcome), oldest first. Missing/corrupt ledger degrades to [] — the
# always-write guarantee must never break the tab.
PROV_EVENTS="[]"
if [ -f "$PROVENANCE_DIR/events.jsonl" ]; then
  PROV_EVENTS=$(jq -c -s '[.[] | select(.event | type == "string" and startswith("autonomy."))] | .[-12:]' "$PROVENANCE_DIR/events.jsonl" 2>/dev/null || echo '[]')
fi

DATA_JSON=$(jq -n --argjson taskSuccess "$TASK_SUCCESS" --argjson latency "$LATENCY" --argjson kv "$KV" \
    --argjson streak "$STREAK" --argjson streakTarget "$STREAK_TARGET" --arg lastEvent "$LAST_EVENT" \
    --arg reviewMode "$REVIEW_MODE" --arg lastUpdated "$LAST_UPDATED" \
    --argjson proposals "$PROPOSALS" --argjson deploys "$DEPLOYS" --argjson runs "$RUNS" \
    --argjson provenanceEvents "$PROV_EVENTS" --argjson metricsMeasured "$METRICS_MEASURED" \
    --argjson proposalRecords "$PROPOSAL_RECORDS" --argjson history "$HISTORY" \
    '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), source: "memory/self-mod/live-metrics.json + memory/self-mod/graduation-streak.json + provenance ledger", taskSuccess: $taskSuccess, taskSuccessSamples: (if ($taskSuccess | type) == "number" then 1 else 0 end), latency: $latency, latencySamples: (if ($latency | type) == "number" then 1 else 0 end), kv: $kv, kvSamples: (if ($kv | type) == "number" then 1 else 0 end), streak: $streak, streakTarget: $streakTarget, lastEvent: $lastEvent, reviewMode: $reviewMode, lastUpdated: $lastUpdated, proposals: $proposals, deploys: $deploys, runs: $runs, provenanceEvents: $provenanceEvents, metricsMeasured: $metricsMeasured, proposalRecords: $proposalRecords, history: $history} | with_entries(select(.value != ""))' \
    2>/dev/null) || DATA_JSON=$(jq -n '{installed: true, measuredAt: (now | strftime("%Y-%m-%dT%H:%M:%SZ")), provenanceEvents: [], proposals: 0, deploys: 0, runs: 0, metricsMeasured: 0}')

FRAG_TMP="$(mktemp -d)"
trap 'rm -rf "$FRAG_TMP"' EXIT
echo "$HTML" > "$FRAG_TMP/html"
echo "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "self_mod" --argjson order 55 --arg label "Self-Mod" --arg icon "🛠️" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/self_mod.json"
rm -rf "$FRAG_TMP"

"$SCRIPT_DIR/dashboard-builder.sh" --focus self_mod
