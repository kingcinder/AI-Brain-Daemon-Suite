#!/bin/bash
# dashboard-refresh.sh — regenerate every organ fragment, rebuild dashboard,
# then FAIL LOUD if any fragment parameter is a placeholder.
#
# The page is still built and published first (a warned page beats no page),
# but a fragment carrying unmeasured/default/never/0.00-placeholder values,
# or stale (>15min) data, makes this job exit nonzero with every offending
# organ/parameter named on stderr. Silent placeholder dashboards are the
# failure this exists to kill: the daemon job must go red, not scroll past.
# The same check rides immune-patrol.sh, where each violating organ
# accumulates immune cells (1 yellow-green, 2 orange, 3 red/jam).
set -u
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
fail=0; ok=0
export BRAIN_DASHBOARD_DEFER_BUILD=1
for s in "$WORKSPACE"/skills/*/scripts/generate-dashboard.sh; do
  [ -x "$s" ] || continue
  if timeout 60 "$s" >/dev/null 2>&1; then ok=$((ok+1)); else fail=$((fail+1)); echo "dashboard-refresh: FAILED $s" >&2; fi
done
if ! timeout 120 bash "$WORKSPACE/core/dashboard/dashboard-builder.sh" --force >/dev/null 2>&1; then
  fail=$((fail+1)); echo "dashboard-refresh: FAILED dashboard-builder.sh" >&2
fi
# Measured check: scanner lives with the immune organ. Prefer the workspace
# copy; fall back to the copy beside this script's tree (fixture workspaces).
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MEASURED_CHECK="$WORKSPACE/skills/immune-system-memory/scripts/dashboard-measured-check.py"
[ -f "$MEASURED_CHECK" ] || MEASURED_CHECK="$SCRIPT_DIR/../../immune-system-memory/scripts/dashboard-measured-check.py"
if [ -f "$MEASURED_CHECK" ]; then
  if ! BRAIN_WORKSPACE="$WORKSPACE" python3 "$MEASURED_CHECK" --format text >&2; then
    fail=$((fail+1))
    echo "dashboard-refresh: PLACEHOLDER/STALE dashboard fragments above — refresh FAILED LOUD (immune station will accumulate cells per violating organ)" >&2
  fi
else
  fail=$((fail+1))
  echo "dashboard-refresh: FAILED measured-check scanner missing ($MEASURED_CHECK) — cannot certify fragments measured" >&2
fi
echo "dashboard-refresh $(date -Is): fragments ok=$ok fail=$fail"
[ "$fail" -eq 0 ] || echo "dashboard-refresh: FAILING (fail=$fail) — see stderr above" >&2
[ "$fail" -eq 0 ]
