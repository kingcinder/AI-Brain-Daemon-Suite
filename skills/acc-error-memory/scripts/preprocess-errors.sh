#!/bin/bash
# Preprocess session transcripts to extract user+assistant exchanges for ACC analysis
# Finds pairs where user might be correcting/frustrated with the assistant
#
# Usage:
#   preprocess-errors.sh                # Process exchanges after watermark
#   preprocess-errors.sh --full         # Process ALL exchanges (ignore watermark)
#   preprocess-errors.sh --limit N      # Limit to last N exchanges
#   preprocess-errors.sh --output FILE  # Write to FILE instead of the
#                                       # canonical pending-errors.json
#                                       # (the encode pipeline uses a
#                                       # staging file + atomic rename, C-08)
#
# Output: pending-errors.json with exchanges to analyze (written
# atomically; duplicate exchanges deduped by content hash, C-14)

set -e

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
AGENT_ID="${AGENT_ID:-main}"
TRANSCRIPT_DIR="${TRANSCRIPT_DIR:-$HOME/.openclaw/agents/$AGENT_ID/sessions}"
OUTPUT="$WORKSPACE/memory/pending-errors.json"
WATERMARK_FILE="$WORKSPACE/memory/acc-watcher-watermark.json"

# Parse arguments
FULL_MODE=false
LIMIT=""
while [[ $# -gt 0 ]]; do
    case $1 in
        --full) FULL_MODE=true; shift ;;
        --limit) LIMIT="$2"; shift 2 ;;
        --output) OUTPUT="$2"; shift 2 ;;
        *) shift ;;
    esac
done
# Screening state (read-only here): used only to prefer the already-judged
# twin when deduplicating (C-14), so existing line keys stay stable.
SCREENING_STATE="$WORKSPACE/memory/errors-screening-state.json"

# Count session files
SESSION_COUNT=$(ls "$TRANSCRIPT_DIR"/*.jsonl 2>/dev/null | wc -l | tr -d ' ')
if [ "$SESSION_COUNT" -eq 0 ]; then
    echo "No session transcripts found in $TRANSCRIPT_DIR"
    exit 1
fi

echo "⚡ ACC Preprocess: Extracting exchanges from $SESSION_COUNT session files"
echo "Mode: $([ "$FULL_MODE" = true ] && echo 'FULL' || echo 'incremental')"

export TRANSCRIPT_DIR OUTPUT WATERMARK_FILE FULL_MODE LIMIT SCREENING_STATE

python3 << 'PYTHON_SCRIPT'
import hashlib
import os
import sys
import json
from datetime import datetime
from glob import glob

transcript_dir = os.environ.get('TRANSCRIPT_DIR', '')
output_file = os.environ.get('OUTPUT', '')
watermark_file = os.environ.get('WATERMARK_FILE', '')
full_mode = os.environ.get('FULL_MODE', 'false') == 'true'
limit_str = os.environ.get('LIMIT', '')
limit = int(limit_str) if limit_str and limit_str.isdigit() else None
screening_state_file = os.environ.get('SCREENING_STATE', '')

# Get watermark timestamp
watermark_ts = None
if not full_mode and os.path.exists(watermark_file):
    try:
        with open(watermark_file, 'r') as f:
            wm = json.load(f)
        ts_str = wm.get('timestamp')
        if ts_str:
            watermark_ts = datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
            print(f"Watermark: {ts_str}")
    except:
        pass

if watermark_ts is None and not full_mode:
    print("Watermark: (none - starting fresh)")

# Collect all messages from all sessions
all_messages = []
session_files = glob(os.path.join(transcript_dir, '*.jsonl'))

for session_file in session_files:
    session_name = os.path.basename(session_file)
    line_num = 0
    try:
        with open(session_file, 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                line_num += 1
                line = line.strip()
                if not line:
                    continue
                
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                
                if data.get('type') != 'message':
                    continue
                
                msg = data.get('message', {})
                role = msg.get('role', '')
                if role not in ('user', 'assistant'):
                    continue
                
                ts_str = data.get('timestamp', '')
                if not ts_str:
                    continue
                
                try:
                    ts = datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
                except:
                    continue
                
                # Filter by watermark
                if not full_mode and watermark_ts and ts <= watermark_ts:
                    continue
                
                # Extract text
                content = msg.get('content', [])
                text = ''
                if isinstance(content, list):
                    for item in content:
                        if isinstance(item, dict) and item.get('type') == 'text':
                            text = item.get('text', '')
                            break
                elif isinstance(content, str):
                    text = content
                
                # Clean and limit
                text = text[:1000].strip()
                if len(text) < 5:
                    continue
                
                # Skip system/cron messages
                if text.startswith('System:') and 'Cron:' in text:
                    continue
                
                all_messages.append({
                    'timestamp': ts_str,
                    'ts_parsed': ts,
                    'role': role,
                    'text': text,
                    'session': session_name,
                    'line': line_num
                })
    except Exception as e:
        continue

# Sort by timestamp
all_messages.sort(key=lambda x: x['ts_parsed'])

# Extract exchanges (assistant followed by user)
exchanges = []
for i, msg in enumerate(all_messages):
    if msg['role'] == 'assistant' and i + 1 < len(all_messages):
        next_msg = all_messages[i + 1]
        if next_msg['role'] == 'user':
            exchanges.append({
                'assistant_text': msg['text'][:500],
                'user_text': next_msg['text'][:500],
                'timestamp': next_msg['timestamp'],
                'session': next_msg['session'],
                'line': next_msg['line']
            })

# C-14: dedupe by content hash — the transcript bridge can carry the same
# exchange twice (verbatim duplication), and line-keyed screening would
# judge the duplicate as a distinct candidate. Same
# timestamp+user_text+assistant_text = one candidate. When one twin's
# "<session>:<line>" key is already in the screening state, keep THAT twin
# so existing judged keys stay attached to the surviving entry.
def content_hash(ex):
    return hashlib.sha256(
        (str(ex.get('timestamp', ''))
         + ex.get('user_text', '')
         + ex.get('assistant_text', '')).encode('utf-8')
    ).hexdigest()

judged_keys = set()
if screening_state_file:
    try:
        with open(screening_state_file, 'r') as f:
            judged_keys = set(json.load(f).get('judged', {}).keys())
    except Exception:
        judged_keys = set()

_groups = {}
for idx, ex in enumerate(exchanges):
    _groups.setdefault(content_hash(ex), []).append(idx)
_keep = set()
_dups = 0
for _h, idxs in _groups.items():
    if len(idxs) == 1:
        _keep.add(idxs[0])
        continue
    _dups += len(idxs) - 1
    chosen = idxs[0]
    for i in idxs:
        if f"{exchanges[i].get('session')}:{exchanges[i].get('line')}" in judged_keys:
            chosen = i
            break
    _keep.add(chosen)
if _dups:
    exchanges = [ex for i, ex in enumerate(exchanges) if i in _keep]
    print(f"Deduped {_dups} duplicate exchange(s) by content hash")

# Apply limit
if limit and len(exchanges) > limit:
    exchanges = exchanges[-limit:]

# Write output atomically (tmp + os.replace): readers of the canonical
# pending-errors.json must never see a half-written file (C-08).
_tmp_output = output_file + '.tmp'
with open(_tmp_output, 'w', encoding='utf-8') as f:
    json.dump(exchanges, f, indent=2, ensure_ascii=False)
os.replace(_tmp_output, output_file)

print(f"Found {len(exchanges)} exchanges to analyze")
if exchanges:
    print(f"Latest: {exchanges[-1]['timestamp']}")
PYTHON_SCRIPT
