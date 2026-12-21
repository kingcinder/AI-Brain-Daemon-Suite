#!/usr/bin/env bash
# Compare the ordinary context loader with a minimal valid synthetic index.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d /tmp/rev6-context.XXXXXXXX)
[[ $tmp == /tmp/rev6-context.* && -d $tmp ]] || exit 1
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/full/memory" "$tmp/minimal/memory" "$tmp/absent/memory" "$tmp/home"
if [[ $(uname -s) == MINGW* || $(uname -s) == MSYS* ]]; then
  mkdir -p "$tmp/bin"
  printf '#!/usr/bin/env bash\nexec %q "$@"\n' "$(command -v python)" > "$tmp/bin/python3"
  chmod +x "$tmp/bin/python3"
  export PATH="$tmp/bin:$PATH"
fi
cat > "$tmp/full/memory/index.json" <<'JSON'
{"version":1,"memories":[{"id":"m1","content":"Synthetic core memory.","importance":0.8,"domain":"user","well_refs":[{"seq":1,"hash":"fixture"}],"interpretationHistory":[],"audit_note":"private fixture marker"},{"id":"m2","content":"Below threshold.","importance":0.2,"domain":"self"}]}
JSON
cat > "$tmp/minimal/memory/index.json" <<'JSON'
{"version":1,"memories":[{"id":"m1","content":"Synthetic core memory.","importance":0.8,"domain":"user"},{"id":"m2","content":"Below threshold.","importance":0.2,"domain":"self"}]}
JSON
printf 'private fixture marker\n' > "$tmp/full/memory/audit-history.txt"
load_fixture() {
  env -i PATH="$PATH" HOME="$tmp/home" WORKSPACE="$tmp/$1" \
    BRAIN_WORKSPACE="$tmp/$1" OPENCLAW_WORKSPACE="$tmp/$1" \
    PYTHONUTF8=1 bash "$root/skills/hippocampus-memory/scripts/load-core.sh" 2>"$tmp/$1.err"
}
load_fixture full > "$tmp/full.out"
load_fixture minimal > "$tmp/minimal.out"
cmp "$tmp/full.out" "$tmp/minimal.out"
grep -F 'Synthetic core memory.' "$tmp/minimal.out" >/dev/null
if grep -E 'private fixture marker|Below threshold|well_refs|interpretationHistory' "$tmp/full.out"; then exit 1; fi
load_fixture absent > "$tmp/absent.out"
grep -F 'No hippocampus index found' "$tmp/absent.out" >/dev/null
echo 'Core context projection and missing-index behavior passed'
