#!/bin/bash
# kill-switch.sh — operator freeze for the live deployment (pen-test
# C12/C17: no kill-switch existed; immune-RED is substring-bypassable and
# only suppresses ingress).
#
# Canonical name/location:
#   ${AIBRAIN_KILL_SWITCH_FILE:-$HOME/.atlas-brain/KILL_SWITCH}
# Deliberately OUTSIDE the workspace: a state restore or workspace rebuild
# must not silently clear a freeze, and organ state writes under
# $WORKSPACE/memory/ never touch it.
#
# Legacy location, also honored everywhere (docs/helm-queue-auth.md):
#   ${BRAIN_KILL_SWITCH_FILE:-$WORKSPACE/memory/KILL_SWITCH}
# Either file freezes; `engage` always creates the canonical file (so the
# freeze survives a state restore replacing memory/), `release` clears
# both, and `status` reports either.
#
# Checked by: brain-daemon.sh (every job firing), bin/openclaw and
# bin/helm-keeper{,-shadow} (mutations/drops refused), atlas-ask,
# core/agent-loop/agent-loop.sh, core/self-mod/run-pipeline.sh and
# check-tier.sh promotion. It does NOT stop already-running job children
# or the keeper/dashboard units — break-glass unit stop is in RECOVERY.md.
# state-restore.sh requires the canonical file specifically: a restore
# replaces memory/, so the legacy file alone cannot hold the freeze.
#
# Honest limit: everything runs as one uid, so this is an operator freeze,
# not a security boundary against same-uid code. Its value is that no
# normal organ/pipeline/agent path clears it; only an operator running
# `kill-switch.sh release` (or deleting both files by hand) does.
set -Eeuo pipefail
umask 077

KILL_SWITCH_FILE="${AIBRAIN_KILL_SWITCH_FILE:-$HOME/.atlas-brain/KILL_SWITCH}"
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
LEGACY_KILL_SWITCH_FILE="${BRAIN_KILL_SWITCH_FILE:-$WORKSPACE/memory/KILL_SWITCH}"

usage() {
  cat <<'EOF'
Usage: kill-switch.sh engage [reason...] | release | status

  engage [reason]  freeze: daemon skips every job firing; helm queue
                   mutations/drops, self-mod pipeline, agent loop and
                   tier promotion refuse
  release          clear the freeze, both locations (operator only)
  status           print state; exit 0 = engaged, 1 = not engaged

Canonical file: ${AIBRAIN_KILL_SWITCH_FILE:-~/.atlas-brain/KILL_SWITCH}
Legacy file (also honored): ${BRAIN_KILL_SWITCH_FILE:-$WORKSPACE/memory/KILL_SWITCH}
EOF
}

[ -n "${HOME:-}" ] || { echo "kill-switch: HOME is not set" >&2; exit 1; }
CMD="${1:-status}"
case "$CMD" in
  engage)
    shift
    REASON="${*:-no reason given}"
    if [ -L "$KILL_SWITCH_FILE" ] || [ -L "$LEGACY_KILL_SWITCH_FILE" ]; then
      echo "kill-switch: refusing symlinked switch file" >&2
      exit 1
    fi
    if [ -e "$KILL_SWITCH_FILE" ]; then
      echo "kill-switch: already engaged:"
      cat "$KILL_SWITCH_FILE"
      [ -e "$LEGACY_KILL_SWITCH_FILE" ] && echo "kill-switch: legacy file also present: $LEGACY_KILL_SWITCH_FILE"
      exit 0
    fi
    mkdir -p "$(dirname "$KILL_SWITCH_FILE")"
    TMP="${KILL_SWITCH_FILE}.tmp-$$"
    {
      echo "engaged_utc=$(date -u +%Y%m%dT%H%M%SZ)"
      echo "reason=$REASON"
      echo "engaged_by=${USER:-unknown} pid=$$"
    } > "$TMP"
    chmod 600 "$TMP"
    mv "$TMP" "$KILL_SWITCH_FILE"
    echo "kill-switch: ENGAGED ($KILL_SWITCH_FILE)"
    [ -e "$LEGACY_KILL_SWITCH_FILE" ] && echo "  legacy file also present: $LEGACY_KILL_SWITCH_FILE"
    echo "  daemon jobs, helm queue, self-mod pipeline, agent loop, and tier promotion are frozen."
    echo "  Release with: scripts/kill-switch.sh release"
    ;;
  release)
    if [ -L "$KILL_SWITCH_FILE" ] || [ -L "$LEGACY_KILL_SWITCH_FILE" ]; then
      echo "kill-switch: refusing symlinked switch file" >&2
      exit 1
    fi
    RELEASED_ANY=0
    for f in "$KILL_SWITCH_FILE" "$LEGACY_KILL_SWITCH_FILE"; do
      if [ -e "$f" ]; then
        echo "kill-switch: was engaged ($f):"
        cat "$f" 2>/dev/null || true
        rm -f "$f"
        RELEASED_ANY=1
      fi
    done
    if [ "$RELEASED_ANY" -eq 1 ]; then
      echo "kill-switch: RELEASED"
    else
      echo "kill-switch: not engaged (nothing to release)"
    fi
    ;;
  status)
    ENGAGED=0
    for f in "$KILL_SWITCH_FILE" "$LEGACY_KILL_SWITCH_FILE"; do
      if [ -e "$f" ]; then
        echo "kill-switch: ENGAGED ($f)"
        cat "$f" 2>/dev/null || true
        ENGAGED=1
      fi
    done
    [ "$ENGAGED" -eq 1 ] && exit 0
    echo "kill-switch: not engaged"
    exit 1
    ;;
  --help|-h|help)
    usage
    ;;
  *)
    echo "kill-switch: unknown command: $CMD" >&2
    usage >&2
    exit 2
    ;;
esac
