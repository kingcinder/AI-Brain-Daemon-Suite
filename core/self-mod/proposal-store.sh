#!/bin/bash
# proposal-store.sh — Append / list / get self-mod proposals (Phase 3).
#
# Store: $WORKSPACE/memory/self-mod/proposals/<id>.json
# Index: $WORKSPACE/memory/self-mod/proposals/index.jsonl
#
# Usage:
#   proposal-store.sh add --file PATH.json | --stdin
#   proposal-store.sh list [--status queued|ranked|accepted|rejected|deployed|rolled_back]
#   proposal-store.sh get --id ID
#   proposal-store.sh set-status --id ID --status STATUS
#
# Trust chain (C3): `add` is the ingress boundary and owns every
# pipeline-state field. It OVERWRITES status (always "queued"),
# created_at/updated_at (store clock — the evaluate age gate measures
# from this, so a proposer-supplied timestamp must never survive),
# origin (always "organ": nothing arriving through the store is
# authenticated as atlas/external/job/supra) and class/proposal_class
# (re-derived store-side from the description, never proposer-chosen),
# and STRIPS approval/stamp-shaped fields (approval(s), approver, gate,
# gate_requirement, content_hash, verified_hash, scores, evaluation,
# provenance). A proposer therefore cannot mint an "accepted" proposal,
# backdate one past the age gate, or claim a routing class/origin.
# Re-adding an existing id with identical content is idempotent (the
# stored record, incl. any evaluate stamp, is preserved; a rejected/
# rolled_back record is re-queued); re-adding the id with different
# content is refused — ids are never silently overwritten.
# `set-status` likewise refuses "accepted": only evaluate-proposal.sh
# stamps acceptance, bound to the evaluated content hash.

set -euo pipefail

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
# proposal_id becomes proposals/<id>.json — it must be a single safe path
# component (pathguard.valid_proposal_id, the shared definition), never a
# traversal spelling like ../escaped that writes outside the store.
valid_pid() {
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 -c \
    'import pathguard, sys; sys.exit(0 if pathguard.valid_proposal_id(sys.argv[1]) else 1)' "$1"
}

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
STORE="$WORKSPACE/memory/self-mod/proposals"
INDEX="$STORE/index.jsonl"

mkdir -p "$STORE"

# Store flock (C11): add/set-status are read-modify-write + index append;
# unlocked, concurrent adds tore JSON, silently overwrote accepted
# proposals, and the ingress hook read another process's index tail.
# Mutations serialize on fd 9; writes themselves are temp+rename.
acquire_store_lock() {
  exec 9>>"$STORE/.store.lock"
  flock -w 30 9 || { echo "proposal-store: lock timeout" >&2; exit 1; }
}
release_store_lock() {
  flock -u 9 || true
  exec 9>&-
}

cmd_add() {
  local file="" use_stdin=0
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --file) file="$2"; shift 2 ;;
      --stdin) use_stdin=1; shift ;;
      *) shift ;;
    esac
  done
  local raw
  if [ "$use_stdin" -eq 1 ]; then
    raw=$(cat)
  elif [ -n "$file" ]; then
    raw=$(cat "$file")
  else
    echo "add requires --file or --stdin" >&2
    exit 2
  fi

  # Write raw JSON to a temp file — do not use a heredoc for the interpreter
  # stdin (that would steal the proposal body from the pipe).
  local raw_file
  raw_file=$(mktemp)
  printf '%s' "$raw" > "$raw_file"
  # Hold the store lock across the exists-check / idempotent-or-collision
  # decision, the proposal publish, and the index append (C11), and
  # capture stdout so the stored id is known exactly (for the ingress
  # hook below) instead of being guessed from the index tail.
  acquire_store_lock
  local _add_out="$raw_file.out" _added_pid=""
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 - "$STORE" "$INDEX" "$raw_file" <<'PY' > "$_add_out" || { cat "$_add_out"; rm -f "$raw_file" "$_add_out"; release_store_lock; exit 1; }
import json, re, sys, hashlib, os, tempfile
from pathlib import Path
from datetime import datetime, timezone

import pathguard

