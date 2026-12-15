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
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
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
echo "immune: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
