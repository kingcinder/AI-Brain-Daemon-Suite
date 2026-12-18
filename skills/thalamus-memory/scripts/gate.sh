#!/bin/bash
# gate.sh — Thalamic attention gate: score, filter, and dispatch signals.
#
# This is the core of the thalamus skill. It reads incoming signals from the
# signal bus (either from stdin or by polling brain-signals.jsonl), scores
# each against the five attention dimensions, and dispatches passing signals
# to target skills via route-signals.sh.
#
# Usage:
#   gate.sh --process              # Process all pending signals
#   gate.sh --stdin                # Read a single signal envelope from stdin
#   gate.sh --status               # Print current attention state
#   gate.sh --boost-goal "<desc>"  # Boost attention weight for a specific goal
#   gate.sh --feedback attend <target> [--weight <0-1>] [--from <skill>]
#                                 # Cortico-thalamic feedback: cortex tells the
#                                 # gate to amplify <target> (a source, signal
#                                 # name, or goal text) — top-down attention.
#   gate.sh --feedback release <target> [--from <skill>]
#                                 # Cortico-thalamic feedback: cortex stands
#                                 # attention down from <target>.
#
# The relay is bidirectional, modeled on cortico-thalamo-cortical loops:
#   feedforward: signals score + dispatch to cortex (the --process/--stdin legs)
#   feedback:    cortical attend/release directives modulate attention focus
#                and per-channel gain (the layer-6 / TRN top-down path).
#                Every dispatch and directive is tallied in .relay.stats so
#                the loop is observable, not just implicit.

set -euo pipefail
# BC-PATH: cron/sandbox env lacks interactive PATH; bc lives in ~/.local/bin.
export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"
# Legacy-home fallback (dual-read): only if bc is not already found.
if ! command -v bc >/dev/null 2>&1; then
  _legacy_bin="$HOME/.jun"'o-brain/bin'
  if [ -x "$_legacy_bin/bc" ]; then PATH="$_legacy_bin:$PATH"; export PATH; fi
  unset _legacy_bin
fi

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
CORE_DIR="$(cd "$SKILL_DIR/../../core" && pwd)"
STATE_FILE="$WORKSPACE/memory/thalamus-state.json"
PFC_STATE="$WORKSPACE/memory/pfc-state.json"
EXEC_LOAD="$WORKSPACE/memory/executive-load.json"
SIGNAL_LOG="$WORKSPACE/memory/brain-signals.jsonl"
CHECKPOINT_DIR="$WORKSPACE/memory/.signal-checkpoints"
GATE_CHECKPOINT="$CHECKPOINT_DIR/thalamus-gate"
DEAD_LETTER="$WORKSPACE/memory/thalamus-dead-letter.jsonl"

# Stored/signal numerics are data, never bc program text: every value
# spliced into a bc expression is first validated as a plain decimal
# (bc has no exponent notation) and, where the domain is 0-1, clamped.
# Invalid reads fall back to the neutral default for that signal/state.
_is_bc_num() { [[ ${1:-} =~ ^-?([0-9]+(\.[0-9]*)?|\.[0-9]+)$ ]]; }
_num_or() { if _is_bc_num "${1:-}"; then printf '%s' "$1"; else printf '%s' "$2"; fi; }
_clamp01() {
    local _v
    _v=$(_num_or "${1:-}" "${2:-0.5}")
    echo "scale=4; if ($_v > 1.0) 1.0 else if ($_v < 0) 0 else $_v" | bc 2>/dev/null || printf '%s' "${2:-0.5}"
}

