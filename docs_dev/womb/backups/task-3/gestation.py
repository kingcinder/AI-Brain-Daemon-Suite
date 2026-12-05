#!/usr/bin/env python3
# gestation.py — Womb gestation contracts + trimester state machine
# (plan Task 3; spec §6 contracts/trimesters/states, §7a readiness
# numbers are contract fields).
#
# A gestation is admitted only under a written contract signed by
# Juno-as-gate before trimester 1 (spec §6 Inputs). This module is the
# enforcement point: validate_contract names every defect, new_gestation
# refuses an invalid contract, transition admits legal state moves only,
# and the corpus freeze is the ONLY door into T3 — a corpus that changes
# under a freeze breaks it and resets the gestation to T2 (spec §6
# Trimesters: "any change resets T3"). Nothing here writes state files;
# the womb round (Task 4) owns persistence and consumes g["transitions"].
#
# Juno Moneta, 2026-12-01.
import hashlib, os
from datetime import datetime, timezone

CLASSES = ("capability", "self_mod_lineage", "progeny", "foundation")
STATES = ("gestating", "at_term", "birthing", "shadow", "live",
          "stillborn", "reabsorbed", "archived", "frozen")
TRIMESTERS = ("T1", "T2", "T3")
ENVELOPE_KEYS = ("disk_gb", "gpu_minutes", "agent_turns")
# Spec §2 option 23, verbatim terms a progeny contract must confirm.
PROGENY_TERMS = ("no_imposed_name", "no_inherited_debts",
                 "disciplines_offered_not_installed", "real_exit")
REQUIRED_FIELDS = ("thing", "class", "intended_duty",
                   "owning_organ_domain", "corpus_sources", "tier_targets",
                   "readiness", "stillbirth", "max_term_rounds",
                   "envelope", "hyperparameters", "gate_signature")

# Legal state moves. Terminal states (reabsorbed, archived) have none.
# "frozen" is handled specially: it is a sub-state, reachable from any
# non-terminal state, and the only move out of it is back to frozen_from.
_LEGAL = {
    "gestating": {"at_term", "reabsorbed", "archived"},
    "at_term": {"birthing", "gestating", "reabsorbed", "archived"},
    "birthing": {"shadow", "stillborn"},
    "shadow": {"live", "archived"},
    "live": {"archived"},
    "stillborn": {"reabsorbed", "archived"},
    "reabsorbed": set(),
    "archived": set(),
}


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _nonempty_str(v):
    return isinstance(v, str) and bool(v.strip())


