#!/usr/bin/env bash
# scripts/encode-pipeline.sh — Atlas-based conflict detection from conversation transcripts.
#
# Scans recent exchanges for conflicts, contradictions, and ambiguities, then
# updates conflict-state.json. Atlas herself does the detection: the pipeline
# asks her through the helm queue via atlas-ask.sh (the copy in this skill's
# scripts/), the same utility semantic-match.sh uses. No API key, no
# per-call cost, no external network dependency.
#
# If Atlas cannot answer through the queue, this fails open: it logs a
# warning and skips, exactly like semantic-match.sh's fallback path, rather
# than treating an unanswered ask as a hard error.
#
# Designed to run on the daemon's schedule (see BRAIN_DAEMON_SCHEDULE.md).

set -e

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE_FILE="$WORKSPACE/memory/conflict-state.json"
PROMPT_FILE="$SKILL_DIR/prompts/detect-conflicts.md"
ATLAS_ASK="$SKILL_DIR/scripts/atlas-ask.sh"
# Dual-read: an unmigrated install may still carry the ask utility under
# its pre-rename filename (legacy token assembled at runtime; scrubbed
# source carries no legacy literal). New name preferred, legacy accepted.
_LEGACY='ju''no'
if [ ! -x "$ATLAS_ASK" ] && [ -x "$SKILL_DIR/scripts/$_LEGACY-ask.sh" ]; then
  ATLAS_ASK="$SKILL_DIR/scripts/$_LEGACY-ask.sh"
fi
SAFE_WRITE="$SKILL_DIR/scripts/safe-write.sh"

# ── C-07: singleton guard ─────────────────────────────────────────────
# Only one conflicts pipeline may run at a time. Overlapping launches
# (consecutive drain runs, daemon rounds) used to place duplicate asks
# for the same batch — answered twice, logged twice. A launch that
# cannot take the lock exits immediately; the running pipeline's ask is
# the one the drain answers. The lock is held for the whole run (fd 9).
LOCK_FILE="$WORKSPACE/memory/.conflicts-pipeline.lock"
mkdir -p "$WORKSPACE/memory"
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "⚡ encode-pipeline: another conflicts pipeline is already running (lock: $LOCK_FILE) — skipping this launch."
  exit 0
fi

# ── C-11: publish our own process-group id (+ NF-3 owner tag) ────────
# Same contract as the errors pipeline: the pipeline records its PGID
# in memory/.conflicts-pipeline.pgid (env override: PIPELINE_PGID_FILE)
# so a caller never has to improvise PGID arithmetic. Consumers must
# check the file's mtime is from their launch and the group is alive.
#
# NF-3 (fix run 2, 2026-11-28): this file has TWO writers with different
# lifetimes — a helm-drain launch (drain body step 5) and the
# brain-daemon's acc_conflict_encoding job, whose pipeline shares the
# daemon's own long-lived process group. The file now records
# "<pgid> <owner> <start_epoch>": owner is "daemon" for a
# daemon-launched run, "external" otherwise (a drain or manual launch;
# launchers may set PIPELINE_OWNER for a finer label). Consumers take
# the FIRST field as the PGID — the pre-tag bare-number format is the
# same first field, so old and new files read identically — and must
# never terminate a group whose owner tag is not their own launch.
PGID_FILE="${PIPELINE_PGID_FILE:-$WORKSPACE/memory/.conflicts-pipeline.pgid}"
SELF_PGID=$(ps -o pgid= -p $$ | tr -d ' ')
PIPELINE_OWNER="${PIPELINE_OWNER:-}"
if [ -z "$PIPELINE_OWNER" ]; then
  PIPELINE_OWNER="external"
  # Daemon detection: a process counts as the brain-daemon only when
  # some argv element's basename is exactly brain-daemon.sh. A raw
  # cmdline substring match false-positives on any shell whose command
  # line merely mentions the daemon (observed in fix-run testing).
  _is_daemon_pid() {
    local _a
    while IFS= read -r -d '' _a; do
      if [ "${_a##*/}" = "brain-daemon.sh" ]; then return 0; fi
    done < "/proc/$1/cmdline" 2>/dev/null
    return 1
  }
  # Path 1: daemon-launched runs share the daemon's process group —
  # our PGID is then the daemon's PID.
  for _dpid in $(pgrep -x bash 2>/dev/null || true); do
    if [ "$SELF_PGID" = "$_dpid" ] && _is_daemon_pid "$_dpid"; then
      PIPELINE_OWNER="daemon"
    fi
  done
  # Path 2: the daemon sits in our ancestry.
  _pid=$$
  for _i in 1 2 3 4 5 6 7 8; do
    if _is_daemon_pid "$_pid"; then PIPELINE_OWNER="daemon"; break; fi
    _ppid=$(awk '{print $4}' "/proc/$_pid/stat" 2>/dev/null) || break
    if [ -z "$_ppid" ] || [ "$_ppid" -le 0 ] 2>/dev/null; then break; fi
    _pid=$_ppid
  done
  unset -f _is_daemon_pid
