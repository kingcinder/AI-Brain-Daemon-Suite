#!/bin/bash
# helm-log-rotate.sh - bounded copy-truncate rotation for harness logs.
# Usage: helm-log-rotate.sh <dir> [<dir>...]
# Rotates *.log / *.jsonl larger than HELM_LOG_MAX_BYTES (default 10 MiB)
# to <file>.1 (single generation), truncating in place so open append
# fds keep working. Exempt: brain-signals.jsonl (line-count checkpoints)
# and keeper-owned spawn-queue/results/deadletter ledgers.
# Prints "rotated <path>" per rotation. Non-zero if a dir arg is bad.
set -u
MAX="${HELM_LOG_MAX_BYTES:-10485760}"
case "$MAX" in ''|*[!0-9]*) MAX=10485760 ;; esac
[ "$MAX" -ge 65536 ] || MAX=65536
rc=0
for dir in "$@"; do
  if [ ! -d "$dir" ]; then echo "helm-log-rotate: not a directory: $dir" >&2; rc=1; continue; fi
  find "$dir" -maxdepth 2 -type f \( -name '*.log' -o -name '*.jsonl' \) -size +"${MAX}"c -print0 2>/dev/null |
  while IFS= read -r -d '' f; do
    case "$(basename "$f")" in
      brain-signals.jsonl|spawn-queue.jsonl|spawn-results.jsonl|spawn-deadletter.jsonl) continue ;;
    esac
    (
      flock -n 9 || exit 0
      sz=$(stat -c %s "$f" 2>/dev/null || echo 0)
      [ "$sz" -gt "$MAX" ] || exit 0
      cp -p "$f" "$f.1" 2>/dev/null || exit 0
      : > "$f" 2>/dev/null || exit 0
      echo "rotated $f"
    ) 9>"$f.rotate.lock"
  done
done
exit "$rc"
