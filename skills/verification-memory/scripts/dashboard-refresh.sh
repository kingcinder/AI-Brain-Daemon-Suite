#!/bin/bash
# dashboard-refresh.sh — regenerate every organ fragment, then rebuild dashboard.
set -u
WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
fail=0; ok=0
for s in "$WORKSPACE"/skills/*/scripts/generate-dashboard.sh; do
  [ -x "$s" ] || continue
  if timeout 60 "$s" >/dev/null 2>&1; then ok=$((ok+1)); else fail=$((fail+1)); echo "dashboard-refresh: FAILED $s" >&2; fi
done
bash "$WORKSPACE/core/dashboard/dashboard-builder.sh" >/dev/null 2>&1 || fail=$((fail+1))
echo "dashboard-refresh $(date -Is): fragments ok=$ok fail=$fail"
[ "$fail" -eq 0 ]
