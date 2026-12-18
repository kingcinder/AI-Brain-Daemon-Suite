#!/bin/bash
# deploy-proposal.sh — Deploy an *accepted* proposal under RWLock + divergence re-check.
#
# Steps (all under the write lock, acquired first — no check/backup
# TOCTOU window):
#   1. Acquire write lock
#   2. Re-run check-target (+ optional re-eval)
#   3. Create baseline snapshot (state files); backup target files
#   4. Divergence check; fresh snapshot if retest required
#   5. Re-run check-target and re-backup immediately before apply
#   6. apply-patch to live suite root
#   7. Point LKG; provenance; release lock
#   8. Write deploy record (incl. canonical accepted targets) for monitor
#
# Usage:
#   deploy-proposal.sh --proposal PATH.json [--suite-root PATH] [--skip-eval]
# Env: WORKSPACE

set -euo pipefail

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SELF_DIR/../.." && pwd)"
SUITE_ROOT="$ROOT"
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
PROPOSAL=""
SKIP_EVAL=0
LOCK_DIR=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --proposal) PROPOSAL="$2"; shift 2 ;;
    --suite-root) SUITE_ROOT="$2"; shift 2 ;;
    --workspace) WORKSPACE="$2"; shift 2 ;;
    --skip-eval) SKIP_EVAL=1; shift ;;
    *) echo "deploy-proposal: unknown option: $1" >&2; exit 2 ;;
  esac
done

[ -f "$PROPOSAL" ] || { echo "deploy requires --proposal" >&2; exit 2; }
PID=$(jq -r '.proposal_id // empty' "$PROPOSAL")
# proposal_id becomes a path component (backups/<id>/, deploys/<id>.json,
# proposals/<id>.json) — validate with the shared pathguard definition
# before any filesystem use.
valid_pid() {
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 -c \
    'import pathguard, sys; sys.exit(0 if pathguard.valid_proposal_id(sys.argv[1]) else 1)' "$1"
}
valid_pid "$PID" || { echo "{\"error\":\"invalid_proposal_id\"}" >&2; exit 1; }
# Content hash binding (P6 C2, C4): acceptance/evaluation is for specific
# content. Hash at entry, require it unchanged before apply; with
# --skip-eval additionally require the STORE record for this id to carry
# evaluate's stamp for exactly this hash — skip-eval must never mean
# skip-acceptance, and the handed file's own status/content_hash fields
# are self-asserted (anyone can compute the unkeyed hash), so they prove
# nothing without the store-side stamp evaluate wrote after comparing
# the store record to the bytes it actually evaluated.
proposal_hash() {
  PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 -c \
    'import json,pathguard,sys; print(pathguard.proposal_content_hash(json.load(open(sys.argv[1]))))' "$1"
}
CONTENT_HASH=$(proposal_hash "$PROPOSAL")
if [ "$SKIP_EVAL" -eq 1 ]; then
  STORE_FILE="$WORKSPACE/memory/self-mod/proposals/${PID}.json"
  if [ ! -f "$STORE_FILE" ]; then
    echo "{\"error\":\"skip_eval_requires_store_stamped_proposal\",\"reason\":\"no_store_record\"}" >&2
    exit 1
  fi
  # The store record must be the accepted, hash-bound stamp for the
  # exact content being deployed: status, top-level stamp, and the
  # evaluation record's hash/accepted flag must all agree with the
  # handed file's content hash. A retained/forged copy whose content
  # differs from what evaluate stamped is refused here.
  if ! jq -e --arg h "$CONTENT_HASH" \
      '.status == "accepted" and .content_hash == $h
       and (.evaluation.accepted == true)
       and (.evaluation.content_hash == $h)' \
      "$STORE_FILE" >/dev/null 2>&1; then
    echo "{\"error\":\"skip_eval_requires_store_stamped_proposal\",\"reason\":\"store_stamp_mismatch\"}" >&2
    exit 1
  fi
  if [ "$(proposal_hash "$STORE_FILE")" != "$CONTENT_HASH" ]; then
    echo "{\"error\":\"skip_eval_requires_store_stamped_proposal\",\"reason\":\"store_content_mismatch\"}" >&2
    exit 1
  fi
fi
LOCK_DIR="${LOCK_DIR:-$WORKSPACE/memory/locks/self-mod-deploy}"
# shellcheck source=/dev/null
source "$ROOT/core/locks/rwlock.sh"

