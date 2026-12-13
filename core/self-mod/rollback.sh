#!/bin/bash
# rollback.sh — Explicit rollback: restore file backups + LKG workspace snapshot.
#
# Prefer:
#   1. File restore from memory/self-mod/backups/<proposal_id>/
#   2. git revert / git checkout if .git present (best-effort)
#   3. snapshot.sh restore --id <pre_snapshot>
#
# Usage:
#   rollback.sh --proposal-id ID [--suite-root PATH] [--reason TEXT]
#   rollback.sh --deploy-record PATH.json

set -euo pipefail

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SELF_DIR/../.." && pwd)"
SUITE_ROOT="$ROOT"
WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
PID=""
RECORD=""
REASON="manual"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --proposal-id) PID="$2"; shift 2 ;;
    --deploy-record) RECORD="$2"; shift 2 ;;
    --suite-root) SUITE_ROOT="$2"; shift 2 ;;
    --workspace) WORKSPACE="$2"; shift 2 ;;
    --reason) REASON="$2"; shift 2 ;;
    *) shift ;;
  esac
done

# proposal_id becomes a path component (backups/<id>/, deploys/<id>.json,
# proposals/<id>.json) — validate with the shared pathguard definition
# before any filesystem use.
valid_pid() {
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 -c \
    'import pathguard, sys; sys.exit(0 if pathguard.valid_proposal_id(sys.argv[1]) else 1)' "$1"
}

if [ -n "$PID" ]; then
  valid_pid "$PID" || { echo "rollback: invalid proposal id" >&2; exit 1; }
fi
if [ -n "$RECORD" ] && [ -f "$RECORD" ]; then
  PID=$(jq -r '.proposal_id // empty' "$RECORD")
elif [ -z "$PID" ] && [ -f "$WORKSPACE/memory/self-mod/deploys/LATEST" ]; then
  PID=$(cat "$WORKSPACE/memory/self-mod/deploys/LATEST")
  valid_pid "$PID" || { echo "rollback: invalid proposal id in LATEST" >&2; exit 1; }
  RECORD="$WORKSPACE/memory/self-mod/deploys/${PID}.json"
fi

if [ -z "$RECORD" ] || [ ! -f "$RECORD" ]; then
  RECORD="$WORKSPACE/memory/self-mod/deploys/${PID}.json"
fi
[ -f "$RECORD" ] || { echo "rollback: deploy record not found for $PID" >&2; exit 1; }

PID=$(jq -r '.proposal_id // empty' "$RECORD")
valid_pid "$PID" || { echo "rollback: invalid proposal id in deploy record" >&2; exit 1; }
BACKUP=$(jq -r '.backup_dir // empty' "$RECORD")
PRE_SNAP=$(jq -r '.pre_snapshot // empty' "$RECORD")
# Record fields are untrusted: suite_root stays pinned to --suite-root/ROOT
# (a crafted record must not redirect restore/delete outside the suite),
# and backup_dir must be exactly this proposal's backup directory.
EXPECTED_BACKUP="$WORKSPACE/memory/self-mod/backups/$PID"
if [ "$BACKUP" != "$EXPECTED_BACKUP" ]; then
  echo "rollback: backup_dir in deploy record is not $EXPECTED_BACKUP; refusing" >&2
  exit 1
fi
if [ -n "$PRE_SNAP" ] && ! [[ "$PRE_SNAP" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$ ]]; then
  echo "rollback: invalid pre_snapshot id in deploy record" >&2
  exit 1
fi

LOCK_DIR="$WORKSPACE/memory/locks/self-mod-deploy"
# shellcheck source=/dev/null
source "$ROOT/core/locks/rwlock.sh"

if ! rwlock_write_acquire "$LOCK_DIR" 120 20; then
  echo '{"error":"write_lock_failed"}' >&2
  exit 1
fi
trap 'rwlock_write_release "$LOCK_DIR" || true' EXIT

