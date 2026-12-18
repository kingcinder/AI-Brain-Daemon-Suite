#!/bin/bash
# action-select.sh — Basal-ganglia multi-agent action selection (Initiative 10).
#
# Receives competing candidate actions (from decide.sh / gate.sh) and applies
# per-option habit bias + exploration noise (epsilon-greedy) to pick the
# winner. Losers are recorded in habit-state.json .selectionLog (NOT
# .suppressions: polluting that collection evicted real suppressions).
#
# Usage:
#   action-select.sh --options '[{"id":"x","label":"...","score":0.7},...]' [--epsilon 0.1]
# Output: JSON {chosen, adjusted_scores, losers, method}
#
# Environment:
#   WORKSPACE — defaults to ~/workspace/harness

set -euo pipefail

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/habit-state.json"
OPTIONS_JSON='[]'
EPSILON="${EPSILON:-0.1}"
THRESHOLD="${THRESHOLD:-0.0}"
NO_RECORD=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --options) OPTIONS_JSON="${2:?--options requires JSON}"; shift 2 ;;
    --epsilon) EPSILON="${2:?--epsilon requires a number}"; shift 2 ;;
    --threshold) THRESHOLD="${2:?--threshold requires a number}"; shift 2 ;;
    --no-record) NO_RECORD=1; shift ;;
    -h|--help) echo "Usage: $0 --options JSON [--epsilon 0.1] [--threshold 0-1] [--no-record]"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

mkdir -p "$WORKSPACE/memory" "$WORKSPACE/run"
# Hold the same mnemonic recall lock every other basal writer takes, for
# the whole read-modify-write, serializing the snapshot and selection
# write with rehearsal and decay: the old code copied state to a temp
# file, then overwrote the whole state from that stale copy unlocked,
# losing concurrent habit updates. WORKSPACE/STATE_FILE are passed
# explicitly (WORKSPACE was never exported, so recording hit the
# default workspace).
exec 200>"$WORKSPACE/run/mnemonic-basal_ganglia-recall.lock"
flock -w 10 200 || exit 3
RUNTIME="$(cd "$(dirname "$0")/../../.." && pwd)/core/runtime"

HABIT_FILE=$(mktemp)
OPT_FILE=$(mktemp)
trap 'rm -f "$HABIT_FILE" "$OPT_FILE"' EXIT
# Snapshot state only after the lock is acquired (re-read under lock,
# never a pre-lock stale copy); the lock is held for the whole
# read-modify-write, so the snapshot cannot go stale against other
# lock-taking writers before publish.
if [ -f "$STATE_FILE" ]; then cp "$STATE_FILE" "$HABIT_FILE"; else printf '%s' '{"habits":[],"suppressions":[]}' > "$HABIT_FILE"; fi
printf '%s' "$OPTIONS_JSON" > "$OPT_FILE"