# Write lock FIRST, before check-target: checking, evaluating, backing
# up, and only then locking was a TOCTOU window — the tree (manifests,
# ownership, target contents) could change between the gate verdict /
# backup and the apply, so the deploy wrote against a stale verdict and
# rollback restored a stale backup. Everything below runs under the
# lock, and the final check + backup are redone immediately before
# apply regardless of divergence.
if ! rwlock_write_acquire "$LOCK_DIR" 120 20; then
  echo '{"error":"write_lock_failed"}' >&2
  exit 1
fi
DEPLOY_CHECK=$(mktemp "${TMPDIR:-/tmp}/aibrain-deploy-check.XXXXXX")
cleanup_deploy() {
  rm -f "$DEPLOY_CHECK"
  rwlock_write_release "$LOCK_DIR" || true
}
trap cleanup_deploy EXIT

# accepted[].target is the gate's canonical form of every write path
# (target_paths + files map + patch headers). Backing up the proposal's
# raw spellings instead would let traversal aliases write backup files
# outside BACKUP_DIR and miss files-map/patch-only targets.
run_check() {
  bash "$SELF_DIR/check-target.sh" --suite-root "$SUITE_ROOT" --proposal "$PROPOSAL" >"$DEPLOY_CHECK" \
    || { echo "deploy: target check failed"; cat "$DEPLOY_CHECK"; exit 1; }
}
BACKUP_DIR="$WORKSPACE/memory/self-mod/backups/$PID"
run_backup() {
  # Fresh backup each time: stale files from an earlier deploy of the
  # same id must not survive into this deploy's rollback set. BACKUP_DIR
  # is built from the validated PID; refuse a symlinked backup dir.
  if [ -L "$BACKUP_DIR" ]; then
    echo "deploy: backup dir is a symlink; refusing" >&2; exit 1
  fi
  rm -rf "$BACKUP_DIR"
  mkdir -p "$BACKUP_DIR"
  local t src
  while IFS= read -r t; do
    [ -z "$t" ] && continue
    src="$SUITE_ROOT/$t"
    mkdir -p "$BACKUP_DIR/$(dirname "$t")"
    if [ -f "$src" ]; then
      cp -a "$src" "$BACKUP_DIR/$t"
    else
      echo "__MISSING__" > "$BACKUP_DIR/$t.missing"
    fi
  done < <(jq -r '[.accepted[].target] | unique[]' "$DEPLOY_CHECK")
}

run_check

# Optional re-eval unless skip (under lock: the sandbox copy is of the
# same tree the gate just judged)
if [ "$SKIP_EVAL" -eq 0 ]; then
  EVAL=$(bash "$SELF_DIR/evaluate-proposal.sh" --proposal "$PROPOSAL" --suite-root "$SUITE_ROOT" --workspace "$WORKSPACE")
  ACC=$(echo "$EVAL" | jq -r .accepted)
  if [ "$ACC" != "true" ]; then
    echo "$EVAL" | jq -c '{proposal_id, accepted:false, stage:"pre-deploy-eval", reason, utility}'
    exit 1
  fi
  if [ "$(proposal_hash "$PROPOSAL")" != "$CONTENT_HASH" ]; then
    echo '{"error":"proposal_content_changed_during_eval"}' >&2
    exit 1
  fi
  # The bytes evaluate judged (its snapshot hash, reported in the eval
  # result) must be the bytes about to deploy — not merely an unchanged
  # handed file (C4: PID aliasing evaluated one proposal and stamped/
  # deployed another under the same id).
  EVAL_HASH=$(echo "$EVAL" | jq -r '.content_hash // ""')
  if [ -z "$EVAL_HASH" ] || [ "$EVAL_HASH" != "$CONTENT_HASH" ]; then
    echo '{"error":"evaluated_content_hash_mismatch"}' >&2
    exit 1
  fi
  rwlock_write_heartbeat "$LOCK_DIR"
fi

# Snapshot workspace state + backup target files
SNAP=$(WORKSPACE="$WORKSPACE" bash "$ROOT/core/snapshot/snapshot.sh" create --label "pre-deploy-$PID")
SNAP_ID=$(echo "$SNAP" | jq -r .snapshot_id)
run_backup

# Divergence check
DIV=$(WORKSPACE="$WORKSPACE" bash "$ROOT/core/snapshot/snapshot.sh" divergence-check --baseline "$SNAP_ID" || true)
RETEST=$(echo "$DIV" | jq -r '.retest_required // false')
if [ "$RETEST" = "true" ]; then
  # Fresh snapshot (state moved under us); the re-check/re-backup below
  # is unconditional, divergence or not.
  SNAP=$(WORKSPACE="$WORKSPACE" bash "$ROOT/core/snapshot/snapshot.sh" create --label "retest-deploy-$PID")
  SNAP_ID=$(echo "$SNAP" | jq -r .snapshot_id)
