#!/bin/bash
# generate-dashboard.sh — Memory Well organ dashboard fragment (23-organ roster).
# Reads ONLY its own state file; fragment always written so the tab appears
# even before state exists (honest "no state yet", never fake zeros as data).
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
[[ $# -eq 0 ]] || { echo "generate-dashboard.sh: unknown argument '$1'" >&2; exit 2; }
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/memory-well-state.json"
mkdir -p "$FRAGMENTS_DIR"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DATA_JSON=$(python3 - "$STATE_FILE" "$SCRIPT_DIR/../bin/well" << 'PYEOF'
import json, os, subprocess, sys
from datetime import datetime, timezone
path = sys.argv[1]
# measuredAt is this reader's stamp (live counts below are measured at
# generation); lastUpdated stays the state file's own age, shown alongside.
data = {"installed": True, "hasState": False, "stateFiles": 0, "keys": [], "counts": {},
        "measuredAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "memory/memory-well-state.json + live counts measured at generation"}
try:
    d = json.load(open(path))
    if isinstance(d, dict):
        data["hasState"] = True; data["stateFiles"] = 1
        data["keys"] = sorted(d.keys())[:24]
        data["counts"] = {k: len(v) for k, v in d.items() if isinstance(v, (list, dict))}
        skip = {"version","lastUpdated","lastConsultedAt","note","batch"}
        metrics = []
        def add(label, v):
            if isinstance(v, bool):
                metrics.append({"label": label, "value": "yes" if v else "no"})
            elif isinstance(v, (int, float)):
                # A measured float 0.0 is a counted zero, not a 0.00 default.
                metrics.append({"label": label, "value": 0 if v == 0 else v})
            elif isinstance(v, str) and 0 < len(v) <= 24 and "T" not in v:
                metrics.append({"label": label, "value": v})
        # Live measurement from the well itself (bin/well status), merged
        # ahead of the state snapshot; snapshot stays as fallback.
        try:
            # Well home is the sibling of the harness workspace; only measure
            # live when it exists there (fixture workspaces stay isolated).
            _well_home = os.path.join(os.path.dirname(os.path.dirname(
                os.path.dirname(os.path.abspath(path)))), "memory-well")
            if not os.path.isdir(_well_home):
                raise RuntimeError("no sibling well home")
            _env = dict(os.environ, WELL_HOME=_well_home)
            _live = json.loads(subprocess.run([sys.argv[2], "status"], capture_output=True,
                                              text=True, timeout=20, env=_env).stdout)
            for _k, _v in sorted((_live.get("counts_by_fidelity") or {}).items()):
                add("fidelity_" + _k, _v)
            add("gaps", _live.get("gaps", 0))
            add("indexStale", bool(_live.get("index_stale")))
            if isinstance(_live.get("head_seq"), int):
                d["head_seq"] = _live["head_seq"]
        except Exception:
            pass
        # priority containers first so the headline numbers lead
        for container in ("totals", "variables", "memoryWell", "lastBinding", "lastSweep", "lastBarrierProbe"):
            sub = d.get(container)
            if isinstance(sub, dict):
                for k, v in sub.items():
                    if k not in skip and not k.endswith("At"):
                        add(k, v)
        for k, v in d.items():
            if k in skip or k.endswith("At") or isinstance(v, (list, dict)):
                continue
            add(k, v)
        seen, uniq = set(), []
        for m in metrics:
            if m["label"] not in seen:
                seen.add(m["label"]); uniq.append(m)
        data["metrics"] = uniq[:18]
        _lu = str(d.get("lastUpdated") or d.get("lastBoundAt") or d.get("lastRun") or "")
        if _lu and _lu != "never":
            data["lastUpdated"] = _lu
except Exception:
    pass
print(json.dumps(data))
PYEOF
)
HTML=$(cat << 'HTMLEOF'
        <div class="card"><div class="card-title">Memory Well</div>
        <div class="stats">
          <div class="stat"><div class="stat-val-sm" id="memory_wellState">—</div><div class="stat-label">State</div></div>
          <div class="stat"><div class="stat-val-sm" id="memory_wellUpdated">—</div><div class="stat-label">Updated</div></div>
        </div>
        <div class="stats" id="memory_wellMetrics"></div><div id="memory_wellDetail" class="list-sub"></div></div>
HTMLEOF
)
SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const s = state.memory_well || {};
  const st = document.getElementById('memory_wellState');
  if (st) st.textContent = s.hasState ? 'live' : 'state files: 0';
  const k = document.getElementById('memory_wellUpdated');
  if (k) k.textContent = s.lastUpdated ? s.lastUpdated.slice(11, 19) + ' UTC' : '—';
  const grid = document.getElementById('memory_wellMetrics');
  if (grid) grid.innerHTML = (s.metrics || []).map(function (m) {
    const label = String(m.label).replace(/([a-z])([A-Z])/g, '$1 $2').replace(/_/g, ' ');
    const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    return '<div class="stat"><div class="stat-val-sm">' + esc(m.value) + '</div><div class="stat-label">' + esc(label) + '</div></div>';
  }).join('') || '<div class="list-sub">Metrics measured: 0.</div>';
  const d = document.getElementById('memory_wellDetail');
  if (d) d.textContent = (s.metrics || []).length + ' metric(s) · ' + (s.keys || []).length + ' state key(s)' + (s.lastUpdated ? ' · updated ' + s.lastUpdated : ' · timestamps recorded: 0');
})();
SCRIPTEOF
)
FRAG_TMP="$(mktemp -d)"; trap 'rm -rf "$FRAG_TMP"' EXIT
printf '%s' "$HTML" > "$FRAG_TMP/html"; printf '%s' "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "memory_well" --argjson order 97 --arg label "Memory Well" --arg icon "🕳️" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/memory_well.json"
bash "$WORKSPACE/core/dashboard/dashboard-builder.sh" --focus memory_well
