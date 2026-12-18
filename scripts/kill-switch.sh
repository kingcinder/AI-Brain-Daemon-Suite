#!/bin/bash
# kill-switch.sh — operator freeze for the live deployment (pen-test
# C12/C17: no kill-switch existed; immune-RED is substring-bypassable and
# only suppresses ingress).
#
# Canonical name/location (coordinate here, nowhere else):
#   ${AIBRAIN_KILL_SWITCH_FILE:-$HOME/.atlas-brain/KILL_SWITCH}
# Deliberately OUTSIDE the workspace: a state restore or workspace rebuild
# must not silently clear a freeze, and organ state writes under
# $WORKSPACE/memory/ never touch it.
#
# Checked by: brain-daemon.sh (every job firing is skipped while engaged),
# core/self-mod/run-pipeline.sh and core/agent-loop/agent-loop.sh (refuse
# to start). It does NOT stop already-running job children or the keeper/
# dashboard units — break-glass unit stop is in RECOVERY.md.
#
# Honest limit: everything runs as one uid, so this is an operator freeze,
# not a security boundary against same-uid code. Its value is that no
# normal organ/pipeline/agent path clears it; only an operator running
# `kill-switch.sh release` (or deleting the file by hand) does.
set -Eeuo pipefail
umask 077

KILL_SWITCH_FILE="${AIBRAIN_KILL_SWITCH_FILE:-$HOME/.atlas-brain/KILL_SWITCH}"

usage() {
  cat <<'EOF'
Usage: kill-switch.sh engage [reason...] | release | status

  engage [reason]  freeze: daemon skips every job firing; self-mod
                   pipeline and agent loop refuse to start
  release          clear the freeze (operator action only)
  status           print state; exit 0 = engaged, 1 = not engaged

File: ${AIBRAIN_KILL_SWITCH_FILE:-~/.atlas-brain/KILL_SWITCH}
EOF
}

[ -n "${HOME:-}" ] || { echo "kill-switch: HOME is not set" >&2; exit 1; }
CMD="${1:-status}"
case "$CMD" in
  engage)
    shift
    REASON="${*:-no reason given}"
    if [ -L "$KILL_SWITCH_FILE" ]; then
      echo "kill-switch: refusing symlinked switch file: $KILL_SWITCH_FILE" >&2
      exit 1
    fi
    if [ -e "$KILL_SWITCH_FILE" ]; then
      echo "kill-switch: already engaged:"
      cat "$KILL_SWITCH_FILE"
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
    echo "  daemon jobs, self-mod pipeline, and agent loop are frozen."
    echo "  Release with: scripts/kill-switch.sh release"
    ;;
  release)
    if [ -L "$KILL_SWITCH_FILE" ]; then
      echo "kill-switch: refusing symlinked switch file: $KILL_SWITCH_FILE" >&2
      exit 1
    fi
    if [ -e "$KILL_SWITCH_FILE" ]; then
      echo "kill-switch: was engaged:"
      cat "$KILL_SWITCH_FILE"
      rm -f "$KILL_SWITCH_FILE"
      echo "kill-switch: RELEASED"
    else
      echo "kill-switch: not engaged (nothing to release)"
    fi
    ;;
  status)
    if [ -e "$KILL_SWITCH_FILE" ]; then
      echo "kill-switch: ENGAGED ($KILL_SWITCH_FILE)"
      cat "$KILL_SWITCH_FILE" 2>/dev/null || true
      exit 0
    fi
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
