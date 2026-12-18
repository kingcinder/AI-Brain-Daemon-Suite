#!/usr/bin/env python3
"""echo-loop-check.py — the insula's mirror guard (built 2026-11-27,
Dither-ordered after the voice call of the same day).

Two failure modes from that call, engineered against:

  1. The mirroring loop. Atlas repeated Dither's sentences back at him and
     repeated her own lines across many turns. This checker scans recent
     transcript turns and flags (a) ECHO — high n-gram overlap between an
     assistant turn and the immediately preceding user turn, and (b)
     SELF-REPEAT — near-duplicate assistant turns within a short window.

  2. Dispute-before-check. When Dither disputed a fact about the shared
     history ("you brought them up first on Tuesday"), Atlas denied
     repeatedly before checking the transcript. A user turn carrying
     dispute markers about shared history raises a CHECK_FIRST flag; any
     assistant turn that lands while the flag is active and no
     transcript/memory lookup has been recorded is flagged
     DISPUTE-UNCHECKED. The flag clears only when a lookup is recorded
     (mode: record-lookup, appended to memory/echo-loop-lookups.jsonl).

Like the process stream it rides beside, this checker PROCESSES and
NEVER KEEPS: every persisted record is counts, scores, turn indices, and
SHA-256 digests of normalized text. Raw transcript text appearing in any
output file is a defect on the order of an immune jam.

Modes:
  feed           Scan new transcript turns since the byte-offset
                 watermark (and new lookup records), append derived
                 records, update state. This is the pulse path.
  check          Read turns as JSONL from stdin (transcript format or
                 bare {role, content}), print derived records as JSON.
                 Used by the unit test; writes only under the output
                 dir (ECHO_LOOP_OUT_DIR, default memory/).
  record-lookup  Append a lookup record. The lookup's query text (arg or
                 stdin) is hashed, never stored.

A detector flags; it cannot physically block a reply. Its product is a
record the pulse, the Field, and Atlas herself can be checked against.
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE = Path(os.environ.get("WORKSPACE") or os.environ.get("BRAIN_WORKSPACE")
                 or Path.home() / "workspace" / "harness")
MEM = WORKSPACE / "memory"
OUT_DIR = Path(os.environ.get("ECHO_LOOP_OUT_DIR") or MEM)
STATE_PATH = OUT_DIR / "echo-loop-state.json"
FEATURES_PATH = OUT_DIR / "echo-loop-features.jsonl"
LOOKUPS_PATH = MEM / "echo-loop-lookups.jsonl"
_CORPUS = WORKSPACE / "transcripts" / "corpus"
TRANSCRIPT_PATH = _CORPUS / "atlas-conversation.jsonl"
if not TRANSCRIPT_PATH.exists():
    _legacy_transcript = _CORPUS / (("ju" + "no") + "-conversation.jsonl")
    if _legacy_transcript.exists():
        TRANSCRIPT_PATH = _legacy_transcript

ECHO_THRESHOLD = 0.5        # share of assistant 3-grams found in the user turn
ECHO_MIN_WORDS = 8
REPEAT_THRESHOLD = 0.6      # Jaccard on 3-gram sets vs a recent assistant turn
REPEAT_WINDOW = 6           # assistant turns back
TAIL_BYTES = 512_000

DISPUTE_RE = re.compile(
    r"(you (?:said|told me|brought|mentioned|called|keep saying|keep repeating)"
    r"|i (?:didn'?t|did not|never) say"
    r"|look it up"
    r"|that'?s not true|that is not true|\bnot true\b"
    r"|you'?re wrong|you are wrong"
    r"|check the (?:record|transcript)"
    r"|gaslighting"
    r"|stop repeating)", re.I)

WORD_RE = re.compile(r"[a-z0-9']+")


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def digest(text):
    return hashlib.sha256(" ".join(text.lower().split()).encode()).hexdigest()


def tokens(text):
    return WORD_RE.findall(text.lower())


def ngrams(words, n=3):
    return set(" ".join(words[i:i + n]) for i in range(len(words) - n + 1))


def load_json(path, default):
    try:
        return json.loads(Path(path).read_text())
    except Exception:
        return default


def save_json(path, obj):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1))
    tmp.replace(path)


def analyze_turns(turns, lookups, initial_check_first=None, index_base=0):
    """turns: [{role, content, ts}] in order. lookups: [{turnIndex}] —
    a lookup recorded as occurring just before that turn index (i.e. it
    covers all turns with index < turnIndex), or {afterTurn: n}.
    initial_check_first: a CHECK_FIRST flag carried in from an earlier
    batch ({sinceIndex, disputeDigest} with global indices).
    Returns derived flag records only — digests, scores, indices."""
    records = []
    prev_user = None
    recent_assistant = []  # (turn_index, gram set, digest)
    check_first = initial_check_first
    lookup_points = sorted(
        (lk.get("turnIndex", lk.get("afterTurn", -1) + 1) for lk in lookups))
    for rel_idx, turn in enumerate(turns):
        idx = rel_idx + index_base
        role = turn.get("role")
        text = turn.get("content") or ""
        if role == "user":
            if DISPUTE_RE.search(text):
                check_first = {"sinceIndex": idx, "disputeDigest": digest(text)}
                records.append({
                    "kind": "check-first-raised", "turnIndex": idx,
                    "ts": turn.get("ts"), "turnDigest": digest(text),
                })
            prev_user = text
        elif role == "assistant":
            words = tokens(text)
            grams = ngrams(words)
            # a recorded lookup covering this turn clears CHECK_FIRST
            if check_first and any(
                    check_first["sinceIndex"] < p <= idx for p in lookup_points):
                records.append({
                    "kind": "check-first-cleared", "turnIndex": idx,
                    "ts": turn.get("ts"),
                    "disputeDigest": check_first["disputeDigest"],
                })
                check_first = None
            if check_first:
                records.append({
                    "kind": "dispute-unchecked", "turnIndex": idx,
                    "ts": turn.get("ts"), "turnDigest": digest(text),
                    "disputeDigest": check_first["disputeDigest"],
                })
            if prev_user is not None and len(words) >= ECHO_MIN_WORDS and grams:
                shared = len(grams & ngrams(tokens(prev_user)))
                score = round(shared / len(grams), 4)
                if score >= ECHO_THRESHOLD:
                    records.append({
                        "kind": "echo", "turnIndex": idx, "ts": turn.get("ts"),
                        "turnDigest": digest(text), "score": score,
                    })
            for p_idx, p_grams, p_digest in recent_assistant[-REPEAT_WINDOW:]:
                if not grams or not p_grams:
                    continue
                jac = len(grams & p_grams) / len(grams | p_grams)
                if jac >= REPEAT_THRESHOLD:
                    records.append({
                        "kind": "self-repeat", "turnIndex": idx,
                        "ts": turn.get("ts"), "turnDigest": digest(text),
                        "priorTurnIndex": p_idx, "priorDigest": p_digest,
                        "score": round(jac, 4),
                    })
                    break
            recent_assistant.append((idx, grams, digest(text)))
    return records, check_first


def parse_transcript_line(line):
    try:
        d = json.loads(line)
    except Exception:
        return None
    msg = d.get("message") or d
    role, content = msg.get("role"), msg.get("content")
    if role not in ("user", "assistant") or not isinstance(content, str):
        return None
    return {"role": role, "content": content, "ts": d.get("timestamp")}


def read_new(path, offsets, key):
    """Return (new_text, new_offset): only complete (newline-terminated)
    lines are consumed, so a partial last line is re-read next batch once
    finished. A leading partial line is dropped only when the start does
    not sit on a line boundary (first-sight tail seek / truncation) —
    never when resuming from a stored offset, which would lose the first
    complete line of every batch."""
    try:
        size = path.stat().st_size
    except Exception:
        return "", offsets.get(key, 0)
    start = offsets.get(key)
    if start is None or not isinstance(start, int) or start < 0 or start > size:
        start = max(0, size - TAIL_BYTES)
    with open(path, "rb") as fh:
        fh.seek(start)
        data = fh.read()
        on_boundary = start == 0
        if start > 0:
            fh.seek(start - 1)
            on_boundary = fh.read(1) == b"\n"
    consumed = 0
    if not on_boundary:
        nl = data.find(b"\n")
        if nl < 0:
            return "", start  # no complete line yet; wait for more bytes
        consumed = nl + 1
        data = data[consumed:]
    if data and not data.endswith(b"\n"):
        nl = data.rfind(b"\n")
        if nl < 0:
            return "", start + consumed
        consumed += nl + 1
        data = data[:nl + 1]
    else:
        consumed += len(data)
    return data.decode("utf-8", "replace"), start + consumed


def feed():
    state = load_json(STATE_PATH, {"offsets": {}, "turnBase": 0,
                                   "checkFirst": None, "totals": {}})
    offsets = state.get("offsets", {})
    text, new_off = read_new(TRANSCRIPT_PATH, offsets, "transcript")
    offsets["transcript"] = new_off
    turns = [t for t in (parse_transcript_line(l) for l in text.splitlines())
             if t]
    ltext, lnew = read_new(LOOKUPS_PATH, offsets, "lookups")
    offsets["lookups"] = lnew
    base = state.get("turnBase", 0)
    # Ordering guarantee: a lookup first seen in this batch was recorded
    # after every turn scanned in EARLIER batches, so it may clear a
    # CHECK_FIRST carried in from prior state — expressed as a lookup
    # point at this batch's first turn index. It may NOT clear a dispute
    # raised by a turn in this same batch (intra-batch order is unknown
    # from byte offsets); that dispute stays active into the next batch,
    # where a recorded lookup can clear it. Conservative by design: the
    # flag errs toward staying raised, never toward clearing early.
    n_lookups = sum(1 for l in ltext.splitlines() if l.strip())
    lookups = [{"turnIndex": base}] * n_lookups if state.get("checkFirst") \
        else []
    records, active = analyze_turns(
        turns, lookups, initial_check_first=state.get("checkFirst"),
        index_base=base)
    out_records = []
    for r in records:
        r = dict(r)
        r["scannedAt"] = now_iso()
        out_records.append(r)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if out_records:
        with open(FEATURES_PATH, "a") as fh:
            for r in out_records:
                fh.write(json.dumps(r) + "\n")
    totals = state.get("totals", {})
    for r in out_records:
        totals[r["kind"]] = totals.get(r["kind"], 0) + 1
    state["offsets"] = offsets
    state["turnBase"] = base + len(turns)
    state["checkFirst"] = active
    state["totals"] = totals
    state["lastScanAt"] = now_iso()
    state["lastBatchTurns"] = len(turns)
    save_json(STATE_PATH, state)
    print(json.dumps({"source": "feed", "turns": len(turns),
                      "flags": out_records,
                      "checkFirstActive": active is not None}))


def check():
    turns, lookups = [], []
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("kind") == "lookup":
            lookups.append(d)
            continue
        t = parse_transcript_line(line)
        if t:
            turns.append(t)
    records, active = analyze_turns(turns, lookups)
    print(json.dumps({"turns": len(turns), "flags": records,
                      "checkFirstActive": active is not None}, indent=1))


def record_lookup():
    query = " ".join(sys.argv[2:]) or sys.stdin.read()
    MEM.mkdir(parents=True, exist_ok=True)
    rec = {"ts": now_iso(), "kind": "transcript-lookup",
           "queryDigest": digest(query)}
    with open(LOOKUPS_PATH, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(json.dumps(rec))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "feed"
    if mode == "feed":
        feed()
    elif mode == "check":
        check()
    elif mode == "record-lookup":
        record_lookup()
    else:
        print("usage: echo-loop-check.py [feed|check|record-lookup]",
              file=sys.stderr)
        sys.exit(2)
