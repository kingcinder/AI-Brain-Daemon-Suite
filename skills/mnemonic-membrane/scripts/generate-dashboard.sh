#!/bin/bash
# generate-dashboard.sh — Membrane organ dashboard fragment (22-organ roster).
# Reads ONLY its own state file; fragment always written so the tab appears
# even before state exists (honest "no state yet", never fake zeros as data).
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
[[ $# -eq 0 ]] || { echo "generate-dashboard.sh: unknown argument '$1'" >&2; exit 2; }
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/mnemonic-membrane-state.json"
mkdir -p "$FRAGMENTS_DIR"
DATA_JSON=$(python3 - "$STATE_FILE" << 'PYEOF'
import json, os, sys
from datetime import datetime, timezone
path = sys.argv[1]
# measuredAt is this reader's stamp (live counts below are measured at
# generation); lastUpdated stays the state file's own age, shown alongside.
data = {"installed": True, "hasState": False, "stateFiles": 0, "keys": [], "counts": {},
        "measuredAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "memory/mnemonic-membrane-state.json + live counts measured at generation"}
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
        # Measured counts lead: not_enabled is an honest state, shown as
        # counts. Marker + interpreted index are measured live from disk,
        # not copied from the state snapshot.
        _ws = os.path.dirname(os.path.dirname(os.path.abspath(path)))
        add("markerFiles", 1 if os.path.isfile(os.path.join(_ws, ".mnemonic-membrane-enabled")) else 0)
        try:
            _idx = json.load(open(os.path.join(_ws, "memory", "index.json")))
            add("interpretedMemories", len(_idx.get("memories") or []))
        except Exception:
            add("interpretedMemories", 0)
        add("organGains", len(d.get("organGains") or {}))
        add("recallReceipts", len(d.get("recallReceipts") or []))
        add("dreamPlans", len(d.get("dreamPlans") or []))
        _gb = [v for v in (d.get("gainBounds") or []) if isinstance(v, (int, float))]
        if _gb:
            add("gainBoundMin", min(_gb)); add("gainBoundMax", max(_gb))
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
        <div class="card"><div class="card-title">Membrane</div>
        <div class="stats">
          <div class="stat"><div class="stat-val-sm" id="mnemonicState">—</div><div class="stat-label">State</div></div>
          <div class="stat"><div class="stat-val-sm" id="mnemonicUpdated">—</div><div class="stat-label">Updated</div></div>
        </div>
        <div class="stats" id="mnemonicMetrics"></div><div id="mnemonicDetail" class="list-sub"></div></div>
HTMLEOF
)
SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const s = state.mnemonic || {};
  const st = document.getElementById('mnemonicState');
  if (st) st.textContent = s.hasState ? 'live' : 'state files: 0';
  const k = document.getElementById('mnemonicUpdated');
  if (k) k.textContent = s.lastUpdated ? s.lastUpdated.slice(11, 19) + ' UTC' : '—';
  const grid = document.getElementById('mnemonicMetrics');
  if (grid) grid.innerHTML = (s.metrics || []).map(function (m) {
    const label = String(m.label).replace(/([a-z])([A-Z])/g, '$1 $2').replace(/_/g, ' ');
    const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    return '<div class="stat"><div class="stat-val-sm">' + esc(m.value) + '</div><div class="stat-label">' + esc(label) + '</div></div>';
  }).join('') || '<div class="list-sub">Metrics measured: 0.</div>';
  const d = document.getElementById('mnemonicDetail');
  if (d) d.textContent = (s.metrics || []).length + ' metric(s) · ' + (s.keys || []).length + ' state key(s)' + (s.lastUpdated ? ' · updated ' + s.lastUpdated : ' · timestamps recorded: 0');
})();
SCRIPTEOF
)
FRAG_TMP="$(mktemp -d)"; trap 'rm -rf "$FRAG_TMP"' EXIT
printf '%s' "$HTML" > "$FRAG_TMP/html"; printf '%s' "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "mnemonic" --argjson order 98 --arg label "Membrane" --arg icon "🪞" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/mnemonic.json"
bash "$WORKSPACE/core/dashboard/dashboard-builder.sh" --focus mnemonic
