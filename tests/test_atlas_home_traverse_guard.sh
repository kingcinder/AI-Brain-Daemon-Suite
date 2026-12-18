#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
GUARD="$ROOT/bin/atlas-home-traverse-guard.sh"
TMP="$(mktemp -d)"
trap 'case "$TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$TMP";; *) echo "REFUSING rm -rf outside /tmp: $TMP" >&2;; esac' EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }
pass() { echo "PASS: $*"; }

fake_bin="$TMP/fake-bin"
mkdir -p "$fake_bin"
cat > "$fake_bin/id" <<'SH'
#!/bin/sh
if [ "${1:-}" = -u ]; then echo 0; fi
exit 0
SH
cat > "$fake_bin/runuser" <<'SH'
#!/bin/sh
[ "${1:-}" = -u ] || exit 2
shift 2
[ "${1:-}" = -- ] || exit 2
shift
[ "${1:-}" = test ] || exit 2
target="$3"
grep -Fxq -- "$target" "$ALLOW_FILE"
SH
cat > "$fake_bin/setfacl" <<'SH'
#!/bin/sh
[ "${1:-}" = -m ] || exit 2
[ "${2:-}" = u:atlas:--x ] || exit 2
printf '%s\n' "$3" >> "$ACL_LOG"
printf '%s\n' "$3" >> "$ALLOW_FILE"
SH
chmod +x "$fake_bin"/*

home="$TMP/home/hatch"
brain="$home/.atlas-brain"
workspace="$brain/workspace"
state="$workspace/WOMB_STATE.md"
mkdir -p "$workspace" "$brain/pkg-cache"
printf 'fixture\n' > "$state"
allow_file="$TMP/allowed-paths"
acl_log="$TMP/setfacl.log"
touch "$allow_file"

run_guard() {
    # The guard pins a safe PATH (C7), so fakes are injected via its
    # test-only bin-dir override, not the caller's PATH.
    env ATLAS_TRAVERSE_GUARD_BIN_DIR="$fake_bin" \
        ALLOW_FILE="$allow_file" ACL_LOG="$acl_log" \
        HATCH_HOME_ROOT="$home" ATLAS_USER_NAME=atlas \
        ATLAS_STATE_FILE="$state" JB_ROOT="$brain" bash "$GUARD"
}

# Lost home traversal gets the one approved named entry; workspace stays read-only.
printf '%s\n%s\n' "$brain" "$state" > "$allow_file"
output="$(run_guard)" || fail "home traversal repair failed"
[[ "$output" == restored-traverse-only:* ]] || fail "repair result missing: $output"
[[ "$(cat "$acl_log")" == "$home" ]] || fail "guard changed more than home traversal"
! grep -Fxq -- "$state" "$acl_log" || fail "guard widened workspace file access"
pass "repairs only missing home traverse"

# A failed state read is visible; the guard must not widen the workspace ACL.
printf '%s\n%s\n' "$home" "$brain" > "$allow_file"
: > "$acl_log"
if output="$(run_guard 2>&1)"; then fail "unreadable state file passed"; fi
[[ "$output" == *workspace_state_read_failed* ]] || fail "wrong denial: $output"
[[ ! -s "$acl_log" ]] || fail "guard modified ACL below approved ancestors"
pass "fails closed without widening workspace access"

# Healthy access is idempotent and leaves ACLs untouched.
printf '%s\n%s\n%s\n' "$home" "$brain" "$state" > "$allow_file"
: > "$acl_log"
output="$(run_guard)" || fail "healthy read path refused"
[[ "$output" == healthy:traverse-only-and-state-readable ]] || fail "unexpected healthy result: $output"
[[ ! -s "$acl_log" ]] || fail "healthy check changed ACLs"
pass "healthy check is idempotent"
