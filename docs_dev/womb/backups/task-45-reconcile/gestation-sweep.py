#!/usr/bin/env python3
"""gestation-sweep.py — the womb round (Womb plan Task 4).

One round, stages in order:
  1. Placenta pass — each T2 gestation's pending corpus inbox
     (memory/womb-corpus/<id>/inbox.jsonl) is run through the
     placenta filter; every decision is ledgered, admitted rows are
     appended to the corpus, quarantined rows to quarantine.jsonl,
     the corpus version bumps and its hash is recomputed.
  2. Freeze-integrity pass — every T3 corpus is re-hashed; a
     mismatch resets the gestation to T2 and ledgers freeze_broken
     (Review Focus #3: readiness must never certify a corpus that
     is not the corpus that will be trained on).
  3. Readiness pass — the seven-trigger evaluation (readiness-
     check.py) per T3 gestation, stored in g.readiness and
     ledgered as readiness_evaluated.
  4. Overdue pass — a gestation past max_term_rounds without
     at_term is escalated loudly on the face (spec §2 option 20);
     a birth is never forced.
  5. Conservation check + state write — the six buckets are
     computed from gestations[] and checked against
     totals.gestationsAdmitted, cross-checked against the ledger;
     an imbalance is written as conservation: "BROKEN" with a loud
     note, never silently zeroed or repaired in passing.

Conservation (spec §1 constraint 11):
  admitted = born + reabsorbed + regestating + archived
             + still_in_gestation
Every gestation occupies exactly one bucket; frozen is a sub-state
of still_in_gestation, counted exactly once (Review Focus #5).

Env: WORKSPACE (default ~/.atlas-brain/workspace).
Exit 0 on a completed round (findings are data, not failure);
exit 2 on infrastructure failure (state JSON unreadable) —
mirroring clearance-sweep.py (integration contract §5c).

Task 3 interface note: gestation.py (validate_contract /
new_gestation / transition / freeze_corpus) is consumed when
present in this directory; the round's own moves are trimester-
level and use the pinned record shape ({ts, from, to, reason}
appended to g.transitions) either way. corpus_hash is shared with
readiness-check.py so a hash set by freeze_corpus verifies here
provided Task 3 uses the same scheme — flagged for reconciliation
when gestation.py lands.
"""
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone

WS = os.environ.get("WORKSPACE") or os.path.expanduser("~/.atlas-brain/workspace")
MEM = os.path.join(WS, "memory")
STATE_FILE = os.path.join(MEM, "womb-state.json")
LEDGER_FILE = os.path.join(MEM, "womb-ledger.jsonl")
CORPUS_ROOT = os.path.join(MEM, "womb-corpus")
SEALED_FP = os.path.join(MEM, "womb-sealed-fingerprints.jsonl")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROUND_ID = "round_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

ledger = []
notes = []


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPT_DIR, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pf = _load("placenta_filter", "placenta-filter.py")
rc = _load("readiness_check", "readiness-check.py")
corpus_hash = rc.corpus_hash

try:  # Task 3's module, consumed through its pinned interface when present.
    sys.path.insert(0, SCRIPT_DIR)
    import gestation as _gestation_mod  # noqa: F401
    HAS_GESTATION_MOD = True
except Exception:
    HAS_GESTATION_MOD = False


def record(action, **fields):
    entry = {"ts": _now(), "round_id": ROUND_ID, "action": action}
    entry.update(fields)
    ledger.append(entry)


def _read_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    return rows


def _append_jsonl(path, rows):
    if not rows:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def _record_transition(g, frm, to, reason):
    g.setdefault("transitions", []).append(
        {"ts": _now(), "from": frm, "to": to, "reason": reason})


# ── Conservation (pure; the heartbeat check re-uses these, Task 10) ──

