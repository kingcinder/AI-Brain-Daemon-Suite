#!/bin/bash
# decide.sh — Executive arbitration among candidate options.
#
# Usage: decide.sh --context <label> --options '[{"id":"x","label":"...","weight":1.0}, ...]'
# Output: JSON {chosen, reasoning, scores}
#
# This is the ONE script in the brain suite that intentionally reads
# sibling state files. That's its job: synthesizing across brain regions
# is what executive function means. Every sibling read below is wrapped
# so a missing sibling just means "no adjustment from that signal" rather
# than a crash — decide.sh must work standalone too.

set -e

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
STATE_FILE="$WORKSPACE/memory/pfc-state.json"
TMP_WORK="$(mktemp -d)"
# Native Windows Python cannot open MSYS /tmp paths embedded in the scoring payload.
if command -v cygpath >/dev/null 2>&1; then
  TMP_WORK="$(cygpath -am "$TMP_WORK")"
fi
trap 'rm -rf "$TMP_WORK"' EXIT

CONTEXT="general"
OPTIONS_JSON="[]"

while [[ $# -gt 0 ]]; do
  case $1 in
    --context) CONTEXT="$2"; shift 2 ;;
    --options) OPTIONS_JSON="$2"; shift 2 ;;
    *) shift ;;
  esac
done

if [ ! -f "$STATE_FILE" ]; then
  echo '{"chosen": null, "reasoning": "prefrontal-cortex-memory not installed"}'
  exit 1
fi

# ── Gather optional sibling signals (all best-effort, all optional) ──────────
read_field() {
  # read_field <file> <jq filter> <default>
  local file="$1" filt="$2" default="$3"
  if [ -f "$file" ]; then
    # $filt is an internal literal from the callers below; the default
    # value passes as data (--argjson), never spliced into the program.
    jq -r --argjson default "$default" "$filt // $default" "$file" 2>/dev/null || echo "$default"
  else
    echo "$default"
  fi
}

COGNITIVE_LOAD=$(read_field "$WORKSPACE/memory/interoceptive-state.json" '.channels.cognitiveLoad' "0.4")
SATURATION=$(read_field "$WORKSPACE/memory/interoceptive-state.json" '.channels.contextSaturation' "0.2")
GUT_SIGNAL=$(read_field "$WORKSPACE/memory/interoceptive-state.json" '.channels.gutSignal' "0.0")
DRIVE=$(read_field "$WORKSPACE/memory/reward-state.json" '.drive' "0.5")
SEEKING=$(read_field "$WORKSPACE/memory/reward-state.json" '(.seeking | length > 0) | tostring' "false")
VALENCE=$(read_field "$WORKSPACE/memory/emotional-state.json" '.dimensions.valence' "0.0")
ENERGY=$(read_field "$WORKSPACE/memory/emotional-state.json" '.dimensions.energy' "0.5")
CONFLICT_LOAD=$(read_field "$WORKSPACE/memory/conflict-state.json" '.conflictLoad' "0.0")
ERROR_PATTERNS=$(read_field "$WORKSPACE/memory/acc-state.json" '(.activePatterns | length)' "0")
# Insula interoceptive discrepancy → PFC confidence (Closed-loop): the body's
# "something's off" prediction error (Craig; Critchley) lowers executive
# confidence. Written by note-uncertainty.sh when the insula publishes
# interoceptive_discrepancy; absent → no dampening (decide.sh must work
# standalone).
INTERO_DISC=$(read_field "$WORKSPACE/memory/pfc-uncertainty.json" '.interoceptiveDiscrepancy' "0.0")
# Snapshot habit + semantic state so the scoring below reads a stable
# copy (Sept behavior, lost in the scrub rewrite): the live files can
# change mid-run. A missing file means "no adjustment from that signal".
HABIT_STATE_FILE="$TMP_WORK/pfc_habit_state"
SEMANTIC_STATE_FILE="$TMP_WORK/pfc_semantic_state"
cp "$WORKSPACE/memory/habit-state.json" "$HABIT_STATE_FILE" 2>/dev/null || echo '{"habits":[]}' > "$HABIT_STATE_FILE"
cp "$WORKSPACE/memory/semantic-state.json" "$SEMANTIC_STATE_FILE" 2>/dev/null || echo '{"patterns":{"themes":[],"strategies":[],"antipatterns":[]}}' > "$SEMANTIC_STATE_FILE"
HABIT_STRENGTH=$(read_field "$HABIT_STATE_FILE" '([.habits[].strength] | if length > 0 then (add / length) else 0 end)' "0.0")
CALIBRATION=$(read_field "$WORKSPACE/memory/cerebellum-state.json" '.globalCalibration' "0.5")
OPEN_LOOPS=$(read_field "$WORKSPACE/memory/social-state.json" '([.relationships[].openLoops[]?] | length)' "0")