# A crafted backup/record must not restore or delete Immutable Core or
# out-of-suite paths: every rel from the backup tree is re-checked in
# lexical + resolved form before touching the suite.
safe_rel() {
  # $2 = "missing" when restoring a .missing marker (delete deployed file):
  # grader paths may be deleted only if the deploy record's accepted
  # target list names them (new-module rollback must remove its own
  # manifest/declared test, which did not exist pre-deploy). Restoring
  # content over grader machinery stays blocked unconditionally.
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 -c '
import json, pathguard, sys
from pathlib import Path
suite, rel = Path(sys.argv[1]).resolve(), sys.argv[2]
imm = pathguard.load_immutable(Path(sys.argv[3]))
declared = pathguard.declared_test_paths(suite)
lex = pathguard.lexical_rel(rel)
canon = pathguard.canonical_rel(suite, rel)
base_ok = canon is not None and not lex.startswith("/") and lex != ".." \
    and not lex.startswith("../") \
    and not any(pathguard.is_immutable(f, imm) or f == "core/self-mod"
                or f.startswith("core/self-mod/") for f in {lex, canon})
grader = any(pathguard.is_grader_path(f, declared) for f in {lex, canon})
ok = base_ok and not grader
if base_ok and grader and len(sys.argv) > 5 and sys.argv[5] == "missing" \
        and lex.startswith("skills/"):
    try:
        record = json.loads(Path(sys.argv[4]).read_text())
        apply_rec = record.get("apply") or {}
        accepted = {t.get("target") for t in apply_rec.get("accepted") or []
                    if isinstance(t, dict)}
        accepted |= {t for t in apply_rec.get("applied") or []
                     if isinstance(t, str)}
    except Exception:
        accepted = set()
    ok = lex in accepted and canon in accepted
sys.exit(0 if ok else 1)
' "$SUITE_ROOT" "$1" "$SELF_DIR/immutable-paths.list" "$RECORD" "${2:-}"
}

restored_files=0
refused_files=0
if [ -d "$BACKUP" ]; then
  while IFS= read -r -d '' f; do
    rel="${f#"$BACKUP"/}"
    if [[ "$rel" == *.missing ]]; then
      safe_rel "${rel%.missing}" missing || { echo "rollback: refusing unsafe backup path: $rel" >&2; refused_files=$((refused_files + 1)); continue; }
      # original was missing — remove deployed file if present
      target_rel="${rel%.missing}"
      rm -f "$SUITE_ROOT/$target_rel" 2>/dev/null || true
      continue
    fi
    safe_rel "$rel" || { echo "rollback: refusing unsafe backup path: $rel" >&2; refused_files=$((refused_files + 1)); continue; }
    dest="$SUITE_ROOT/$rel"
    mkdir -p "$(dirname "$dest")"
    cp -a "$f" "$dest"
    restored_files=$((restored_files + 1))
  done < <(find "$BACKUP" -type f -print0 2>/dev/null)
fi

if [ "$refused_files" -gt 0 ]; then
  echo "rollback: $refused_files unsafe backup path(s) refused; rollback incomplete, not marking rolled_back" >&2
  exit 1
fi

# Best-effort git restore if repo
GIT_OK=false
if [ -d "$SUITE_ROOT/.git" ]; then
  if git -C "$SUITE_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    # checkout backed-up paths from HEAD if still dirty — prefer backup files already restored
    GIT_OK=true
  fi
fi

# Restore workspace LKG state from pre-deploy snapshot
SNAP_OK=false
if [ -n "$PRE_SNAP" ] && [ "$PRE_SNAP" != "null" ]; then
  if WORKSPACE="$WORKSPACE" bash "$ROOT/core/snapshot/snapshot.sh" restore --id "$PRE_SNAP" >/dev/null 2>&1; then
    SNAP_OK=true
  fi
fi

TS=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
python3 - "$RECORD" "$TS" "$REASON" "$restored_files" "$GIT_OK" "$SNAP_OK" <<'PY'
import json,sys
from pathlib import Path
rec=Path(sys.argv[1])
d=json.loads(rec.read_text())
d["rolled_back"]=True
d["rollback_at"]=sys.argv[2]
d["rollback_reason"]=sys.argv[3]
d["rollback_detail"]={
  "files_restored": int(sys.argv[4]),
  "git_repo": sys.argv[5]=="true",
  "snapshot_restored": sys.argv[6]=="true",
}
d.setdefault("monitor",{})["status"]="rolled_back"
rec.write_text(json.dumps(d,indent=2,sort_keys=True)+"\n")
print(json.dumps(d, indent=2))
PY

# Proposal status
if [ -f "$WORKSPACE/memory/self-mod/proposals/${PID}.json" ]; then
  WORKSPACE="$WORKSPACE" bash "$SELF_DIR/proposal-store.sh" set-status --id "$PID" --status rolled_back >/dev/null || true
fi

WORKSPACE="$WORKSPACE" bash "$ROOT/core/provenance/log-provenance.sh" append \
  --proposal-id "$PID" \
  --content "rollback:$PID:$REASON" \
  --parent-hash "$PRE_SNAP" \
  --proposer "rollback" \
  --rollback-status rolled_back >/dev/null 2>&1 || true
