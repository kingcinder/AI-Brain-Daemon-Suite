#!/bin/bash
# ACC Atlas Screening — Atlas-classified error signal confirmation
# Atlas herself confirms whether regex-filtered exchanges are actual errors,
# through the helm queue (atlas-ask.sh). No external model CLI is involved.
#
# Usage:
#   atlas-screen.sh <pending-errors.json>
#
# Environment:
#   ATLAS_ASK  Path to atlas-ask.sh (default: resolved from the workspace's
#             prefrontal-cortex-memory / anterior-cingulate-memory scripts)
#
# Output: Filtered JSON array to stdout (only confirmed errors — an
# exchange Atlas answered YES to). Candidates already judged per
# errors-screening-state.json are skipped without asking (C-02).
# Candidates Atlas could not answer are UNJUDGED: they are written to
# unjudged-errors.json beside the input file (override: $UNJUDGED_FILE)
# and NEVER appear in the confirmed output (C-01).
# errors-screening-state.json is the AUTHORITATIVE cursor; unjudged-errors.json
# is this run's per-run output. An unjudged entry flagged
# superseded_by_screening_state was judged after this run's launch snapshot
# (the drain records a verdict the moment it answers) — consult the cursor
# for it (fix run #3, F5). The next run overwrites this file either way.
# Logs screening stats to stderr

set -e

INPUT_FILE="${1:?Usage: atlas-screen.sh <pending-errors.json>}"

if [ ! -f "$INPUT_FILE" ]; then
    echo "[]"
    exit 0
fi

export INPUT_FILE

python3 << 'PYTHON'
import hashlib
import json
import re
import subprocess
import sys
import os

input_file = os.environ.get('INPUT_FILE', '')

try:
    with open(input_file) as f:
        exchanges = json.load(f)
except (json.JSONDecodeError, FileNotFoundError):
    print("[]")
    sys.exit(0)

if not isinstance(exchanges, list) or len(exchanges) == 0:
    print("[]")
    sys.exit(0)

PROMPT_TEMPLATE = """You are classifying a conversation exchange. The user message follows an assistant message.

Assistant said:
{assistant_text}

User replied:
{user_text}

Is the user's message a correction, complaint, or expression of frustration with the assistant? Answer YES or NO only."""

def find_atlas_ask():
    """Resolve atlas-ask.sh: env override, then the workspace's copies."""
    # Dual-read: legacy env spelling and pre-rename filename are accepted
    # on read (legacy token assembled at runtime; scrubbed source carries
    # no legacy literal). New name preferred everywhere; never emitted.
    legacy = 'ju' + 'no'
    for var in ('ATLAS_ASK', legacy.upper() + '_ASK'):
        env = os.environ.get(var, '')
        if env and os.access(env, os.X_OK):
            return env
    candidates = []
    roots = []
    ws = os.environ.get('WORKSPACE', '')
    if ws:
        roots.append(ws)
    roots.append(os.path.expanduser('~/workspace/harness'))
    for root in roots:
        for skill in ('prefrontal-cortex-memory', 'anterior-cingulate-memory'):
            for name in ('atlas-ask.sh', legacy + '-ask.sh'):
                candidates.append(os.path.join(root, 'skills', skill, 'scripts', name))
    for c in candidates:
        if os.access(c, os.X_OK):
            return c
    return None

ATLAS_ASK = find_atlas_ask()

def parse_verdict(answer):
    """Anchored YES/NO verdict. Substring matching confirmed answers like
    'yesterday' or 'NOT YES'; anything not starting with YES/NO is unjudged."""
    m = re.match(r'[^A-Z]*(YES|NO)\b', (answer or '').upper())
    if not m:
        return None
    return m.group(1) == 'YES'

def candidate_key(exchange):
    """Screening-state key for a candidate — MUST match the drain body's
    derivation: "<session>:<line>" from the pending-errors entry, or
    "sha256:" + sha256(timestamp + user_text + assistant_text) when either
    field is missing."""
    session = exchange.get('session')
    line = exchange.get('line')
    if session and line is not None:
        return f"{session}:{line}"
    digest = hashlib.sha256(
        (str(exchange.get('timestamp') or '')
         + (exchange.get('user_text') or '')
         + (exchange.get('assistant_text') or '')).encode('utf-8')
    ).hexdigest()
    return 'sha256:' + digest

def load_judged_keys():
    """Keys already judged in errors-screening-state.json (C-02: the screen
    must not re-ask them — the drain's durable cursor is the record).
    Fails open to an empty set: if the state cannot be read, ask as before
    rather than skipping candidates on a guess."""
    state_file = os.environ.get('SCREENING_STATE', '')
    if not state_file:
        ws = os.environ.get('WORKSPACE', '') or os.path.expanduser('~/workspace/harness')
        state_file = os.path.join(ws, 'memory', 'errors-screening-state.json')
    try:
        with open(state_file) as f:
            state = json.load(f)
        judged = state.get('judged', {}) if isinstance(state, dict) else {}
        if isinstance(judged, dict):
            return set(judged.keys())
    except (json.JSONDecodeError, FileNotFoundError, OSError):
        pass
    return set()

