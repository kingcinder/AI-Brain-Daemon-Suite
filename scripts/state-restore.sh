#!/bin/bash
# state-restore.sh — restore live runtime state from a state-backup.sh
# generation. See RECOVERY.md for the ordered rebuild procedure; in short:
# engage the kill-switch (or stop the units) FIRST, restore, verify, then
# release/start. This script refuses to run over a live daemon's state
# unless the kill-switch is engaged or --yes is given explicitly.
#
# Safety properties (pen-test C12/C18):
#   - MANIFEST.sha256 is verified before the workspace is touched; a
#     corrupt or tampered generation restores nothing
#   - symlinks in the generation, or a symlinked generation/workspace,
#     abort the restore
#   - current state is never deleted: it is moved aside to
#     $WORKSPACE/memory.pre-restore-<utc>-<pid> and left for the operator
#   - the restored tree is staged beside memory/ and renamed into place,
#     then re-verified against the manifest
set -Eeuo pipefail
umask 077

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
FROM=""
ASSUME_YES=0
KILL_SWITCH_FILE="${AIBRAIN_KILL_SWITCH_FILE:-$HOME/.atlas-brain/KILL_SWITCH}"

usage() {
  cat <<'EOF'
Usage: state-restore.sh --from GENERATION_DIR [--workspace DIR] [--yes]

  --from DIR       generation written by scripts/state-backup.sh
                   (contains memory/, MANIFEST.sha256, META)
  --workspace DIR  live workspace (default: $WORKSPACE/$BRAIN_WORKSPACE
                   or ~/workspace/harness); $DIR/memory is replaced
  --yes            proceed without kill-switch / confirmation prompt

Current state is preserved at $WORKSPACE/memory.pre-restore-<utc>-<pid>.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --from) FROM="${2:?--from needs a value}"; shift 2 ;;
    --workspace) WORKSPACE="${2:?--workspace needs a value}"; shift 2 ;;
    --yes|-y) ASSUME_YES=1; shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "state-restore: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

[ -n "$FROM" ] || { echo "state-restore: --from is required" >&2; usage >&2; exit 2; }
command -v sha256sum >/dev/null 2>&1 || {
  echo "state-restore: sha256sum is required (coreutils)" >&2; exit 1; }
[ -n "${HOME:-}" ] || { echo "state-restore: HOME is not set" >&2; exit 1; }
[ ! -L "$FROM" ] || {
  echo "state-restore: refusing symlinked generation: $FROM" >&2; exit 1; }
[ -d "$FROM/memory" ] && [ -f "$FROM/MANIFEST.sha256" ] || {
  echo "state-restore: $FROM is not a state-backup generation" >&2
  echo "  (expected memory/ and MANIFEST.sha256 inside it)" >&2; exit 1; }
[ ! -L "$WORKSPACE" ] || {
  echo "state-restore: refusing symlinked workspace: $WORKSPACE" >&2; exit 1; }
mkdir -p "$WORKSPACE"
WS_ABS="$(cd "$WORKSPACE" && pwd -P)"
FROM_ABS="$(cd "$FROM" && pwd -P)"
case "$FROM_ABS/" in
  "$WS_ABS"/*)
    echo "state-restore: generation must not be inside the workspace" >&2
    exit 1 ;;
esac

LINK="$(find "$FROM_ABS" -type l -print -quit)"
if [ -n "$LINK" ]; then
  echo "state-restore: refusing generation containing a symlink: $LINK" >&2
  exit 1
fi

# Verify before touching the workspace.
echo "state-restore: verifying $FROM_ABS/MANIFEST.sha256 ..."
if ! (cd "$FROM_ABS" && sha256sum -c --quiet MANIFEST.sha256); then
  echo "state-restore: manifest verification FAILED — nothing restored" >&2
  exit 1
fi
echo "state-restore: manifest OK"

# A restore over running state races the daemon/keeper. Require the
# freeze or an explicit operator override. Canonical kill-switch file
# specifically: the legacy memory/KILL_SWITCH sits inside the tree being
# replaced, so it cannot hold a freeze across the restore.
if [ "$ASSUME_YES" -ne 1 ] && [ ! -e "$KILL_SWITCH_FILE" ]; then
  if [ -t 0 ]; then
    printf 'Kill-switch is not engaged (%s absent).\n' "$KILL_SWITCH_FILE"
    printf 'Engage it first (scripts/kill-switch.sh engage) or type yes to restore anyway: '
    read -r ans || ans=""
    [ "$ans" = "yes" ] || { echo "state-restore: aborted"; exit 1; }
  else
    echo "state-restore: kill-switch not engaged and no --yes; refusing" >&2
    echo "  Engage it: scripts/kill-switch.sh engage \"state restore\"" >&2
    echo "  (memory/KILL_SWITCH alone does not count: restore replaces memory/)" >&2
    exit 1
  fi
fi

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STAGE="$WS_ABS/.memory.restore-stage-$$"
ASIDE="$WS_ABS/memory.pre-restore-${STAMP}-$$"
[ ! -e "$STAGE" ] && [ ! -e "$ASIDE" ] || {
  echo "state-restore: staging path already exists; re-run" >&2; exit 1; }
cleanup_stage() { rm -rf "$STAGE"; }
trap cleanup_stage ERR
cp -a --no-preserve=ownership "$FROM_ABS/memory" "$STAGE"

if [ -e "$WS_ABS/memory" ]; then
  [ ! -L "$WS_ABS/memory" ] || {
    echo "state-restore: refusing to replace symlinked $WS_ABS/memory" >&2
    exit 1; }
  mv "$WS_ABS/memory" "$ASIDE"
  echo "state-restore: previous state preserved at $ASIDE"
fi
mv "$STAGE" "$WS_ABS/memory"
trap - ERR

# Re-verify what actually landed.
if ! (cd "$WS_ABS" && sha256sum -c --quiet "$FROM_ABS/MANIFEST.sha256"); then
  echo "state-restore: post-restore verification FAILED" >&2
  echo "  Previous state is still at: $ASIDE" >&2
  exit 1
fi
echo "state-restore: restored $FROM_ABS -> $WS_ABS/memory (verified)"
echo "state-restore: when satisfied, remove the preserved copy: rm -rf $ASIDE"