# ── Integrative State Layer: global neuromod ──────────────────────────────────
NEURO_DA=0.5
NEURO_CORT=0.5
if [ -x "$SCRIPT_DIR/../thalamus-memory/scripts/get-neuromod.sh" ]; then
    NEURO_DA=$("$SCRIPT_DIR/../thalamus-memory/scripts/get-neuromod.sh" --get dopamine 2>/dev/null || echo "0.5")
    NEURO_CORT=$("$SCRIPT_DIR/../thalamus-memory/scripts/get-neuromod.sh" --get cortisol 2>/dev/null || echo "0.5")
fi

# ── Goals & inhibitions (PFC's own state) ────────────────────────────────────
GOALS=$(jq -c '[.goals[] | select(.status == "active")]' "$STATE_FILE")
INHIBITIONS=$(jq -c '.inhibitions' "$STATE_FILE")

# ── Semantic matching (replaces the old word-overlap heuristic when available) ─
# The heuristic is NOT deleted — it's demoted to a fallback for when the local
# Atlas is unreachable, times out, or returns something that fails validation.
# This is a whole-call decision (semantic OR heuristic), not mixed per-item:
# if Atlas validly returns zero matches for a given goal, that's a real
# "no match" verdict, and falling back to the heuristic for just that one
# goal would make it ambiguous whether "no match" was a decision or an
# omission. See semantic-match.sh for the full validation contract.
SEMANTIC_METHOD="heuristic-fallback"
SEMANTIC_GOAL_MATCHES="[]"
SEMANTIC_INHIBITION_MATCHES="[]"

if [ "${PFC_SEMANTIC_MATCHING:-auto}" != "off" ] && [ -x "$SCRIPT_DIR/semantic-match.sh" ]; then
  # NOTE: must capture output+status via if/then, not a bare assignment —
  # under `set -e`, a command substitution that legitimately returns non-zero
  # (semantic-match.sh's designed fallback signal) kills the WHOLE calling
  # script right there, before the next line even runs. if/then is exempt.
  if SEMANTIC_RESULT=$("$SCRIPT_DIR/semantic-match.sh" --options "$OPTIONS_JSON" --goals "$GOALS" --inhibitions "$INHIBITIONS" 2>"$TMP_WORK/pfc_semantic_err"); then
    SEMANTIC_STATUS=0
  else
    SEMANTIC_STATUS=$?
  fi
  if [ "$SEMANTIC_STATUS" -eq 0 ]; then
    METHOD_CHECK=$(echo "$SEMANTIC_RESULT" | jq -r '.method // empty' 2>/dev/null)
    # Accept the pre-rename method value on read; emit semantic-atlas.
    if [ "$METHOD_CHECK" = "semantic-atlas" ] || [ "$METHOD_CHECK" = 'semantic-ju''no' ]; then
      SEMANTIC_METHOD="semantic-atlas"
      SEMANTIC_GOAL_MATCHES=$(echo "$SEMANTIC_RESULT" | jq -c '.goal_matches // []')
      SEMANTIC_INHIBITION_MATCHES=$(echo "$SEMANTIC_RESULT" | jq -c '.inhibition_matches // []')
    fi
  fi
  rm -f "$TMP_WORK/pfc_semantic_err"
fi

# Read decaying historical concerns separately from new conflict evidence.
RECALL_BIAS="$SCRIPT_DIR/../../mnemonic-membrane/scripts/recall_bias.py"
if [ -f "$RECALL_BIAS" ] && [ -f "$WORKSPACE/.mnemonic-membrane-enabled" ]; then
  python3 "$RECALL_BIAS" "$WORKSPACE" > "$TMP_WORK/pfc_recall_bias" || echo '{"acc":0,"pfc":{}}' > "$TMP_WORK/pfc_recall_bias"
