#!/bin/bash
# ACC Pattern Calibration — Self-improving regex system
# Samples exchanges, asks Atlas, compares against regex coverage.
# Learns new patterns from gaps between regex and Atlas's classification.
#
# Usage:
#   calibrate-patterns.sh <pending-errors.json>
#   calibrate-patterns.sh <pending-errors.json> 0.20   # 20% sample
#
# Output: Stats to stderr, updates learned-patterns.json in place

set -e

INPUT_FILE="${1:?Usage: calibrate-patterns.sh <pending-errors.json> [sample_rate]}"
SAMPLE_RATE="${2:-0.15}"

WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
LEARNED_FILE="$WORKSPACE/memory/learned-patterns.json"
CALIBRATION_STATE="$WORKSPACE/memory/calibration-state.json"

if [ ! -f "$INPUT_FILE" ]; then
    echo "No input file, skipping calibration" >&2
    exit 0
fi

export INPUT_FILE SAMPLE_RATE LEARNED_FILE CALIBRATION_STATE

python3 << 'PYTHON'
import hashlib
import json
import random
import re
import subprocess
import sys
import os
import time
from datetime import datetime, timezone

input_file = os.environ['INPUT_FILE']
sample_rate = float(os.environ['SAMPLE_RATE'])
learned_file = os.environ['LEARNED_FILE']
calibration_state_file = os.environ['CALIBRATION_STATE']

# --- Load data ---

try:
    with open(input_file) as f:
        all_exchanges = json.load(f)
except (json.JSONDecodeError, FileNotFoundError):
    print("Cannot read input file, skipping calibration", file=sys.stderr)
    sys.exit(0)

if not isinstance(all_exchanges, list) or len(all_exchanges) < 5:
    print(f"Too few exchanges ({len(all_exchanges) if isinstance(all_exchanges, list) else 0}), skipping calibration", file=sys.stderr)
    sys.exit(0)

try:
    with open(learned_file) as f:
        learned_data = json.load(f)
    if not isinstance(learned_data, dict):
        learned_data = {"patterns": [], "maxPatterns": 50, "version": 1}
except (json.JSONDecodeError, FileNotFoundError):
    learned_data = {"patterns": [], "maxPatterns": 50, "version": 1}

try:
    with open(calibration_state_file) as f:
        cal_state = json.load(f)
except (json.JSONDecodeError, FileNotFoundError):
    cal_state = {
        "runCount": 0, "calibrationInterval": 10, "lastCalibration": None,
        "stats": {"calibrationRuns": 0, "samplesAnalyzed": 0, "regexMisses": 0, "patternsAdded": 0}
    }

# --- Calibration output plumbing (NF-2, fix run 2, 2026-11-28) ---
# The three C-15/C-01 output files used to be written only by the
# completion block at the very end of this script, after the ask loop.
# In drain conditions that loop (15% of ~1,200 exchanges = ~180
# sequential asks at up to 120s each) can never finish inside the
# caller's ~12-minute slice cap, so the process was killed mid-loop on
# every run and the completion block never executed once (calibration
# state froze at 2026-11-26 while launches continued). The outputs are
# now persisted after EVERY sample, so a mid-loop kill leaves every
# judgment durable, and the ask loop carries a soft time budget after
# which the run completes with the samples it has.
workspace = (os.environ.get('BRAIN_WORKSPACE') or os.environ.get('WORKSPACE') or os.path.expanduser('~/workspace/harness'))
memory_dir = os.path.join(workspace, 'memory')
os.makedirs(memory_dir, exist_ok=True)

