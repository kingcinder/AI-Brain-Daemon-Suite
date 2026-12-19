#!/bin/bash
# generate-dashboard.sh — Heart Window organ dashboard fragment (23-organ
# roster): pulse waveform, organ signal graph, salience/affect, gate
# verdicts, proposals, memory-well depth, sub-self activity, and the
# subconscious (rolling last twelve recorded turns). Refreshes memory/heart.json first, then
# writes the fragment; live-refreshes from GET /__heart when served.
# All rendered strings are XSS-escaped in the fragment script.
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
[[ $# -eq 0 ]] || { echo "generate-dashboard.sh: unknown argument '$1'" >&2; exit 2; }
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
mkdir -p "$FRAGMENTS_DIR"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
bash "$SCRIPT_DIR/heart-window.sh" >/dev/null
DATA_JSON=$(python3 "$SCRIPT_DIR/heart_window.py" fragment-data)

HTML=$(cat << 'HTMLEOF'
        <div class="card"><div class="card-title">🫀 Heart Window — Haxx's subconscious, pulse, organ signals</div>
        <div class="stats-4">
          <div class="stat"><div class="stat-val-sm" id="hwThoughts">—</div><div class="stat-label">Subconscious entries</div></div>
          <div class="stat"><div class="stat-val-sm" id="hwSalience">—</div><div class="stat-label">Salience (latest)</div></div>
          <div class="stat"><div class="stat-val-sm" id="hwOrgans">—</div><div class="stat-label">Organs ok</div></div>
          <div class="stat"><div class="stat-val-sm" id="hwPulse">—</div><div class="stat-label">Pulse</div></div>
        </div>
        <div id="hwDegraded" class="list-sub" style="margin-top:8px"></div>
        <div class="list-sub">Raw inference is not capturable; this window shows recorded deliberations, decisions and organ signals.</div></div>
        <div class="card"><div class="card-title">Pulse waveform · salience over time</div><div id="hwWave"></div></div>
        <div class="card"><div class="card-title">Organ signals — firing in the thought ledger · health</div><div id="hwOrganGraph"></div><div id="hwOrganGrid"></div></div>
        <div class="card"><div class="card-title">Affect — amygdala · insula · neuromodulators</div><div id="hwAffect"></div></div>
        <div class="card"><div class="card-title">Subconscious — last twelve turns, deliberations &amp; decisions</div><div id="hwThoughtStream"></div></div>
        <div class="card"><div class="card-title">Gate verdicts · kill-switch</div><div id="hwGate"></div></div>
        <div class="card"><div class="card-title">Self-mod proposals · memory well · sub-selves</div><div id="hwQueues"></div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const esc = v => String(v ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])).replace(/'/g, '&#39;');
  const pct = v => (typeof v === 'number') ? Math.round(Math.max(0, Math.min(1, Math.abs(v))) * 100) + '%' : '—';
  const bar = (label, v, color) => '<div class="dim"><span class="dim-name">' + esc(label) + '</span>' +
    '<span class="dim-bar"><span class="dim-fill" style="display:block;width:' + pct(v) + ';background:' + color + '"></span></span>' +
    '<span class="dim-val">' + (typeof v === 'number' ? v.toFixed(2) : '—') + '</span></div>';
  function render(s) {
    s = s || {};
    const ledger = s.thought_ledger || {};
    const sal = s.salience || {};
    const organs = s.organs || [];
    const ok = organs.filter(o => o.health === 'ok').length;
    const set = (id, text) => { const el = document.getElementById(id); if (el) el.textContent = text; };
    set('hwThoughts', ledger.total ?? 0);
    set('hwSalience', typeof sal.latest === 'number' ? sal.latest.toFixed(2) : '—');
    set('hwOrgans', ok + '/' + (s.organ_count ?? organs.length));
    const pulse = s.pulse || {};
    set('hwPulse', pulse.beat_count ?? (pulse.tick ? pulse.tick.runs_last_hour + ' runs/h' : '—'));
    const flags = (s.degraded && s.degraded.flags) || [];
    const kill = s.gate && s.gate.kill_switch && s.gate.kill_switch.engaged;
    set('hwDegraded', (kill ? '⛔ KILL-SWITCH ENGAGED · ' : '') +
      (flags.length ? 'degraded: ' + flags.join(', ') : 'core not degraded') +
      (s.generated_at ? ' · snapshot ' + s.generated_at : ''));
    // Waveform: salience series as an SVG polyline over a pulse baseline.
    const series = sal.series || [];
    const wave = document.getElementById('hwWave');
    if (wave) {
      if (series.length > 1) {
        const pts = series.map((p, i) => (i / (series.length - 1) * 100).toFixed(1) + ',' + (38 - (p.salience || 0) * 34).toFixed(1)).join(' ');
        wave.innerHTML = '<svg viewBox="0 0 100 42" width="100%" height="84" preserveAspectRatio="none" role="img" aria-label="Salience waveform">' +
          '<polyline points="' + esc(pts) + '" fill="none" stroke="#ec4899" stroke-width="1.2"/></svg>' +
          '<div class="list-sub">' + series.length + ' salience point(s) · mean ' + (sal.mean_recent ?? '—') + ' · max ' + (sal.max_recent ?? '—') +
          ' · tick runs last hour ' + ((pulse.tick || {}).runs_last_hour ?? '—') + '</div>';
      } else {
        wave.innerHTML = '<div class="list-sub">Salience points recorded: ' + series.length + ' — the waveform draws itself as thoughts are recorded.</div>';
      }
    }
    // Organ signal graph: ledger firing counts; health grid below.
    const firing = ledger.organ_firing || {};
    const maxFire = Math.max(1, ...Object.values(firing));
    const graph = document.getElementById('hwOrganGraph');
    if (graph) graph.innerHTML = organs.map(o =>
      bar(o.label, (firing[o.id] || 0) / maxFire, o.health === 'ok' ? '#10b981' : (o.health === 'missing' || o.health === 'red') ? '#ef4444' : '#f59e0b')
    ).join('');
    const grid = document.getElementById('hwOrganGrid');
    if (grid) grid.innerHTML = '<div class="list-sub">' + organs.map(o =>
      esc(o.label) + ': ' + esc(o.health) + (o.immune_cells ? ' (' + o.immune_cells + ' cell(s))' : '')).join(' · ') + '</div>';
    // Affect channels.
    const affect = s.affect || {};
    const aff = document.getElementById('hwAffect');
    if (aff) {
      let html = '';
      [['amygdala', '#ec4899'], ['insula', '#14b8a6']].forEach(([name, color]) => {
        const dims = affect[name] || {};
        Object.keys(dims).sort().forEach(k => { html += bar(name + ' ' + k, dims[k], color); });
      });
      const mods = (affect.neuromod || {}).modulators || {};
      Object.keys(mods).sort().forEach(k => { html += bar('neuromod ' + k, mods[k], '#a855f7'); });
      aff.innerHTML = html || '<div class="list-sub">Affect sources recorded: 0 in this snapshot.</div>';
    }
    // Thought stream, newest first.
    const stream = document.getElementById('hwThoughtStream');
    if (stream) {
      const recent = [...(s.subconscious || ledger.recent || [])].slice(-12).reverse();
      stream.innerHTML = recent.length ? recent.map(e =>
        '<div class="list-item"><span class="badge">' + esc(String(e.timestamp || '').slice(11, 19)) + '</span>' +
        '<span class="list-text">' + esc(e.thought) +
        (e.decision ? '<span class="dim-sub">→ ' + esc(e.decision) + '</span>' : '') +
        '<span class="dim-sub">salience ' + (typeof e.salience === 'number' ? e.salience.toFixed(2) : '—') +
        ' · ' + esc((e.organs || []).join(', ')) + ' · ' + esc(e.session || '') + '</span></span></div>'
      ).join('') : '<div class="list-sub">Thoughts recorded: 0 — append via thought-append.sh.</div>';
    }
    // Gate verdicts.
    const gateEl = document.getElementById('hwGate');
    if (gateEl) {
      const verdicts = [...((s.gate || {}).verdicts || [])].reverse();
      gateEl.innerHTML = (verdicts.length ? verdicts.map(v =>
        '<div class="list-item"><span class="badge">' + esc(v.event) + '</span><span class="list-text">' +
        esc(v.timestamp || '') + ' · ' + esc(v.actor || '') +
        (v.detail && v.detail.mode ? ' · ' + esc(v.detail.mode) : '') + '</span></div>').join('')
        : '<div class="list-sub">Gate verdicts recorded: 0 in this snapshot.</div>') +
        '<div class="list-sub">kill-switch: ' + (kill ? 'ENGAGED' : 'clear') +
        ' · signal-bus entries: ' + (((s.gate || {}).signals || {}).total ?? '—') + '</div>';
    }
    // Queues: self-mod, memory well, sub-selves.
    const q = document.getElementById('hwQueues');
    if (q) {
      const sm = s.self_mod || {}, well = s.memory_well || {}, sub = s.sub_selves || {};
      let html = '<div class="list-sub">self-mod queue depth ' + (sm.queue_depth ?? '—') +
        ' · proposals ' + (sm.proposals_total ?? '—') +
        (sm.autonomy ? ' · autonomy ' + esc(sm.autonomy.mode || '') : '') +
        ' · memory-well depth ' + (well.depth ?? '—') +
        ' · sub-self queue ' + (sub.spawn_queue_depth ?? '—') +
        ' · sub-self results ' + (sub.spawn_results_total ?? '—') + '</div>';
      html += [...(sm.recent || [])].reverse().map(p =>
        '<div class="list-item"><span class="badge">' + esc(p.status) + '</span><span class="list-text">' +
        esc(p.id) + (p.module ? ' · ' + esc(p.module) : '') + '</span></div>').join('');
      html += [...(sub.recent || [])].reverse().map(r =>
        '<div class="list-item"><span class="badge">' + esc(r.status || 'sub-self') + '</span><span class="list-text">' +
        esc(r.job || '') + ' · ' + esc(r.timestamp || '') + '</span></div>').join('');
      q.innerHTML = html;
    }
  }
  render(state.heart_window);
  // Live refresh from the read-only /__heart endpoint when served.
  if (window.fetch && location.protocol.indexOf('http') === 0) {
    const pull = () => {
      const headers = {};
      if (window.__DASH_TOKEN) headers['X-Dashboard-Token'] = window.__DASH_TOKEN;
      fetch('/__heart', {headers}).then(r => r.ok ? r.json() : null)
        .then(d => { if (d) render(d); }).catch(() => {});
    };
    setInterval(pull, 15000);
  }
})();
SCRIPTEOF
)

FRAG_TMP="$(mktemp -d)"; trap 'rm -rf "$FRAG_TMP"' EXIT
printf '%s' "$HTML" > "$FRAG_TMP/html"; printf '%s' "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "heart_window" --argjson order 3 --arg label "Heart Window" --arg icon "🫀" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/heart_window.json"
bash "$WORKSPACE/core/dashboard/dashboard-builder.sh" --focus heart_window 2>/dev/null || \
  bash "$(cd "$SCRIPT_DIR/../../.." && pwd)/core/dashboard/dashboard-builder.sh" --focus heart_window
