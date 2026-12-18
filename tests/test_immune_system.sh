#!/usr/bin/env bash
# test_immune_system.sh — immune organ: manifest, filter fail-closed, stations/jam, face.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCR="$ROOT/skills/immune-system-memory/scripts"
pass=0; fail=0
ok(){ if [ "$1" -eq 0 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $2"; fi; }
bash "$ROOT/core/schema/validate-manifest.sh" "$ROOT/skills/immune-system-memory/capability-manifest.json" >/dev/null; ok $? manifest-valid
python3 -m py_compile "$SCR"/*.py; ok $? py-compile
bash -n "$SCR/immune-patrol.sh"; ok $? patrol-syntax
TMP=$(mktemp -d); trap 'case "$TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$TMP";; *) echo "REFUSING rm -rf outside /tmp: $TMP" >&2;; esac' EXIT
mkdir -p "$TMP/memory"
# filter: missing pending fail-closed rc2
BRAIN_WORKSPACE="$TMP" python3 "$SCR/filter-pending.py" 2>/dev/null; [ $? -eq 2 ]; ok $? filter-missing-failclosed
echo 'not json' > "$TMP/memory/pending-memories.json"
BRAIN_WORKSPACE="$TMP" python3 "$SCR/filter-pending.py" 2>/dev/null; [ $? -eq 2 ]; ok $? filter-corrupt-failclosed
cat > "$TMP/memory/pending-memories.json" <<'JSON'
{"pending":[{"role":"user","raw_text":"I said hello to you"},{"role":"user","raw_text":"step instructions: return zero or more items"},42,{"raw_text":123}]}
JSON
out=$(BRAIN_WORKSPACE="$TMP" python3 "$SCR/filter-pending.py"); echo "$out" | grep -q "clean=1 .*quarantine=3"; ok $? "filter-classify ($out)"
# stations: no patrol rc2; jam at 3 cells one organ
BRAIN_WORKSPACE="$TMP" python3 "$SCR/immune-stations-update.py" 2>/dev/null; [ $? -eq 2 ]; ok $? stations-no-patrol-failclosed
printf '## Immune patrol — t\n- organ womb: MISSING — WARNING\n- organ womb2: x\nVERDICT: WARNINGS\n' > "$TMP/memory/immune-patrol.log"
for i in 1 2 3; do printf '## Immune patrol — t%s\n- organ womb: MISSING age=%s — WARNING\n' "$i" "$i" >> "$TMP/memory/immune-patrol.log"; BRAIN_WORKSPACE="$TMP" python3 "$SCR/immune-stations-update.py" >/dev/null; done
python3 -c "import json;d=json.load(open('$TMP/memory/immune-jam.json'));assert d['jammed'] and d['organs'][0]['cells']>=3"; ok $? jam-at-3
# face write renders jam, atomic
BRAIN_WORKSPACE="$TMP" python3 "$SCR/immune-face-write.py" >/dev/null && grep -q "IMMUNE JAM" "$TMP/IMMUNE_STATE.md"; ok $? face-jam
# escalation levels + envelope block/annoy + gate penalty
python3 -c "
import sys;sys.path.insert(0,'$SCR')
import immune_escalation as e
assert e.describe(1)['name']=='yellow-green' and e.describe(1)['color']=='#a3e635'
assert e.describe(2)['name']=='orange' and e.describe(2)['annoying']
assert e.describe(3)['name']=='red' and e.describe(5)['blocked']
"; ok $? escalation-levels
grep -q '"escalation"' "$TMP/memory/immune-jam.json"; ok $? jam-escalation-field
# red: envelope ingress blocks non-immune, allows immune-fix
mkdir -p "$TMP/memory"; printf '{"organCells":{"womb":3}}' > "$TMP/memory/immune-stations.json"
mk_env(){ python3 -c "import json,sys;print(json.dumps({'signal_id':sys.argv[1],'origin':'atlas','source_id':sys.argv[2],'ts':'2026-12-14T00:00:00Z','type':sys.argv[3],'urgency':'routine','destination':'brain-signals','provenance':{'evidence':['t']},'payload_ref':'x'}))" "$1" "$2" "$3"; }
mk_env red1 atlas atlas_output > "$TMP/env.json"
BRAIN_WORKSPACE="$TMP" python3 "$ROOT/core/gate/envelope.py" ingress "$TMP/env.json" >/dev/null 2>&1; [ $? -eq 5 ]; ok $? red-blocks-nonimmune
mk_env red2 immune-system-memory immune_repair > "$TMP/env.json"
# immune-fix passes escalation (may fail later on bus in tmp; must not be rc5)
BRAIN_WORKSPACE="$TMP" python3 "$ROOT/core/gate/envelope.py" ingress "$TMP/env.json" >/dev/null 2>&1; [ $? -ne 5 ]; ok $? red-allows-immune-fix
# substring smuggling no longer exempts: immune/repair/jam in payload_ref
# or type with a non-allowlisted source stays blocked at red
python3 -c "import json;print(json.dumps({'signal_id':'red3','origin':'external','source_id':'evil','ts':'2026-12-14T00:00:00Z','type':'immune_repair','urgency':'routine','destination':'brain-signals','provenance':{'evidence':['t']},'payload_ref':'immune/repair/jam'}))" > "$TMP/env.json"
BRAIN_WORKSPACE="$TMP" python3 "$ROOT/core/gate/envelope.py" ingress "$TMP/env.json" >/dev/null 2>&1; [ $? -eq 5 ]; ok $? red-blocks-substring-smuggle
# orange: annoying warnings on stderr, not blocked
printf '{"organCells":{"womb":2}}' > "$TMP/memory/immune-stations.json"; rm -f "$TMP/memory/immune-jam.json"
mk_env org1 atlas atlas_output > "$TMP/env.json"
err=$(BRAIN_WORKSPACE="$TMP" python3 "$ROOT/core/gate/envelope.py" ingress "$TMP/env.json" 2>&1 >/dev/null); echo "$err" | grep -c "IMMUNE ORANGE" | grep -q "^3$"; ok $? orange-annoying-x3
# dashboard colors/banner present in generator
grep -q "yellowgreen:'#a3e635'" "$SCR/generate-dashboard.sh" && grep -q "IMMUNE RED" "$SCR/generate-dashboard.sh" && grep -q "IMMUNE ORANGE" "$SCR/generate-dashboard.sh"; ok $? dashboard-escalation
grep -q "IMMUNE RED" "$ROOT/brain-daemon.sh" && grep -q "PAUSED until immune repair" "$ROOT/brain-daemon.sh"; ok $? daemon-red-pause
grep -q "IMMUNE ORANGE" "$ROOT/skills/thalamus-memory/scripts/gate.sh"; ok $? gate-orange-penalty
echo "immune: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