else
  echo '{"acc":0,"pfc":{}}' > "$TMP_WORK/pfc_recall_bias"
fi
echo "$OPTIONS_JSON" > "$TMP_WORK/pfc_options"
echo "$GOALS" > "$TMP_WORK/pfc_goals"
echo "$INHIBITIONS" > "$TMP_WORK/pfc_inhibitions"
echo "$SEMANTIC_GOAL_MATCHES" > "$TMP_WORK/pfc_semantic_goals"
echo "$SEMANTIC_INHIBITION_MATCHES" > "$TMP_WORK/pfc_semantic_inhibitions"

jq -n --arg context "$CONTEXT" --arg semantic_method "$SEMANTIC_METHOD" \
  --arg cognitive_load "$COGNITIVE_LOAD" --arg saturation "$SATURATION" \
  --arg gut_signal "$GUT_SIGNAL" --arg drive "$DRIVE" --arg seeking "$SEEKING" \
  --arg valence "$VALENCE" --arg energy "$ENERGY" --arg conflict_load "$CONFLICT_LOAD" \
  --arg error_patterns "$ERROR_PATTERNS" --arg habit_strength "$HABIT_STRENGTH" \
  --arg calibration "$CALIBRATION" --arg open_loops "$OPEN_LOOPS" \
  --arg intero_disc "$INTERO_DISC" --arg dopamine "$NEURO_DA" --arg cortisol "$NEURO_CORT" \
  '{context:$context, semantic_method:$semantic_method, cognitive_load:$cognitive_load,
    saturation:$saturation, gut_signal:$gut_signal, drive:$drive, seeking:$seeking,
    valence:$valence, energy:$energy, conflict_load:$conflict_load,
    error_patterns:$error_patterns, habit_strength:$habit_strength,
    calibration:$calibration, open_loops:$open_loops, intero_disc:$intero_disc,
    dopamine:$dopamine, cortisol:$cortisol}' > "$TMP_WORK/pfc_signals"