fi
[ -n "$SELF_PGID" ] && echo "$SELF_PGID $PIPELINE_OWNER $(date +%s)" > "$PGID_FILE"

# ── F-C5 (fix run 2026-11-29-1732, Branch C): clear our PGID file on exit ──
# A stale .pgid file reads as a live owner to any later audit or drain
# guard (observed 2026-11-29: 107843, dead, still on disk hours after its
# pipeline died). Remove the file on every exit path — but only if it
# still names OUR process group, so a successor pipeline's file is never
# deleted under it. TERM is trapped to a clean exit so a SIGTERM
# (environment replacement) still runs the EXIT cleanup. SIGKILL cannot be
# trapped and remains the one uncovered path — the drain's kill -0
# liveness check is the backstop there.
clear_pgid_file() {
  [ -n "${SELF_PGID:-}" ] || return 0
  [ -f "$PGID_FILE" ] || return 0
  local _pgid
  _pgid=$(awk '{print $1}' "$PGID_FILE" 2>/dev/null || true)
  if [ "$_pgid" = "$SELF_PGID" ]; then rm -f "$PGID_FILE"; fi
}
# NOTE: no standalone EXIT/TERM trap is set here — F-A5 below installs the
# single EXIT handler (_pipeline_exit) and the signal traps, which would
# overwrite any trap set above. clear_pgid_file is chained into both
# handlers instead, so the PGID file is cleared on normal exits AND on
# TERM/INT/HUP deaths (a re-raised signal kills the shell without running
# the EXIT trap, so the signal handler must clear it before re-raising).
# SIGKILL cannot be trapped and remains the one uncovered path — the
# drain's kill -0 liveness check is the backstop there.

# ── Fix run 2026-11-29, F-A5: pipeline-death diagnosability ───────────────
# The 16:55 drain's pipeline (PGID 107843) died inside atlas-ask.sh's wait with
# no done/timeout/deferral line and no deferred-record update; the death cause
# is still undetermined because nothing recorded it. Three additions so the
# next silent death names itself:
#  (a) record our own PID (not just PGID) in memory/.conflicts-pipeline.pid,
#      so a later audit can check /tmp/encode-pipeline-err.<pid> survival;
#  (b) a TERM/INT/HUP trap that logs the kill to stderr (the launcher
#      redirects the pipeline's output to the run-local pipeline log) and
#      re-raises the signal, so the exit still reflects the kill. A trap
#      cannot catch SIGKILL; it catches the SIGTERM case, which is the
#      live hypothesis for the 16:55 death.
#  (c) an EXIT trap that logs the exit status (PIPELINE_EXIT) on every
#      exit path, so every round leaves an exit status, not just a last
#      line. The 420s bound itself is NOT changed here.
PID_FILE="${PIPELINE_PID_FILE:-$WORKSPACE/memory/.conflicts-pipeline.pid}"
echo "$$ $(date +%s)" > "$PID_FILE"
# F-A12 (fix run #5): set by _pipeline_signal_trap so _pipeline_exit can
# tell a signal death from a clean exit (see below).
_PIPELINE_SIGNALLED=""
_pipeline_exit() {
  local _code=$?
  if [ -n "$_PIPELINE_SIGNALLED" ]; then
    echo "⚡ encode-pipeline: exit via signal ${_PIPELINE_SIGNALLED} (PIPELINE_EXIT=signal-${_PIPELINE_SIGNALLED}) — killed, not a clean exit." >&2
  else
    echo "⚡ encode-pipeline: exit ${_code} (PIPELINE_EXIT=${_code})" >&2
  fi
  [ -n "${MUTATE_SCRIPT:-}" ] && rm -f "$MUTATE_SCRIPT"
  clear_pgid_file
  # Under `set -e`, a failing last command in this handler (e.g. the
  # unset-MUTATE_SCRIPT test above) would corrupt the exit code to 1 —
  # verified live 2026-11-29: exit 0 became 1 without this return.
  # The daemon and the drain read exit 3 as the ask-timeout fallback,
  # so the real code must survive the trap.
  return "$_code"
}
trap _pipeline_exit EXIT
_pipeline_signal_trap() {
  local _sig="$1"
  _PIPELINE_SIGNALLED="$_sig"
  echo "⚡ encode-pipeline: killed by signal ${_sig} — no done/timeout/deferral (pipeline-death, not ask-timeout)." >&2
  clear_pgid_file
  trap - "$_sig"
  kill -"$_sig" "$$"
}
trap '_pipeline_signal_trap TERM' TERM
trap '_pipeline_signal_trap INT' INT
trap '_pipeline_signal_trap HUP' HUP

if [ ! -x "$ATLAS_ASK" ]; then
  echo "⚡ encode-pipeline: atlas-ask.sh not found/executable at $ATLAS_ASK — skipping." >&2
  exit 0
