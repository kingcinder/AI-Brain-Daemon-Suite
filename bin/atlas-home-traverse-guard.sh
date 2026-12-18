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

[ "$(id -u)" = 0 ] || fail "must_run_as_root"
id "$ATLAS_USER_NAME" >/dev/null 2>&1 || fail "atlas_user_missing"
[ -d "$HATCH_HOME_ROOT" ] || fail "hatch_home_missing"
[ -d "$HATCH_HOME_ROOT/.atlas-brain" ] || fail "atlas_brain_home_missing"
[ -f "$ATLAS_STATE_FILE" ] || fail "workspace_state_missing"

PATH="$JB_ROOT/pkg-root/usr/bin:$PATH"
export PATH
if ! command -v setfacl >/dev/null 2>&1; then
    acl_deb="$(find "$JB_ROOT/pkg-cache" -maxdepth 1 -type f -name 'acl_*.deb' -print -quit 2>/dev/null || true)"
    [ -n "$acl_deb" ] || fail "setfacl_missing_and_acl_package_unavailable"
    command -v dpkg >/dev/null 2>&1 || fail "dpkg_missing_for_acl_reinstall"
    dpkg -i "$acl_deb" >/dev/null 2>&1 || fail "acl_package_reinstall_failed"
    command -v setfacl >/dev/null 2>&1 || fail "setfacl_unavailable_after_acl_reinstall"
fi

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
