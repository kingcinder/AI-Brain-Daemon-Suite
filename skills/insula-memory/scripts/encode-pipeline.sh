#!/usr/bin/env bash
# encode-pipeline.sh — Full interoceptive encoding pipeline
# 1. Preprocess transcripts for signals
# 2. Apply rule-based signals directly (no Atlas ask needed for insula)
# 3. Sync state → INSULA_STATE.md
# 4. Update dashboard
# 5. Log event
set -euo pipefail

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE_FILE="$WORKSPACE/memory/interoceptive-state.json"
PENDING="$WORKSPACE/memory/pending-sense.json"

echo "🌡️ Insula Encode Pipeline — $(date -u +"%Y-%m-%dT%H:%M:%SZ")"

[ ! -f "$STATE_FILE" ] && echo "Not installed. Run ./install.sh first." && exit 1

# Step 1: Preprocess
echo "Step 1: Preprocessing transcripts..."
WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/preprocess-sense.sh"

# Step 2: Apply detected signals
if [ -f "$PENDING" ]; then
  COUNT=$(jq 'if type == "array" then length else 0 end' "$PENDING")
  echo "Step 2: Applying $COUNT signals..."
  if [ "$COUNT" -gt 0 ]; then
    python3 - "$PENDING" "$SCRIPT_DIR" << 'PYTHON'
import json, sys, subprocess
from pathlib import Path
from collections import Counter

pending = json.load(open(sys.argv[1]))
script_dir = sys.argv[2]

# Aggregate signals — find the most common, apply weighted
signal_counts = Counter(e.get('signal') for e in pending)
total = len(pending)

# Apply EVERY signal type: truncating to top-4 silently lost the rest
# behind the advancing watermark.
failed = []
for signal, count in signal_counts.most_common():
    # Scale intensity: more occurrences = higher intensity (max 0.8)
    intensity = min(0.8, 0.3 + (count / total) * 0.5)
    source = f"auto-detected: {count}/{total} exchanges"
    r = subprocess.run([
        f"{script_dir}/update-state.sh",
        "--signal", signal,
        "--intensity", f"{intensity:.2f}",
        "--source", source
    ], check=False)
    if r.returncode != 0:
        failed.append(signal)

# Advance watermark to last signal ONLY if every signal applied; a failed
# signal must be retried next run, not lost behind the watermark.
if failed:
    print(f"❌ signals failed to apply: {failed}; watermark not advanced", file=sys.stderr)
    sys.exit(1)
if pending:
    last_id = pending[-1].get('id', pending[-1].get('timestamp', ''))
    if last_id:
        r = subprocess.run([f"{script_dir}/update-watermark.sh", str(last_id)], check=False)
        if r.returncode != 0:
            print("❌ watermark update failed", file=sys.stderr)
            sys.exit(1)
PYTHON
  fi
fi

# Step 3: Decay (partial — encoding also applies gentle drift toward baseline)
echo "Step 3: Applying gentle decay..."
WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/decay-sense.sh" > /dev/null 2>&1 || true

# Step 4: Sync markdown
echo "Step 4: Syncing INSULA_STATE.md..."
WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/sync-state.sh"

# Step 5: Dashboard
echo "Step 5: Updating dashboard..."
WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/generate-dashboard.sh" > /dev/null 2>&1 || true

# Step 6: Log event
SIGNALS_FOUND=$(jq 'if type == "array" then length else 0 end' "$PENDING" 2>/dev/null || echo 0)
GUT=$(jq -r '.channels.gutSignal // 0' "$STATE_FILE")
LOAD=$(jq -r '.channels.cognitiveLoad // 0.3' "$STATE_FILE")
WORKSPACE="$WORKSPACE" "$SCRIPT_DIR/log-event.sh" encoding signals_found="$SIGNALS_FOUND" gutSignal="$GUT" cognitiveLoad="$LOAD"

echo "✅ Insula pipeline complete"
