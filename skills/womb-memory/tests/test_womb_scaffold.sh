#!/bin/bash
# Womb scaffold test — Task 2, Step 1 assertions, in order:
# 1. skills/womb-memory/SKILL.md exists and its frontmatter name == "womb-memory"
# 2. capability-manifest.json parses, .module == "womb-memory", .schema == 1,
#    first output target == "memory/womb-state.json"
# 3. memory/womb-state.json parses and has all seven top-level keys
# 4. read-state.sh exits 0 and advances lastConsultedAt;
#    lastUpdated is byte-identical before/after the read
# 5. sync-state.sh exits 0 and WOMB_STATE.md contains "Last round:",
#    "Last consulted:", "## Lifetime totals", "## Last round"
set -eu
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WS="$(mktemp -d)"
trap 'case "$WS" in /tmp/*|/private/tmp/*) rm -rf -- "$WS";; *) echo "REFUSING rm -rf outside /tmp: $WS" >&2;; esac' EXIT
export WORKSPACE="$WS"
STATE="$WS/memory/womb-state.json"
FACE="$WS/WOMB_STATE.md"
fail() { echo "FAIL: $1"; exit 1; }

mkdir -p "$WS/memory"
cat > "$STATE" <<'JSON'
{"version":"1.0","lastConsultedAt":null,"lastRound":{"round_id":"scaffold-fixture"},"lastRoundAt":null,"lastUpdated":null,"totals":{},"gestations":[]}
JSON
printf '%s\n' '# Womb State' > "$FACE"

# 1
[ -f "$SKILL_DIR/SKILL.md" ] || fail "assertion 1: SKILL.md missing"
grep -q '^name: womb-memory$' "$SKILL_DIR/SKILL.md" || fail "assertion 1: frontmatter name != womb-memory"

# 2
[ -f "$SKILL_DIR/capability-manifest.json" ] || fail "assertion 2: capability-manifest.json missing"
jq -e '.module == "womb-memory" and .schema == 1 and .outputs[0].target == "memory/womb-state.json"' \
  "$SKILL_DIR/capability-manifest.json" >/dev/null || fail "assertion 2: manifest module/schema/first-output mismatch"

# 3
[ -f "$STATE" ] || fail "assertion 3: memory/womb-state.json missing"
for k in lastConsultedAt lastRound lastRoundAt lastUpdated totals version gestations; do
  jq -e "has(\"$k\")" "$STATE" >/dev/null || fail "assertion 3: state missing key $k"
done

# 4
BEFORE_UPDATED=$(jq -r '.lastUpdated' "$STATE")
BEFORE_CONSULTED=$(jq -r '.lastConsultedAt // ""' "$STATE")
"$SKILL_DIR/scripts/read-state.sh" >/dev/null || fail "assertion 4: read-state.sh exit != 0"
AFTER_UPDATED=$(jq -r '.lastUpdated' "$STATE")
AFTER_CONSULTED=$(jq -r '.lastConsultedAt // ""' "$STATE")
[ "$BEFORE_UPDATED" = "$AFTER_UPDATED" ] || fail "assertion 4: read-state.sh changed lastUpdated"
[ -n "$AFTER_CONSULTED" ] && [ "$AFTER_CONSULTED" != "null" ] || fail "assertion 4: lastConsultedAt not stamped"
[ "$AFTER_CONSULTED" != "$BEFORE_CONSULTED" ] || fail "assertion 4: lastConsultedAt did not advance"

# 5
"$SKILL_DIR/scripts/sync-state.sh" >/dev/null || fail "assertion 5: sync-state.sh exit != 0"
for s in "Last round:" "Last consulted:" "## Lifetime totals" "## Last round"; do
  grep -qF "$s" "$FACE" || fail "assertion 5: WOMB_STATE.md missing '$s'"
done

echo "PASS: all five scaffold assertions"
