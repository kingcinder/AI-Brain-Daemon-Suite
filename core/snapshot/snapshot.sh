#!/bin/bash
# snapshot.sh — Snapshot + divergence checking (Phase 1b / Immutable Core support).
#
# Snapshot Divergence Rule (V4.0):
#   - Goals/Inhibitions: any change → fresh snapshot + re-test
#   - Executive Load: absolute difference > 0.12 → re-test
# Write-lock should be held by caller from check until apply/reject.
# Primary loop reads last-known-good while write-locked.
#
# Usage:
#   snapshot.sh create --label NAME [--files f1,f2,...]
#   snapshot.sh restore --id ID
#   snapshot.sh latest
#   snapshot.sh divergence-check --baseline ID|--latest [--current-eload N]
#   snapshot.sh lkg-path          # path to last-known-good pointer

set -euo pipefail

_SNAP_WS="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
SNAP_ROOT="${SNAPSHOT_ROOT:-$_SNAP_WS/memory/snapshots}"
LKG_POINTER="$SNAP_ROOT/last-known-good"
DEFAULT_FILES=(
  "$_SNAP_WS/memory/pfc-state.json"
  "$_SNAP_WS/memory/executive-load.json"
  "$_SNAP_WS/memory/decision-queue.json"
)

# Stored-state numerics are data, never code: validate before use and
# pass via argv; a non-numeric executive load fails closed (retest).
_is_num() { [[ ${1:-} =~ ^-?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][-+]?[0-9]+)?$ ]]; }

hash_file() {
  if [ -f "$1" ]; then
    sha256sum "$1" | awk '{print $1}'
  else
    echo "missing"
  fi
}

goals_hash() {
  local f="$_SNAP_WS/memory/pfc-state.json"
  if [ -f "$f" ]; then
    jq -c '[.goals[]? | select(.status=="active")]' "$f" 2>/dev/null | sha256sum | awk '{print $1}'
  else
    echo "missing"
  fi
}

inhibitions_hash() {
  local f="$_SNAP_WS/memory/pfc-state.json"
  if [ -f "$f" ]; then
    jq -c '.inhibitions // []' "$f" 2>/dev/null | sha256sum | awk '{print $1}'
  else
    echo "missing"
  fi
}

current_eload() {
  local f="$_SNAP_WS/memory/executive-load.json"
  if [ -f "$f" ]; then
    # Type-check in jq: a string/object E is corrupt state, not a number
    # to splice downstream. Emit empty so callers fail closed.
    jq -r 'if (.E | type) == "number" then .E else empty end' "$f" 2>/dev/null || true
  else
    echo 0
  fi
}

cmd_create() {
  local label="auto"
  local files_csv=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --label) label="$2"; shift 2 ;;
      --files) files_csv="$2"; shift 2 ;;
      *) shift ;;
    esac
  done

  # Label becomes a path component of the snapshot id; single safe
  # component only (no traversal out of SNAP_ROOT).
  if ! [[ "$label" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$ ]]; then
    echo "snapshot: invalid label" >&2
    exit 2
  fi
  local id ts dir
  ts=$(date -u +"%Y%m%dT%H%M%SZ")
  id="${ts}-${label}-$$"
  dir="$SNAP_ROOT/$id"
  mkdir -p "$dir/files"

  local -a files=()
  if [ -n "$files_csv" ]; then
    IFS=',' read -ra files <<< "$files_csv"
  else
    files=("${DEFAULT_FILES[@]}")
  fi

  local file_meta="[]"
  local f base
  for f in "${files[@]}"; do
    [ -z "$f" ] && continue
    base=$(basename "$f")
    if [ -f "$f" ]; then
      cp -a "$f" "$dir/files/$base"
      file_meta=$(echo "$file_meta" | jq -c --arg p "$f" --arg b "$base" --arg h "$(hash_file "$f")" \
        '. + [{path:$p, stored_as:$b, sha256:$h}]')
    else
      file_meta=$(echo "$file_meta" | jq -c --arg p "$f" --arg b "$base" \
        '. + [{path:$p, stored_as:$b, sha256:"missing"}]')
    fi
  done

  local eload_now
  eload_now=$(current_eload)
  # Record null (not a fabricated 0) for corrupt load so divergence-check
  # later fails closed instead of comparing against an invented baseline.
  _is_num "$eload_now" || eload_now=null
  local meta
  meta=$(jq -nc \
    --arg id "$id" \
    --arg ts "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
    --argjson files "$file_meta" \
    --argjson eload "$eload_now" \
    --arg gh "$(goals_hash)" \
    --arg ih "$(inhibitions_hash)" \
    '{
      snapshot_id: $id,
      created_at: $ts,
      files: $files,
      executive_load: $eload,
      goals_hash: $gh,
      inhibitions_hash: $ih
    }')
  echo "$meta" > "$dir/meta.json"
  mkdir -p "$SNAP_ROOT"
  echo "$id" > "$LKG_POINTER"
  echo "$meta"
}