store = Path(sys.argv[1])
index = Path(sys.argv[2])

def _atomic_write(_path, _obj):
    # Temp + fsync + rename in the same directory: readers never see a
    # torn proposal, and a crash cannot leave a truncated record (C11).
    _fd, _tmp = tempfile.mkstemp(dir=str(_path.parent),
                                 prefix=".proposal.", suffix=".tmp")
    try:
        with os.fdopen(_fd, "w") as _f:
            _f.write(json.dumps(_obj, indent=2, sort_keys=True) + "\n")
            _f.flush()
            os.fsync(_f.fileno())
        os.replace(_tmp, _path)
    except BaseException:
        try:
            os.unlink(_tmp)
        except OSError:
            pass
        raise

def _append_index(_entry):
    with open(index, "a") as f:
        f.write(json.dumps(_entry, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())
prop = json.loads(Path(sys.argv[3]).read_text())
if not isinstance(prop, dict):
    print(json.dumps({"ok": False, "error": "proposal_not_an_object"}))
    sys.exit(1)
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
if not prop.get("proposal_id"):
    blob = json.dumps(prop, sort_keys=True)
    prop["proposal_id"] = "prop_" + hashlib.sha256(blob.encode()).hexdigest()[:16]
pid = prop["proposal_id"]
if not pathguard.valid_proposal_id(pid):
    print(json.dumps({"ok": False, "error": "invalid_proposal_id"}))
    sys.exit(1)
# Ingress owns pipeline state (see header): strip approval/stamp-shaped
# fields, then overwrite status/timestamps/origin/class. `source` and
# `proposer` remain as untrusted labels only — nothing downstream may
# treat them as authenticated identity.
for _owned in ("approval", "approvals", "approver", "gate",
               "gate_requirement", "content_hash", "verified_hash",
               "scores", "evaluation", "provenance"):
    prop.pop(_owned, None)
prop["status"] = "queued"
prop["created_at"] = now
prop["updated_at"] = now
prop["origin"] = "organ"
# Class is re-derived store-side (same defect-fix inference the gate
# hook used to apply to the proposer-claimed class): a proposer can
# neither claim "routine" for a defect-fix to dodge the helm queue nor
# claim a critical class it was not routed as.
_desc = f"{prop.get('description') or ''} {prop.get('title') or ''}"
_targets = prop.get("target_paths") or prop.get("targets") or []
if re.search(r"defect|overwrite|regression|live code", _desc, re.I) \
        and isinstance(_targets, list) and len(_targets) > 0:
    prop["class"] = "defect-fix"
else:
    prop["class"] = "routine"
prop["proposal_class"] = prop["class"]
path = store / f"{pid}.json"
if path.is_file():
    # Idempotent re-add / collision refusal: identical content (hash
    # excludes exactly the ingress/stamp-owned fields) preserves the
    # stored record — re-adding must not reset an accepted/deployed
    # proposal or its stamp; a terminally rejected/rolled_back record
    # may be re-queued for a fresh evaluation. Different content under
    # an existing id is refused, never a silent overwrite.
    try:
        existing = json.loads(path.read_text())
    except Exception:
        existing = None
    if isinstance(existing, dict) and \
            pathguard.proposal_content_hash(existing) == \
            pathguard.proposal_content_hash(prop):
        if existing.get("status") in ("rejected", "rolled_back"):
            for _owned in ("approval", "approvals", "approver", "gate",
                           "gate_requirement", "content_hash",
                           "verified_hash", "scores", "evaluation",
                           "provenance"):
                existing.pop(_owned, None)
            existing["status"] = "queued"
            existing["created_at"] = now
            existing["updated_at"] = now
            existing["origin"] = "organ"
            existing["class"] = prop["class"]
            existing["proposal_class"] = prop["class"]
            _atomic_write(path, existing)
            _append_index({"proposal_id": pid, "status": "queued", "ts": now})
            print(json.dumps({"stored": str(path), "proposal_id": pid, "status": "queued", "requeued": True}, indent=2))
        else:
            _append_index({"proposal_id": pid, "status": existing.get("status"), "ts": now})
            print(json.dumps({"stored": str(path), "proposal_id": pid,
                              "status": existing.get("status"),
                              "already_stored": True}, indent=2))
        sys.exit(0)
    print(json.dumps({"ok": False, "error": "proposal_id_collision",
                      "proposal_id": pid}))
    sys.exit(1)
_atomic_write(path, prop)
_append_index({"proposal_id": pid, "status": prop["status"], "ts": now})
print(json.dumps({"stored": str(path), "proposal_id": pid, "status": prop["status"]}, indent=2))
PY
  cat "$_add_out"
  _added_pid=$(jq -r '.proposal_id // empty' "$_add_out" 2>/dev/null || true)
  rm -f "$raw_file" "$_add_out"
  # Release before the ingress hook: the gate call (timeout 60) must not
  # hold the store lock, and must not inherit fd 9.
  release_store_lock

  # ── Gated ingress (Phase C, Gated-Ingress Refactor 2026-11-20) ──────
  # Every proposal enters the substrate as an envelope through the
  # thalamic gate. Defect-fix class (re-derived store-side at ingress:
  # fix-shaped description + live target paths; a proposer-claimed
  # class is overwritten, never trusted) is
  # CRITICAL and routes to the helm decision queue under invariant I5 —
  # never only to the Sunday batch. Best-effort by design: a missing or
  # rejecting gate must never break the store; all hook output goes to
  # memory/self-mod/gate-ingress.log, stdout stays byte-identical.
  {
    local _pid _pfile _class _urgency _dest _gate _root _env_tmp _src _origin
    # The id THIS add stored (captured under the store lock) — never
    # the index tail, which under concurrency is another process's
    # proposal (duplicate ingress for one, none for the other).
    _pid="$_added_pid"
    _pfile="$STORE/${_pid}.json"
    _root="$(cd "$(dirname "$0")/../.." && pwd)"
    # Route through the gate LIBRARY directly (core/gate/envelope.py):
    # validation + registry routing + I5 enqueue, bounded and fast.
    # (gate.sh --envelope wraps the library in the thalamus's legacy
    # scoring machinery, whose _ensure_relay path can block for
    # minutes — the hook must never hang the store. Found by Phase F
    # probe 3, 2026-11-20.)
    _gate="$_root/core/gate/envelope.py"
    if [ -n "$_pid" ] && [ -f "$_pfile" ] && [ -f "$_gate" ]; then
      # Class/origin were overwritten store-side at ingress (cmd_add):
      # class is the store's own derivation and origin is always
      # "organ" — neither is proposer-claimed, so the envelope simply
      # carries the stored values. `source` stays an untrusted label
      # (source_id only; it confers no origin authority).
      _class=$(jq -r '.class // "routine"' "$_pfile")
      case "$_class" in
        defect-fix) _urgency="critical"; _dest="helm-queue" ;;
        *) _class="routine"; _urgency="routine"; _dest="self-mod-proposals" ;;
      esac
      _src=$(jq -r '.source // "proposal-store"' "$_pfile" | tr -c 'A-Za-z0-9._-' '-' | cut -c1-64)
      case "$_src" in [A-Za-z0-9]*) ;; *) _src="proposal-store" ;; esac
      # Origin is store-derived (B: proposer origin stripped); juno stays
      # distinct from atlas/organ (D: never alias identities).
      case "$_src" in juno) _origin="juno" ;; *) _origin="organ" ;; esac
      _env_tmp=$(mktemp)
      jq -nc --arg sid "env_${_pid#prop_}" --arg cls "$_class" \
         --arg urg "$_urgency" --arg dst "$_dest" \
         --arg src "$_src" --arg origin "$_origin" \
         --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
         --arg ref "$_pfile" --arg pid "$_pid" \
         '{signal_id:$sid, origin:$origin, source_id:$src,
           ts:$ts, type:("proposal." + $cls), urgency:$urg,
           destination:$dst,
           provenance:{parents:[$pid], evidence:[$src]},
           payload_ref:$ref}' > "$_env_tmp"
      gate_workspace="$WORKSPACE"
      env WORKSPACE="$gate_workspace" BRAIN_WORKSPACE="$gate_workspace" \
        timeout 60 python3 "$_gate" ingress "$_env_tmp" \
            >> "$WORKSPACE/memory/self-mod/gate-ingress.log" 2>&1 || true
      rm -f "$_env_tmp"
    fi
  } || true
}

