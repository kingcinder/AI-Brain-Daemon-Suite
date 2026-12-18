#!/bin/bash
# Exercise real state writers in a disposable workspace, with inert side effects.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP=$(mktemp -d)
trap 'case "$TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$TMP";; *) echo "REFUSING rm -rf outside /tmp: $TMP" >&2;; esac' EXIT
export WORKSPACE="$TMP/workspace" OPENCLAW_WORKSPACE="$TMP/workspace"
SCRIPTS="$TMP/acc/scripts"
mkdir -p "$WORKSPACE/memory" "$SCRIPTS"
for script in conflict-state-io.sh flag-attention.sh load-state.sh log-conflict.sh; do
  cp "$ROOT/skills/anterior-cingulate-memory/scripts/$script" "$SCRIPTS/$script"
done
for script in sync-state.sh log-event.sh; do
  printf '#!/bin/bash\nexit 0\n' > "$SCRIPTS/$script"
  chmod +x "$SCRIPTS/$script"
done
# Concurrent installer initialization must use the same lock and preserve
# an existing state. All side effects are confined to the disposable fixture.
cp "$ROOT/skills/anterior-cingulate-memory/install.sh" "$TMP/acc/install.sh"
(
  export WORKSPACE="$TMP/init-workspace" OPENCLAW_WORKSPACE="$TMP/init-workspace"
  state="$WORKSPACE/memory/conflict-state.json"
  mkdir -p "$WORKSPACE/memory"
  # While another process owns the state lock, the installer must not publish.
  exec 8>"$state.lock"
  flock -x 8
  ( exec 8>&-; bash "$TMP/acc/install.sh" >/dev/null ) &
  installer=$!
  sleep 0.2
  [[ ! -e "$state" ]]
  flock -u 8
  exec 8>&-
  wait "$installer"
  jq -e '.version == "1.0" and .stats.totalConflictsLogged == 0' "$state" >/dev/null
  before=$(sha256sum "$state")
  pids=()
  for i in $(seq 1 4); do
    bash "$TMP/acc/install.sh" >/dev/null &
    pids+=("$!")
  done
  for pid in "${pids[@]}"; do wait "$pid"; done
  [[ "$before" == "$(sha256sum "$state")" ]]
)
STATE="$WORKSPACE/memory/conflict-state.json"
cat > "$STATE" <<'JSON'
{"conflictLoad":0.3,"baseline":{"conflictLoad":0.1},"attentionFlags":[],"activeConflicts":{},"resolvedConflicts":[],"uncertaintyZones":{},"stats":{"totalConflictsLogged":0,"totalResolved":0,"totalAttentionFlags":0},"lastUpdated":"initial"}
JSON

# Distinct writes must all survive; duplicate flags must not inflate the count.
pids=()
for i in $(seq 1 12); do
  bash "$SCRIPTS/flag-attention.sh" --add "topic-$i" --reason "test" >/dev/null &
  pids+=("$!")
done
for i in $(seq 1 4); do
  bash "$SCRIPTS/flag-attention.sh" --add "shared" --reason "test" >/dev/null &
  pids+=("$!")
  bash "$SCRIPTS/load-state.sh" >/dev/null &
  pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
jq -e '(.attentionFlags | length) == 13 and .stats.totalAttentionFlags == 13 and ([.attentionFlags[].topic] | unique | length) == 13' "$STATE" >/dev/null

# Holding the same lock must prevent consultation metadata from overwriting data.
(
  flock -x 9
  before=$(sha256sum "$STATE")
  bash "$SCRIPTS/load-state.sh" >/dev/null
  after=$(sha256sum "$STATE")
  [[ "$before" == "$after" ]]
) 9>"$STATE.lock"

# Ensure invalid replacement never destroys the previous valid state.
(
  source "$SCRIPTS/conflict-state-io.sh"
  STATE_FILE="$STATE"
  acc_lock_state
  before=$(sha256sum "$STATE")
  if acc_replace_state 'not JSON' 2>/dev/null; then exit 1; fi
  [[ "$before" == "$(sha256sum "$STATE")" ]]
  acc_unlock_state
)

if command -v bc >/dev/null; then
  # Force two distinct conflicts into the same timestamp bucket.
  mkdir -p "$TMP/bin"
  cat > "$TMP/bin/date" <<'DATE'
#!/bin/bash
if [[ "${1:-}" == "+%s" ]]; then echo 1800000000; else exec /usr/bin/date "$@"; fi
DATE
  chmod +x "$TMP/bin/date"
  PATH="$TMP/bin:$PATH" bash "$SCRIPTS/log-conflict.sh" --type factual --description "one" --resolution-hint "test" >/dev/null
  PATH="$TMP/bin:$PATH" bash "$SCRIPTS/log-conflict.sh" --type factual --description "two" --resolution-hint "test" >/dev/null
  jq -e '(.activeConflicts | length) == 2 and .stats.totalConflictsLogged == 2' "$STATE" >/dev/null
fi
echo "PASS: ACC concurrent mutations and snapshot integrity"
