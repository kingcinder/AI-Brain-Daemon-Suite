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

set -euo pipefail

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
# proposal_id becomes proposals/<id>.json — it must be a single safe path
# component (pathguard.valid_proposal_id, the shared definition), never a
# traversal spelling like ../escaped that writes outside the store.
valid_pid() {
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 -c \
    'import pathguard, sys; sys.exit(0 if pathguard.valid_proposal_id(sys.argv[1]) else 1)' "$1"
}

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
STORE="$WORKSPACE/memory/self-mod/proposals"
INDEX="$STORE/index.jsonl"

mkdir -p "$STORE"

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
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 - "$STORE" "$INDEX" "$raw_file" <<'PY' || { rm -f "$raw_file"; exit 1; }
import json, sys, hashlib
from pathlib import Path
from datetime import datetime, timezone

import pathguard

store = Path(sys.argv[1])
index = Path(sys.argv[2])
prop = json.loads(Path(sys.argv[3]).read_text())
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
if not prop.get("proposal_id"):
    blob = json.dumps(prop, sort_keys=True)
    prop["proposal_id"] = "prop_" + hashlib.sha256(blob.encode()).hexdigest()[:16]
prop.setdefault("status", "queued")
prop.setdefault("created_at", now)
prop.setdefault("updated_at", now)
pid = prop["proposal_id"]
if not pathguard.valid_proposal_id(pid):
    print(json.dumps({"ok": False, "error": "invalid_proposal_id"}))
    sys.exit(1)
path = store / f"{pid}.json"
path.write_text(json.dumps(prop, indent=2, sort_keys=True) + "\n")
with open(index, "a") as f:
    f.write(json.dumps({"proposal_id": pid, "status": prop["status"], "ts": now}, sort_keys=True) + "\n")
print(json.dumps({"stored": str(path), "proposal_id": pid, "status": prop["status"]}, indent=2))
PY
  rm -f "$raw_file"

  # ── Gated ingress (Phase C, Gated-Ingress Refactor 2026-11-20) ──────
  # Every proposal enters the substrate as an envelope through the
  # thalamic gate. Defect-fix class (explicit class/proposal_class
  # field, or inferred: fix-shaped description + live target paths) is
  # CRITICAL and routes to the helm decision queue under invariant I5 —
  # never only to the Sunday batch. Best-effort by design: a missing or
  # rejecting gate must never break the store; all hook output goes to
  # memory/self-mod/gate-ingress.log, stdout stays byte-identical.
  {
    local _pid _pfile _class _urgency _dest _gate _root _env_tmp _src _origin
    _pid=$(tail -n 1 "$INDEX" 2>/dev/null | jq -r '.proposal_id // empty' 2>/dev/null || true)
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
      _class=$(jq -r '.class // .proposal_class // ""' "$_pfile")
      if [ -z "$_class" ]; then
        if jq -e '((.description // "") + " " + (.title // "")) | test("defect|overwrite|regression|live code"; "i")' "$_pfile" >/dev/null 2>&1 \
           && [ "$(jq -r '(.target_paths // .targets // []) | length' "$_pfile")" -gt 0 ]; then
          _class="defect-fix"
        else
          _class="routine"
        fi
      fi
      case "$_class" in
        defect-fix|defect_fix|critical-fix) _urgency="critical"; _dest="helm-queue" ;;
        *) _urgency="routine"; _dest="self-mod-proposals" ;;
      esac
      # Origin/source preserve the proposer: .origin if it is a valid
      # envelope origin, else derived from .source ("atlas"/"juno"/
      # "organ" pass through; any other named source is an organ-side
      # producer, kept verbatim as source_id). Never hardcode juno.
      _src=$(jq -r '.source // "proposal-store"' "$_pfile")
      _origin=$(jq -r '.origin // ""' "$_pfile")
      case "$_origin" in
        external|organ|atlas|juno|job|supra) ;;
        *)
          case "$_src" in
            atlas|juno|external|job|supra) _origin="$_src" ;;
            *) _origin="organ" ;;
          esac
          ;;
      esac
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
  python3 - "$STORE/$id.json" "$status" "$INDEX" <<'PY'
import json, sys
from pathlib import Path
from datetime import datetime, timezone
path = Path(sys.argv[1])
status = sys.argv[2]
index = Path(sys.argv[3])
d = json.loads(path.read_text())
d["status"] = status
d["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
path.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n")
with open(index, "a") as f:
    f.write(json.dumps({"proposal_id": d["proposal_id"], "status": status, "ts": d["updated_at"]}, sort_keys=True) + "\n")
print(json.dumps({"proposal_id": d["proposal_id"], "status": status}))
PY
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
