#!/bin/bash
# Update ACC watermark after processing
#
# Usage:
#   update-watermark.sh --timestamp "2026-02-11T10:00:00Z"
#   update-watermark.sh --from-pending    # Use latest timestamp from pending-errors.json
#
# --from-pending FAILS CLOSED: a missing/corrupt/empty pending file is an
# error, never a silent jump to "now" (that skipped unprocessed exchanges).
# Values reach Python via argv only (the old unquoted heredoc interpolated
# --timestamp straight into Python source: code injection).

set -e

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
WATERMARK_FILE="$WORKSPACE/memory/acc-watcher-watermark.json"
PENDING_FILE="$WORKSPACE/memory/pending-errors.json"

TIMESTAMP=""
FROM_PENDING=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --timestamp) TIMESTAMP="${2:?--timestamp requires a value}"; shift 2 ;;
        --from-pending) FROM_PENDING=true; shift ;;
        *) echo "Unknown option: $1" >&2; exit 2 ;;
    esac
done

if [ "$FROM_PENDING" = true ]; then
    if ! TIMESTAMP=$(python3 - "$PENDING_FILE" << 'PY'
import json, sys
try:
    with open(sys.argv[1]) as f:
        data = json.load(f)
    ts = data[-1]["timestamp"]
    if not isinstance(ts, str) or not ts:
        raise ValueError("empty timestamp")
    print(ts)
except Exception as e:
    print(f"cannot read latest pending timestamp: {e}", file=sys.stderr)
    sys.exit(1)
PY
    ); then
        echo "❌ --from-pending failed; watermark left unchanged" >&2
        exit 1
    fi
fi

if [ -z "$TIMESTAMP" ]; then
    TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
fi

mkdir -p "$(dirname "$WATERMARK_FILE")"
python3 - "$WATERMARK_FILE" "$TIMESTAMP" << 'PY'
import json, os, sys
path, ts = sys.argv[1], sys.argv[2]
watermark = {"session": None, "line": 0, "timestamp": ts}
tmp = path + ".tmp." + str(os.getpid())
with open(tmp, "w") as f:
    json.dump(watermark, f, indent=2)
    f.write("\n")
os.replace(tmp, path)
print(f"✓ Watermark updated: {ts}")
PY
