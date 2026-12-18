#!/usr/bin/env bash
# Restore only Atlas's approved traverse-only access on the two private path
# ancestors, then verify the approved workspace state file as Atlas.
set -u

HATCH_HOME_ROOT="${HATCH_HOME_ROOT:-/home/hatch}"
ATLAS_USER_NAME="${ATLAS_USER_NAME:-atlas}"
ATLAS_STATE_FILE="${ATLAS_STATE_FILE:-$HATCH_HOME_ROOT/.atlas-brain/workspace/WOMB_STATE.md}"
JB_ROOT="${JB_ROOT:-$HATCH_HOME_ROOT/.atlas-brain}"

fail() {
    printf 'atlas-home-traverse-guard: %s\n' "$1" >&2
    exit 1
}

# Safe PATH: system dirs first (runuser lives in /usr/sbin on Debian/
# Ubuntu); user-writable pkg-root only supplements, never shadows.
# ATLAS_TRAVERSE_GUARD_BIN_DIR is a test-only override so fixtures can
# fake id/runuser/setfacl without depending on the caller's PATH; the
# production keepalive caller never sets it (the env vars above are
# already trusted the same way). Set before any tool lookup so a
# caller-supplied PATH cannot shadow system tools.
PATH="${ATLAS_TRAVERSE_GUARD_BIN_DIR:+$ATLAS_TRAVERSE_GUARD_BIN_DIR:}/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:$JB_ROOT/pkg-root/usr/bin"
export PATH

[ "$(id -u)" = 0 ] || fail "must_run_as_root"
id "$ATLAS_USER_NAME" >/dev/null 2>&1 || fail "atlas_user_missing"
[ -d "$HATCH_HOME_ROOT" ] || fail "hatch_home_missing"
[ -d "$HATCH_HOME_ROOT/.atlas-brain" ] || fail "atlas_brain_home_missing"
[ -f "$ATLAS_STATE_FILE" ] || fail "workspace_state_missing"

# No dpkg install fallback (C7): runuser/setfacl must come from the
# platform image. Absence fails closed with a named reason instead of
# surfacing later as a cryptic ACL-restore failure.
command -v runuser >/dev/null 2>&1 || fail "runuser_missing_provision_util_linux_in_image"
command -v setfacl >/dev/null 2>&1 || fail "setfacl_missing_provision_acl_package_in_image"

repairs=""
for path in "$HATCH_HOME_ROOT" "$HATCH_HOME_ROOT/.atlas-brain"; do
    if ! runuser -u "$ATLAS_USER_NAME" -- test -x "$path"; then
        setfacl -m "u:$ATLAS_USER_NAME:--x" "$path" || fail "traverse_acl_restore_failed:$path"
        runuser -u "$ATLAS_USER_NAME" -- test -x "$path" || fail "traverse_acl_verify_failed:$path"
        repairs="$repairs $path"
    fi
done

runuser -u "$ATLAS_USER_NAME" -- test -r "$ATLAS_STATE_FILE" || fail "workspace_state_read_failed"
if [ -n "$repairs" ]; then
    printf 'restored-traverse-only:%s\n' "${repairs# }"
else
    printf 'healthy:traverse-only-and-state-readable\n'
fi