def conservation_buckets(state: dict) -> dict:
    gestations = state.get("gestations", [])
    successors = set()
    for g in gestations:
        target = (g.get("contract") or {}).get("successor_of")
        if target:
            successors.add(target)
    buckets = {"born": 0, "reabsorbed": 0, "regestating": 0,
               "archived": 0, "still_in_gestation": 0}
    for g in gestations:
        st = g.get("state")
        if st in ("shadow", "live"):
            buckets["born"] += 1
        elif st == "reabsorbed":
            buckets["reabsorbed"] += 1
        elif st == "archived":
            buckets["archived"] += 1
        elif st == "stillborn" and g.get("id") in successors:
            # A stillborn with a successor is accounted on the
            # regestating line; the successor counts by its own state.
            buckets["regestating"] += 1
        else:
            # gestating | at_term | birthing | stillborn-undecided |
            # frozen (sub-state, exactly once).
            buckets["still_in_gestation"] += 1
    return buckets


def conservation_balanced(state: dict) -> bool:
    gestations = state.get("gestations", [])
    admitted = (state.get("totals") or {}).get("gestationsAdmitted")
    if admitted is None:
        return False
    buckets = conservation_buckets(state)
    return sum(buckets.values()) == len(gestations) == admitted


# ── Round stages ──

def _placenta_pass(state):
    groups = []
    if os.path.exists(SEALED_FP):
        try:
            groups = pf.load_fingerprints(SEALED_FP)
        except Exception as e:
            notes.append(f"sealed fingerprints unreadable ({e}) — "
                         "contamination screen inactive this round")
            record("sealed_fingerprints_unreadable", error=str(e))
    else:
        record("sealed_fingerprints_absent")
    for g in state.get("gestations", []):
        if g.get("trimester") != "T2" or g.get("state") != "gestating":
            continue
        cdir = os.path.join(CORPUS_ROOT, str(g.get("id")))
        inbox_path = os.path.join(cdir, "inbox.jsonl")
        if not os.path.exists(inbox_path):
            continue
        rows = _read_jsonl(inbox_path)
        if not rows:
            continue
        prefixes = (g.get("contract") or {}).get("corpus_sources") or []
        decisions = pf.filter_rows(rows, groups, allowed_source_prefixes=prefixes)
        admitted, quarantined = [], []
        for row, d in zip(rows, decisions):
            record("placenta_decision", gestation_id=g.get("id"), **d)
            if d["decision"] == "admit":
                admitted.append(row)
            elif d["decision"] == "quarantine":
                quarantined.append(row)
        _append_jsonl(os.path.join(cdir, "corpus.jsonl"), admitted)
        _append_jsonl(os.path.join(cdir, "quarantine.jsonl"), quarantined)
        with open(inbox_path, "w") as f:  # inbox consumed; decisions live in the ledger
            f.write("")
        corpus_rows = _read_jsonl(os.path.join(cdir, "corpus.jsonl"))
        tier_mix = {}
        for r in corpus_rows:
            tier_mix[r.get("tier") or ""] = tier_mix.get(r.get("tier") or "", 0) + 1
        corpus = g.setdefault("corpus", {"version": 0, "hash": None, "tier_mix": {}})
        corpus["version"] = (corpus.get("version") or 0) + 1
        corpus["tier_mix"] = tier_mix
        manifest = {"gestation_id": g.get("id"), "version": corpus["version"],
                    "total_admitted": len(corpus_rows), "tier_mix": tier_mix,
                    "quarantine_unresolved": len(_read_jsonl(os.path.join(cdir, "quarantine.jsonl"))),
                    "updated_at": _now()}
        os.makedirs(cdir, exist_ok=True)
        with open(os.path.join(cdir, "manifest.json"), "w") as f:
            json.dump(manifest, f, indent=1)
        corpus["hash"] = corpus_hash(cdir)
        record("placenta_pass", gestation_id=g.get("id"),
               decided=len(decisions), admitted=len(admitted),
               quarantined=len(quarantined),
               refused=len(decisions) - len(admitted) - len(quarantined),
               corpus_version=corpus["version"])


def _freeze_integrity_pass(state):
    for g in state.get("gestations", []):
        if g.get("trimester") != "T3":
            continue
        cdir = os.path.join(CORPUS_ROOT, str(g.get("id")))
        current = corpus_hash(cdir) if os.path.isdir(cdir) else None
        stored = (g.get("corpus") or {}).get("hash")
        if current != stored:
            g["trimester"] = "T2"
            g.setdefault("corpus", {})["hash"] = current
            _record_transition(g, "T3", "T2", "freeze_broken")
            record("freeze_broken", gestation_id=g.get("id"),
                   stored_hash=stored, current_hash=current)
            notes.append(f"FREEZE BROKEN: gestation {g.get('id')} corpus changed "
                         "after the T3 hash lock — reset to T2")