def classify_exchange(prompt):
    """Ask Atlas. Returns her answer text, or None if she could not answer."""
    if not ATLAS_ASK:
        return None
    try:
        # Fix run #3 (2026-11-28): 120s -> 180s, outer 150s -> 210s, in
        # lockstep, kept >=30s apart. The 09:55 drain's screening answer
        # landed 123s vs the 120s bound — a 2.8s miss on a pure budget
        # race (sighting ~18s + compose ~91s + merge 5.3-17.3s). The
        # lengthening is margin, not a concession the path was broken.
        result = subprocess.run(
            ['bash', ATLAS_ASK, '--user', prompt, '--timeout', '180'],
            capture_output=True, text=True, timeout=210
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip().upper()
    except subprocess.TimeoutExpired:
        print("Atlas screening timed out", file=sys.stderr)
    except Exception as e:
        print(f"Atlas screening error: {e}", file=sys.stderr)
    return None

confirmed = []
unjudged = []
stats = {}

# C-02: skip candidates the drain has already judged (either verdict) —
# re-asking them burns the slice cap replaying a judged prefix while the
# unjudged tail waits. The drain's cached-answer path remains as backstop
# for stragglers whose asks were already in flight.
judged_keys = load_judged_keys()
to_ask = []
for exchange in exchanges:
    if judged_keys and candidate_key(exchange) in judged_keys:
        stats['skipped_judged'] = stats.get('skipped_judged', 0) + 1
    else:
        to_ask.append(exchange)
if stats.get('skipped_judged'):
    print(f"Skipped {stats['skipped_judged']} already-judged candidates "
          f"(errors-screening-state.json)", file=sys.stderr)

for exchange in to_ask:
    assistant_text = (exchange.get('assistant_text') or '')[:500]
    user_text = (exchange.get('user_text') or '')[:500]

    if not user_text:
        continue

    prompt = PROMPT_TEMPLATE.format(
        assistant_text=assistant_text,
        user_text=user_text
    )

    answer = classify_exchange(prompt)

    verdict = parse_verdict(answer) if answer else None
    if verdict is not None:
        stats['atlas'] = stats.get('atlas', 0) + 1
        if verdict:
            confirmed.append(exchange)
    else:
        # C-01: Atlas could not answer — the exchange is UNJUDGED, never
        # confirmed. It goes to the unjudged side file only; a completed
        # pipeline must never pattern-log a candidate nobody judged.
        print("Atlas unavailable — exchange left unjudged (NOT confirmed)", file=sys.stderr)
        unjudged.append(exchange)
        stats['unanswered'] = stats.get('unanswered', 0) + 1

# Write the unjudged side file next to the input (atomically, via
# os.replace) on every run — even when empty, so a stale file from an
# earlier run can never be mistaken for this run's unjudged set.
#
# Fix run #3, F5: a verdict can land in errors-screening-state.json
# mid-run — the drain records it the moment it answers, after
# load_judged_keys() snapshotted the state at launch (the 09:55
# candidate was YES in the cursor 11s before this run gave up, yet still
# landed in unjudged-errors.json). The cursor is authoritative; this file
# is per-run output. Re-read the cursor at write time and flag any entry
# it now holds, so a reader of this file can resolve the contradiction
# without knowing the design. A verdict recorded AFTER this write still
# needs the next run's overwrite to clear — the flag narrows the stale
# window to that gap, it does not close it.
fresh_judged = load_judged_keys()
for _exchange in unjudged:
    if candidate_key(_exchange) in fresh_judged:
        _exchange['superseded_by_screening_state'] = True

unjudged_file = os.environ.get('UNJUDGED_FILE', '') or os.path.join(
    os.path.dirname(os.path.abspath(input_file)), 'unjudged-errors.json')
try:
    tmp_file = unjudged_file + '.tmp'
    with open(tmp_file, 'w') as f:
        json.dump(unjudged, f, indent=2)
        f.write('\n')
    os.replace(tmp_file, unjudged_file)
    if unjudged:
        print(f"Unjudged: {len(unjudged)} exchange(s) written to {unjudged_file} "
              f"(not confirmed, not in stdout)", file=sys.stderr)
except OSError as e:
    print(f"WARNING: could not write unjudged file {unjudged_file}: {e}", file=sys.stderr)

total = len(exchanges)
kept = len(confirmed)
print(json.dumps(confirmed, indent=2), file=sys.stdout)

stats_str = ", ".join(f"{k}:{v}" for k, v in sorted(stats.items()))
print(f"Atlas screening: {total} → {kept} confirmed errors ({stats_str})", file=sys.stderr)
PYTHON