fi

# Final re-check + re-backup under the lock, immediately before apply:
# the verdict and the rollback set must describe the tree as it is now,
# not as it was before evaluation.
run_check
run_backup
rwlock_write_heartbeat "$LOCK_DIR"

# Final binding check under the write lock, immediately before apply:
# the bytes about to land must be the bytes that were evaluated/accepted.
if [ "$(proposal_hash "$PROPOSAL")" != "$CONTENT_HASH" ]; then
  echo '{"error":"proposal_content_changed_before_apply"}' >&2
  exit 1
fi

# Apply to live suite
APPLY=$(bash "$SELF_DIR/apply-patch.sh" --suite-root "$SUITE_ROOT" --proposal "$PROPOSAL")
OK=$(echo "$APPLY" | jq -r .ok)
if [ "$OK" != "true" ]; then
  echo "$APPLY" | jq -c --arg pid "$PID" '{proposal_id:$pid, deployed:false, apply:.}'
  exit 1
fi

# Post-deploy LKG snapshot
POST=$(WORKSPACE="$WORKSPACE" bash "$ROOT/core/snapshot/snapshot.sh" create --label "post-deploy-$PID")
POST_ID=$(echo "$POST" | jq -r .snapshot_id)

# Deploy record for monitor
mkdir -p "$WORKSPACE/memory/self-mod/deploys"
TS=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
# Baseline metrics for the monitor (fix 2026-11-19, Atlas): embed the measured
# pre-deploy baseline in the record. Without it, monitor.sh falls back to a
# default task_success baseline of 1.0 and rolls the deploy back against
# whatever the live sweep happens to read — that artifact killed
# prop_f8123e6a5856f7bc on 2026-11-16 (live 0.7 was measured BEFORE its deploy).
BASELINE_JSON="null"
if [ -f "$WORKSPACE/memory/self-mod/baseline-metrics.json" ]; then
  BASELINE_JSON=$(cat "$WORKSPACE/memory/self-mod/baseline-metrics.json")
fi
RECORD=$(jq -nc \
  --arg pid "$PID" \
  --arg ts "$TS" \
  --arg snap "$SNAP_ID" \
  --arg post "$POST_ID" \
  --arg backup "$BACKUP_DIR" \
  --arg suite "$SUITE_ROOT" \
  --arg chash "$CONTENT_HASH" \
  --argjson apply "$APPLY" \
  --argjson accepted "$(jq -c '.accepted' "$DEPLOY_CHECK")" \
  --arg module "$(jq -r '.module // empty' "$DEPLOY_CHECK")" \
  --argjson div "$DIV" \
  --argjson baseline "$BASELINE_JSON" \
  '{
    proposal_id: $pid,
    content_hash: $chash,
    module: (if $module == "" then null else $module end),
    deployed_at: $ts,
    pre_snapshot: $snap,
    post_snapshot: $post,
    backup_dir: $backup,
    suite_root: $suite,
    accepted: $accepted,
    apply: $apply,
    divergence_at_deploy: $div,
    baseline_metrics: $baseline,
    monitor: {status: "active", breaches: []},
    rolled_back: false
  }')
echo "$RECORD" > "$WORKSPACE/memory/self-mod/deploys/${PID}.json"
echo "$PID" > "$WORKSPACE/memory/self-mod/deploys/LATEST"

# Update proposal status
if [ -f "$WORKSPACE/memory/self-mod/proposals/${PID}.json" ]; then
  WORKSPACE="$WORKSPACE" bash "$SELF_DIR/proposal-store.sh" set-status --id "$PID" --status deployed >/dev/null || true
fi

# Provenance
WORKSPACE="$WORKSPACE" bash "$ROOT/core/provenance/log-provenance.sh" append \
  --proposal-id "$PID" \
  --content "deployed:$PID:$POST_ID" \
  --parent-hash "$SNAP_ID" \
  --proposer "deploy-proposal" \
  --sandbox-score 1 \
  --utility-score "$(jq -r '.scores.post_utility // 0' "$PROPOSAL" 2>/dev/null || echo 0)" \
  --rollback-status none >/dev/null 2>&1 || true

echo "$RECORD" | jq .
# lock released by trap