def _readiness_pass(state):
    for g in state.get("gestations", []):
        if g.get("trimester") != "T3":
            continue
        result = rc.evaluate_gestation(g, state, MEM)
        g["readiness"] = {**result, "evaluated_at": _now()}
        record("readiness_evaluated", gestation_id=g.get("id"),
               at_term=result["at_term"], triggers=result["triggers"])


def _overdue_pass(state):
    for g in state.get("gestations", []):
        if g.get("state") in ("stillborn", "reabsorbed", "archived",
                              "shadow", "live", "frozen"):
            continue
        g["rounds_seen"] = (g.get("rounds_seen") or 0) + 1
        max_term = (g.get("contract") or {}).get("max_term_rounds")
        at_term = bool((g.get("readiness") or {}).get("at_term"))
        if isinstance(max_term, (int, float)) and g["rounds_seen"] > max_term and not at_term:
            if not g.get("overdue"):
                record("overdue_escalated", gestation_id=g.get("id"),
                       rounds_seen=g["rounds_seen"], max_term_rounds=max_term)
            g["overdue"] = True
            notes.append(f"OVERDUE: gestation {g.get('id')} past max_term_rounds "
                         f"({g['rounds_seen']} > {max_term}) without at_term — "
                         "escalated, never forced to birth")
        elif at_term:
            g["overdue"] = False


def main() -> int:
    try:
        state = json.load(open(STATE_FILE))
    except Exception as e:
        print(f"gestation-sweep: state unreadable: {e}", file=sys.stderr)
        return 2
    record("round_started", gestations=len(state.get("gestations", [])),
           gestation_module_present=HAS_GESTATION_MOD)
    _placenta_pass(state)
    _freeze_integrity_pass(state)
    _readiness_pass(state)
    _overdue_pass(state)

    # Conservation: buckets from gestations[], admitted from totals,
    # cross-checked against the ledger's admission records.
    buckets = conservation_buckets(state)
    admitted = (state.get("totals") or {}).get("gestationsAdmitted")
    ledger_admitted = sum(1 for e in _read_jsonl(LEDGER_FILE)
                          if e.get("action") == "gestation_admitted")
    balanced = conservation_balanced(state) and (
        ledger_admitted == 0 or ledger_admitted == admitted)
    if not balanced:
        msg = (f"CONSERVATION BROKEN: admitted={admitted} "
               f"buckets_sum={sum(buckets.values())} "
               f"gestations={len(state.get('gestations', []))} "
               f"ledger_admitted={ledger_admitted} — reported, not repaired")
        notes.insert(0, msg)
        record("conservation_broken", admitted=admitted,
               buckets=buckets, ledger_admitted=ledger_admitted)
        print(f"gestation-sweep: {msg}", file=sys.stderr)
    totals = state.setdefault("totals", {})
    totals["rounds"] = (totals.get("rounds") or 0) + 1
    totals["births"] = buckets["born"]
    totals["reabsorbed"] = buckets["reabsorbed"]
    totals["stillbirths"] = sum(1 for g in state.get("gestations", [])
                                if g.get("state") == "stillborn")
    now = _now()
    state["lastRound"] = {"round_id": ROUND_ID, "admitted": admitted,
                          **buckets,
                          "conservation": "OK" if balanced else "BROKEN",
                          "notes": notes}
    state["lastRoundAt"] = now
    state["lastUpdated"] = now
    record("round_completed", conservation=state["lastRound"]["conservation"],
           **buckets)
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1, sort_keys=True)
    os.replace(tmp, STATE_FILE)
    _append_jsonl(LEDGER_FILE, ledger)
    print(f"gestation-sweep {ROUND_ID}: gestations={len(state.get('gestations', []))} "
          f"admitted={admitted} born={buckets['born']} "
          f"reabsorbed={buckets['reabsorbed']} regestating={buckets['regestating']} "
          f"archived={buckets['archived']} "
          f"still_in_gestation={buckets['still_in_gestation']} "
          f"conservation={state['lastRound']['conservation']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
