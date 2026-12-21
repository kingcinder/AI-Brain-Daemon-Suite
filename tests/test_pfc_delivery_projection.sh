#!/usr/bin/env bash
# Exercise the registered PFC receiver and its downstream decision reader.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d /tmp/rev6-pfc.XXXXXXXX)
[[ $tmp == /tmp/rev6-pfc.* && -d $tmp ]] || exit 1
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/work/memory" "$tmp/home" "$tmp/bin"
if [[ $(uname -s) == MINGW* || $(uname -s) == MSYS* ]]; then
  printf '#!/usr/bin/env bash\nexec %q "$@"\n' "$(command -v python)" > "$tmp/bin/python3"
  # Sequential fixture only. Windows does not establish flock behavior.
  printf '#!/bin/sh\nexit 0\n' > "$tmp/bin/flock"
  chmod +x "$tmp/bin/"*
  export PATH="$tmp/bin:$PATH"
fi
printf '{"goals":[],"inhibitions":[],"decisionLog":[]}\n' > "$tmp/work/memory/pfc-state.json"
run_fixture() {
  env -i PATH="$PATH" HOME="$tmp/home" WORKSPACE="$tmp/work" \
    BRAIN_WORKSPACE="$tmp/work" OPENCLAW_WORKSPACE="$tmp/work" \
    TMPDIR="$tmp" PFC_SEMANTIC_MATCHING=off PYTHONUTF8=1 "$@"
}
receiver="$root/skills/prefrontal-cortex-memory/scripts/note-uncertainty.sh"
reader="$root/skills/prefrontal-cortex-memory/scripts/decide.sh"
options='[{"id":"work","label":"work","weight":1.0}]'
run_fixture bash "$receiver" --value 0.1 > "$tmp/receiver-low"
run_fixture bash "$reader" --context fixture --options "$options" > "$tmp/low.json"
run_fixture bash "$receiver" --value 0.9 > "$tmp/receiver-high"
run_fixture bash "$reader" --context fixture --options "$options" > "$tmp/high.json"
low=$(jq -er '.scores.work' "$tmp/low.json")
high=$(jq -er '.scores.work' "$tmp/high.json")
awk -v low="$low" -v high="$high" 'BEGIN { exit !(high < low && high >= 0.7 * low - 0.001) }'
jq -e '.interoceptiveDiscrepancy == 0.9' "$tmp/work/memory/pfc-uncertainty.json" >/dev/null
echo 'PFC receiver and downstream bounded score response passed'