RESULT=$(python3 - "$TMP_WORK" <<'PYEOF'
import json, math, os, random, sys

# PF-01: every shell/state value arrives as JSON data (argv[1] = temp dir
# holding pfc_* files, incl. pfc_signals); nothing is interpolated into
# this program's source, so a quote in --context or a crafted string in
# sibling state is data, never code. Non-numeric signals fall back to
# their defaults instead of crashing the decision.
tmp_work = sys.argv[1]
def load_json(name, default):
    try:
        with open(os.path.join(tmp_work, name)) as handle:
            return json.load(handle)
    except Exception:
        return default
def safe_float(value, default):
    if isinstance(value, bool):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default
def safe_int(value, default):
    number = safe_float(value, None)
    return default if number is None else int(number)

options = load_json('pfc_options', [])
recall_bias = load_json('pfc_recall_bias', {})
goals = load_json('pfc_goals', [])
inhibitions = load_json('pfc_inhibitions', [])
semantic_goal_matches = load_json('pfc_semantic_goals', [])
semantic_inhibition_matches = load_json('pfc_semantic_inhibitions', [])
signals = load_json('pfc_signals', {})
if not isinstance(options, list): options = []
if not isinstance(goals, list): goals = []
if not isinstance(inhibitions, list): inhibitions = []
if not isinstance(recall_bias, dict): recall_bias = {}
if not isinstance(signals, dict): signals = {}
using_semantic = signals.get('semantic_method') in ('semantic-atlas', 'semantic-' + 'ju' + 'no')
context = signals.get('context') if isinstance(signals.get('context'), str) else 'general'

cognitive_load = safe_float(signals.get('cognitive_load'), 0.4)
saturation = safe_float(signals.get('saturation'), 0.2)
gut_signal = safe_float(signals.get('gut_signal'), 0.0)
drive = safe_float(signals.get('drive'), 0.5)
seeking = signals.get('seeking') == 'true'
valence = safe_float(signals.get('valence'), 0.0)
energy = safe_float(signals.get('energy'), 0.5)
conflict_load = safe_float(signals.get('conflict_load'), 0.0)
error_patterns = safe_int(signals.get('error_patterns'), 0)
habit_strength = safe_float(signals.get('habit_strength'), 0.0)
calibration = safe_float(signals.get('calibration'), 0.5)
open_loops = safe_int(signals.get('open_loops'), 0)
intero_disc = safe_float(signals.get('intero_disc'), 0.0)
dopamine = safe_float(signals.get('dopamine'), 0.5)
cortisol = safe_float(signals.get('cortisol'), 0.5)
habit_state_file = os.path.join(tmp_work, 'pfc_habit_state')
semantic_file = os.path.join(tmp_work, 'pfc_semantic_state')

notes = []
scores = {}

STOPWORDS = {'a','an','the','to','on','of','for','and','or','your','you','is','are','it',
             'option','do','doing','this','that','with','at','in'}

def words(text):
    return {w for w in ''.join(c if c.isalnum() else ' ' for c in text.lower()).split() if w and w not in STOPWORDS}

def overlaps(a, b):
    wa, wb = words(a), words(b)
    return bool(wa) and bool(wb) and bool(wa & wb)

for opt in options:
    score = safe_float(opt.get('weight', 0.5), 0.5) if isinstance(opt, dict) else 0.5
    oid = opt.get('id', '') if isinstance(opt, dict) else ''
    label = (opt.get('label') or '').lower() if isinstance(opt, dict) and isinstance(opt.get('label'), str) else ''

    # High cognitive load / context saturation: favor low-effort options
    high_effort = oid in ('project_work', 'own_projects', 'social_interaction')
    low_effort = oid in ('idle', 'dreaming', 'social_media')
    if cognitive_load > 0.65 or saturation > 0.65:
        if high_effort:
            score *= 0.6
        if low_effort:
            score *= 1.3

    # Unresolved conflicts or error patterns: bias toward dreaming/consolidation
    # (resolve what's open before starting something new)
    if (conflict_load > 0.5 or error_patterns > 2) and oid == 'dreaming':
        score *= 1.4
        notes.append('unresolved conflicts/errors favor consolidation')

    # Active drive/seeking: favor project work
    if seeking and high_effort:
        score *= 1.2
        notes.append('active seeking favors project work')
    if drive > 0.6 and oid in ('project_work', 'own_projects'):
        score *= 1.15

    # Low energy or negative mood: favor idle/low-effort
    if energy < 0.35 or valence < -0.2:
        if low_effort:
            score *= 1.25
        if high_effort:
            score *= 0.75
        notes.append('low energy/mood favors lighter options')

    # Active goals matching this option's label give it a direct boost
    if using_semantic:
        seen_goal_matches = set()
        for gm in semantic_goal_matches if isinstance(semantic_goal_matches, list) else []:
            gi = gm.get('goal_index') if isinstance(gm, dict) else None
            if gm.get('option_id') == oid and type(gi) is int and 0 <= gi < len(goals) and gi not in seen_goal_matches:
                seen_goal_matches.add(gi)
                g = goals[gi] if isinstance(goals[gi], dict) else {}
                score *= (1.0 + safe_float(g.get('priority', 0.5), 0.5)) * (0.8 + 0.4 * dopamine)
                notes.append(f"active goal '{g.get('description')}' boosts {oid} (semantic match, DA={dopamine:.2f})")
    else:
        for g in goals:
            desc = g.get('description') or ''
            if desc and overlaps(desc, label):
                score *= (1.0 + safe_float(g.get('priority', 0.5), 0.5)) * (0.8 + 0.4 * dopamine)
                notes.append(f"active goal '{g.get('description')}' boosts {oid} (heuristic match, DA={dopamine:.2f})")

    # Inhibitions suppress matching options entirely (impulse control)
    if using_semantic:
        seen_inh_matches = set()
        for im in semantic_inhibition_matches if isinstance(semantic_inhibition_matches, list) else []:
            ii = im.get('inhibition_index') if isinstance(im, dict) else None
            if im.get('option_id') == oid and type(ii) is int and 0 <= ii < len(inhibitions) and ii not in seen_inh_matches:
                seen_inh_matches.add(ii)
                inh = inhibitions[ii] if isinstance(inhibitions[ii], dict) else {}
                score *= max(0.0, 1.0 - safe_float(inh.get('strength', 0.8), 0.8))
                notes.append(f"inhibition '{inh.get('pattern')}' suppresses {oid} (semantic match)")
    else:
        for inh in inhibitions:
            pat = inh.get('pattern') or ''
            if pat and (overlaps(pat, label) or overlaps(pat, oid)):
                score *= max(0.0, 1.0 - safe_float(inh.get('strength', 0.8), 0.8))
                notes.append(f"inhibition '{inh.get('pattern')}' suppresses {oid} (heuristic match)")

    # ── Per-option habit pull (Closed-loop: basal-ganglia → PFC decide) ──
    # Read the full habit state and match by option label overlap — gives
    # well-rehearsed behaviors their real pull instead of a coarse global
    # average that treats all options the same.
    if habit_state_file:
        try:
            habit_state = json.load(open(habit_state_file))
            habit_entries = habit_state.get('habits', [])
            for he in habit_entries:
                h_label = (he.get('label') or he.get('description') or '').lower()
                if h_label and (overlaps(h_label, label) or overlaps(h_label, oid)):
                    h_strength = safe_float(he.get('strength', 0.5), 0.5)
                    # Per-option habit pull: well-worn grooves are cheap to act on
                    score *= (0.9 + 0.2 * h_strength)
                    notes.append(f"habit '{he.get('label','')[:40]}' pull {h_strength:.2f} on {oid}")
                    break
        except Exception:
            pass

    # Legacy global habit pull (fallback when no per-option match above)
    if habit_strength > 0.6 and high_effort:
        score *= 1.1

    # Low execution calibration favors lower-stakes options while the agent
    # is shaky; high calibration is a light green light for project work.
    if calibration < 0.4 and high_effort:
        score *= 0.85
    elif calibration > 0.75 and high_effort:
        score *= 1.1

    # Open loops owed to people nudge toward social interaction if that's
    # a candidate on the table.
    if open_loops > 0 and oid == 'social_interaction':
        score *= (1.0 + min(open_loops, 5) * 0.08)
        notes.append(f'{open_loops} open loop(s) favor social_interaction')

    # ── Insula gutSignal → PFC inhibition (Closed-loop) ───────────────────
    # High gut signal (a somatic bad feeling) applies inhibition strength to
    # options whose label overlaps any active inhibition pattern — the body's
    # alarm system gates executive decisions.
    if gut_signal > 0.5:
        for inh in inhibitions:
            pat = inh.get('pattern') or ''
            if pat and (overlaps(pat, label) or overlaps(pat, oid)):
                # Gut signal amplifies the inhibition: stronger body alarm = stronger block
                inh_power = safe_float(inh.get('strength', 0.6), 0.6) * (0.7 + 0.3 * gut_signal)
                score *= max(0.05, 1.0 - inh_power)
                notes.append(f"gutSignal={gut_signal:.2f} amplifies inhibition '{pat[:30]}' on {oid}")

    # Somatic bias: under acute stress (cortisol > 0.6), options that look
    # uncertain/novel get dampened — prefer the known over the unknown.
    if cortisol > 0.6:
        UNCERTAINTY_MARKERS = ('maybe', 'uncertain', 'try', 'experiment', 'new', 'explore')
        if any(m in label for m in UNCERTAINTY_MARKERS):
            score *= (1.0 - 0.2 * cortisol)
            notes.append(f"stress (cortisol={cortisol:.2f}) dampens uncertain option {oid}")

    # Insula interoceptive discrepancy → PFC confidence (Closed-loop)
    # High body-level prediction error (Craig's predictive-coding insula;
    # Critchley's decision-confidence extension) lowers executive confidence:
    # dampen ALL candidates by up to 30% as the discrepancy approaches 1.0.
    if intero_disc > 0.3:
        damp = 1.0 - 0.3 * min(intero_disc, 1.0)
        score *= damp
        notes.append(f"interoceptive discrepancy {intero_disc:.2f} dampens all options (confidence {damp:.2f})")

    # ── Semantic knowledge boost (Initiative 7) ─────────────────────────
    # Options whose label overlaps an extracted theme or strategy from
    # the episodic store get a light nudge — the brain has learned
    # that this kind of thing works.
    if semantic_file:
        try:
            sem_state = json.load(open(semantic_file))
            patterns = sem_state.get('patterns', {})
            semantic_labels = []
            for th in patterns.get('themes', []):
                semantic_labels.append(th.get('label', ''))
            for s in patterns.get('strategies', []):
                summary = s.get('summary', '')
                if summary:
                    semantic_labels.append(summary)
            for sl in semantic_labels:
                if sl and (overlaps(sl, label) or overlaps(sl, oid)):
                    score *= 1.08  # +8% boost for semantic match
                    notes.append(f"semantic match '{sl[:40]}' boosts {oid}")
                    break
        except Exception:
            pass

    # Recalled concern nudges deliberation, not a veto or a fresh conflict.
    acc_bias = safe_float(recall_bias.get('acc', 0), 0)
    if oid == 'dreaming' and acc_bias > 0:
        score *= 1 + 0.4 * acc_bias
        notes.append('recalled conflict gently favors consolidation')
    pfc_bias = recall_bias.get('pfc', {})
    historical_uncertainty = safe_float(pfc_bias.get(oid, 0), 0) if isinstance(pfc_bias, dict) else 0
    if historical_uncertainty > 0:
        score *= 1 - 0.3 * historical_uncertainty
        notes.append('recalled uncertainty modestly dampens ' + oid)
    scores[oid] = round(score, 3)

if not scores:
    print(json.dumps({'chosen': None, 'reasoning': 'no candidate options provided', 'scores': {}, 'matching_method': 'n/a'}))
else:
    ids = list(scores.keys())
    weights = [max(0.001, scores[i]) for i in ids]
    chosen = random.choices(ids, weights=weights, k=1)[0]
    reasoning = '; '.join(notes) if notes else 'no strong signals either way — picked by relative weight'
    matching_method = 'semantic-atlas' if using_semantic else 'heuristic-fallback'
    print(json.dumps({'chosen': chosen, 'reasoning': reasoning, 'scores': scores, 'context': context, 'matching_method': matching_method}))
PYEOF
)
echo "$RESULT"
rm -f "$TMP_WORK"/pfc_signals "$TMP_WORK"/pfc_options "$TMP_WORK"/pfc_goals "$TMP_WORK"/pfc_inhibitions "$TMP_WORK"/pfc_semantic_goals "$TMP_WORK"/pfc_semantic_inhibitions "$TMP_WORK"/pfc_habit_state "$TMP_WORK"/pfc_semantic_state