# ── Parse args strictly BEFORE taking any lock or touching state ───────
# Unknown flags, missing values, conflicting modes, and stray feedback
# options are usage errors (exit 2), never a silent --process run.
MODE="process"
MODE_SET=0
BOOST_GOAL=""; FEEDBACK_KIND=""; FEEDBACK_TARGET=""
FEEDBACK_WEIGHT=""; FEEDBACK_FROM=""
_usage_error() {
    echo "gate.sh: $1" >&2
    echo "usage: gate.sh [--process|--stdin|--envelope|--status|--boost-goal <desc>|--feedback <attend|release> <target> [--weight <0-1>] [--from <skill>]]" >&2
    exit 2
}
_set_mode() {
    [[ "$MODE_SET" -eq 0 ]] || _usage_error "conflicting mode flags"
    MODE="$1"; MODE_SET=1
}
while [[ $# -gt 0 ]]; do
    case "$1" in
        --process)    _set_mode process; shift ;;
        --stdin)      _set_mode stdin; shift ;;
        --envelope)   _set_mode envelope; shift ;;
        --status)     _set_mode status; shift ;;
        --boost-goal)
            _set_mode boost
            [[ $# -ge 2 && -n "$2" ]] || _usage_error "--boost-goal requires a non-empty value"
            BOOST_GOAL="$2"; shift 2 ;;
        --feedback)
            _set_mode feedback
            [[ $# -ge 3 && -n "$2" && -n "$3" ]] || _usage_error "--feedback requires <attend|release> <target>"
            [[ "$2" = "attend" || "$2" = "release" ]] || _usage_error "unknown feedback kind '$2' (expected attend|release)"
            FEEDBACK_KIND="$2"; FEEDBACK_TARGET="$3"; shift 3 ;;
        --weight)
            [[ -z "$FEEDBACK_WEIGHT" ]] || _usage_error "duplicate --weight"
            [[ $# -ge 2 && "$2" =~ ^[0-9]*\.?[0-9]+$ ]] || _usage_error "--weight requires a numeric value"
            FEEDBACK_WEIGHT="$2"; shift 2 ;;
        --from)
            [[ -z "$FEEDBACK_FROM" ]] || _usage_error "duplicate --from"
            [[ $# -ge 2 && -n "$2" ]] || _usage_error "--from requires a value"
            FEEDBACK_FROM="$2"; shift 2 ;;
        *) _usage_error "unknown argument '$1'" ;;
    esac
done
if [[ "$MODE" != "feedback" && ( -n "$FEEDBACK_WEIGHT" || -n "$FEEDBACK_FROM" ) ]]; then
    _usage_error "--weight/--from are only valid with --feedback"
fi

# ── Read stdin BEFORE the lock ──────────────────────────────────────────
# A slow/absent producer must never hold the gate lock (it wedged decay.sh
# and every other gate invocation). Buffer the whole payload first.
STDIN_PAYLOAD=""
ENVELOPE_TMP=""
if [[ "$MODE" = "stdin" ]]; then
    STDIN_PAYLOAD=$(cat)
elif [[ "$MODE" = "envelope" ]]; then
    ENVELOPE_TMP=$(mktemp)
    trap 'rm -f "$ENVELOPE_TMP"' EXIT
    cat > "$ENVELOPE_TMP"
fi

# ── Lock (bounded wait) ─────────────────────────────────────────────────
# Serialize read-modify-write against decay.sh and concurrent gate
# invocations (thalamus_gate + signal_dispatch jobs, manual runs) — all
# write thalamus-state.json. --status is read-only: shared lock, and it
# creates nothing (no dirs, no lock file, no state file).
LOCK_TIMEOUT="${GATE_LOCK_TIMEOUT:-10}"
[[ "$LOCK_TIMEOUT" =~ ^[0-9]+(\.[0-9]+)?$ ]] || LOCK_TIMEOUT=10
if [[ "$MODE" = "status" ]]; then
    if [[ -f "$STATE_FILE.lock" ]]; then
        exec 200<"$STATE_FILE.lock"
        if ! flock -s -w "$LOCK_TIMEOUT" 200; then
            echo "gate.sh: timed out after ${LOCK_TIMEOUT}s waiting for shared state lock" >&2
            exit 75
        fi
    fi
else
    mkdir -p "$CHECKPOINT_DIR" "$(dirname "$STATE_FILE")"
    exec 200>"$STATE_FILE.lock"
    if ! flock -w "$LOCK_TIMEOUT" 200; then
        echo "gate.sh: timed out after ${LOCK_TIMEOUT}s waiting for state lock" >&2
        exit 75
    fi
fi

# ── Initialize state if missing ─────────────────────────────────────────
_init_state() {
    if [[ ! -f "$STATE_FILE" ]]; then
        cat > "$STATE_FILE" << 'EOF'
{
  "version": "1.0",
  "lastUpdated": "",
  "attentionFocus": [],
  "suppressedQueue": [],
  "stats": {
    "totalSignalsProcessed": 0,
    "amplified": 0,
    "passed": 0,
    "attenuated": 0,
    "suppressed": 0,
    "dispatchedToTargets": 0
  },
  "gateSensitivity": 0.5,
  "lastGateRun": "",
  "relay": {
    "feedback": [],
    "history": [],
    "stats": {"feedforward": 0, "feedback": 0, "lastLoopAt": ""}
  }
}
EOF
    fi
}

# ── Seed the relay block into a pre-relay state file ────────────────────
_ensure_relay() {
    # A state file written before the relay existed lacks .relay; the jq
    # below auto-vivifies keys on path assignment anyway, but a clean seed
    # keeps the schema explicit and idempotent on every later run.
    local tmp="$STATE_FILE.tmp.$$"
    jq 'if has("relay") then . else . + {relay: {feedback: [], history: [], stats: {feedforward: 0, feedback: 0, lastLoopAt: ""}}} end' \
       "$STATE_FILE" > "$tmp" 2>/dev/null && mv "$tmp" "$STATE_FILE" || true
}

# ── Read current PFC goals for relevance matching ───────────────────────
_get_active_goals() {
    if [[ -f "$PFC_STATE" ]]; then
        jq -r '[.goals[]? | select(.status == "active") | .description] | join("\n")' "$PFC_STATE" 2>/dev/null || true
    fi
}

# ── Read executive load ─────────────────────────────────────────────────
_get_exec_load() {
    local _e="0.5"
    if [[ -f "$EXEC_LOAD" ]]; then
        _e=$(jq -r 'if (.E | type) == "number" then .E else 0.5 end' "$EXEC_LOAD" 2>/dev/null || echo "0.5")
    fi
    _num_or "$_e" "0.5"
}

# ── Compute circadian gain ──────────────────────────────────────────────
_get_circadian_gain() {
    local hour
    hour=$(date -u +%H)
    hour=$((10#$hour))
    # Active hours (8-20): gain 1.5
    # Transition (6-8, 20-22): gain 1.0
    # Sleep (22-6): gain 0.5
    if [[ $hour -ge 8 && $hour -lt 20 ]]; then
        echo "1.5"
    elif [[ $hour -ge 6 && $hour -lt 8 ]] || [[ $hour -ge 20 && $hour -lt 22 ]]; then
        echo "1.0"
    else
        echo "0.5"
    fi
}

# ── Read the global neuromodulator vector (neutral when absent) ─────────
_get_neuromod() {
    # Reads once per call; called from within _score_signal (a pipeline
    # subshell), so state set here cannot be hoisted to _process.
    if [[ -x "$SCRIPT_DIR/get-neuromod.sh" ]]; then
        NEURO_NA=$("$SCRIPT_DIR/get-neuromod.sh" --get noradrenaline 200>&- 2>/dev/null || echo "0.5")
        NEURO_DA=$("$SCRIPT_DIR/get-neuromod.sh" --get dopamine 200>&- 2>/dev/null || echo "0.5")
        NEURO_ACH=$("$SCRIPT_DIR/get-neuromod.sh" --get acetylcholine 200>&- 2>/dev/null || echo "0.5")
        NEURO_CORT=$("$SCRIPT_DIR/get-neuromod.sh" --get cortisol 200>&- 2>/dev/null || echo "0.5")
        NEURO_SP=$("$SCRIPT_DIR/get-neuromod.sh" --get sleepPressure 200>&- 2>/dev/null || echo "0")
        NEURO_PRESENT=$([[ -f "$WORKSPACE/memory/neuromod-state.json" ]] && echo "1" || echo "0")
        # Absent vector = NO stress: cortisol must read 0 (so the out-of-focus
        # suppression factor is (1 - 0.25*0) = 1.0), NOT the 0.5 baseline —
        # the 0.5 baseline would scale every out-of-focus score by 0.875 on a
        # fresh install, violating the neutral-by-default guarantee.
        NEURO_NA=$(_clamp01 "$NEURO_NA" 0.5)
        NEURO_DA=$(_clamp01 "$NEURO_DA" 0.5)
        NEURO_ACH=$(_clamp01 "$NEURO_ACH" 0.5)
        NEURO_CORT=$(_clamp01 "$NEURO_CORT" 0.5)
        NEURO_SP=$(_clamp01 "$NEURO_SP" 0)
        [[ "$NEURO_PRESENT" = "1" ]] || NEURO_CORT="0"
    else
        NEURO_NA="0.5"; NEURO_DA="0.5"; NEURO_ACH="0.5"; NEURO_CORT="0"; NEURO_SP="0"
        NEURO_PRESENT="0"
    fi
}

# ── Score a single signal ───────────────────────────────────────────────
_score_signal() {
    local signal_json="$1"
    local goals
    goals=$(_get_active_goals)

    local source signal_name intensity
    # Two envelope shapes share the bus: the legacy publish.sh shape
    # (.source/.signal/.intensity/.payload) and the gated-ingress shape
    # (.envelope.source_id/.type/.urgency/.payload_ref, envelope.py
    # Phase B). Read both — before this normalization (2026-11-25) every
    # envelope-shaped signal parsed as empty source/signal, scored 0 on
    # goal relevance, and was auto-suppressed unread.
    source=$(echo "$signal_json" | jq -r '.envelope.source_id // .source // .envelope.origin // .origin // ""' 2>/dev/null || echo "")
    # Envelope origin dual-read: legacy author origin reads as atlas;
    # everything dispatched/written from here carries the atlas origin.
    _legacy_origin='jun''o'
    if [[ "$source" = "$_legacy_origin" ]]; then source="atlas"; fi
    unset _legacy_origin
    signal_name=$(echo "$signal_json" | jq -r '.envelope.type // .signal // ""' 2>/dev/null || echo "")
    intensity=$(echo "$signal_json" | jq -r 'if (.intensity | type) == "number" then .intensity else ({"routine":0.5,"elevated":0.75,"critical":1.0}[.envelope.urgency // "routine"] // 0.5) end' 2>/dev/null || echo "0.5")
    intensity=$(_clamp01 "$intensity" 0.5)

    # 1. Goal relevance: does signal text match any active goal description?
    local goal_relevance=0.0
    if [[ -n "$goals" ]]; then
        local combined
        combined="$source $signal_name $(echo "$signal_json" | jq -r '.payload // .envelope.payload_ref // "" | tostring' 2>/dev/null || echo '')"
        while IFS= read -r goal; do
            [[ -z "$goal" ]] && continue
            # Simple word overlap scoring — literal substring match (glob with
            # quoted RHS), NOT regex: goal words containing regex metacharacters
            # (., +, [, etc.) must match literally.
            local overlap=0
            for word in $goal; do
                [[ "$combined" == *"$word"* ]] && overlap=$((overlap + 1))
            done
            # Normalize: each overlapping word adds 0.15, capped at 1.0
            local gscore
            gscore=$(echo "scale=4; if ($overlap > 0) $(echo "scale=4; $overlap * 0.15" | bc) else 0" | bc 2>/dev/null || echo "0")
            goal_relevance=$(echo "scale=4; if ($gscore > $goal_relevance) $gscore else $goal_relevance" | bc 2>/dev/null || echo "$goal_relevance")
        done <<< "$goals"
        goal_relevance=$(echo "scale=4; if ($goal_relevance > 1.0) 1.0 else $goal_relevance" | bc 2>/dev/null || echo "$goal_relevance")
    fi

    # 2. Novelty bonus: check if signal type is recently seen
    local novelty=0.3
    if [[ -f "$STATE_FILE" ]]; then
        local recent_count
        recent_count=$(jq --arg src "$source" --arg sig "$signal_name" \
            '[.suppressedQueue[]? | select(.signal.source == $src and .signal.signal == $sig)] | length' \
            "$STATE_FILE" 2>/dev/null || echo "0")
        [[ "$recent_count" =~ ^[0-9]{1,9}$ ]] || recent_count=0
        # Less suppressed = more novel
        novelty=$(echo "scale=4; if ($recent_count > 5) 0.1 else if ($recent_count > 2) 0.3 else if ($recent_count > 0) 0.5 else 0.7" | bc 2>/dev/null || echo "0.3")
    fi

    # 3. Urgency: from intensity and source priority, chemically modulated
    #    (noradrenaline: urgency_factor = 0.7 + 0.6*NA, range 0.7-1.3).
    _get_neuromod
    local source_priority=0.5
    case "$source" in
        acc-error-memory|anterior-cingulate-memory) source_priority=0.9 ;;
        amygdala-memory|heartbeat-memory) source_priority=0.7 ;;
        prefrontal-cortex-memory) source_priority=0.8 ;;
        vta-memory) source_priority=0.6 ;;
        *) source_priority=0.5 ;;
    esac
    local urgency urgency_factor
    urgency_factor=$(echo "scale=4; 0.7 + 0.6 * $NEURO_NA" | bc 2>/dev/null || echo "1.0")
    urgency=$(echo "scale=4; $intensity * $source_priority * $urgency_factor" | bc 2>/dev/null || echo "0.5")

    # 4. Load headroom: inverse of executive load
    local exec_load
    exec_load=$(_get_exec_load)
    local headroom
    headroom=$(echo "scale=4; 1.0 - $exec_load" | bc 2>/dev/null || echo "0.5")
    if (( $(echo "$headroom < 0" | bc -l 2>/dev/null) )); then
        headroom=0.0
    fi

    # 5. Circadian gain
    local circadian
    circadian=$(_get_circadian_gain)

    # Final score — dopamine modulates the goal-relevance weight
    # (0.35*(0.8+0.4*DA), range 0.28-0.42); sleep pressure floors the
    # circadian gain (gain' = gain*(1 - 0.3*SP)).
    local da_weight circadian_final score
    da_weight=$(echo "scale=6; 0.35 * (0.8 + 0.4 * $NEURO_DA)" | bc 2>/dev/null || echo "0.35")
    circadian_final=$(echo "scale=4; $circadian * (1.0 - 0.3 * $NEURO_SP)" | bc 2>/dev/null || echo "$circadian")
    score=$(echo "scale=6; ($goal_relevance * $da_weight + $novelty * 0.15 + $urgency * 0.25 + $headroom * 0.25) * $circadian_final" | bc 2>/dev/null || echo "0.3")

    # Focus sharpening + off-focus suppression (ACh and cortisol act only on
    # signals OUTSIDE the boosted attentionFocus list).
    local in_focus=0
    if jq -e --arg s "$signal_name" --arg src "$source" \
      '[.attentionFocus[]? | contains($s) or contains($src)] | any' \
      "$STATE_FILE" > /dev/null 2>&1; then
        in_focus=1
    fi
    if [[ "$in_focus" -eq 0 ]]; then
        if (( $(echo "$NEURO_ACH > 0.6" | bc -l 2>/dev/null) )); then
            score=$(echo "scale=6; $score * (1.0 - 0.3 * (($NEURO_ACH - 0.6) / 0.4))" | bc 2>/dev/null || echo "$score")
        fi
        score=$(echo "scale=6; $score * (1.0 - 0.25 * $NEURO_CORT)" | bc 2>/dev/null || echo "$score")
    fi

    # ── Cortico-thalamic feedback gain (the feedback leg of the relay) ──
    # A signal whose source or signal name matches an active attend directive
    # is amplified by (1.0 + 0.5×weight) — the layer-6 / TRN top-down bias
    # that makes attended channels pass (or amplify) more easily. No attend
    # directives → gain is exactly 1.0 → byte-identical to a run without the
    # relay (neutral-by-default, protecting the regression lock).
    local relay_gain=0
    local targets
    targets=$(jq -r '[.relay.feedback[]? | select(.kind == "attend") | .target] | .[]' "$STATE_FILE" 2>/dev/null || true)
    if [[ -n "$targets" ]]; then
        local combined_lc
        combined_lc=$(printf '%s' "$source $signal_name" | tr '[:upper:]' '[:lower:]')
        while IFS= read -r tgt; do
            [[ -z "$tgt" ]] && continue
            # Literal substring match (quoted RHS glob), case-insensitive —
            # consistent with the attentionFocus in-focus check above.
            if [[ "$combined_lc" == *"$(printf '%s' "$tgt" | tr '[:upper:]' '[:lower:]')"* ]]; then
                local w
                w=$(jq -r --arg tgt "$tgt" '[.relay.feedback[]? | select(.kind == "attend" and .target == $tgt) | .weight | select(type == "number")] | max // 0.6' "$STATE_FILE" 2>/dev/null || echo "0.6")
                w=$(_clamp01 "$w" 0.6)
                relay_gain=$(echo "scale=4; if ($w > $relay_gain) $w else $relay_gain" | bc 2>/dev/null || echo "$relay_gain")
            fi
        done <<< "$targets"
    fi
    if (( $(echo "$relay_gain > 0" | bc -l 2>/dev/null) )); then
        score=$(echo "scale=6; $score * (1.0 + 0.5 * $relay_gain)" | bc 2>/dev/null || echo "$score")
    fi

    # Immune escalation (Cody 2026-12-14): 1 yellow-green visible,
    # 2 orange = very annoying (non-immune score penalty, immune boost,
    # repeated stderr warning every signal), 3+ red = suppress all
    # non-immune-fix signals (envelope ingress hard-blocks them too).
    local immune_max=0 immune_penalty=0
    immune_max=$(jq -r '[.organCells[]?] | max // 0' "$WORKSPACE/memory/immune-stations.json" 2>/dev/null || echo 0)
    [[ "$immune_max" =~ ^[0-9]+$ ]] || immune_max=0
    local immune_fix=0
    case "$(printf '%s %s' "$source" "$signal_name" | tr '[:upper:]' '[:lower:]')" in *immune*|*repair*|*jam*) immune_fix=1;; esac
    if [[ "$immune_max" -ge 3 && "$immune_fix" -eq 0 ]]; then
        echo "🔴 IMMUNE RED: $immune_max cells — signal suppressed; Atlas blocked until immune repair" >&2
        score=0; immune_penalty=1
    elif [[ "$immune_max" -eq 2 ]]; then
        for _i in 1 2 3; do echo "🟠 IMMUNE ORANGE: 2 cells — FIX IT before red (warning $_i/3, repeats every signal)" >&2; done
        if [[ "$immune_fix" -eq 1 ]]; then
            score=$(echo "scale=6; $score + 0.25" | bc 2>/dev/null || echo "$score")
        else
            score=$(echo "scale=6; $score - 0.25" | bc 2>/dev/null || echo "$score"); immune_penalty=0.25
        fi
        urgency=$(echo "scale=4; $urgency * 1.5" | bc 2>/dev/null || echo "$urgency")
    elif [[ "$immune_max" -eq 1 ]]; then
        echo "🟡🟢 IMMUNE yellow-green: 1 cell stationed — visible, fix soon" >&2
    fi
    if (( $(echo "$score < 0" | bc -l 2>/dev/null) )); then score=0; fi
    if (( $(echo "$score > 1" | bc -l 2>/dev/null) )); then score=1; fi

    # Determine action
    local action
    if (( $(echo "$score >= 0.70" | bc -l 2>/dev/null) )); then
        action="amplify"
    elif (( $(echo "$score >= 0.40" | bc -l 2>/dev/null) )); then
        action="pass"
    elif (( $(echo "$score >= 0.20" | bc -l 2>/dev/null) )); then
        action="attenuate"
    else
        action="suppress"
    fi

    # Output as JSON for downstream consumption
    jq -nc \
        --arg source "$source" \
        --arg signal "$signal_name" \
        --argjson intensity "$intensity" \
        --argjson score "$score" \
        --arg action "$action" \
        --argjson goalRelevance "$goal_relevance" \
        --argjson novelty "$novelty" \
        --argjson urgency "$urgency" \
        --argjson headroom "$headroom" \
        --argjson circadian "$circadian" \
        --argjson immuneMaxCells "$immune_max" --argjson immunePenalty "$immune_penalty" \
    '{
        source: $source,
        signal: $signal,
        intensity: $intensity,
        gateScore: $score,
        action: $action,
        dimensions: {
            goalRelevance: $goalRelevance,
            noveltyBonus: $novelty,
            urgency: $urgency,
            loadHeadroom: $headroom,
            circadianGain: $circadian,
            immuneMaxCells: $immuneMaxCells,
            immunePenalty: $immunePenalty
        }
    }'
}

