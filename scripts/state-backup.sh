#!/bin/bash
# state-backup.sh — multi-generation backup of live runtime state.
#
# Backs up $WORKSPACE/memory/ (the state that is NOT in git: ledgers, ask
# queue results, organ state) into a timestamped generation directory:
#   $DEST/state-YYYYmmddTHHMMSSZ-<pid>/memory/...
#   $DEST/state-.../MANIFEST.sha256   (sha256 of every backed-up file)
#   $DEST/state-.../META              (created_utc, workspace, file_count)
# Restore with scripts/state-restore.sh (verifies MANIFEST before touching
# the workspace). See RECOVERY.md.
#
# Safety properties (pen-test C12/C18):
#   - generations are never overwritten; pruning keeps the newest --keep
#     generations and only ever removes dirs matching state-* that contain
#     a MANIFEST.sha256 (i.e. generations this script created)
#   - symlinks anywhere in the source state abort the backup (a planted
#     link must not smuggle outside files into, or out of, a generation)
#   - destination inside the workspace, or a symlinked workspace/dest,
#     is refused
#   - the generation is staged in a temp dir and renamed into place, so a
#     killed backup never leaves a half-written generation that looks whole
set -Eeuo pipefail
umask 077

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
DEST="${AIBRAIN_BACKUP_DIR:-$HOME/.atlas-brain/backups}"
KEEP=7

usage() {
  cat <<'EOF'
Usage: state-backup.sh [--workspace DIR] [--dest DIR] [--keep N]

  --workspace DIR  live workspace (default: $WORKSPACE/$BRAIN_WORKSPACE
                   or ~/workspace/harness); $DIR/memory is backed up
  --dest DIR       backup root (default: $AIBRAIN_BACKUP_DIR or
                   ~/.atlas-brain/backups)
  --keep N         generations to retain (default 7, minimum 1)
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --workspace) WORKSPACE="${2:?--workspace needs a value}"; shift 2 ;;
    --dest) DEST="${2:?--dest needs a value}"; shift 2 ;;
    --keep) KEEP="${2:?--keep needs a value}"; shift 2 ;;
    --help|-h) usage; exit 0 ;;
    *) echo "state-backup: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

case "$KEEP" in
  ''|*[!0-9]*) echo "state-backup: --keep must be a positive integer" >&2; exit 2 ;;
esac
[ "$KEEP" -ge 1 ] || { echo "state-backup: --keep must be >= 1" >&2; exit 2; }
command -v sha256sum >/dev/null 2>&1 || {
  echo "state-backup: sha256sum is required (coreutils)" >&2; exit 1; }

[ -n "${HOME:-}" ] || { echo "state-backup: HOME is not set" >&2; exit 1; }
[ ! -L "$WORKSPACE" ] || {
  echo "state-backup: refusing symlinked workspace: $WORKSPACE" >&2; exit 1; }
[ -d "$WORKSPACE/memory" ] || {
  echo "state-backup: no state dir at $WORKSPACE/memory" >&2; exit 1; }
[ ! -L "$WORKSPACE/memory" ] || {
  echo "state-backup: refusing symlinked state dir: $WORKSPACE/memory" >&2; exit 1; }

# Resolve to absolute paths without following a symlinked final component
# (already refused above); parent symlinks are the operator's own layout.
WS_ABS="$(cd "$WORKSPACE" && pwd -P)"
mkdir -p "$DEST"
[ ! -L "$DEST" ] || {
  echo "state-backup: refusing symlinked dest: $DEST" >&2; exit 1; }
DEST_ABS="$(cd "$DEST" && pwd -P)"
case "$DEST_ABS/" in
  "$WS_ABS"/*)
    echo "state-backup: dest must not be inside the workspace ($DEST_ABS)" >&2
    exit 1 ;;
esac

# Reject symlinks in state before copying anything.
LINK="$(find "$WS_ABS/memory" -type l -print -quit)"
if [ -n "$LINK" ]; then
  echo "state-backup: refusing to back up state containing a symlink: $LINK" >&2
  echo "  Remove or replace the link, then re-run. (See RECOVERY.md.)" >&2
  exit 1
fi

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
GEN="state-${STAMP}-$$"
STAGE="$DEST_ABS/.staging-${GEN}"
[ ! -e "$STAGE" ] && [ ! -e "$DEST_ABS/$GEN" ] || {
  echo "state-backup: generation already exists: $GEN" >&2; exit 1; }
cleanup_stage() { rm -rf "$STAGE"; }
trap cleanup_stage ERR
mkdir -p "$STAGE"
cp -a --no-preserve=ownership "$WS_ABS/memory" "$STAGE/memory"

# Manifest over the staged copy (what restore will verify), paths relative
# to the generation root.
(
  cd "$STAGE"
  find memory -type f -print0 | LC_ALL=C sort -z | \
    xargs -0 -r sha256sum > MANIFEST.sha256
)
FILE_COUNT="$(wc -l < "$STAGE/MANIFEST.sha256" | tr -d ' ')"
{
  echo "created_utc=$STAMP"
  echo "workspace=$WS_ABS"
  echo "file_count=$FILE_COUNT"
  echo "tool=scripts/state-backup.sh"
} > "$STAGE/META"
mv "$STAGE" "$DEST_ABS/$GEN"
trap - ERR
echo "state-backup: wrote $DEST_ABS/$GEN ($FILE_COUNT files)"

# Prune oldest generations beyond --keep. Only dirs this tool created
# (state-* with a MANIFEST.sha256) are candidates; the generation just
# written is newest by name sort and therefore never pruned here.
mapfile -t GENS < <(
  for d in "$DEST_ABS"/state-*; do
    [ -d "$d" ] && [ ! -L "$d" ] && [ -f "$d/MANIFEST.sha256" ] && \
      printf '%s\n' "$d"
  done | LC_ALL=C sort
)
TOTAL="${#GENS[@]}"
if [ "$TOTAL" -gt "$KEEP" ]; then
  PRUNE=$((TOTAL - KEEP))
  for ((i = 0; i < PRUNE; i++)); do
    rm -rf "${GENS[$i]}"
    echo "state-backup: pruned old generation ${GENS[$i]}"
  done
fi
