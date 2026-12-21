#!/usr/bin/env bash
# Exercise the proposed rider in a disposable tree. Other pulse riders are inert.
set -euo pipefail
root=$(cd "$(dirname "$0")/../../.." && pwd -P)
tmp=$(mktemp -d /tmp/rev6-pulse.XXXXXXXX)
[[ $tmp == /tmp/rev6-pulse.* && -d $tmp ]] || exit 1
trap 'rm -rf -- "$tmp"' EXIT
tree="$tmp/work"
mkdir -p "$tree/skills/heartbeat-memory/scripts" "$tree/skills/turn-boundary/scripts" \
  "$tmp/shims" "$tmp/home" "$tmp/work/memory"
cp "$root/skills/heartbeat-memory/scripts/helm-pulse.sh" "$tree/skills/heartbeat-memory/scripts/"
cp "$root/skills/turn-boundary/scripts/turn_adjudicator.py" \
  "$root/skills/turn-boundary/scripts/turn_packet.py" \
  "$root/skills/turn-boundary/scripts/banned_refrains.json" "$tree/skills/turn-boundary/scripts/"
touch "$tree/skills/heartbeat-memory/scripts/generate-dashboard.sh" \
  "$tree/skills/heartbeat-memory/scripts/dashboard-builder.sh"
cp -R "$root/skills/turn-boundary/tests/fixtures/turns" "$tmp/work/memory/conversation-turns"
pulse="$tree/skills/heartbeat-memory/scripts/helm-pulse.sh"
original=$(sha256sum "$pulse" | cut -d' ' -f1)
apply_rider() {
  git -c core.autocrlf=false -c core.eol=lf -C "$tree" apply "$@" \
    "$root/skills/turn-boundary/helm-pulse-rider.patch"
}
apply_rider --check
apply_rider

real_timeout=$(command -v timeout)
if [[ $(uname -s) == MINGW* || $(uname -s) == MSYS* ]]; then
  real_python=$(command -v python)
else
  real_python=$(command -v python3)
fi
cat > "$tmp/shims/timeout" <<'EOF'
#!/bin/bash
printf 'timeout|%s|%s\n' "$1" "${3##*/}" >> "$PULSE_TRACE"
exec "$PULSE_TIMEOUT" "$@"
EOF
cat > "$tmp/shims/python3" <<'EOF'
#!/bin/bash
name=${1##*/}
printf 'python|%s|%s|%s\n' "$name" "${2-}" "${3-}" >> "$PULSE_TRACE"
case "$name" in
  turn_adjudicator.py|turn_packet.py)
    if [[ ${PULSE_FAIL:-} == "${name%.py}" ]]; then exit 124; fi
    exec "$PULSE_PYTHON" "$@";;
  *) exit 0;;
esac
EOF
cat > "$tmp/shims/bash" <<'EOF'
#!/bin/bash
printf 'bash|%s\n' "${1##*/}" >> "$PULSE_TRACE"
exit 0
EOF
# Windows Git Bash lacks flock. This fixture only checks sequential rider behavior.
if ! command -v flock >/dev/null; then
  printf '#!/bin/sh\nexit 0\n' > "$tmp/shims/flock"
fi
chmod +x "$tmp/shims/"*
trace="$tmp/trace"
run_pulse() {
  "$real_timeout" 30 env -i PATH="$tmp/shims:/usr/bin:/bin" HOME="$tmp/home" \
    WORKSPACE="$tmp/work" PULSE_TRACE="$trace" PULSE_TIMEOUT="$real_timeout" \
    PULSE_PYTHON="$real_python" PULSE_FAIL="${1:-}" "$BASH" "$pulse" >/dev/null
}
run_pulse
ledger="$tmp/work/memory/turn-adjudication-ledger.jsonl"
packet="$tmp/work/memory/turn-packet.json"
if [[ ! -s $ledger || ! -s $packet ]]; then
  cat "$trace" "$tmp/work/memory/turn-boundary.log" 2>/dev/null >&2 || true
  exit 1
fi
[[ -s $ledger && -s $packet ]]
[[ $(wc -l < "$ledger") -eq 6 ]]
grep -F "python|turn_adjudicator.py|--workspace|$tmp/work" "$trace" >/dev/null
grep -F "python|turn_packet.py|--workspace|$tmp/work" "$trace" >/dev/null
grep -F 'timeout|30|turn_adjudicator.py' "$trace" >/dev/null
grep -F 'timeout|30|turn_packet.py' "$trace" >/dev/null
adjudicator_line=$(grep -n 'python|turn_adjudicator.py|' "$trace" | head -1 | cut -d: -f1)
packet_line=$(grep -n 'python|turn_packet.py|' "$trace" | head -1 | cut -d: -f1)
telemetry_line=$(grep -n 'bash|generate-dashboard.sh' "$trace" | head -1 | cut -d: -f1)
[[ $adjudicator_line -lt $packet_line && $packet_line -lt $telemetry_line ]]
before=$(sha256sum "$ledger" | cut -d' ' -f1)
run_pulse
[[ $(sha256sum "$ledger" | cut -d' ' -f1) == "$before" ]]
printf '{partial' >> "$ledger"
partial=$(sha256sum "$ledger" | cut -d' ' -f1)
run_pulse
[[ $(sha256sum "$ledger" | cut -d' ' -f1) == "$partial" ]]
grep -F 'turn_adjudicator rc=1' "$tmp/work/memory/turn-boundary.log" >/dev/null
run_pulse turn_packet
grep -F 'turn_packet rc=124' "$tmp/work/memory/turn-boundary.log" >/dev/null
apply_rider --reverse --check
apply_rider --reverse
if [[ $(sha256sum "$pulse" | cut -d' ' -f1) != "$original" ]]; then
  diff -u "$root/skills/heartbeat-memory/scripts/helm-pulse.sh" "$pulse" >&2 || true
  exit 1
fi
echo 'Pulse rider ordering, duplicate, partial ledger, timeout and restoration passed'
