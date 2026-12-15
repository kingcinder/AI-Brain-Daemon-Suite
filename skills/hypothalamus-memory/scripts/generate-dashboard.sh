#!/bin/bash
# generate-dashboard.sh — Homeostasis organ dashboard fragment (22-organ roster).
# Reads ONLY its own state file; fragment always written so the tab appears
# even before state exists (honest "no state yet", never fake zeros as data).
set -euo pipefail
WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
[[ $# -eq 0 ]] || { echo "generate-dashboard.sh: unknown argument '$1'" >&2; exit 2; }
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/hypothalamus-state.json"
mkdir -p "$FRAGMENTS_DIR"
DATA_JSON=$(python3 - "$STATE_FILE" << 'PYEOF'
import json, os, sys
path = sys.argv[1]
data = {"installed": True, "hasState": False, "keys": [], "counts": {}, "lastUpdated": ""}
try:
    d = json.load(open(path))
    if isinstance(d, dict):
        data["hasState"] = True
        data["keys"] = sorted(d.keys())[:24]
        data["counts"] = {k: len(v) for k, v in d.items() if isinstance(v, (list, dict))}
        data["lastUpdated"] = str(d.get("lastUpdated") or d.get("lastBoundAt") or d.get("lastRun") or "")
except Exception:
    pass
print(json.dumps(data))
PYEOF
)
HTML=$(cat << 'HTMLEOF'
        <div class="card"><div class="card-title">Homeostasis</div>
        <div class="stats">
          <div class="stat"><div class="stat-val-sm" id="hypothalamusState">—</div><div class="stat-label">State</div></div>
          <div class="stat"><div class="stat-val-sm" id="hypothalamusKeys">0</div><div class="stat-label">State Keys</div></div>
        </div>
        <div id="hypothalamusDetail" class="list-sub"></div></div>
HTMLEOF
)
SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const s = state.hypothalamus || {};
  const st = document.getElementById('hypothalamusState');
  if (st) st.textContent = s.hasState ? 'live' : 'no state yet';
  const k = document.getElementById('hypothalamusKeys');
  if (k) k.textContent = (s.keys || []).length;
  const d = document.getElementById('hypothalamusDetail');
  if (d) d.textContent = s.hasState
    ? ('keys: ' + (s.keys || []).join(', ') + (s.lastUpdated ? ' · updated ' + s.lastUpdated : ''))
    : 'No state file yet — organ installed, awaiting first run.';
})();
SCRIPTEOF
)
FRAG_TMP="$(mktemp -d)"; trap 'rm -rf "$FRAG_TMP"' EXIT
printf '%s' "$HTML" > "$FRAG_TMP/html"; printf '%s' "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "hypothalamus" --argjson order 72 --arg label "Homeostasis" --arg icon "🌡️" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/hypothalamus.json"
bash "$WORKSPACE/core/dashboard/dashboard-builder.sh" --focus hypothalamus