cmd_restore() {
  local id=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --id) id="$2"; shift 2 ;;
      *) shift ;;
    esac
  done
  if [ -z "$id" ]; then
    echo "restore requires --id" >&2
    exit 2
  fi
  # id is a single path component under SNAP_ROOT, never a traversal.
  if ! [[ "$id" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$ ]] || [[ "$id" == *".."* ]]; then
    echo "snapshot: invalid snapshot id" >&2
    exit 2
  fi
  local dir="$SNAP_ROOT/$id"
  if [ -L "$dir" ] || [ ! -f "$dir/meta.json" ]; then
    echo "snapshot not found: $id" >&2
    exit 1
  fi
  # Meta is untrusted input (a crafted snapshot must not turn restore
  # into an arbitrary-file write): every entry is validated BEFORE any
  # file is copied — stored_as must resolve inside this snapshot's
  # files/ dir, the destination path must resolve inside
  # $WORKSPACE/memory (where every default snapshot file lives), and a
  # stored file's sha256 must match meta when meta records one.
  if ! python3 - "$dir" "$WORKSPACE" <<'PYEOF'
import hashlib, json, sys
from pathlib import Path

snap = Path(sys.argv[1]).resolve()
ws_memory = (Path(sys.argv[2]).resolve() / "memory")
try:
    meta = json.loads((snap / "meta.json").read_text())
    entries = meta["files"]
    assert isinstance(entries, list)
except Exception:
    print("snapshot: invalid meta.json", file=sys.stderr); sys.exit(1)
for e in entries:
    if not isinstance(e, dict):
        print("snapshot: invalid meta entry", file=sys.stderr); sys.exit(1)
    stored, path, sha = e.get("stored_as"), e.get("path"), e.get("sha256")
    if not isinstance(stored, str) or not isinstance(path, str) \
            or not stored or "/" in stored or stored in (".", ".."):
        print(f"snapshot: stored_as escapes snapshot: {stored!r}", file=sys.stderr); sys.exit(1)
    src = (snap / "files" / stored)
    if src.is_symlink() or (src.exists() and snap / "files" not in src.resolve().parents):
        print(f"snapshot: stored file escapes snapshot: {stored}", file=sys.stderr); sys.exit(1)
    dest = Path(path)
    if not dest.is_absolute():
        print(f"snapshot: destination not absolute: {path}", file=sys.stderr); sys.exit(1)
    # Lexical + resolved containment: a symlinked parent inside
    # memory/ must not redirect the write outside it.
    try:
        dest.resolve().relative_to(ws_memory)
    except ValueError:
        print(f"snapshot: destination outside workspace memory: {path}", file=sys.stderr); sys.exit(1)
    if src.is_file() and isinstance(sha, str) and sha != "missing":
        if hashlib.sha256(src.read_bytes()).hexdigest() != sha:
            print(f"snapshot: sha256 mismatch for {stored}", file=sys.stderr); sys.exit(1)
PYEOF
  then
    echo "snapshot: meta containment check failed; refusing restore" >&2
    exit 1
  fi
  jq -c '.files[]' "$dir/meta.json" | while read -r entry; do
    local path stored
    path=$(echo "$entry" | jq -r .path)
    stored=$(echo "$entry" | jq -r .stored_as)
    if [ -f "$dir/files/$stored" ]; then
      mkdir -p "$(dirname "$path")"
      cp -a "$dir/files/$stored" "$path"
    fi
  done
  echo "restored snapshot $id"
}