cmd_list() {
  local status=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --status) status="$2"; shift 2 ;;
      *) shift ;;
    esac
  done
  python3 - "$STORE" "$status" <<'PY'
import json, sys
from pathlib import Path
store = Path(sys.argv[1])
want = sys.argv[2] or ""
rows = []
for p in sorted(store.glob("*.json")):
    if p.name == "index.jsonl":
        continue
    try:
        d = json.loads(p.read_text())
    except Exception:
        continue
    if want and d.get("status") != want:
        continue
    rows.append({
        "proposal_id": d.get("proposal_id"),
        "status": d.get("status"),
        "module": d.get("module"),
        "target_paths": d.get("target_paths") or d.get("targets"),
        "pre_utility": (d.get("scores") or {}).get("pre_utility"),
    })
print(json.dumps(rows, indent=2))
PY
}

cmd_get() {
  local id=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --id) id="$2"; shift 2 ;;
      *) shift ;;
    esac
  done
  [ -n "$id" ] || { echo "get requires --id" >&2; exit 2; }
  valid_pid "$id" || { echo "invalid proposal id: $id" >&2; exit 2; }
  local f="$STORE/$id.json"
  [ -f "$f" ] || { echo "not found: $id" >&2; exit 1; }
  cat "$f"
}

cmd_set_status() {
  local id="" status=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --id) id="$2"; shift 2 ;;
      --status) status="$2"; shift 2 ;;
      *) shift ;;
    esac
  done
  [ -n "$id" ] && [ -n "$status" ] || { echo "set-status requires --id and --status" >&2; exit 2; }
  valid_pid "$id" || { echo "invalid proposal id: $id" >&2; exit 2; }
  # "accepted" is not settable here: acceptance is stamped only by
  # evaluate-proposal.sh, bound to the evaluated content hash (C3/C4).
  # Any other status string is likewise refused rather than recorded.
  case "$status" in
    queued|ranked|rejected|deployed|rolled_back) ;;
    *) echo "set-status: status not settable via store: $status" >&2; exit 2 ;;
  esac
  acquire_store_lock
  python3 - "$STORE/$id.json" "$status" "$INDEX" <<'PY' || { release_store_lock; exit 1; }
