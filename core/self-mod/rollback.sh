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
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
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

# A crafted backup/record must not restore or delete Immutable Core,
# grader, or out-of-suite paths, and the backup tree may only name
# paths the deploy actually accepted: every backup rel (minus .missing)
# must be a subset member of the record's canonical accepted targets,
# in exact canonical form (lex == canon == accepted target, so symlink
# swaps and traversal aliases refuse). Grader .missing deletion is
# blocked except for gate-flagged new_module targets (the module's own
# manifest/tests, which did not exist pre-deploy); a crafted record
# naming a live grader test in accepted/applied deletes nothing.
# ALL rels are validated before anything is restored or deleted.
safe_rel() {
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 -c '
import json, pathguard, sys
from pathlib import Path
suite, rel = Path(sys.argv[1]).resolve(), sys.argv[2]
imm = pathguard.load_immutable(Path(sys.argv[3]))
declared = pathguard.declared_test_paths(suite)
lex = pathguard.lexical_rel(rel)
canon = pathguard.canonical_rel(suite, rel)
base_ok = canon is not None and lex == canon \
    and not lex.startswith("/") and lex != ".." \
    and not lex.startswith("../") \
    and not any(pathguard.is_immutable(f, imm) or f == "core/self-mod"
                or f.startswith("core/self-mod/") for f in {lex, canon})
accepted = {}
try:
    record = json.loads(Path(sys.argv[4]).read_text())
    apply_rec = record.get("apply") or {}
    entries = record.get("accepted") or apply_rec.get("accepted") or []
    for t in entries:
        if isinstance(t, dict) and t.get("target"):
            accepted[pathguard.lexical_rel(str(t["target"]))] = bool(t.get("new_module"))
    if not accepted:
        # Legacy records (pre-accepted-field): canonicalize applied/targets.
        # Never new_module: grader deletion stays blocked for them.
        for t in (apply_rec.get("applied") or []) + (apply_rec.get("targets") or []):
            if isinstance(t, str):
                accepted[pathguard.canonical_rel(suite, t) or pathguard.lexical_rel(t)] = False
except Exception:
    accepted = {}
grader = any(pathguard.is_grader_path(f, declared) for f in {lex, canon})
missing = len(sys.argv) > 5 and sys.argv[5] == "missing"
ok = base_ok and lex in accepted and (
    not grader or (missing and accepted.get(lex) is True))
sys.exit(0 if ok else 1)
' "$SUITE_ROOT" "$1" "$SELF_DIR/immutable-paths.list" "$RECORD" "${2:-}"
}

restored_files=0
refused_files=0
if [ -L "$BACKUP" ]; then
  echo "rollback: backup dir is a symlink; refusing" >&2
  exit 1
fi
backup_rels=()
if [ -d "$BACKUP" ]; then
  while IFS= read -r -d '' f; do
    backup_rels+=("${f#"$BACKUP"/}")
  done < <(find "$BACKUP" \( -type f -o -type l \) -print0 2>/dev/null)
fi
# Pre-validate the whole set; restore nothing if any rel is unsafe or
# outside the accepted subset.
for rel in "${backup_rels[@]}"; do
  if [ -L "$BACKUP/$rel" ]; then
    echo "rollback: refusing symlinked backup path: $rel" >&2
    refused_files=$((refused_files + 1))
  elif [[ "$rel" == *.missing ]]; then
    safe_rel "${rel%.missing}" missing || { echo "rollback: refusing unsafe backup path: $rel" >&2; refused_files=$((refused_files + 1)); }
  else
    safe_rel "$rel" || { echo "rollback: refusing unsafe backup path: $rel" >&2; refused_files=$((refused_files + 1)); }
  fi
done

if [ "$refused_files" -gt 0 ]; then
  echo "rollback: $refused_files unsafe backup path(s) refused; rollback incomplete, not marking rolled_back" >&2
  exit 1
fi

for rel in "${backup_rels[@]}"; do
  if [[ "$rel" == *.missing ]]; then
    # original was missing — remove deployed file if present
    rm -f "$SUITE_ROOT/${rel%.missing}" 2>/dev/null || true
    continue
  fi
  dest="$SUITE_ROOT/$rel"
  mkdir -p "$(dirname "$dest")"
  cp -a "$BACKUP/$rel" "$dest"
  restored_files=$((restored_files + 1))
done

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