cmd_latest() {
  if [ -f "$LKG_POINTER" ]; then
    local id
    id=$(cat "$LKG_POINTER")
    if [[ "$id" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$ ]] && [[ "$id" != *".."* ]] \
        && [ -f "$SNAP_ROOT/$id/meta.json" ]; then
      cat "$SNAP_ROOT/$id/meta.json"
      return 0
    fi
  fi
  echo '{"error":"no last-known-good snapshot"}' >&2
  return 1
}

cmd_divergence() {
  local baseline="" current_e=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --baseline) baseline="$2"; shift 2 ;;
      --latest) baseline=$(cat "$LKG_POINTER" 2>/dev/null || true); shift ;;
      --current-eload) current_e="$2"; shift 2 ;;
      *) shift ;;
    esac
  done
  if [ -z "$baseline" ] || ! [[ "$baseline" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$ ]] \
      || [[ "$baseline" == *".."* ]] || [ ! -f "$SNAP_ROOT/$baseline/meta.json" ]; then
    echo "divergence-check: missing baseline" >&2
    exit 2
  fi
  local meta gh ih base_e
  meta=$(cat "$SNAP_ROOT/$baseline/meta.json")
  gh=$(echo "$meta" | jq -r .goals_hash)
  ih=$(echo "$meta" | jq -r .inhibitions_hash)
  base_e=$(echo "$meta" | jq -r 'if (.executive_load | type) == "number" then .executive_load else empty end')
  [ -n "$current_e" ] || current_e=$(current_eload)

  local cur_gh cur_ih
  cur_gh=$(goals_hash)
  cur_ih=$(inhibitions_hash)

  local goals_changed=false inhib_changed=false eload_divergent=false retest=false
  [ "$cur_gh" != "$gh" ] && goals_changed=true
  [ "$cur_ih" != "$ih" ] && inhib_changed=true

  local delta
  if _is_num "$current_e" && _is_num "$base_e"; then
    delta=$(python3 -c 'import sys; print(abs(float(sys.argv[1]) - float(sys.argv[2])))' "$current_e" "$base_e")
    python3 -c 'import sys; sys.exit(0 if abs(float(sys.argv[1])-float(sys.argv[2])) > 0.12 else 1)' "$current_e" "$base_e" && eload_divergent=true || true
  else
    # Corrupt/non-numeric load on either side: divergence unknown, so
    # fail closed and require a retest rather than certifying sameness.
    eload_divergent=true
    delta=0
    _is_num "$base_e" || base_e=0
    _is_num "$current_e" || current_e=0
  fi

  if $goals_changed || $inhib_changed || $eload_divergent; then
    retest=true
  fi

  jq -nc \
    --arg baseline "$baseline" \
    --argjson goals_changed "$goals_changed" \
    --argjson inhib_changed "$inhib_changed" \
    --argjson eload_divergent "$eload_divergent" \
    --argjson retest "$retest" \
    --argjson base_e "$base_e" \
    --argjson cur_e "$current_e" \
    --argjson delta "$delta" \
    '{
      baseline: $baseline,
      goals_changed: $goals_changed,
      inhibitions_changed: $inhib_changed,
      executive_load_divergent: $eload_divergent,
      executive_load_delta: $delta,
      baseline_executive_load: $base_e,
      current_executive_load: $cur_e,
      retest_required: $retest,
      rule: {
        goals_inhibitions: "any change -> fresh snapshot + re-test",
        executive_load: "abs diff > 0.12 -> re-test"
      }
    }'
}

case "${1:-}" in
  create) shift; cmd_create "$@" ;;
  restore) shift; cmd_restore "$@" ;;
  latest) shift; cmd_latest "$@" ;;
  divergence-check) shift; cmd_divergence "$@" ;;
  lkg-path) echo "$LKG_POINTER" ;;
  *)
    echo "Usage: $0 {create|restore|latest|divergence-check|lkg-path} ..." >&2
    exit 2
    ;;
esac