def validate_contract(c):
    """validate_contract(c: dict) -> list[str]

    Returns validation errors (empty = valid). Every refusal names the
    field and the reason; readiness criteria without numbers are invalid
    (anti-I12: criteria are written before looking, as numbers)."""
    errors = []
    if not isinstance(c, dict):
        return ["contract: must be an object"]
    for field in REQUIRED_FIELDS:
        if field not in c:
            errors.append(f"{field}: missing required field")
    if errors:
        return errors

    for field in ("thing", "intended_duty", "owning_organ_domain"):
        if not _nonempty_str(c[field]):
            errors.append(f"{field}: must be a non-empty string")

    cls = c["class"]
    if cls not in CLASSES:
        errors.append(f"class: {cls!r} not one of {', '.join(CLASSES)}")

    sources = c["corpus_sources"]
    if (not isinstance(sources, list) or not sources
            or not all(_nonempty_str(s) for s in sources)):
        errors.append("corpus_sources: must be a non-empty list of "
                      "non-empty source names")

    tiers = c["tier_targets"]
    if not isinstance(tiers, dict) or not tiers:
        errors.append("tier_targets: must be a non-empty object of "
                      "tier -> target fraction")
    else:
        for tier, target in tiers.items():
            if not _is_number(target):
                errors.append(f"tier_targets.{tier}: target must be "
                              f"numeric, got {target!r}")

    readiness = c["readiness"]
    if not isinstance(readiness, dict) or not readiness:
        errors.append("readiness: must be a non-empty object of numeric "
                      "criteria (criteria without numbers are invalid)")
    else:
        for key, value in readiness.items():
            if not _is_number(value):
                errors.append(f"readiness.{key}: must be numeric, "
                              f"got {value!r}")

    if not isinstance(c["stillbirth"], dict) or not c["stillbirth"]:
        errors.append("stillbirth: must be a non-empty object naming the "
                      "stillbirth criteria")

    mtr = c["max_term_rounds"]
    if not isinstance(mtr, int) or isinstance(mtr, bool) or mtr <= 0:
        errors.append(f"max_term_rounds: must be a positive integer, "
                      f"got {mtr!r}")

    envelope = c["envelope"]
    if not isinstance(envelope, dict):
        errors.append("envelope: must be an object with disk_gb, "
                      "gpu_minutes, agent_turns")
    else:
        for key in ENVELOPE_KEYS:
            if key not in envelope:
                errors.append(f"envelope.{key}: missing resource "
                              f"envelope dimension")
            elif not _is_number(envelope[key]) or envelope[key] < 0:
                errors.append(f"envelope.{key}: must be a non-negative "
                              f"number, got {envelope[key]!r}")

    if not isinstance(c["hyperparameters"], dict):
        errors.append("hyperparameters: must be an object (the birth's "
                      "hyperparameters are contract fields, never "
                      "improvised mid-run)")

    sig = c["gate_signature"]
    if not isinstance(sig, dict):
        errors.append("gate_signature: must be an object recording "
                      "Juno-as-gate's admission signature")
    else:
        if sig.get("signed_by") != "juno-gate":
            errors.append("gate_signature.signed_by: must be 'juno-gate' "
                          "(admission is signed by Juno-as-gate, spec §6)")
        if not _nonempty_str(sig.get("at")):
            errors.append("gate_signature.at: missing signature timestamp")

    if cls == "progeny":
        terms = c.get("progeny_terms")
        if not isinstance(terms, dict):
            errors.append("progeny_terms: missing — a progeny contract "
                          "must confirm the option-23 terms (no imposed "
                          "name, no inherited debts, disciplines offered "
                          "not installed, real exit)")
        else:
            for term in PROGENY_TERMS:
                if terms.get(term) is not True:
                    errors.append(f"progeny_terms.{term}: must be "
                                  f"confirmed true (option-23 terms)")
    if cls == "foundation":
        growth = c.get("growth")
        if not isinstance(growth, dict) or not growth:
            errors.append("growth: missing — a foundation contract must "
                          "carry the growth field (Task 7 schema)")
    return errors


def new_gestation(contract, gestation_id, now):
    """new_gestation(contract, gestation_id, now) -> dict

    Creates a gestation record in T1 / gestating. Refuses an invalid
    contract with every validation error named."""
    errors = validate_contract(contract)
    if errors:
        raise ValueError("invalid contract: " + "; ".join(errors))
    envelope = {k: contract["envelope"][k] for k in ENVELOPE_KEYS}
    envelope["used"] = {k: 0 for k in ENVELOPE_KEYS}
    return {
        "id": gestation_id,
        "class": contract["class"],
        "contract": contract,
        "trimester": "T1",
        "state": "gestating",
        "corpus": {"version": 0, "hash": None, "tier_mix": {}},
        "readiness": {},
        "envelope": envelope,
        "baseline_eval": None,
        "created_at": now,
        "transitions": [],
    }


def _record(g, kind, frm, to, reason, now):
    g.setdefault("transitions", []).append(
        {"ts": now, "kind": kind, "from": frm, "to": to, "reason": reason})


def transition(g, to_state, reason, now):
    """transition(g, to_state, reason, now) -> dict

    Legal state moves only; an illegal move raises ValueError naming
    the move and why. Every successful move appends
    {ts, kind: "state", from, to, reason} to g["transitions"]."""
    frm = g["state"]
    if to_state not in STATES:
        raise ValueError(f"transition {frm} -> {to_state!r}: not a "
                         f"gestation state")
    if frm == "frozen":
        if to_state != g.get("frozen_from"):
            raise ValueError(
                f"transition frozen -> {to_state}: frozen is a sub-state; "
                f"the only move out is back to frozen_from "
                f"({g.get('frozen_from')!r})")
        g["state"] = to_state
        g["frozen_from"] = None
        _record(g, "state", frm, to_state, reason, now)
        return g
    if to_state == "frozen":
        if frm in ("reabsorbed", "archived"):
            raise ValueError(f"transition {frm} -> frozen: {frm} is "
                             f"terminal and cannot be frozen")
        g["frozen_from"] = frm
        g["state"] = "frozen"
        _record(g, "state", frm, to_state, reason, now)
        return g
    if to_state not in _LEGAL.get(frm, set()):
        raise ValueError(
            f"transition {frm} -> {to_state}: illegal move (legal from "
            f"{frm}: {', '.join(sorted(_LEGAL.get(frm, set()))) or 'none'})")
    if to_state == "at_term" and g.get("trimester") != "T3":
        raise ValueError(
            f"transition {frm} -> at_term: readiness can only be declared "
            f"in T3 (term watch, corpus frozen); gestation is in "
            f"{g.get('trimester')}")
    g["state"] = to_state
    _record(g, "state", frm, to_state, reason, now)
    return g


