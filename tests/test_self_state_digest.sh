#!/bin/bash
# Unit test: self-state-digest.py renders the components registry from
# fixture state, with polarity following the fixture facts.
set -euo pipefail
TMP=$(mktemp -d)
trap 'case "$TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$TMP";; *) echo "REFUSING rm -rf outside /tmp: $TMP" >&2;; esac' EXIT
mkdir -p "$TMP/memory"
cat > "$TMP/memory/helm-health.json" <<EOF
{"epoch": 9999999999, "ts_utc": "fixture", "queue_depth": 0, "deadletter_count": 0}
EOF
cat > "$TMP/memory/immune-fix-queue.json" <<'EOF'
{"updated": "fixture", "queue": [{"aspect": "named emotions"}, {"aspect": "hippocampus"}]}
EOF
echo '{"jammed": false, "organs": []}' > "$TMP/memory/immune-jam.json"
echo '{"stations": []}' > "$TMP/memory/immune-stations.json"
cat > "$TMP/memory/acc-state.json" <<'EOF'
{"activePatterns": {"denied-own-system-state": {"count": 17, "mitigation": "read the report"}}}
EOF
SUITE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT_DIR="$SUITE_ROOT/skills/heartbeat-memory"
WORKSPACE="$TMP" python3 "$SCRIPT_DIR/scripts/self-state-digest.py" >/dev/null || {
  echo "FAIL: digest script exited nonzero"; exit 1; }
python3 - "$TMP" <<'PY'
import json, sys
d = json.load(open(sys.argv[1] + "/memory/self-state-digest.json"))
c = d["components"]["immune queue"]
assert c["polarity"] == "nonempty", c
assert "named emotions" in c["fact"], c
assert d["components"]["keeper"]["polarity"] == "ok", d["components"]["keeper"]
assert d["components"]["immune jam"]["polarity"] == "clear"
assert any("denied-own-system-state" in t for t in d["topAccPatterns"])
print("PASS: digest renders registry with fixture-true polarity")
PY
[ -f "$TMP/memory/self-state-digest.md" ] || { echo "FAIL: no .md rendered"; exit 1; }