# Log the decision (best-effort, never block the caller on this).
# flock-guarded via safe-write.sh: this file is written on every decide.sh
# call, and decide.sh may run concurrently (e.g. heartbeat firing while
# another agent turn also calls decide.sh directly) — an unlocked
# read-modify-write here is exactly the lost-update race safe-write.sh exists
# to close. The mutation lives in a temp SCRIPT FILE rather than an inline
# `bash -c '...'` string — nesting this script's quoting inside bash -c's
# quoting inside jq's own $var syntax is a real trap (three shells' worth of
# escaping rules stacked on each other) and not worth the risk versus just
# writing a normal, single-layer script to a temp file.
NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
LOG_ENTRY=$(echo "$RESULT" | jq -c --arg now "$NOW" '. + {timestamp: $now}')

if [ -x "$SCRIPT_DIR/safe-write.sh" ]; then
  MUTATE_SCRIPT=$(mktemp)
  echo "$LOG_ENTRY" > "$TMP_WORK/pfc_log_entry"
  cat > "$MUTATE_SCRIPT" << 'MUTATE_EOF'
#!/bin/bash
set -e
ENTRY=$(cat "$PFC_LOG_ENTRY_FILE")
jq --argjson entry "$ENTRY" \
  '.decisionLog = ([$entry] + .decisionLog | .[0:30]) | .lastUpdated = $entry.timestamp' \
  "$STATE_FILE" > "$STATE_FILE.tmp" && mv "$STATE_FILE.tmp" "$STATE_FILE"
MUTATE_EOF
  chmod +x "$MUTATE_SCRIPT"
  PFC_LOG_ENTRY_FILE="$TMP_WORK/pfc_log_entry" "$SCRIPT_DIR/safe-write.sh" "$STATE_FILE" "$MUTATE_SCRIPT" 2>/dev/null || true
  rm -f "$MUTATE_SCRIPT" "$TMP_WORK/pfc_log_entry"
else
  jq --argjson entry "$LOG_ENTRY" '.decisionLog = ([$entry] + .decisionLog | .[0:30]) | .lastUpdated = $entry.timestamp' \
    "$STATE_FILE" > "$STATE_FILE.tmp" 2>/dev/null && mv "$STATE_FILE.tmp" "$STATE_FILE" || true
fi