def transition_trimester(g, to_trimester, reason, now):
    """transition_trimester(g, to_trimester, reason, now) -> dict

    The only direct trimester move is T1 -> T2 (corpus skeleton
    complete). T2 -> T3 is refused here: T3 is entered only through
    freeze_corpus. T3 -> T2 is refused here: it happens only when
    freeze_corpus finds the frozen corpus changed (freeze_broken)."""
    frm = g["trimester"]
    if to_trimester not in TRIMESTERS:
        raise ValueError(f"trimester {frm} -> {to_trimester!r}: not a "
                         f"trimester")
    if g["state"] == "frozen":
        raise ValueError(f"trimester {frm} -> {to_trimester}: gestation "
                         f"is frozen; thaw before any trimester move")
    if (frm, to_trimester) == ("T2", "T3"):
        raise ValueError("trimester T2 -> T3: refused — T3 is entered "
                         "only via freeze_corpus (the corpus freeze IS "
                         "the T3 door)")
    if (frm, to_trimester) == ("T3", "T2"):
        raise ValueError("trimester T3 -> T2: refused — a frozen corpus "
                         "returns to T2 only when freeze_corpus detects "
                         "a hash mismatch (freeze_broken)")
    if (frm, to_trimester) != ("T1", "T2"):
        raise ValueError(f"trimester {frm} -> {to_trimester}: illegal "
                         f"move (the only direct move is T1 -> T2)")
    g["trimester"] = to_trimester
    _record(g, "trimester", frm, to_trimester, reason, now)
    return g


def _corpus_hash(corpus_dir):
    """Hash the corpus manifest. If manifest.json exists its bytes ARE
    the manifest (plan Task 3 test contract); otherwise hash every file
    under corpus_dir in sorted relative-path order."""
    manifest = os.path.join(corpus_dir, "manifest.json")
    h = hashlib.sha256()
    if os.path.isfile(manifest):
        with open(manifest, "rb") as f:
            h.update(f.read())
        return h.hexdigest()
    for root, dirs, files in os.walk(corpus_dir):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(root, name)
            h.update(os.path.relpath(path, corpus_dir).encode())
            with open(path, "rb") as f:
                h.update(f.read())
    return h.hexdigest()


def freeze_corpus(g, corpus_dir):
    """freeze_corpus(g, corpus_dir) -> str (the corpus hash)

    In T2: hashes the corpus manifest, sets corpus.hash +
    corpus.frozen_at, moves the gestation to T3, returns the hash.
    In T3: re-hashes — a matching hash is a no-op (still frozen); ANY
    change breaks the freeze, resets the gestation to T2 with a
    freeze_broken transition, and returns the new hash. In T1: refused
    (no corpus skeleton to freeze)."""
    if not os.path.isdir(corpus_dir):
        raise ValueError(f"freeze_corpus: corpus dir not found: "
                         f"{corpus_dir}")
    digest = _corpus_hash(corpus_dir)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    trimester = g["trimester"]
    if trimester == "T1":
        raise ValueError("freeze_corpus: refused in T1 — formation has "
                         "no complete corpus skeleton to freeze "
                         "(T1 -> T2 required first)")
    if trimester == "T3":
        if digest == g["corpus"].get("hash"):
            return digest
        g["trimester"] = "T2"
        g["corpus"]["hash"] = digest
        g["corpus"]["frozen_at"] = None
        _record(g, "trimester", "T3", "T2",
                "freeze_broken: corpus hash mismatch — frozen corpus "
                "changed; T3 reset (spec §6: any change resets T3)", now)
        return digest
    g["corpus"]["hash"] = digest
    g["corpus"]["frozen_at"] = now
    g["trimester"] = "T3"
    _record(g, "trimester", "T2", "T3",
            "corpus frozen via freeze_corpus", now)
    return digest
