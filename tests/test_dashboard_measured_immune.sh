#!/usr/bin/env bash
# test_dashboard_measured_immune.sh — measured station: dashboard fragment
# placeholders/staleness station immune cells per organ (1 yellow-green,
# 2 orange, 3 red/jam), patrol carries the verdict, dashboard-refresh
# fails loud (nonzero + stderr) on placeholders and passes when measured.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCR="$ROOT/skills/immune-system-memory/scripts"
CHECK="$SCR/dashboard-measured-check.py"
pass=0; fail=0
ok(){ if [ "$1" -eq 0 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $2"; fi; }
TMP=$(mktemp -d); trap 'case "$TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$TMP";; *) echo "REFUSING rm -rf outside /tmp: $TMP" >&2;; esac' EXIT
mkdir -p "$TMP/memory/dashboard-fragments"
NOW=$(date +%s)
iso(){ date -u -d "@$1" +%Y-%m-%dT%H:%M:%SZ; }
frag(){ # id data-json [mtime-epoch]
  python3 - "$TMP/memory/dashboard-fragments/$1.json" "$1" "$2" <<'PY'
import json,sys
json.dump({"id":sys.argv[2],"order":1,"label":sys.argv[2],"icon":"x",
           "html":"<div>x</div>","script":"void 0","data":json.loads(sys.argv[3])},
          open(sys.argv[1],"w"))
PY
  [ -n "${3:-}" ] && touch -d "@$3" "$TMP/memory/dashboard-fragments/$1.json"
  return 0
}
scan(){ BRAIN_WORKSPACE="$TMP" python3 "$CHECK" --now "$NOW" --expected "" "$@"; }

# 1. Clean measured fragment: int 0 counts, empty list, false bool, and
#    prose containing "never" are measured data, not placeholders.
frag amygdala "{\"installed\":true,\"failed\":0,\"queue\":0,\"loadReduction\":false,\"tags\":[],\"note\":\"never smoothed\",\"valence\":0.14,\"lastUpdated\":\"$(iso $NOW)\",\"lastConsultedAt\":\"$(iso $NOW)\"}"
out=$(scan); rc=$?; [ $rc -eq 0 ]; ok $? "clean-fragment-passes ($out)"

# 2. Every placeholder kind is caught, one verdict line for the organ.
for spec in \
  '"lastConsultedAt":"never"' \
  '"band":"default"' \
  '"band":"unmeasured"' \
  '"band":"—"' \
  '"band":"?"' \
  '"predictionError":null' \
  '"latestProposal":""' \
  '"load":"0.00"' \
  '"load":0.0' \
  '"hasState":false' \
  '"installed":false' ; do
  frag amygdala "{\"installed\":true,$spec,\"lastUpdated\":\"$(iso $NOW)\"}"
  # installed:false case duplicates the key; JSON last-wins keeps it false.
  out=$(scan); rc=$?
  [ $rc -eq 1 ] && echo "$out" | grep -q "PLACEHOLDER dashboard fragment amygdala"; ok $? "placeholder-caught $spec"
done

# 3. Stale data-as-of (>15min) and stale fragment file both jam, even with
#    otherwise measured values; missing as-of is unmeasured.
frag amygdala "{\"installed\":true,\"valence\":0.14,\"lastUpdated\":\"$(iso $((NOW-901)))\"}"
out=$(scan); [ $? -eq 1 ] && echo "$out" | grep -q "stale-parameter"; ok $? "stale-asof-901s"
frag amygdala "{\"installed\":true,\"valence\":0.14,\"lastUpdated\":\"$(iso $((NOW-900)))\"}"
scan >/dev/null; ok $? "asof-exactly-900s-passes"
frag amygdala "{\"installed\":true,\"valence\":0.14,\"lastUpdated\":\"$(iso $NOW)\"}" $((NOW-901))
out=$(scan); [ $? -eq 1 ] && echo "$out" | grep -q "stale-fragment"; ok $? "stale-fragment-file"
frag amygdala '{"installed":true,"valence":0.14}'
out=$(scan); [ $? -eq 1 ] && echo "$out" | grep -q "unmeasured-no-asof"; ok $? "missing-asof"
echo 'not json' > "$TMP/memory/dashboard-fragments/amygdala.json"
out=$(scan); [ $? -eq 1 ] && echo "$out" | grep -q "malformed"; ok $? "malformed-json"
rm "$TMP/memory/dashboard-fragments/amygdala.json"
out=$(BRAIN_WORKSPACE="$TMP" python3 "$CHECK" --now "$NOW" --expected amygdala); rc=$?
[ $rc -eq 1 ] && echo "$out" | grep -q "unmeasured-no-fragments"; ok $? "no-fragments-at-all"
frag amygdala "{\"installed\":true,\"valence\":0.14,\"lastUpdated\":\"$(iso $NOW)\"}"
out=$(BRAIN_WORKSPACE="$TMP" python3 "$CHECK" --now "$NOW" --expected amygdala,thalamus); rc=$?
[ $rc -eq 1 ] && echo "$out" | grep -q "dashboard fragment thalamus.*missing-fragment"; ok $? "missing-expected-fragment"
# json format is machine-readable
frag amygdala "{\"installed\":true,\"lastConsultedAt\":\"never\",\"lastUpdated\":\"$(iso $NOW)\"}"
BRAIN_WORKSPACE="$TMP" python3 "$CHECK" --now "$NOW" --expected "" --format json \
  | python3 -c "import json,sys;d=json.load(sys.stdin);assert d['violating']==1 and d['fragments'][0]['violations'][0]['kind']=='placeholder-never'"; ok $? "json-format"

# 4. Station accumulation + escalation: patrol-format verdicts feed
#    stations-update; 1 cycle yellow-green, 2 orange, 3 red/jam; a clean
#    measured fragment releases the station and clears the jam.
rm -f "$TMP/memory/immune-stations.json" "$TMP/memory/immune-jam.json" "$TMP/memory/immune-patrol.log"
cycle(){ # n
  { echo "## Immune patrol — cycle $1"
    BRAIN_WORKSPACE="$TMP" python3 "$CHECK" --now "$NOW" --expected "" --format patrol
  } >> "$TMP/memory/immune-patrol.log"
  BRAIN_WORKSPACE="$TMP" python3 "$SCR/immune-stations-update.py" >/dev/null 2>&1
}
cycle 1
python3 -c "
import json; d=json.load(open('$TMP/memory/immune-stations.json'))
assert d['organCells']=={'amygdala':1}, d
assert d['escalation']['name']=='yellow-green' and not d['escalation']['blocked']
assert d['stations'][0]['aspect']=='dashboard fragment amygdala'
assert 'measured dashboard fragment' in d['stations'][0]['bar']"; ok $? "cycle1-yellow-green"
cycle 2
python3 -c "
import json; d=json.load(open('$TMP/memory/immune-stations.json'))
assert d['organCells']=={'amygdala':2} and d['escalation']['name']=='orange' and d['escalation']['annoying']"; ok $? "cycle2-orange"
cycle 3
python3 -c "
import json; d=json.load(open('$TMP/memory/immune-stations.json')); j=json.load(open('$TMP/memory/immune-jam.json'))
assert d['organCells']=={'amygdala':3} and d['escalation']['name']=='red' and d['escalation']['blocked']
assert j['jammed'] and j['organs'][0]['organ']=='amygdala' and j['organs'][0]['cells']==3"; ok $? "cycle3-red-jam"
frag amygdala "{\"installed\":true,\"valence\":0.14,\"lastUpdated\":\"$(iso $NOW)\",\"lastConsultedAt\":\"$(iso $NOW)\"}"
cycle 4
python3 -c "
import json; d=json.load(open('$TMP/memory/immune-stations.json')); j=json.load(open('$TMP/memory/immune-jam.json'))
assert d['organCells']=={} and d['escalation']['level']==0 and not j['jammed']"; ok $? "repaired-clears-jam"

# 5. Patrol integration: the real patrol emits the fragment WARNING aspect.
frag amygdala "{\"installed\":true,\"lastConsultedAt\":\"never\",\"lastUpdated\":\"$(iso $(date +%s))\"}"
out=$(BRAIN_WORKSPACE="$TMP" bash "$SCR/immune-patrol.sh" 2>&1); rc=$?
[ $rc -eq 1 ] && echo "$out" | grep -q "^- dashboard fragment amygdala:.*WARNING"; ok $? "patrol-carries-fragment-warning"

# 6. dashboard-refresh fails loud: placeholder fragment -> nonzero + stderr
#    naming the organ; measured fragment -> zero. Fixture workspace with a
#    generator + builder stub; scanner resolves from the refresh tree.
WS2="$TMP/ws2"; mkdir -p "$WS2/skills/fake-memory/scripts" "$WS2/core/dashboard" "$WS2/memory/dashboard-fragments"
cat > "$WS2/core/dashboard/dashboard-builder.sh" <<'EOS'
#!/bin/bash
echo built > "$WORKSPACE/brain-dashboard.html"
EOS
cat > "$WS2/skills/fake-memory/scripts/generate-dashboard.sh" <<'EOS'
#!/bin/bash
mkdir -p "$WORKSPACE/memory/dashboard-fragments"
python3 - "$WORKSPACE/memory/dashboard-fragments/amygdala.json" <<'PY'
import json,os,sys
from datetime import datetime,timezone
now=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
data={"installed":True,"valence":0.14,"lastUpdated":now,
      "lastConsultedAt": os.environ.get("FAKE_CONSULTED", now)}
json.dump({"id":"amygdala","order":1,"label":"a","icon":"x","html":"<div/>",
           "script":"void 0","data":data}, open(sys.argv[1],"w"))
PY
EOS
chmod +x "$WS2/skills/fake-memory/scripts/generate-dashboard.sh" "$WS2/core/dashboard/dashboard-builder.sh"
err=$(FAKE_CONSULTED=never BRAIN_WORKSPACE="$WS2" bash "$ROOT/skills/verification-memory/scripts/dashboard-refresh.sh" 2>&1 >/dev/null); rc=$?
[ $rc -ne 0 ] && echo "$err" | grep -q "PLACEHOLDER dashboard fragment amygdala" && echo "$err" | grep -q "FAILED LOUD"; ok $? "refresh-fails-loud-placeholder (rc=$rc)"
[ -f "$WS2/brain-dashboard.html" ]; ok $? "refresh-still-publishes-page"
BRAIN_WORKSPACE="$WS2" bash "$ROOT/skills/verification-memory/scripts/dashboard-refresh.sh" >/dev/null 2>&1; ok $? "refresh-passes-when-measured"

echo "dashboard-measured-immune: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