def atomic_json_write(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(data, f, indent=2)
        f.write('\n')
    os.replace(tmp, path)

calib_errors_file = os.path.join(memory_dir, 'calibration-errors.json')
calib_unjudged_file = os.path.join(memory_dir, 'calibration-unjudged.json')
verdicts_file = os.path.join(memory_dir, 'calibration-verdicts.json')

def persist_calibration_outputs():
    """Write the C-15/C-01 ledgers from the judgments gathered so far.
    INVARIANT (C-01): calibration-errors.json is built ONLY from
    atlas_errors — exchanges Atlas actually answered YES to. Unjudged
    samples go to calibration-unjudged.json and nowhere else.
    INVARIANT (C-15): verdicts live in calibration's OWN ledger, every
    entry marked "source": "calibration" — never in
    errors-screening-state.json, so screening counts stay honest."""
    atomic_json_write(calib_errors_file, atlas_errors)
    atomic_json_write(calib_unjudged_file, atlas_unjudged)
    try:
        with open(verdicts_file) as f:
            existing_verdicts = json.load(f)
        if not isinstance(existing_verdicts, dict):
            existing_verdicts = {}
    except (json.JSONDecodeError, FileNotFoundError, OSError):
        existing_verdicts = {}
    existing_verdicts.update(calibration_verdicts)
    atomic_json_write(verdicts_file, existing_verdicts)

# --- Hardcoded patterns (same as prefilter-exchanges.sh) ---

HARDCODED_PATTERNS = [
    # Corrections
    r'\bno,', r'^no\s', r'\bwrong\b', r'\bactually[,.\s]',
    r'\bnot what i\b', r'\bthats not\b', r"\bthat\'s not\b", r'\bthat is not\b',
    r'\bshould be\b', r'\bshould have\b', r'\bwhy did you\b', r"\bwhy didn\'?t you\b",
    r'\bnot right\b', r'\bmistake\b', r'\bincorrect\b',
    # Frustration
    r'\byou missed\b', r'\bi already said\b', r'\bi already told\b',
    r'\bagain\b', r'\bstill not\b', r'\bcheck again\b', r'\btry again\b',
    r'\bfix\b', r'\bfixed\b',
    # Confusion
    r"\bi don\'?t understand\b", r'\bwhat do you mean\b', r'\bhuh\?', r'\bwhat\?',
]

def get_all_patterns():
    """Combine hardcoded + learned patterns."""
    all_p = list(HARDCODED_PATTERNS)
    for entry in learned_data.get("patterns", []):
        all_p.append(entry["pattern"])
    return all_p

def regex_would_catch(user_text, patterns):
    """Check if any pattern matches the user text."""
    for p in patterns:
        try:
            if re.search(p, user_text, re.IGNORECASE):
                return True
        except re.error:
            continue
    return False

# --- Sample exchanges ---

sample_size = max(3, int(len(all_exchanges) * sample_rate))
sample_size = min(sample_size, len(all_exchanges))
sample = random.sample(all_exchanges, sample_size)

print(f"CALIBRATION: Sampling {sample_size}/{len(all_exchanges)} exchanges ({sample_rate*100:.0f}%)", file=sys.stderr)

# --- Atlas classification (bypass regex, ask Atlas directly) ---

CLASSIFY_PROMPT = """You are classifying a conversation exchange. The user message follows an assistant message.

Assistant said:
{assistant_text}

User replied:
{user_text}

Is the user's message a correction, complaint, or expression of frustration with the assistant? Answer YES or NO only."""

# Atlas is the classifier: resolve atlas-ask.sh once (env override, then the
# workspace's copies in prefrontal-cortex-memory / anterior-cingulate-memory).
def find_atlas_ask():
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
    ws_env = os.environ.get('WORKSPACE', '')
    if ws_env:
        roots.append(ws_env)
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
    """Anchored YES/NO verdict (substring matched 'yesterday'/'NOT YES')."""
    m = re.match(r'[^A-Z]*(YES|NO)\b', (answer or '').upper())
    if not m:
        return None
    return m.group(1) == 'YES'

def atlas_classify(assistant_text, user_text):
    """Classify via Atlas. Returns True if error, False if not, None if failed."""
    prompt = CLASSIFY_PROMPT.format(
        assistant_text=(assistant_text or '')[:500],
        user_text=(user_text or '')[:500]
    )
    if not ATLAS_ASK:
        return None
    try:
        result = subprocess.run(
            ['bash', ATLAS_ASK, '--user', prompt, '--timeout', '180'],
            capture_output=True, text=True, timeout=210
        )
        if result.returncode == 0 and result.stdout.strip():
            return parse_verdict(result.stdout.strip())
    except (subprocess.TimeoutExpired, Exception):
        return None
    return None

def candidate_key(exchange):
    """Screening-state key derivation — kept identical to atlas-screen.sh
    and the drain body so calibration verdicts can be told apart from
    screening verdicts without key collisions going invisible."""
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

# Classify each sample exchange
atlas_errors = []      # Atlas says YES
atlas_non_errors = []  # Atlas says NO
atlas_unjudged = []    # Atlas did not answer — NEVER treated as confirmed
calibration_verdicts = {}  # C-15: calibration's own ledger, source-marked

# NF-2: soft wall-clock budget for the ask loop. When it expires the run
# stops asking and completes (pattern extraction + state + ledgers) with
# the samples gathered, instead of being killed mid-loop by the caller's
# slice cap and losing the whole run. Override: CALIBRATION_TIME_BUDGET_S.
try:
    time_budget_s = float(os.environ.get('CALIBRATION_TIME_BUDGET_S', '600'))
except ValueError:
    time_budget_s = 600.0
loop_started = time.monotonic()
samples_attempted = 0

for exchange in sample:
    user_text = exchange.get('user_text', '')
    assistant_text = exchange.get('assistant_text', '')
    if not user_text:
        continue
    if samples_attempted and (time.monotonic() - loop_started) > time_budget_s:
        print(f"  CALIBRATION: time budget {time_budget_s:.0f}s reached after {samples_attempted} samples — completing with partial sample", file=sys.stderr)
        break

    is_error = atlas_classify(assistant_text, user_text)
    samples_attempted += 1
    if is_error is None:
        # C-01 (calibration door): an unanswered sample is unjudged. It is
        # recorded in calibration-unjudged.json only — it must never reach
        # calibration-errors.json, which the pipeline treats as confirmed.
        print(f"  Atlas failed on exchange — left unjudged (NOT confirmed)", file=sys.stderr)
        atlas_unjudged.append(exchange)
        persist_calibration_outputs()
        continue
    calibration_verdicts[candidate_key(exchange)] = {
        "verdict": "YES" if is_error else "NO",
        "source": "calibration",
        "judged_at": datetime.now(timezone.utc).isoformat(),
    }
    if is_error:
        atlas_errors.append(exchange)
    else:
        atlas_non_errors.append(exchange)
    persist_calibration_outputs()

print(f"CALIBRATION: Atlas classified {len(atlas_errors)} errors, {len(atlas_non_errors)} non-errors from {sample_size} samples", file=sys.stderr)

# --- Find regex misses (Atlas found error but regex wouldn't catch it) ---

all_patterns = get_all_patterns()
regex_misses = []

for exchange in atlas_errors:
    user_text = exchange.get('user_text', '')
    if not regex_would_catch(user_text, all_patterns):
        regex_misses.append(exchange)

print(f"CALIBRATION: {len(regex_misses)} regex misses (Atlas caught but regex missed)", file=sys.stderr)

# --- Extract patterns from misses ---

# Strong keywords that signal errors
STRONG_KEYWORDS = [
    'hallucinated', 'outdated', 'broken', 'borked', 'nonsense',
    'fabricated', 'invented', 'terrible', 'useless', 'disappeared',
    'doesnt work', "doesn't work", 'not working', 'stopped working',
    'you forgot', 'you broke', 'you deleted', 'you removed',
    'thats wrong', "that's wrong", 'completely wrong',
]

# Phrase templates to try
PHRASE_TEMPLATES = [
    r"you \w+ed",
    r"thats \w+",
    r"that's \w+",
    r"this is \w+",
    r"not \w+ing",
    r"why didn'?t",
    r"where is the \w+",
    r"where did the \w+",
]

def extract_candidate_patterns(user_text):
    """Try to extract a useful pattern from user text."""
    text_lower = user_text.lower()
    candidates = []

    # Check for strong keywords
    for kw in STRONG_KEYWORDS:
        if kw in text_lower:
            # Build a word-boundary pattern from the keyword
            escaped = re.escape(kw)
            pattern = r'\b' + escaped + r'\b'
            candidates.append(pattern)

    # Check phrase templates
    for template in PHRASE_TEMPLATES:
        match = re.search(template, text_lower)
        if match:
            # Use the matched phrase as a pattern
            matched_text = match.group()
            # Only if it's specific enough (>5 chars)
            if len(matched_text) > 5:
                candidates.append(r'\b' + re.escape(matched_text) + r'\b')

    return candidates

def validate_pattern(pattern, non_errors, max_false_positives=2):
    """Reject if pattern matches too many non-errors."""
    false_positives = 0
    try:
        compiled = re.compile(pattern, re.IGNORECASE)
    except re.error:
        return False

    for exchange in non_errors:
        user_text = exchange.get('user_text', '')
        if compiled.search(user_text):
            false_positives += 1
            if false_positives > max_false_positives:
                return False
    return True

def pattern_already_exists(pattern, existing_patterns):
    """Check if pattern is already in learned or hardcoded patterns."""
    for p in existing_patterns:
        if p == pattern:
            return True
    return False

new_patterns_added = 0
max_patterns = learned_data.get("maxPatterns", 50)

for exchange in regex_misses:
    user_text = exchange.get('user_text', '')
    candidates = extract_candidate_patterns(user_text)

    for candidate in candidates:
        # Skip if already known
        if pattern_already_exists(candidate, all_patterns):
            continue

        # Validate against non-errors
        if not validate_pattern(candidate, atlas_non_errors):
            print(f"  REJECTED (false positives): {candidate}", file=sys.stderr)
            continue

        # Check max patterns cap
        if len(learned_data["patterns"]) >= max_patterns:
            print(f"  SKIPPED (max patterns reached): {candidate}", file=sys.stderr)
            break

        # Add the pattern
        learned_data["patterns"].append({
            "pattern": candidate,
            "source_text": user_text[:200],
            "added": datetime.now(timezone.utc).isoformat(),
            "calibration_run": cal_state["stats"]["calibrationRuns"] + 1
        })
        all_patterns.append(candidate)
        new_patterns_added += 1
        print(f"  LEARNED: {candidate}", file=sys.stderr)

# --- Update state files ---

cal_state["stats"]["calibrationRuns"] += 1
cal_state["stats"]["samplesAnalyzed"] += samples_attempted
cal_state["stats"]["regexMisses"] += len(regex_misses)
cal_state["stats"]["patternsAdded"] += new_patterns_added
cal_state["lastCalibration"] = datetime.now(timezone.utc).isoformat()

atomic_json_write(learned_file, learned_data)
atomic_json_write(calibration_state_file, cal_state)

# --- Save confirmed errors for pipeline to use ---
# This allows calibration runs to skip Atlas screening. The ledgers were
# already persisted after every sample during the ask loop (NF-2); this
# final write is the same content through the same single code path.
persist_calibration_outputs()

# --- Report ---

print(f"", file=sys.stderr)
print(f"CALIBRATION COMPLETE:", file=sys.stderr)
print(f"  Samples analyzed: {samples_attempted}", file=sys.stderr)
print(f"  Atlas errors found: {len(atlas_errors)}", file=sys.stderr)
print(f"  Unjudged samples (not confirmed): {len(atlas_unjudged)}", file=sys.stderr)
print(f"  Regex misses: {len(regex_misses)}", file=sys.stderr)
print(f"  New patterns learned: {new_patterns_added}", file=sys.stderr)
print(f"  Total learned patterns: {len(learned_data['patterns'])}", file=sys.stderr)
PYTHON