RESULT=$(RUNTIME="$RUNTIME" WORKSPACE="$WORKSPACE" STATE_FILE="$STATE_FILE" HABIT_FILE="$HABIT_FILE" OPT_FILE="$OPT_FILE" EPSILON="$EPSILON" THRESHOLD="$THRESHOLD" NO_RECORD="$NO_RECORD" python3 << 'PYTHON'
import json, os, random, re, sys, copy

habit_file = os.environ['HABIT_FILE']
state_file = os.environ['STATE_FILE']
workspace = os.environ['WORKSPACE']
opt_file = os.environ['OPT_FILE']
try:
    epsilon = float(os.environ['EPSILON'])
    threshold = float(os.environ.get('THRESHOLD', '0.0'))
except ValueError:
    print(json.dumps({'error': 'epsilon/threshold must be numeric'}))
    sys.exit(2)
if not (0.0 <= epsilon <= 1.0):
    print(json.dumps({'error': 'epsilon must be in 0..1'}))
    sys.exit(2)
no_record = os.environ.get('NO_RECORD', '0') == '1'

with open(opt_file) as f:
    options = json.load(f)
if not isinstance(options, list):
    print(json.dumps({'error': 'options must be a JSON array'}))
    sys.exit(2)
# habit_file was snapshotted from state_file after the lock was
# acquired (re-read under lock, never a pre-lock snapshot); the shell
# seeds the default state when state_file does not exist yet.
with open(habit_file) as f:
    habit_state = json.load(f)

habits = habit_state.get('habits', [])

STOPWORDS = {'a','an','the','to','on','of','for','and','or','in','is','it','at','with',
             'was','that','this','be','are','has','had','not','but','from','by','we','i',
             'you','they','he','she','option','do','doing'}

def words(text):
    return {w for w in re.sub(r'[^a-z0-9\s]', ' ', text.lower()).split() if w and w not in STOPWORDS}

def overlaps(a, b):
    wa, wb = words(a), words(b)
    return bool(wa) and bool(wb) and bool(wa & wb)

# ── Per-option habit bias ─────────────────────────────────────────────────
adjusted = []
for opt in options:
    score = float(opt.get('score', opt.get('weight', 0.5)))
    label = (opt.get('label') or opt.get('id') or '').lower()
    oid = opt.get('id', label[:8])

    habit_pull = 1.0
    reason = 'outcompeted'
    for he in habits:
        h_label = ' '.join(str(he.get(k) or '') for k in ('label', 'pattern', 'cue', 'routine')).lower()
        if h_label.strip() and (overlaps(h_label, label) or overlaps(h_label, oid)):
            h_strength = float(he.get('strength', 0.5))
            habit_pull = 0.9 + 0.2 * h_strength
            reason = f'outcompeted (habit {h_label[:30]} pull={h_strength:.2f})'
            break

    adj = round(score * habit_pull, 4)
    adjusted.append({'id': oid, 'label': opt.get('label',''), 'score': score, 'adjusted': adj, 'habit_pull': round(habit_pull, 4)})

# ── Epsilon-greedy selection ──────────────────────────────────────────────
if not adjusted:
    print(json.dumps({'chosen': None, 'adjusted_scores': [], 'losers': [],
                      'method': 'no-options', 'epsilon': epsilon,
                      'threshold': threshold}, indent=2))
    sys.exit(0)
method = 'weighted'
if random.random() < epsilon and len(adjusted) > 1:
    chosen = random.choice(adjusted)
    method = f'explore (epsilon={epsilon})'
else:
    chosen = max(adjusted, key=lambda x: x['adjusted'])
    method = 'greedy'
    # Explicit skill links only. Rehearsal may break a greedy tie, never
    # alter empirical calibration, scores, exploration or the no-go threshold.
    if os.path.isfile(os.path.join(workspace, '.mnemonic-membrane-enabled')):
        tied = [(item, opt.get('skill_id')) for item, opt in zip(adjusted, options)
                if item['adjusted'] == chosen['adjusted']]
        if len(tied) > 1 and all(isinstance(k, str) and k for _, k in tied):
            try:
                import datetime as dt
                with open(os.path.join(workspace, 'memory/cerebellum-state.json')) as f:
                    calibration = json.load(f)
                now = dt.datetime.now(dt.timezone.utc)
                active = set()
                for row in calibration.get('recallResponses', []):
                    if (row.get('origin') == 'recall' and row.get('new_experience') is False
                            and row.get('organ') == 'cerebellum' and row['intensity'] > 0
                            and 0 <= (now - dt.datetime.fromisoformat(row['at'])).total_seconds() < 3600):
                        action, key = row['label'].split(':', 1)
                        if action in ('ready', 'caution'):
                            active.add(key)
                def preference(pair):
                    key = pair[1]
                    skill = calibration['skills'][key]
                    precision = skill['precision']
                    readiness = skill['rehearsalReadiness'] if key in active else precision
                    for v in (precision, readiness):
                        if type(v) not in (int, float) or not 0 <= v <= 1:
                            raise ValueError('invalid calibration')
                    return readiness - precision
                winner = max(tied, key=preference)[0]
                if winner is not chosen:
                    chosen = winner
                    method = 'greedy-rehearsal-tie'
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                pass

# ── Selection threshold / no-go gate (Mink's gating framework; Frank) ────
# Basal-ganglia selection RELEASES a candidate only when the strongest
# adjusted score crosses a threshold; below it the no-go pathway holds the
# action. Default threshold 0 changes nothing (scores are ≥ 0); raising it
# gates weak candidates entirely (chosen: null, method: 'gated').
if chosen is not None and chosen['adjusted'] < threshold:
    chosen = None
    method = f'gated (best {max(a["adjusted"] for a in adjusted)} < threshold {threshold})'

losers = adjusted if chosen is None else [a for a in adjusted if a['id'] != chosen['id']]

# ── Record losers (unless --no-record) ────────────────────────────────────
if not no_record and losers:
    now = os.environ.get('NOW', __import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    sup_state = copy.deepcopy(habit_state)
    for loser in losers:
        sup_state.setdefault('selectionLog', []).append({
            'id': loser['id'],
            'label': loser.get('label', ''),
            'score': loser['score'],
            'reason': 'outcompeted (habit bias)' if loser.get('habit_pull') != 1.0 else 'outcompeted',
            'timestamp': now
        })
    # Cap the selection log; .suppressions is never touched here.
    sup_state['selectionLog'] = sup_state['selectionLog'][-50:]
    # ── Record gated selections (the no-go pathway, Mink/Frank) ──────────
    # When the threshold gate HOLDS the action (chosen: null), that is a
    # distinct basal-ganglia event worth persisting — not a suppression of
    # losers but a refusal to release any candidate. Stored as
    # .gatedSelections (capped at 20) so the dashboard/sync-state can show
    # the no-go pathway firing.
    if chosen is None and 'gated' in method:
        best_adj = max(a['adjusted'] for a in adjusted) if adjusted else 0.0
        sup_state.setdefault('gatedSelections', []).append({
            'at': now,
            'best': best_adj,
            'threshold': threshold,
            'candidates': len(adjusted),
            'method': method
        })
        sup_state['gatedSelections'] = sup_state['gatedSelections'][-20:]
    sys.path.insert(0, os.environ["RUNTIME"])
    from atomic_state import publish
    publish(state_file, sup_state)

print(json.dumps({
    'chosen': chosen,
    'adjusted_scores': adjusted,
    'losers': [{'id': l['id'], 'label': l.get('label',''), 'score': l['score'], 'adjusted': l['adjusted']} for l in losers],
    'method': method,
    'epsilon': epsilon,
    'threshold': threshold
}, indent=2))
PYTHON
)

echo "$RESULT"
exit 0