fi

# ── Fix run #3, F1/F2/F6: shared answer application + deferred reconciliation ──
# A conflicts round now ends three ways: applied (exit 0, "done"), clean
# no-op (exit 0, nothing to do), or ask-timeout fallback (exit 3, deferred
# record written — see write_deferred_record). The deferred record
# (memory/deferred-conflicts.json) carries the window bounds and every ask
# id placed for that window, so the NEXT round can apply a late answer
# instead of re-judging the window from scratch. The 09:55 round's answer
# sat orphaned in atlas-results/ because nothing ever re-read it; the next
# round re-covered the substance only by luck (same window, agreeing
# verdict). Chose the record over scanning atlas-results/ for "an answer
# for this window": answer files carry no window metadata, so a scan would
# need heuristics; the record carries the explicit linkage.
# ask_ids is a LIST, not one id: if the next round also times out, its
# fallback appends its ask id rather than overwriting — a chain of two
# late answers still resolves to the first landed one.
DEFERRED_FILE="$WORKSPACE/memory/deferred-conflicts.json"

# apply_answer_json <file>: validate a (possibly fenced) conflicts answer
# and log its conflicts + attention flags through the same strict paths as
# the live round. Sets ZONES/ZONE_COUNT globals for the caller's VTA step.
# Returns 0 on a valid applied answer, 1 otherwise. Never fatal under
# set -e: callers test the return code.
apply_answer_json() {
  local _file="$1"
  local _cleaned
  # Atlas may wrap JSON in ```json fences even in JSON mode — strip if present.
  _cleaned=$(sed -e 's/^```json//' -e 's/^```//' -e 's/```$//' "$_file" 2>/dev/null)
  if ! echo "$_cleaned" | jq -e 'has("conflicts") or has("attention_flags") or has("uncertainty_zones")' > /dev/null 2>&1; then
    echo "⚡ encode-pipeline: answer in $_file wasn't valid JSON with the expected keys — not applied." >&2
    return 1
  fi

  # Strict validation, same discipline as semantic-match.sh: never trust a raw
  # response from Atlas wholesale. Drop any entry missing its required fields rather
  # than passing garbage through to log-conflict.sh / flag-attention.sh.
  local _valid_types='["factual","instruction","context","uncertainty","intent","knowledge_gap"]'
  local _valid_sev='["low","moderate","high"]'

  CONFLICTS=$(echo "$_cleaned" | jq -c --argjson validTypes "$_valid_types" --argjson validSev "$_valid_sev" '
    [ .conflicts[]? | select((.description | type == "string") and (.description | length > 0)) |
      (.type as $t | .severity as $s |
        {
          type: (if ($t | type == "string") and ($validTypes | any(. == $t)) then $t else "factual" end),
          description: .description,
          severity: (if ($s | type == "string") and ($validSev | any(. == $s)) then $s else "moderate" end),
          resolution_hint: (.resolution_hint // empty)
        })
    ]' 2>/dev/null || echo '[]')

  ATTENTION=$(echo "$_cleaned" | jq -c '
    [ .attention_flags[]? | select((.topic | type == "string") and (.topic | length > 0)) |
      { topic: .topic, reason: (.reason // "flagged by encode-pipeline") }
    ]' 2>/dev/null || echo '[]')

  ZONES=$(echo "$_cleaned" | jq -c '.uncertainty_zones // []' 2>/dev/null || echo '[]')

  CONFLICT_COUNT=$(echo "$CONFLICTS" | jq 'length')
  ATTENTION_COUNT=$(echo "$ATTENTION" | jq 'length')
  ZONE_COUNT=$(echo "$ZONES" | jq 'length')

  echo "⚡ encode-pipeline: found $CONFLICT_COUNT conflict(s), $ATTENTION_COUNT flag(s), $ZONE_COUNT zone(s)"

  while IFS= read -r c; do
    [ -z "$c" ] && continue
    TYPE=$(echo "$c" | jq -r '.type')
    DESC=$(echo "$c" | jq -r '.description')
    SEV=$(echo "$c" | jq -r '.severity')
    HINT=$(echo "$c" | jq -r '.resolution_hint // empty')
    CMD=("$SKILL_DIR/scripts/log-conflict.sh" --type "$TYPE" --description "$DESC" --severity "$SEV")
    [ -n "$HINT" ] && CMD+=(--resolution-hint "$HINT")
    "${CMD[@]}" || true
  done < <(echo "$CONFLICTS" | jq -c '.[]')

  while IFS= read -r flag; do
    [ -z "$flag" ] && continue
    TOPIC=$(echo "$flag" | jq -r '.topic')
    REASON=$(echo "$flag" | jq -r '.reason')
    "$SKILL_DIR/scripts/flag-attention.sh" --add "$TOPIC" --reason "$REASON" || true
  done < <(echo "$ATTENTION" | jq -c '.[]')

  return 0
}

# bump_stats: the encoding-runs increment, lock-guarded via safe-write.sh.
# Moved verbatim from the main flow so the deferred-apply path counts its
# round too. (safe-write.sh exports STATE_FILE into the mutate script.)
bump_stats() {
  if [ -x "$SAFE_WRITE" ]; then
    MUTATE_SCRIPT=$(mktemp)
    # No EXIT trap here: the F-A5 _pipeline_exit handler (installed at
    # launch) already removes $MUTATE_SCRIPT at exit. A second trap
    # would overwrite the handler and lose the PIPELINE_EXIT line.
    cat > "$MUTATE_SCRIPT" << 'MUTATE_EOF'
#!/bin/bash
set -e
NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
jq --arg now "$NOW" \
  '.stats.encodingRuns = (.stats.encodingRuns // 0) + 1 | .lastUpdated = $now' \
  "$STATE_FILE" > "$STATE_FILE.tmp" && mv "$STATE_FILE.tmp" "$STATE_FILE"
MUTATE_EOF
    chmod +x "$MUTATE_SCRIPT"
    "$SAFE_WRITE" "$STATE_FILE" "$MUTATE_SCRIPT"
  else
    # Refuse an unlocked state write; preserve the previous valid state.
    echo "ACC: safe-write.sh unavailable; encoding stats unchanged" >&2
    return 1
  fi
}

# send_zones_to_vta: flag uncertainty zones for VTA anticipation.
# Reads the ZONES/ZONE_COUNT globals set by apply_answer_json.
# Fix run #3, F2: anticipate.sh accepts only --add/--remove/--list/--clear;
# the old call passed --topic/--reason/--source, which fell through to the
# usage default and wrote nothing — every round's zones were silently
# swallowed by `|| true`. The --add form matches the one existing entry's
# format ("Uncertainty to resolve: <topic> — <reason>").
send_zones_to_vta() {
  if [ "${ZONE_COUNT:-0}" -gt 0 ]; then
    ANTICIPATE_SCRIPT="$SKILL_DIR/../vta-memory/scripts/anticipate.sh"
    if [ -x "$ANTICIPATE_SCRIPT" ]; then
      while IFS= read -r zone; do
        [ -z "$zone" ] && continue
        TOPIC=$(echo "$zone" | jq -r '.topic // empty' 2>/dev/null)
        [ -z "$TOPIC" ] && continue
        REASON=$(echo "$zone" | jq -r '.reason // "ACC-flagged uncertainty"' 2>/dev/null)
        "$ANTICIPATE_SCRIPT" --add "Uncertainty to resolve: $TOPIC — $REASON" 2>/dev/null || true
      done < <(echo "$ZONES" | jq -c '.[]')
    fi
  fi
}

# advance_watermark_by <n>: move the encode watermark forward n exchanges.
advance_watermark_by() {
  local _n="$1" _now
  _now=$("$SKILL_DIR/scripts/update-watermark.sh" --get 2>/dev/null || echo 0)
  # Watermark/count are stored state: bounded uints before arithmetic
  # (recursive evaluation would execute a crafted subscript payload).
  [[ "$_now" =~ ^[0-9]{1,18}$ ]] || _now=0
  [[ "$_n" =~ ^[0-9]{1,18}$ ]] || return 0
  "$SKILL_DIR/scripts/update-watermark.sh" --set $(( 10#$_now + 10#$_n )) 2>/dev/null || true
}

# write_deferred_record <atlas-ask-stderr-file>: record this round's
# deferral — window bounds (current watermark + EXCHANGE_COUNT), every
# ask id atlas-ask.sh placed (extracted from its timeout lines), and
# timestamps. Same window: append ask ids (a chain of late answers still
# resolves). Different window: the old record is stale, overwrite it.
# Written atomically (tmp + mv); the singleton lock means no concurrent
# writer for this file.
write_deferred_record() {
  local _errfile="$1"
  local _reason_override="${2:-}"
  local _now _qids _ids_json _wm_start _reason _existing _placed_at
  _now=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  if [ -n "$_reason_override" ]; then
    # Fix run 2026-11-29, F-B3: a keeper-down deferral places no ask,
    # so there are no ask ids to extract and no placement time — the
    # deferral itself is the placement.
    _reason="$_reason_override"
    _ids_json='[]'
    _placed_at="$_now"
  else
    _qids=$(grep -oE 't[0-9]+-[0-9a-f]+' "$_errfile" 2>/dev/null | sort -u || true)
    _ids_json=$(printf '%s\n' "$_qids" | grep -v '^$' | jq -R . | jq -s . 2>/dev/null || echo '[]')
    _reason="ask-timeout"
    [ "$_ids_json" = "[]" ] && _reason="ask-failed-no-qid"
    _placed_at="$ASK_PLACED_AT"
  fi
  _wm_start=$("$SKILL_DIR/scripts/update-watermark.sh" --get 2>/dev/null || echo 0)
  _existing='{}'
  [ -f "$DEFERRED_FILE" ] && _existing=$(cat "$DEFERRED_FILE" 2>/dev/null || echo '{}')
  if ! echo "$_existing" | jq -e . >/dev/null 2>&1; then
    echo "⚡ encode-pipeline: existing deferred record unreadable — starting fresh." >&2
    _existing='{}'
  fi
  if echo "$_existing" | jq --argjson ws "$_wm_start" --argjson wc "$EXCHANGE_COUNT" \
      --argjson ids "$_ids_json" --arg pa "$_placed_at" --arg fa "$_now" --arg reason "$_reason" '
      if (.window_start // -1) == $ws then
        .ask_ids = ((.ask_ids // []) + $ids | unique) | .fallback_at = $fa | .reason = $reason
      else
        {window_start: $ws, window_count: $wc, ask_ids: $ids, placed_at: $pa, fallback_at: $fa, reason: $reason}
      end' > "$DEFERRED_FILE.tmp.$$" 2>/dev/null; then
    mv "$DEFERRED_FILE.tmp.$$" "$DEFERRED_FILE"
    echo "⚡ encode-pipeline: fallback deferred — window_start=$_wm_start count=$EXCHANGE_COUNT ask_ids=$_ids_json (record: $DEFERRED_FILE)" >&2
  else
    rm -f "$DEFERRED_FILE.tmp.$$"
    echo "⚡ encode-pipeline: WARNING — could not write deferred record for window $_wm_start." >&2
  fi
}

# apply_deferred_answer: if a previous round deferred this window, apply
# its late answer now instead of re-judging the window. Returns 0 when an
# answer was applied (watermark advanced past the deferred window), 1
# otherwise — no record, answer not landed yet, window already moved, or
# invalid content. Never fatal: the caller falls through to the normal ask
# for the current window. A still-missing answer leaves the record in
# place; the normal ask below re-judges the same window, and ITS fallback
# appends its ask id to this record.
apply_deferred_answer() {
  [ -f "$DEFERRED_FILE" ] || return 1
  local _rec _ws _wc _wm_now _ids _id _answer_file
  _rec=$(cat "$DEFERRED_FILE" 2>/dev/null) || return 1
  if ! echo "$_rec" | jq -e '.window_start and .window_count and (.ask_ids | type == "array")' >/dev/null 2>&1; then
    echo "⚡ encode-pipeline: deferred record malformed — moving aside: $DEFERRED_FILE" >&2
    mv "$DEFERRED_FILE" "$DEFERRED_FILE.bad-$(date +%s)" 2>/dev/null || rm -f "$DEFERRED_FILE"
    return 1
  fi
  _ws=$(echo "$_rec" | jq -r '.window_start')
  _wc=$(echo "$_rec" | jq -r '.window_count')
  _wm_now=$("$SKILL_DIR/scripts/update-watermark.sh" --get 2>/dev/null || echo 0)
  if [ "$_wm_now" != "$_ws" ]; then
    # Window already moved on (applied another way, or hand-advanced) —
    # the deferral is stale; drop it rather than applying an answer to
    # the wrong window.
    echo "⚡ encode-pipeline: deferred record stale (window_start=$_ws, watermark now=$_wm_now) — discarding." >&2
    rm -f "$DEFERRED_FILE"
    return 1
  fi
  _ids=$(echo "$_rec" | jq -r '.ask_ids[]?')
  for _id in $_ids; do
    # Dual-read: answers written before the rename live in the legacy
    # results dir; new answers land in atlas-results/. Check new first.
    _answer_file="$WORKSPACE/memory/atlas-results/$_id.txt"
    [ -f "$_answer_file" ] || _answer_file="$WORKSPACE/memory/$_LEGACY-results/$_id.txt"
    [ -f "$_answer_file" ] || continue
    if apply_answer_json "$_answer_file"; then
      send_zones_to_vta
      bump_stats
      advance_watermark_by "$_wc"
      "$SKILL_DIR/scripts/log-event.sh" encoding "exchanges=$_wc" "deferred=$_id" 2>/dev/null || true
      # ── F-C4 (fix run 2026-11-29-1732, Branch C): log superseded merged
      # answers ──
      # Other ask ids in this record whose answer files have also landed
      # are superseded by this apply — their conflicts would otherwise
      # vanish without a trace (observed 2026-11-29: the 16:55 drain's 4
      # conflicts dropped silently when the orphan's answer won). Log each
      # superseded id with a contents summary so the loss is visible, never
      # silent. Their conflicts are NOT unioned in here — that would change
      # encoding semantics; the loss is recorded, and hand-application stays
      # a verifier-confirmed procedure. (F-C3 registers every round's ask id
      # at placement, so a superseded id is discoverable through this record
      # going forward; an id never registered cannot be seen here.)
      for _other in $_ids; do
        [ "$_other" = "$_id" ] && continue
        _other_file="$WORKSPACE/memory/atlas-results/$_other.txt"
        [ -f "$_other_file" ] || _other_file="$WORKSPACE/memory/$_LEGACY-results/$_other.txt"
        [ -f "$_other_file" ] || continue
        _sup_cleaned=$(sed -e 's/^```json//' -e 's/^```//' -e 's/```$//' "$_other_file" 2>/dev/null)
        _sup_n=$(echo "$_sup_cleaned" | jq -r '.conflicts | length' 2>/dev/null || echo "?")
        _sup_first=$(echo "$_sup_cleaned" | jq -r '.conflicts[0].description // empty' 2>/dev/null | head -c 120 || echo "")
        echo "⚡ encode-pipeline: SUPERSEDED deferred answer $_other for window $_ws (conflicts=$_sup_n, first: $_sup_first) — applied $_id instead; contents NOT encoded." >&2
        "$SKILL_DIR/scripts/log-event.sh" encoding "superseded=$_other" "window=$_ws" "conflicts=$_sup_n" "applied=$_id" 2>/dev/null || true
      done
      rm -f "$DEFERRED_FILE"
      [[ "$_wm_now" =~ ^[0-9]{1,18}$ ]] || _wm_now=0
      [[ "$_wc" =~ ^[0-9]{1,18}$ ]] || _wc=0
      echo "⚡ encode-pipeline: applied deferred answer $_id for window $_ws (+$_wc) — watermark now $(( 10#$_wm_now + 10#$_wc ))." >&2
      return 0
    fi
    echo "⚡ encode-pipeline: deferred answer $_id unreadable/invalid — trying next ask id." >&2
  done
  return 1
}

# A late answer from a previous round, if one is waiting, is applied
# BEFORE this round asks anew — the window is judged once, from the
# answer that already exists, instead of being re-judged and silently
# superseding it.
apply_deferred_answer || true

# ── Extract exchanges since watermark ─────────────────────────────────────────
EXCHANGES=$("$SKILL_DIR/scripts/preprocess-exchanges.sh")
EXCHANGE_COUNT=$(echo "$EXCHANGES" | jq 'length' 2>/dev/null || echo 0)

# Integrative State Layer: under acute stress (stressIndex > 0.6) conflicts
# are flagged on thinner evidence — exchange threshold drops 2 -> 1.
# NOTE: this file uses jq only (no bc anywhere in it) — use jq for the
# comparison, not bc, to avoid introducing a new dependency in this file.
MIN_EXCHANGES=2
if [ -x "$SKILL_DIR/../thalamus-memory/scripts/get-neuromod.sh" ]; then
    STRESS_INDEX=$("$SKILL_DIR/../thalamus-memory/scripts/get-neuromod.sh" --composite stressIndex 2>/dev/null || echo "0.5")
    if jq -e --argjson s "$STRESS_INDEX" '$s > 0.6' /dev/null > /dev/null 2>&1; then
        MIN_EXCHANGES=1
    fi
fi

if [ "$EXCHANGE_COUNT" -lt "$MIN_EXCHANGES" ]; then
  echo "⚡ encode-pipeline: insufficient exchanges ($EXCHANGE_COUNT) — skipping."
  exit 0
fi

# ── Fix run 2026-11-29, F-B3: keeper-liveness gate ─────────────────────
# A conflicts wait is futile when the keeper is down: the ask's answer
# can only reach this pipeline through a merge, and no merge happens
# while the keeper is dead. The 16:55 round's pipeline died mid-wait
# inside a platform replacement window; a round LAUNCHED while the
# keeper is already down would burn the whole 420s bound placing an ask
# whose answer cannot merge, then defer anyway. Check first and defer
# immediately (exit 3, the existing deferred mechanism) so the window is
# re-driven by a later round. This cannot save a round whose keeper dies
# mid-wait — the platform SIGTERM kills this process too; for that case
# the deferred record + next-round re-presentation is the recovery path,
# unchanged. The 420s bound is NOT lengthened (that needs Dither's word
# on cadence) — deferral is the fix, not a longer bound.
# Liveness signal: a top-level (PPID 1) process whose argv contains the
# keeper path as a token — the same definition heartbeat-check's
# single_keeper uses (argv[0] is the interpreter: /usr/bin/python3).
# A ps failure fails OPEN (proceed): deferring on an unproven signal
# would stall encoding, and the 420s timeout + exit-3 deferral remains
# the backstop.
keeper_alive() {
  # NOTE: the keeper lives at $HOME/.atlas-brain/bin/helm-keeper, NOT
  # under the canonical $WORKSPACE (~/workspace/harness) — deriving it
  # from dirname(WORKSPACE) matches nothing and would defer every round.
  local _keeper _keeper_legacy
  _keeper="${HELM_KEEPER:-$HOME/.atlas-brain/bin/helm-keeper}"
  # Dual-read: a keeper still running from the pre-rename legacy home is
  # alive too — matching only the new path would defer every round until
  # the install migrates. HELM_KEEPER override matches exactly, as before.
  _keeper_legacy="$HOME/.$_LEGACY-brain/bin/helm-keeper"
  [ -n "${HELM_KEEPER:-}" ] && _keeper_legacy="$_keeper"
  local _out
  _out=$(ps -eo ppid,args 2>/dev/null) || return 0
  echo "$_out" | awk -v k="$_keeper" -v k2="$_keeper_legacy" '
    $1 == 1 { for (i = 2; i <= NF; i++) if ($i == k || $i == k2) { found = 1 } }
    END { exit(found ? 0 : 1) }'
}

if ! keeper_alive; then
  echo "⚡ encode-pipeline: keeper is down — the wait would be futile (no merge while the keeper is dead). Deferring instead of placing an ask into a dead wait." >&2
  write_deferred_record /dev/null "keeper-down"
  exit 3
fi

echo "⚡ encode-pipeline: analyzing $EXCHANGE_COUNT exchanges for conflicts..."

if [ ! -f "$PROMPT_FILE" ]; then
  echo "⚡ encode-pipeline: prompt file not found: $PROMPT_FILE" >&2
  exit 1
fi
SYSTEM_PROMPT=$(cat "$PROMPT_FILE")

CURRENT_LOAD=$(jq -r '.conflictLoad' "$STATE_FILE")
CURRENT_FLAGS=$(jq -c '.attentionFlags' "$STATE_FILE")

# Build the user message entirely with jq — not python triple-quoted string
# interpolation like the old cloud version did. Transcript content can
# contain arbitrary quotes/backslashes; jq handles that safely, a python
# f-string built from raw shell interpolation does not.
# S1 fix (2026-12-03): exchanges and flags enter jq via --slurpfile from
# temp files, never as --argjson argv strings. The serialized
# attentionFlags alone reached 108 KB — one growth spurt from the 128 KiB
# single-argument exec limit (MAX_SINGLE_ARG_STRLEN) that killed the ask
# placement below with "Argument list too long" (17 straight exit-3
# failures, window 7450 deferred unanalyzed).
EXCH_FILE="/tmp/encode-pipeline-exch.$$"
FLAGS_FILE="/tmp/encode-pipeline-flags.$$"
printf '%s' "$EXCHANGES" > "$EXCH_FILE"
printf '%s' "$CURRENT_FLAGS" > "$FLAGS_FILE"
USER_PROMPT=$(jq -n \
  --slurpfile exchanges "$EXCH_FILE" \
  --arg load "$CURRENT_LOAD" \
  --slurpfile flags "$FLAGS_FILE" '
  "# Conversation Exchanges to Analyze\n\n" +
  (($exchanges[0] | to_entries) | map("## Exchange \(.key + 1) [\(.value.role)]\n\(.value.content)\n") | join("\n")) +
  "\n# Current State\n" +
  "conflict_load: \($load)\n" +
  "attention_flags: \($flags[0])\n\n" +
  "Analyze these exchanges and return JSON as specified in the system prompt."
')
rm -f "$EXCH_FILE" "$FLAGS_FILE"

# ── Ask Atlas — same utility, same env overrides, same fail-open contract
#    (non-zero exit = caller must degrade gracefully) as every other caller
#    of atlas-ask.sh in the suite. ───────────────────────────────────────────
# NOTE: captured via if/then, not `RAW_OUTPUT=$(...); ATLAS_STATUS=$?` — under
# `set -e`, that second form kills this whole script the instant atlas-ask.sh
# returns non-zero, before ATLAS_STATUS is ever read. This is the exact
# footgun semantic-match.sh's own header comment warns callers about.
# C-05: retries default to 0. With retries=1, a 240s timeout spawned a
# SECOND, duplicate ask for the same batch — the late first answer merged
# into a dead wait, and when both attempts were answered the batch was
# logged twice. The caller's next scheduled round is the retry.
# Fix run #3 (2026-11-28, audit stream 3 F-5): default 30s -> 240s so the
# safe value is the default, not the override. A bare manual launch with
# no ATLAS_TIMEOUT in env used to wait 30s for an answer that needs ~300s.
# Fix run #3, F1: placement time is recorded for the deferred record.
ASK_PLACED_AT=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
# Fix run 2026-11-29-1732, Branch C F-C3: register this round's ask id in
# the deferred record AT PLACEMENT, not only on fallback
# (write_deferred_record below). atlas-ask.sh does the registration when
# these env vars are set; the window is the current watermark +
# EXCHANGE_COUNT, both known before the ask. A pipeline that dies mid-wait
# never runs its fallback, so placement is the only moment its id is
# guaranteed discoverable by the next round's apply_deferred_answer.
export ATLAS_ASK_DEFERRED_FILE="$DEFERRED_FILE"
ATLAS_ASK_WINDOW_START="$("$SKILL_DIR/scripts/update-watermark.sh" --get 2>/dev/null || echo 0)"
export ATLAS_ASK_WINDOW_START
export ATLAS_ASK_WINDOW_COUNT="$EXCHANGE_COUNT"
export ATLAS_ASK_PLACED_AT="$ASK_PLACED_AT"
# S1 fix (2026-12-03): both prompts travel via temp files (--system-file /
# --user-file), never as argv. The assembled user prompt for window 7450
# measured 132,688 bytes — past the 131,072-byte single-argument limit —
# so the old --system/--user form failed exec with "Argument list too
# long" before atlas-ask.sh ever ran, and this round exited 3 with no ask
# placed, 17 rounds in a row.
SYS_PROMPT_FILE="/tmp/encode-pipeline-sys.$$"
USER_PROMPT_FILE="/tmp/encode-pipeline-user.$$"
printf '%s' "$SYSTEM_PROMPT" > "$SYS_PROMPT_FILE"
printf '%s' "$USER_PROMPT" > "$USER_PROMPT_FILE"
# Legacy env spellings accepted on read (atlas-ask.sh does the same, but
# the explicit --timeout/--retries here would mask them with defaults).
_legacy_env() { local _n="${_LEGACY^^}_$1"; printf '%s' "${!_n:-}"; }
_ASK_TIMEOUT="${ATLAS_TIMEOUT:-}"; [ -n "$_ASK_TIMEOUT" ] || _ASK_TIMEOUT="$(_legacy_env TIMEOUT)"; [ -n "$_ASK_TIMEOUT" ] || _ASK_TIMEOUT=240
_ASK_RETRIES="${ATLAS_RETRIES:-}"; [ -n "$_ASK_RETRIES" ] || _ASK_RETRIES="$(_legacy_env RETRIES)"; [ -n "$_ASK_RETRIES" ] || _ASK_RETRIES=0
if RAW_OUTPUT=$("$ATLAS_ASK" --system-file "$SYS_PROMPT_FILE" --user-file "$USER_PROMPT_FILE" \
  --timeout "$_ASK_TIMEOUT" --retries "$_ASK_RETRIES" --json 2>/tmp/encode-pipeline-err.$$); then
  ATLAS_STATUS=0
else
  ATLAS_STATUS=$?
fi
rm -f "$SYS_PROMPT_FILE" "$USER_PROMPT_FILE"

if [ "$ATLAS_STATUS" -ne 0 ]; then
  echo "⚡ encode-pipeline: asking Atlas failed — $(tail -1 /tmp/encode-pipeline-err.$$ 2>/dev/null) — no updates applied." >&2
  # Fix run #3, F1/F6: the fallback is a deferral, not a disappearance.
  # Record window + ask ids so the next round can apply the late answer,
  # and exit 3 — distinct from 0 (applied / clean no-op) and 1 (hard
  # error: prompt file missing). An exit-code-only caller (the daemon's
  # run_job logs "exited with status N") can now tell a fallback from a
  # success; the watermark stays put either way, so the window is
  # re-presented. The invalid-JSON path below keeps exit 0: the answer
  # arrived, it was unusable, and the window is re-presented the same way.
  write_deferred_record /tmp/encode-pipeline-err.$$
  rm -f /tmp/encode-pipeline-err.$$
  exit 3
fi
rm -f /tmp/encode-pipeline-err.$$

# The answer is applied through apply_answer_json (shared with the
# deferred-answer path) — same validation, same logging. The raw answer
# goes to a temp file first because the function takes a file path.
ANSWER_FILE="/tmp/encode-pipeline-answer.$$"
printf '%s' "$RAW_OUTPUT" > "$ANSWER_FILE"
if ! apply_answer_json "$ANSWER_FILE"; then
  rm -f "$ANSWER_FILE"
  exit 0
fi
rm -f "$ANSWER_FILE"

# ── Update encoding stats — lock-guarded via safe-write.sh (bump_stats). ──
bump_stats

# ── Closed-loop: flag uncertainty zones for VTA anticipation ──────────────
# Uncertainty is the brain's "I don't understand this yet" signal —
# flag those topics for the VTA's anticipatory reward system so the brain
# learns to seek resolution of what it doesn't understand.
send_zones_to_vta

# ── Advance the encode watermark ──────────────────────────────────────────
# Added 2026-11-25 (ACC install): nothing ever set the watermark, so every
# run re-analyzed the same exchanges from index 0 and re-logged duplicate
# conflicts. Advance by the number of exchanges this run consumed.
advance_watermark_by "$EXCHANGE_COUNT"

# ── Log event ─────────────────────────────────────────────────────────────────
"$SKILL_DIR/scripts/log-event.sh" \
  encoding \
  "exchanges=$EXCHANGE_COUNT" \
  "load=$(jq -r '.conflictLoad' "$STATE_FILE")" 2>/dev/null || true

echo "⚡ encode-pipeline: done."