# ── Update state stats ──────────────────────────────────────────────────
_update_stats() {
    local action="$1"
    local tmp="$STATE_FILE.tmp.$$"
    jq --arg action "$action" \
       --arg now "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
    '.stats.totalSignalsProcessed += 1 |
     .stats.amplified += (if $action == "amplify" then 1 else 0 end) |
     .stats.passed += (if $action == "pass" then 1 else 0 end) |
     .stats.attenuated += (if $action == "attenuate" then 1 else 0 end) |
     .stats.suppressed += (if $action == "suppress" then 1 else 0 end) |
     .stats.dispatchedToTargets += (if $action != "suppress" then 1 else 0 end) |
     .relay.stats.feedforward = ((.relay.stats.feedforward // 0) + 1) |
     .relay.stats.lastLoopAt = $now' \
    "$STATE_FILE" > "$tmp" && mv "$tmp" "$STATE_FILE" || return 1
}

# ── Dispatch to target skills via route-signals.sh ──────────────────────
_dispatch() {
    local source="$1" signal_name="$2" action="$3" intensity="$4" score="$5" raw_signal="$6"
    local route_script="$CORE_DIR/signaling/route-signals.sh"

    # Suppressed signals go to the pending queue, not dispatched
    if [[ "$action" = "suppress" ]]; then
        local tmp="$STATE_FILE.tmp.$$"
        jq --arg src "$source" --arg sig "$signal_name" --argjson intensity "$intensity" \
           --arg raw "$raw_signal" \
           --arg now "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
           --arg retry "$(date -u -d '+1 hour' +"%Y-%m-%dT%H:%M:%SZ" 2>/dev/null || date -u +"%Y-%m-%dT%H:%M:%SZ")" \
        '.suppressedQueue += [{
            signal: {source: $src, signal: $sig},
            intensity: $intensity,
            suppressedAt: $now,
            retryAfter: $retry,
            reason: "gate score below threshold",
            raw: $raw
        }]' "$STATE_FILE" > "$tmp" && mv "$tmp" "$STATE_FILE" || return 1
        # Propagate queue-write failure: caller marks scored only on success.
        return 0
    fi

    if [[ ! -x "$route_script" ]]; then
        echo "thalamus: route script missing/not executable: $route_script" >&2
        return 1
    fi

    # Integrative State Layer: broadcast the passing signal to the global
    # workspace (event-driven currentFocus / recentBroadcasts).
    if [[ -x "$SCRIPT_DIR/broadcast.sh" ]]; then
        ( exec 200>&- 2>/dev/null || true
          bash "$SCRIPT_DIR/broadcast.sh" --source "$source" --signal "$signal_name" \
               --action "$action" --gate-score "$score" 2>/dev/null ) &
    fi

    # Determine dispatch intensity (validated/clamped before bc: the
    # caller-supplied intensity is signal data, not a bc program).
    intensity=$(_clamp01 "$intensity" 0.5)
    local dispatch_intensity="$intensity"
    if [[ "$action" = "amplify" ]]; then
        dispatch_intensity=$(echo "scale=4; if ($intensity * 1.3 > 1.0) 1.0 else $intensity * 1.3" | bc 2>/dev/null || echo "$intensity")
    elif [[ "$action" = "attenuate" ]]; then
        dispatch_intensity=$(echo "scale=4; $intensity * 0.5" | bc 2>/dev/null || echo "$intensity")
    fi

    # Look up target routes and dispatch
    if [[ -x "$route_script" ]]; then
        # Capture route-script stderr instead of /dev/null: a crashing
        # route-signals.sh used to return through the pipeline unchecked
        # (only PIPESTATUS[1], the while loop, was tested), so _dispatch
        # returned 0, gate-finish ran, the cursor committed, and the
        # signal was never delivered and never recorded anywhere.
        local route_err
        route_err=$(mktemp) || return 1
        if ! "$route_script" 200>&- 2>"$route_err" | while IFS='|' read -r src sig tgt script args; do
            [[ "$src" = "$source" && "$sig" = "$signal_name" ]] || continue

            # Payload placeholders (signal data).
            local payload_type payload_pattern payload_mitigation payload_description
            payload_type=$(echo "$raw_signal" | jq -r '.payload.type // "" | if type == "string" then . else tostring end' 2>/dev/null || echo "")
            payload_pattern=$(echo "$raw_signal" | jq -r '.payload.pattern // "" | if type == "string" then . else tostring end' 2>/dev/null || echo "")
            payload_mitigation=$(echo "$raw_signal" | jq -r '.payload.mitigation // "" | if type == "string" then . else tostring end' 2>/dev/null || echo "")
            payload_description=$(echo "$raw_signal" | jq -r '.payload.description // "" | if type == "string" then . else tostring end' 2>/dev/null || echo "")

            # Tokenize the TRUSTED route template first, then substitute
            # placeholders inside each token. Signal/payload text therefore
            # always lands inside exactly one argv element: embedded
            # quotes, whitespace, or leading dashes in a payload can never
            # split into extra handler options (argument injection).
            local -a dispatch_args=()
            if [ -n "$args" ]; then
                local -a _template_tokens=()
                mapfile -t _template_tokens < <(printf '%s\n' "$args" | xargs -n 1)
                local _tok
                for _tok in "${_template_tokens[@]}"; do
                    _tok="${_tok//\{intensity\}/$dispatch_intensity}"
                    _tok="${_tok//\{signal\}/$signal_name}"
                    _tok="${_tok//\{source\}/$source}"
                    _tok="${_tok//\{energy\}/$dispatch_intensity}"
                    _tok="${_tok//\{payload_type\}/$payload_type}"
                    _tok="${_tok//\{payload_pattern\}/$payload_pattern}"
                    _tok="${_tok//\{payload_mitigation\}/$payload_mitigation}"
                    _tok="${_tok//\{payload_description\}/$payload_description}"
                    dispatch_args+=("$_tok")
                done
            fi

            local target_path="$WORKSPACE/skills/$tgt/$script"
            # Persist a delivery intent before the bus cursor can advance.
            # The async worker records its exit status independently of the gate.
            local receipt_dir="$WORKSPACE/memory/thalamus-delivery-receipts"
            local receipt_helper="$SCRIPT_DIR/delivery-receipts.py"
            local receipt_id
            if ! receipt_id=$(python3 "$receipt_helper" prepare "$receipt_dir" "$source" "$signal_name" "$tgt" "$script" "$raw_signal" 200>&-); then
                echo "thalamus: delivery receipt registration failed for $tgt/$script" >&2
                return 1
            fi
            # A claimed delivery is never automatically replayed.
            [[ -e "$receipt_dir/$receipt_id.claim" ]] && continue
            # Keep the gate lock out of the worker: some handlers call the gate.
            ( exec 200>&-
              python3 "$receipt_helper" run "$receipt_dir" "$receipt_id" "$target_path" "${dispatch_args[@]}" ) &
        done; then
            # The while loop runs in a pipeline subshell: its `return 1`
            # (receipt registration failure) only exits the subshell, so
            # propagate BOTH pipeline stages explicitly — PIPESTATUS[0]
            # is route-signals.sh itself, [1] is the dispatch loop — or
            # _score_once would gate-finish a signal whose delivery was
            # never registered (or whose routes never even loaded).
            # `if ! pipeline` also shields this from set -e/pipefail
            # exiting before PIPESTATUS can be read on the --stdin path.
            # Stderr goes to our stderr: in --process that lands in the
            # dead-letter error text; deliveries already spawned before
            # the failure keep their receipts, so reconciliation
            # (gate-abandon + resubmit) never replays a claimed delivery.
            local -a _pipe_status=("${PIPESTATUS[@]}")
            echo "thalamus: dispatch failed (route-signals rc=${_pipe_status[0]:-?}, dispatch-loop rc=${_pipe_status[1]:-?}) for $source/$signal_name" >&2
            cat "$route_err" >&2
            rm -f "$route_err"
            return 1
        fi
        rm -f "$route_err"
    else
        # Missing/non-executable route table is the same silent-loss
        # class as a crashing one: fail loudly so the caller
        # dead-letters instead of gate-finishing an undelivered signal.
        echo "thalamus: dispatch failed: route script missing or not executable: $route_script" >&2
        return 1
    fi
    return 0
}

