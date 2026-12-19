#!/bin/bash
# generate-dashboard.sh — Clearance organ dashboard fragment (23-organ roster).
# Reads ONLY its own state file; fragment always written so the tab appears
# even before state exists (honest "no state yet", never fake zeros as data).
set -euo pipefail
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
[[ $# -eq 0 ]] || { echo "generate-dashboard.sh: unknown argument '$1'" >&2; exit 2; }
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
STATE_FILE="$WORKSPACE/memory/glymphatic-state.json"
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
        skip = {"version","lastUpdated","lastConsultedAt","note","batch"}
        metrics = []
        def add(label, v):
            if isinstance(v, bool):
                metrics.append({"label": label, "value": "yes" if v else "no"})
            elif isinstance(v, (int, float)):
                metrics.append({"label": label, "value": v})
            elif isinstance(v, str) and 0 < len(v) <= 24 and "T" not in v:
                metrics.append({"label": label, "value": v})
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
        data["metrics"] = uniq[:12]
        data["lastUpdated"] = str(d.get("lastUpdated") or d.get("lastBoundAt") or d.get("lastRun") or "")
        data["lastConsultedAt"] = d.get("lastConsultedAt") or ""
        from datetime import datetime, timezone
        data["measuredAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        data["source"] = "memory/" + os.path.basename(path)
except Exception:
    pass
try:
    ledger = os.path.join(os.path.dirname(path), "clearance-ledger.jsonl")
    n = sum(1 for line in open(ledger) if line.strip())
    data.setdefault("metrics", []).append({"label": "clearanceLedgerEntries", "value": n})
    data["source"] += " + memory/clearance-ledger.jsonl"
except Exception:
    pass
print(json.dumps(data))
PYEOF
)
HTML=$(cat << 'HTMLEOF'
        <div class="card"><div class="card-title">Clearance</div>
        <div class="stats">
          <div class="stat"><div class="stat-val-sm" id="glymphaticState">—</div><div class="stat-label">State</div></div>
          <div class="stat"><div class="stat-val-sm" id="glymphaticUpdated">—</div><div class="stat-label">Updated</div></div>
        </div>
        <div class="stats" id="glymphaticMetrics"></div><div id="glymphaticDetail" class="list-sub"></div></div>
HTMLEOF
)
SCRIPT=$(cat << 'SCRIPTEOF'
(function () {
  const s = state.glymphatic || {};
  const st = document.getElementById('glymphaticState');
  if (st) st.textContent = s.hasState ? 'live' : 'no state yet';
  const k = document.getElementById('glymphaticUpdated');
  if (k) k.textContent = s.lastUpdated ? s.lastUpdated.slice(11, 19) + ' UTC' : '—';
  const grid = document.getElementById('glymphaticMetrics');
  if (grid) grid.innerHTML = (s.metrics || []).map(function (m) {
    const label = String(m.label).replace(/([a-z])([A-Z])/g, '$1 $2').replace(/_/g, ' ');
    const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    return '<div class="stat"><div class="stat-val-sm">' + esc(m.value) + '</div><div class="stat-label">' + esc(label) + '</div></div>';
  }).join('') || '<div class="list-sub">No metrics in state yet.</div>';
  const d = document.getElementById('glymphaticDetail');
  if (d) d.textContent = s.hasState
    ? ('updated ' + (s.lastUpdated || 'unknown') + ' · consulted ' + (s.lastConsultedAt || 'not yet') + ' · measured ' + (s.measuredAt || '—'))
    : 'No state file yet — organ installed, awaiting first run.';
})();
SCRIPTEOF
)
FRAG_TMP="$(mktemp -d)"; trap 'rm -rf "$FRAG_TMP"' EXIT
printf '%s' "$HTML" > "$FRAG_TMP/html"; printf '%s' "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "glymphatic" --argjson order 90 --arg label "Clearance" --arg icon "🌊" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id, order:$order, label:$label, icon:$icon, html:$html, script:$script, data:$data}' \
  > "$FRAGMENTS_DIR/glymphatic.json"
bash "$WORKSPACE/core/dashboard/dashboard-builder.sh" --focus glymphatic