import json, sys, os, tempfile
from pathlib import Path
from datetime import datetime, timezone
path = Path(sys.argv[1])
status = sys.argv[2]
index = Path(sys.argv[3])
d = json.loads(path.read_text())
d["status"] = status
if status in ("queued", "ranked", "rejected", "rolled_back"):
    # Leaving (or never reaching) acceptance voids any prior stamp, so a
    # stale content_hash can never ride a later status flip.
    d["content_hash"] = None
    if isinstance(d.get("evaluation"), dict):
        d["evaluation"] = {**d["evaluation"], "accepted": False}
d["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
_fd, _tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".proposal.", suffix=".tmp")
with os.fdopen(_fd, "w") as _f:
    _f.write(json.dumps(d, indent=2, sort_keys=True) + "\n")
    _f.flush()
    os.fsync(_f.fileno())
os.replace(_tmp, path)
with open(index, "a") as f:
    f.write(json.dumps({"proposal_id": d["proposal_id"], "status": status, "ts": d["updated_at"]}, sort_keys=True) + "\n")
    f.flush()
    os.fsync(f.fileno())
print(json.dumps({"proposal_id": d["proposal_id"], "status": status}))
PY
  release_store_lock
}

case "${1:-}" in
  add) shift; cmd_add "$@" ;;
  list) shift; cmd_list "$@" ;;
  get) shift; cmd_get "$@" ;;
  set-status) shift; cmd_set_status "$@" ;;
  *)
    echo "Usage: $0 {add|list|get|set-status} ..." >&2
    exit 2
    ;;
esac