# ── Process pending signals ─────────────────────────────────────────────

# ── signal_id validation (Atlas, 2026-12-12) ───────────────────────────
# Dedup authority is remote .signal-effects via _score_once/gate-begin;
# this is validation policy only. Strict charset, 1-128 chars, enforced
# on every ingress path so malformed ids fail cleanly (exit 3 / skip)
# instead of wedging the bus cursor at gate-begin.
_valid_signal_id() { [[ "$1" =~ ^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$ ]]; }
# Prints: absent | invalid | valid <id>. Type-aware: present-but-null,
# non-string, empty, non-object envelope, and conflicting top-level vs
# envelope ids are all invalid (matching signal_bus transition()).
_signal_id_state() {
    printf '%s' "$1" | jq -r '
      # Charset+length checked HERE, in jq, on the raw string: the caller
      # captures this output with $(...), which strips trailing newlines,
      # so an id like "abc\n" would otherwise reach _valid_signal_id as
      # "abc" and slip through, then wedge --process at gate-begin
      # (signal_bus rejects multiline identities). explode/all sees the
      # newline codepoint (10) and marks it invalid before any stripping.
      def alnum: (. >= 48 and . <= 57) or (. >= 65 and . <= 90)
                 or (. >= 97 and . <= 122);
      def idok: type == "string" and length >= 1 and length <= 128
                and (explode as $c | ($c[0] | alnum)
                     and ($c | all(alnum or . == 46 or . == 95
                                   or . == 58 or . == 47 or . == 45)));
      def idval: if idok then ["valid",.] else ["invalid",""] end;
      if type != "object" then "invalid"
      elif has("envelope") and (.envelope | type != "object") then "invalid"
      else
        (if has("signal_id") then (.signal_id | idval) else ["absent",""] end) as $top
        | (if has("envelope") and (.envelope | has("signal_id"))
           then (.envelope.signal_id | idval) else ["absent",""] end) as $env
        | if $top[0] == "invalid" or $env[0] == "invalid" then "invalid"
          elif $top[0] == "valid" and $env[0] == "valid" and $top[1] != $env[1] then "invalid"
          elif $env[0] == "valid" then "valid \($env[1])"
          elif $top[0] == "valid" then "valid \($top[1])"
          else "absent" end
      end' 2>/dev/null || echo invalid
}
# Returns 0 if absent or valid-charset, 1 if invalid. Never echoes the id.
_signal_id_ok() {
    local state id
    state=$(_signal_id_state "$1")
    [[ "$state" == absent ]] && return 0
    [[ "$state" == valid\ * ]] || return 1
    id="${state#valid }"
    _valid_signal_id "$id"
}

