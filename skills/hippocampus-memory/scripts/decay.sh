#!/bin/bash
# Apply time-based decay to memory importance scores
# Formula: new_importance = importance * (0.99 ^ days_since_last_decay_or_access)
# (incremental: each run charges only the days not already decayed —
# charging days-since-access every run double-compounds and erases memory)
# Based on Stanford Generative Agents paper (Park et al., 2023)
#
# Environment:
#   WORKSPACE - OpenClaw workspace directory (default: ~/workspace/harness)

set -e

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
SKILL_DIR="${SKILL_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
INDEX="$WORKSPACE/memory/index.json"
BACKUP="$WORKSPACE/memory/index.backup.json"
DECAY_RATE=0.99
TODAY="${HIPPOCAMPUS_DECAY_TODAY:-$(date +%Y-%m-%d)}"
case "$TODAY" in [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]) ;; *) echo "❌ HIPPOCAMPUS_DECAY_TODAY must be YYYY-MM-DD" >&2; exit 1 ;; esac

if [ ! -f "$INDEX" ]; then
    echo "❌ index.json not found at $INDEX"
    exit 1
fi

mkdir -p "$WORKSPACE/run"
exec 201>"$WORKSPACE/run/mnemonic-hippocampus-recall.lock"
flock -w 10 201 || { echo "Hippocampus index busy" >&2; exit 3; }
# Backup before modifying
cp "$INDEX" "$BACKUP"

echo "🧠 Memory Decay Process"
echo "======================="
echo "Date: $TODAY"
echo "Decay rate: $DECAY_RATE per day"
echo ""

# Check if decay was already run today
LAST_DECAY=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("decayLastRun", "never"))' "$INDEX" 2>/dev/null || echo "never")
if [ "$LAST_DECAY" = "$TODAY" ]; then
    echo "⏸️  Decay already ran today ($LAST_DECAY). Skipping."
    exit 0
fi

# Process each memory
echo "Processing memories..."

python3 - "$(dirname "$0")" "$INDEX" "$TODAY" << 'PYTHON'
import json
import sys
from datetime import datetime, date

sys.path.insert(0, sys.argv[1])
from index_store import atomic
INDEX_PATH = sys.argv[2]
DECAY_RATE = 0.99
ARCHIVE_THRESHOLD = 0.2
TODAY = date.fromisoformat(sys.argv[3])

with open(INDEX_PATH, 'r') as f:
    data = json.load(f)

decayed = 0
archived_candidates = []

def parse_date(v):
    if not isinstance(v, str) or not v:
        return None
    try:
        return datetime.fromisoformat(v.replace('Z', '+00:00')).date() if 'T' in v \
            else datetime.strptime(v, '%Y-%m-%d').date()
    except Exception:
        return None

# Days already charged by previous runs must not be charged again.
last_decay = parse_date(data.get('decayLastRun'))
if last_decay and last_decay >= TODAY:
    print(f'Decay already ran {last_decay}; skipping.')
    sys.exit(0)

for mem in data.get('memories', []):
    last_date = parse_date(mem.get('lastAccessed') or mem.get('created')) or TODAY
    # Charge only un-decayed days: since the later of last decay run and
    # last access (first ever run: since access). Future stamps clamp to 0.
    start = max(last_date, last_decay) if last_decay else last_date
    days = max(0, (TODAY - start).days)

    if days > 0:
        old_importance = mem.get('importance', 0)
        if not isinstance(old_importance, (int, float)) or isinstance(old_importance, bool):
            continue
        # Apply exponential decay
        new_importance = old_importance * (DECAY_RATE ** days)
        # Round to 3 decimal places
        mem['importance'] = round(new_importance, 6)  # 3dp rounding compounds daily
        
        if new_importance < old_importance:
            decayed += 1
            print(f"  📉 {mem.get('id','?')}: {old_importance:.3f} → {new_importance:.3f} ({days}d)")
        
        # Mark for archival review if below threshold
        if new_importance < ARCHIVE_THRESHOLD:
            archived_candidates.append(mem.get('id','?'))

# Update metadata
data['decayLastRun'] = str(TODAY)
data['lastUpdated'] = datetime.now().isoformat()

# Write back
atomic(INDEX_PATH, data)

print(f"\n✅ Decayed {decayed} memories")
if archived_candidates:
    print(f"⚠️  {len(archived_candidates)} memories below {ARCHIVE_THRESHOLD} threshold:")
    for mid in archived_candidates:
        print(f"   - {mid}")
    print("   Consider reviewing these for archival.")
PYTHON

echo ""
echo "Done. Backup saved to: $BACKUP"

exec 201>&-
# Sync core memories to markdown for OpenClaw indexing
SYNC_SCRIPT="$SKILL_DIR/scripts/sync-core.sh"
if [ -x "$SYNC_SCRIPT" ]; then
    echo ""
    WORKSPACE="$WORKSPACE" "$SYNC_SCRIPT"
fi

# Regenerate brain dashboard
[ -x "$SKILL_DIR/scripts/generate-dashboard.sh" ] && WORKSPACE="$WORKSPACE" "$SKILL_DIR/scripts/generate-dashboard.sh" 2>/dev/null || true

[ -x "$SKILL_DIR/scripts/log-event.sh" ] && WORKSPACE="$WORKSPACE" "$SKILL_DIR/scripts/log-event.sh" decay status=complete 2>/dev/null || true