# ── Dead-letter append (fsynced) ───────────────────────────────────────
# Every line the cursor advances past without scoring — invalid
# signal_id, non-JSON/non-object poison, semantic poison — is recorded
# here first. The append is fsynced (file + parent dir) BEFORE the
# caller commits the cursor, so a crash cannot leave the cursor past a
# line whose only record sat in page cache. A crash between append and
# cursor commit re-records the line next run: duplicate dead-letter
# entries are acceptable, silent loss is not. Returns nonzero on any
# write failure; callers must then stop WITHOUT committing the cursor.
_dead_letter() {
    local error="$1" raw="$2"
    jq -nc --arg ts "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
           --arg error "$error" --arg raw "$raw" \
           '{ts:$ts, error:$error, raw:$raw}' \
      | python3 -c '
import os, sys
path, data = sys.argv[1], sys.stdin.buffer.read()
if not data:
    sys.exit(1)
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
try:
    while data:
        data = data[os.write(fd, data):]
    os.fsync(fd)
finally:
    os.close(fd)
dfd = os.open(os.path.dirname(path) or ".", os.O_DIRECTORY | os.O_RDONLY)
try:
    os.fsync(dfd)
finally:
    os.close(dfd)
' "$DEAD_LETTER"
}

# ── Bus scan with poison-line quarantine ───────────────────────────────
# signal_bus.scan raises on a non-JSON / non-object bus line, and the
# cursor never advances past it — one poison line wedges every later
# signal forever. On scan failure, retry with the same bus primitives
# (writer lock, checkpoint start, generation marker) but dead-letter
# the poison lines (fsynced, see _dead_letter) so the cursor commits
# past them with a durable record. If the dead-letter append fails the
# fallback raises, no .next cursor is written, and nothing advances.
_scan_bus() {
    local bus="$CORE_DIR/signaling/signal_bus.py" out="$1"
    if python3 "$bus" scan "$SIGNAL_LOG" "$GATE_CHECKPOINT" "$GATE_CHECKPOINT.next" > "$out"; then
        return 0
    fi
    echo "thalamus: bus scan failed; retrying with poison-line quarantine" >&2
    python3 - "$CORE_DIR/signaling" "$SIGNAL_LOG" "$GATE_CHECKPOINT" "$GATE_CHECKPOINT.next" "$DEAD_LETTER" > "$out" <<'PYEOF'
import datetime, json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import signal_bus as sb
path, checkpoint, pending = Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
dead_letter = Path(sys.argv[5])
def quarantine(count, raw, reason):
    record = json.dumps({
        "ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "error": f"poison bus line {count}: {reason}",
        "raw": raw.decode("utf-8", "replace").rstrip("\n"),
    }) + "\n"
    fd = os.open(dead_letter, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        data = record.encode()
        while data:
            data = data[os.write(fd, data):]
        os.fsync(fd)
    finally:
        os.close(fd)
    sb.sync_parent(dead_letter)
    print(f"thalamus: quarantining poison bus line {count} ({reason})", file=sys.stderr)
with sb.writer(path) as (stream, _):
    initial = sb.marker(stream, stream.seek(0, os.SEEK_END))
    count, offset = sb.start(stream, checkpoint)
    reader = os.fdopen(os.dup(stream.fileno()), "rb")
with reader:
    reader.seek(offset)
    while offset < initial[2]:
        raw = reader.readline(initial[2] - offset)
        if not raw.endswith(b"\n"):
            break
        count += 1
        offset += len(raw)
        if not raw.strip():
            continue
        try:
            event = json.loads(raw)
            if not isinstance(event, dict):
                raise ValueError("not a JSON object")
            if "envelope" in event and not isinstance(event["envelope"], dict):
                raise ValueError("envelope not an object")
        except ValueError as exc:
            # Dead-letter (fsynced) before the .next cursor is written
            # below; a failed append raises out of the fallback so the
            # cursor does not advance past an unrecorded line.
            quarantine(count, raw, str(exc))
            continue
        sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()
    if sb.marker(reader, initial[2]) != initial:
        raise SystemExit("signal log changed during scan")
    cursor = sb.marker(reader, offset)
sb.replace(pending, (str(count) + "\n" + json.dumps(cursor) + "\n").encode())
PYEOF
}

_score_once() {
    # Every step checks its status explicitly: _process calls this in an
    # `if !` context for per-line error isolation, and bash suppresses
    # set -e inside a function invoked in a conditional context. Relying
    # on set -e here would score+dispatch a signal whose gate-begin just
    # raised (digest conflict / unconfirmed claim / corrupt effect).
    local action source signal_name intensity gate_score
    local raw_signal="$1" bus="$CORE_DIR/signaling/signal_bus.py"
    scored=$(python3 "$bus" gate-begin "$SIGNAL_LOG" <<< "$raw_signal") || return 1
    if [[ -n "$scored" ]]; then
        scored=$(jq -c '. + {duplicate:true, scored:false}' <<< "$scored") || return 1
        return 0
    fi
    scored=$(_score_signal "$raw_signal") || return 1
    action=$(echo "$scored" | jq -r '.action' 2>/dev/null || echo "suppress")
    source=$(echo "$scored" | jq -r '.source' 2>/dev/null || echo "")
    signal_name=$(echo "$scored" | jq -r '.signal' 2>/dev/null || echo "")
    intensity=$(echo "$scored" | jq -r '.intensity' 2>/dev/null || echo "0.5")
    gate_score=$(echo "$scored" | jq -r '.gateScore' 2>/dev/null || echo "0")

    _update_stats "$action" || return 1
    _dispatch "$source" "$signal_name" "$action" "$intensity" "$gate_score" "$raw_signal" || return 1

    python3 "$bus" gate-finish "$SIGNAL_LOG" "$scored" <<< "$raw_signal" || return 1
}

_process() {
    local scored
    _init_state
    _ensure_relay

    # ── Retry expired suppressions ──────────────────────────────────────
    # Added 2026-11-25: until now NOTHING ever re-read the suppressed
    # queue — retryAfter was written and displayed but never honored, so
    # a suppressed signal was silently final. Entries whose retryAfter
    # has passed are removed and re-scored from their stored raw signal
    # (raw is stored at suppression time; a fresh suppression re-queues
    # with a new retryAfter). Legacy entries without raw cannot be
    # re-scored and are dropped at expiry.
    local now_epoch expired_count expired_json
    now_epoch=$(date -u +%s)
    expired_json=$(jq -c --argjson now "$now_epoch" \
        '[.suppressedQueue[]? | select((.retryAfter | fromdateiso8601? // 0) <= $now)]' \
        "$STATE_FILE" 2>/dev/null || echo '[]')
    expired_count=$(jq -r 'length' <<< "$expired_json" 2>/dev/null || echo 0)
    if [[ "${expired_count:-0}" -gt 0 ]]; then
        # Snapshot-then-restore, NOT dequeue-then-hope: the expired
        # entries are lifted out as a snapshot, and an entry is only
        # truly gone once its re-dispatch succeeds. On any failure the
        # failed entry AND every not-yet-attempted expired entry go
        # back onto the queue verbatim, and the bus scan still runs —
        # previously all expired entries were dequeued up front, so a
        # dispatch failure under set -e silently lost the failed entry
        # and every remaining one. Legacy entries without raw cannot
        # be re-scored and are still dropped at expiry (documented
        # above); a fresh suppression re-queues via _dispatch itself.
        local tmp_r
        tmp_r="$STATE_FILE.tmp.$$"
        if ! jq --argjson now "$now_epoch" \
            '.suppressedQueue = [.suppressedQueue[]? | select((.retryAfter | fromdateiso8601? // 0) > $now)]' \
            "$STATE_FILE" > "$tmp_r" || ! mv "$tmp_r" "$STATE_FILE"; then
            echo "thalamus: suppressed-retry dequeue failed; queue left intact" >&2
            rm -f "$tmp_r"
            return 1
        fi
        # Deliberately bypass _score_once: a suppressed signal already
        # gate-finished, so _score_once would return the prior result
        # and the retry would never actually re-score.
        local idx=0
        while [[ "$idx" -lt "$expired_count" ]]; do
            local raw_line rscored raction rsource rsignal rintensity rscore retry_ok=1
            raw_line=$(jq -r --argjson i "$idx" '.[$i].raw // empty' <<< "$expired_json")
            if [[ -n "$raw_line" ]]; then
                # Stats before dispatch (as in _score_once): a failed
                # dispatch then double-counts on the next retry, but a
                # failed stats write after a successful dispatch would
                # restore the entry and duplicate the delivery — the
                # double-count is the lesser evil.
                rscored=$(_score_signal "$raw_line") || retry_ok=0
                if [[ "$retry_ok" -eq 1 ]]; then
                    raction=$(echo "$rscored" | jq -r '.action' 2>/dev/null || echo "suppress")
                    rsource=$(echo "$rscored" | jq -r '.source' 2>/dev/null || echo "")
                    rsignal=$(echo "$rscored" | jq -r '.signal' 2>/dev/null || echo "")
                    rintensity=$(echo "$rscored" | jq -r '.intensity' 2>/dev/null || echo "0.5")
                    rscore=$(echo "$rscored" | jq -r '.gateScore' 2>/dev/null || echo "0")
                    _update_stats "$raction" || retry_ok=0
                fi
                if [[ "$retry_ok" -eq 1 ]]; then
                    _dispatch "$rsource" "$rsignal" "$raction" "$rintensity" "$rscore" "$raw_line" || retry_ok=0
                fi
            fi
            if [[ "$retry_ok" -eq 0 ]]; then
                local restore_json
                restore_json=$(jq -c --argjson i "$idx" '.[$i:]' <<< "$expired_json")
                echo "thalamus: suppressed-retry dispatch failed; restoring $((expired_count - idx)) expired entr(ies) to the queue" >&2
                if ! jq --argjson restore "$restore_json" \
                        '.suppressedQueue += $restore' "$STATE_FILE" > "$tmp_r" \
                     || ! mv "$tmp_r" "$STATE_FILE"; then
                    echo "thalamus: suppressed-retry restore FAILED; $((expired_count - idx)) entr(ies) not restored" >&2
                    rm -f "$tmp_r"
                    return 1
                fi
                break
            fi
            idx=$((idx + 1))
        done
    fi

    local bus="$CORE_DIR/signaling/signal_bus.py"
    local next_cursor="$GATE_CHECKPOINT.next"
    # Buffer the scan snapshot first: a poison line must not leave a
    # half-processed snapshot with an uncommitted cursor (see _scan_bus).
    local scan_out
    scan_out=$(mktemp)
    if ! _scan_bus "$scan_out"; then
        rm -f "$scan_out"
        echo "thalamus: bus scan failed; cursor not advanced" >&2
        return 1
    fi
    # Register every matching delivery before committing this snapshot.
    # Per-line error isolation: a semantic-poison line (digest conflict,
    # unconfirmed gate:null claim, corrupt effect record, legacy id)
    # raises inside _score_once; under set -e that used to kill --process
    # before the cursor commit, so every later run re-hit the same line
    # and no signal after it was ever processed. Now the line is
    # dead-lettered with the error and the cursor advances past it.
    # Reconciliation: inspect memory/thalamus-dead-letter.jsonl; for an
    # unconfirmed claim, `signal_bus.py gate-abandon <bus>` with the raw
    # event on stdin clears the null claim so the signal can be
    # re-submitted. gate-abandon is OPERATOR-ONLY (never run it from a
    # daemon/cron/auto-repair): only abandon after confirming no live
    # gate process could still finish that claim, or the resubmission
    # can double-dispatch alongside the original; abandon itself does
    # not requeue or redispatch anything. A corrupt .signal-effects
    # record must be moved aside manually. If the dead-letter write
    # itself fails, stop WITHOUT committing the cursor rather than
    # dropping the line silently.
    local line_err
    line_err=$(mktemp)
    while IFS= read -r line <&3; do
        [[ -z "$line" ]] && continue
        if ! _signal_id_ok "$line"; then
            # Dead-letter it like every other unprocessable line: this
            # used to be stderr-only with the cursor committing past
            # it (including the trailing-newline-id class), so the
            # signal vanished with no durable record. Never echo the
            # id itself to stderr: it may contain newlines (the raw
            # line is preserved, JSON-escaped, in the dead-letter).
            echo "thalamus: dead-lettering bus line with invalid signal_id" >&2
            if ! _dead_letter "invalid signal_id" "$line"; then
                echo "thalamus: dead-letter write failed; cursor not advanced" >&2
                rm -f "$scan_out" "$line_err"
                return 1
            fi
            continue
        fi
        if ! _score_once "$line" 2>"$line_err"; then
            local err_text
            err_text=$(cat "$line_err")
            echo "thalamus: dead-lettering unprocessable bus line: $err_text" >&2
            if ! _dead_letter "$err_text" "$line"; then
                echo "thalamus: dead-letter write failed; cursor not advanced" >&2
                rm -f "$scan_out" "$line_err"
                return 1
            fi
        fi
    done 3< "$scan_out"
    rm -f "$scan_out" "$line_err"

    python3 "$bus" commit "$SIGNAL_LOG" "$GATE_CHECKPOINT" "$next_cursor" 200>&-
    rm -f -- "$next_cursor"

    # Update last run timestamp
    local tmp="$STATE_FILE.tmp.$$"
    jq --arg now "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" '.lastGateRun = $now | .lastUpdated = $now' "$STATE_FILE" > "$tmp" && mv "$tmp" "$STATE_FILE"
}

# ── Process single signal from stdin ────────────────────────────────────
_stdin_process() {
    _init_state
    _ensure_relay
    # Payload was buffered before the lock was taken (see top of script).
    local raw_signal="$STDIN_PAYLOAD"
    [[ -z "$raw_signal" ]] && return 0

    if ! printf '%s' "$raw_signal" | jq -e 'type == "object"' > /dev/null 2>&1; then
        echo '{"rejected":true,"reasons":["stdin signal is not a JSON object"]}' >&2
        exit 3
    fi
    if ! _signal_id_ok "$raw_signal"; then
        echo '{"rejected":true,"reasons":["invalid signal_id: must match [A-Za-z0-9][A-Za-z0-9._:/-]{0,127}"]}' >&2
        exit 3
    fi
    local scored
    _score_once "$raw_signal"
    # Emit the scored envelope so callers (tests, manual runs) can consume it.
    echo "$scored"
}

# ── Status display ──────────────────────────────────────────────────────
_status() {
    # Read-only: never _init_state here — a missing state file is reported,
    # not created (session-startup callers must not mutate the workspace).
    echo "🚦 Thalamus Attention Gate"
    echo "═══════════════════════════"
    echo ""
    if [[ -f "$STATE_FILE" ]]; then
        local total amp passed att supp disp focus
        total=$(jq -r '.stats.totalSignalsProcessed // 0' "$STATE_FILE")
        amp=$(jq -r '.stats.amplified // 0' "$STATE_FILE")
        passed=$(jq -r '.stats.passed // 0' "$STATE_FILE")
        att=$(jq -r '.stats.attenuated // 0' "$STATE_FILE")
        supp=$(jq -r '.stats.suppressed // 0' "$STATE_FILE")
        disp=$(jq -r '.stats.dispatchedToTargets // 0' "$STATE_FILE")
        focus=$(jq -r '.attentionFocus | join(", ")' "$STATE_FILE" 2>/dev/null || echo "none")
        local last_run
        last_run=$(jq -r '.lastGateRun // "never"' "$STATE_FILE")

        echo "Signals processed: $total"
        echo "  🔺 Amplified:  $amp"
        echo "  ✅ Passed:     $passed"
        echo "  🔻 Attenuated: $att"
        echo "  🚫 Suppressed: $supp"
        echo "  📤 Dispatched: $disp"
        echo ""
        echo "Attention focus: $focus"
        echo "Relay loop: $(jq -r '.relay.stats.feedforward // 0' "$STATE_FILE") feedforward · $(jq -r '.relay.stats.feedback // 0' "$STATE_FILE") feedback"
        local attends
        attends=$(jq -r '[.relay.feedback[]? | select(.kind == "attend") | .target] | if length > 0 then join(", ") else "none" end' "$STATE_FILE" 2>/dev/null || echo "none")
        echo "Attending (cortical feedback): $attends"
        echo "Gate sensitivity: $(jq -r '.gateSensitivity // 0.5' "$STATE_FILE")"
        echo "Circadian gain: $(_get_circadian_gain)×"
        echo "Last gate run: $last_run"
        echo ""
        local pending
        pending=$(jq -r '.suppressedQueue | length // 0' "$STATE_FILE")
        echo "Suppressed queue: $pending pending for retry"
    else
        echo "No state file yet — run --process first"
    fi
}

# ── Cortico-thalamic feedback directive (feedback leg of the relay) ────
_feedback() {
    _init_state
    if [[ -z "${FEEDBACK_TARGET:-}" ]]; then
        echo "gate.sh --feedback <attend|release> <target> [--weight <0-1>] [--from <skill>]" >&2
        echo "  target required (a source skill name, signal name, or goal text)" >&2
        exit 1
    fi
    if [[ -n "${FEEDBACK_WEIGHT:-}" ]] && ! [[ "$FEEDBACK_WEIGHT" =~ ^[0-9]*\.?[0-9]+$ ]]; then
        echo "gate.sh: --weight must be a number (got '$FEEDBACK_WEIGHT')" >&2
        exit 1
    fi
    _ensure_relay

    local weight="${FEEDBACK_WEIGHT:-0.6}"
    weight=$(_num_or "$weight" 0.6)
    # Clamp weight to [0,1] — beyond 1.0 would overdrive the gain; negative
    # weights are "release", not attend.
    weight=$(echo "scale=4; if ($weight > 1.0) 1.0 else if ($weight < 0.0) 0.0 else $weight" | bc 2>/dev/null || echo "0.6")
    local from="${FEEDBACK_FROM:-cortex}"
    local now
    now=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    local tmp="$STATE_FILE.tmp.$$"

    case "$FEEDBACK_KIND" in
        attend)
            jq --arg tgt "$FEEDBACK_TARGET" --arg w "$weight" --arg from "$from" --arg now "$now" \
            '.attentionFocus = ([$tgt] + [.attentionFocus[]? | select(. != $tgt)] | .[0:10])
             | .relay.feedback = ([{kind:"attend", target:$tgt, weight:($w | tonumber), from:$from, issuedAt:$now}] + [.relay.feedback[]? | select(.target != $tgt)])[0:20]
             | .relay.history = ([{kind:"attend", target:$tgt, weight:($w | tonumber), from:$from, issuedAt:$now}] + (.relay.history // []))[0:10]
             | .relay.stats.feedback = ((.relay.stats.feedback // 0) + 1)
             | .relay.stats.lastLoopAt = $now
             | .lastUpdated = $now' \
            "$STATE_FILE" > "$tmp" && mv "$tmp" "$STATE_FILE"
            local gain
            gain=$(echo "scale=2; 1.0 + 0.5 * $weight" | bc 2>/dev/null || echo "1.3")
            echo "🚦 Thalamus relay: cortex now attending '$FEEDBACK_TARGET' (gain ×$gain)"
            ;;
        release)
            jq --arg tgt "$FEEDBACK_TARGET" --arg from "$from" --arg now "$now" \
            '.attentionFocus = [.attentionFocus[]? | select(. != $tgt)]
             | .relay.feedback = [.relay.feedback[]? | select(.target != $tgt)]
             | .relay.history = ([{kind:"release", target:$tgt, from:$from, issuedAt:$now}] + (.relay.history // []))[0:10]
             | .relay.stats.feedback = ((.relay.stats.feedback // 0) + 1)
             | .relay.stats.lastLoopAt = $now
             | .lastUpdated = $now' \
            "$STATE_FILE" > "$tmp" && mv "$tmp" "$STATE_FILE"
            echo "🚦 Thalamus relay: attention released from '$FEEDBACK_TARGET'"
            ;;
        *)
            echo "gate.sh: unknown feedback kind '$FEEDBACK_KIND' (expected attend|release)" >&2
            exit 1
            ;;
    esac
}

# ── Boost a goal's attention weight ─────────────────────────────────────
_boost() {
    _init_state
    [[ -n "$BOOST_GOAL" ]] || return 1
    local tmp="$STATE_FILE.tmp.$$"
    jq --arg goal "$BOOST_GOAL" \
    'if (.attentionFocus | index($goal)) then . else .attentionFocus += [$goal] end' \
    "$STATE_FILE" > "$tmp" && mv "$tmp" "$STATE_FILE" || return 1
    if [[ -n "${THALAMUS_RECEIPT_ID:-}" ]]; then
        python3 "${THALAMUS_RECEIPT_HELPER:?}" ack "${THALAMUS_RECEIPT_DIR:?}" "$THALAMUS_RECEIPT_ID" thalamus-memory \
            "$(jq -nc --arg goal "$BOOST_GOAL" '{goal:$goal}')" || return 1
    fi
    echo "🚦 Boosted attention for goal: $BOOST_GOAL"
}

# ── Gated ingress: envelope validation + routing (Phase B, 2026-11-20) ────
# The ONE gated ingress (design invariant I1/I5): an information unit
# enters the substrate as an envelope with mandatory fields, validated
# against the flow registry (core/gate/flows.json) by core/gate/
# envelope.py. Invalid → exit 3, nothing routed. Valid → ingress appends
# it to the signal bus, critical units bound for the helm decision queue
# are enqueued there immediately, and the envelope is scored/dispatched
# through the same relevance machinery as legacy signals.
_envelope() {
    _init_state
    _ensure_relay
    # Envelope was buffered to ENVELOPE_TMP before the lock was taken.
    local tmp_env="$ENVELOPE_TMP"
    if [[ ! -s "$tmp_env" ]]; then
        echo '{"rejected":true,"reasons":["empty envelope"]}' >&2
        rm -f "$tmp_env"
        exit 3
    fi
    local gate_lib="$CORE_DIR/gate/envelope.py"
    if [[ ! -f "$gate_lib" ]]; then
        echo '{"rejected":true,"reasons":["gate library missing: core/gate/envelope.py"]}' >&2
        rm -f "$tmp_env"
        exit 3
    fi
    # Validate before ingress: ingress appends to the bus and enqueues
    # critical helm tasks, so a malformed envelope must be rejected
    # before either side effect. `validate` is side-effect free.
    # Validate the id via _signal_id_ok on the wrapped envelope, NOT via
    # jq -r into $(...): command substitution strips trailing newlines,
    # so "abc\n" used to pass here (envelope.py is the second line).
    if ! _signal_id_ok "$(jq -c '{envelope: .}' "$tmp_env" 2>/dev/null)"; then
        echo '{"rejected":true,"reasons":["invalid signal_id: must match [A-Za-z0-9][A-Za-z0-9._:/-]{0,127}"]}' >&2
        rm -f "$tmp_env"
        exit 3
    fi
    # Normalize a legacy envelope origin/source_id to atlas before
    # validation/ingress so the bus only ever records the new origin.
    _legacy_origin='jun''o'
    if jq -e --arg legacy "$_legacy_origin" \
         '(.origin // .source_id // .source // "") == $legacy' \
         "$tmp_env" >/dev/null 2>&1; then
        _norm_env="$tmp_env.norm.$$"
        if jq --arg legacy "$_legacy_origin" '
            if .origin == $legacy then .origin = "atlas" else . end
            | if .source_id == $legacy then .source_id = "atlas" else . end
            | if .source == $legacy then .source = "atlas" else . end
        ' "$tmp_env" > "$_norm_env" 2>/dev/null; then
            mv "$_norm_env" "$tmp_env"
        else
            rm -f "$_norm_env"
        fi
        unset _norm_env
    fi
    unset _legacy_origin
    local receipt gate_workspace="$WORKSPACE"
    if ! env WORKSPACE="$gate_workspace" BRAIN_WORKSPACE="$gate_workspace" python3 "$gate_lib" validate "$tmp_env" > /dev/null; then
        rm -f "$tmp_env"
        exit 3
    fi
    if ! receipt=$(env WORKSPACE="$gate_workspace" BRAIN_WORKSPACE="$gate_workspace" python3 "$gate_lib" ingress "$tmp_env"); then
        rm -f "$tmp_env"
        exit 3
    fi
    # Use the identical envelope shape that ingress wrote to the bus. The
    # direct and later scan paths now share event identity and receipt content.
    local raw scored
    raw=$(python3 -c 'import json,sys; print(json.dumps({"envelope":json.load(sys.stdin)}))' < "$tmp_env")
    rm -f "$tmp_env"
    _score_once "$raw"
    echo "$scored" | jq -c --argjson receipt "$receipt" '. + {ingress: $receipt}'
}

# ── Dispatch ────────────────────────────────────────────────────────────
case "$MODE" in
    process) _process ;;
    stdin)   _stdin_process ;;
    envelope) _envelope ;;
    status)  _status ;;
    boost)   _boost ;;
    feedback) _feedback ;;
    *)       echo "Unknown mode: $MODE" >&2; exit 1 ;;
esac

# Keep the 🚦 Thalamus tab fresh with the latest gate state — but only on
# state-mutating modes. --status is read-only and called frequently (e.g.
# session startup per AGENTS.md); it must not rebuild the dashboard.
if [ "$MODE" != "status" ]; then
    # Release the state lock BEFORE rendering: the render (sync-state +
    # dashboard builder) can block on its own locks and must not wedge
    # decay.sh / concurrent gate runs behind the state lock.
    flock -u 200 2>/dev/null || true
    exec 200>&-
    # Face render (F3 fix 2026-12-03): gate.sh is the organ's scheduled round;
    # it must render THALAMUS_STATE.md via sync-state.sh — previously only
    # install.sh did, so the face froze 2026-11-28 while thalamus-state.json
    # kept advancing. sync-state.sh also rebuilds the dashboard fragment,
    # so this single call is the whole render (no second generate-dashboard).
    env WORKSPACE="$WORKSPACE" BRAIN_WORKSPACE="$WORKSPACE" \
        bash "$SCRIPT_DIR/sync-state.sh" </dev/null >/dev/null 2>&1 || true
fi

exit 0
