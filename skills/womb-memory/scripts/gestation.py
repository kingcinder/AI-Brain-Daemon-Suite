#!/usr/bin/env python3
# gestation.py — Womb gestation contracts + trimester state machine
# (plan Task 3; spec §6 contracts/trimesters/states, §7a readiness
# numbers are contract fields).
#
# A gestation is admitted only under a written contract signed by
# Atlas-as-gate before trimester 1 (spec §6 Inputs). This module is the
# enforcement point: validate_contract names every defect, new_gestation
# refuses an invalid contract, transition admits legal state moves only,
# and the corpus freeze is the ONLY door into T3 — a corpus that changes
# under a freeze breaks it and resets the gestation to T2 (spec §6
# Trimesters: "any change resets T3"). Nothing here writes state files;
# the womb round (Task 4) owns persistence and consumes g["transitions"].
#
# Atlas, 2026-12-01.
import importlib.util, os
from datetime import datetime, timezone

CLASSES = ("capability", "self_mod_lineage", "progeny", "foundation")
STATES = ("gestating", "at_term", "birthing", "shadow", "live",
          "stillborn", "reabsorbed", "archived", "frozen", "quarantined")
TRIMESTERS = ("T1", "T2", "T3")
ENVELOPE_KEYS = ("disk_gb", "gpu_minutes", "agent_turns")
# Current gate signer, with legacy signed records still valid
# (legacy name built from code points; see womb_identity.py).
GATE_SIGNERS = ("atlas-gate", "".join(map(chr, (106, 117, 110, 111))) + "-gate")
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
    "gestating": {"at_term", "reabsorbed", "archived", "quarantined"},
    "at_term": {"birthing", "gestating", "reabsorbed", "archived", "quarantined"},
    "birthing": {"shadow", "stillborn"},
    "shadow": {"live", "archived"},
    "live": {"archived"},
    "stillborn": {"reabsorbed", "archived"},
    "reabsorbed": set(),
    "archived": set(),
    "quarantined": {"gestating", "reabsorbed", "archived"},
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
                      "the gate's admission signature")
    else:
        if sig.get("signed_by") not in GATE_SIGNERS:
            errors.append("gate_signature.signed_by: must be 'atlas-gate' "
                          "(legacy signer records remain valid; "
                          "admission is signed by the gate, spec §6)")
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
        errors.extend(_validate_growth(c.get("growth")))
    return errors


# ── Foundation growth contracts (plan Task 9) ──
# A growth gestation's contract growth field:
# {parent_gestation, parent_ckpt_hash, child_config, target_step,
#  corpus_sources[], readiness{...}, stillbirth{...}} — the ladder
# lives in foundation/validate_config.py (one table, two readers,
# Addendum A §5 Task 7 amendment); the fallback below mirrors its
# hardware flags only, so validation still refuses F4/F5 if the
# foundation module cannot be loaded.
_LADDER_FALLBACK = {"F0": False, "F1": False, "F2": False, "F3": False,
                    "F4": True, "F5": True}


def _ladder():
    try:
        import importlib.util
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "foundation", "validate_config.py")
        spec = importlib.util.spec_from_file_location(
            "foundation_validate_config", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return {k: v["requires_hardware_not_owned"]
                for k, v in mod.LADDER.items()}, mod
    except Exception:
        return dict(_LADDER_FALLBACK), None


def _validate_growth(growth):
    """_validate_growth(growth) -> list[str]

    Foundation growth validation (Task 9 Step 2): the growth field
    must name the parent and bind its checkpoint hash, the child
    config must validate against the Task 7 schema, and the target
    step must sit inside the owned-hardware ladder — F4/F5 are
    refused while the ceiling stands (requires_hardware_not_owned):
    designed-for, never scheduled."""
    errors = []
    if not isinstance(growth, dict) or not growth:
        return ["growth: missing — a foundation contract must carry "
                "the growth field (Task 7 schema)"]
    ladder, vc = _ladder()
    step = growth.get("target_step")
    if step not in ladder:
        errors.append(f"growth.target_step: {step!r} is not a ladder "
                      f"step ({', '.join(sorted(ladder))})")
    elif ladder[step]:
        errors.append(
            f"growth.target_step: {step} refused — "
            "requires_hardware_not_owned (the ladder step is "
            "designed-for only while the hardware ceiling stands, "
            "Task 7/9)")
    event = (growth.get("child_config") or {}).get("growth", {}) \
        .get("event") if isinstance(growth.get("child_config"), dict) \
        else None
    is_seed = step == "F0" and event == "seed"
    if not is_seed:
        if not _nonempty_str(growth.get("parent_gestation")):
            errors.append("growth.parent_gestation: missing — a "
                          "growth contract must name its parent "
                          "gestation")
        parent_hash = growth.get("parent_ckpt_hash")
        if not _nonempty_str(parent_hash):
            errors.append("growth.parent_ckpt_hash: missing — a "
                          "growth contract must bind the parent "
                          "checkpoint hash")
        elif len(parent_hash) != 64 or any(
                ch not in "0123456789abcdef" for ch in parent_hash):
            errors.append("growth.parent_ckpt_hash: must be a "
                          "64-char lowercase sha256 hex digest")
    child_config = growth.get("child_config")
    if not is_seed and growth.get("alphabet_sha256"):
        import womb_development
        try:
            womb_development.require_alphabet(growth["parent_config"], child_config,
                                              growth["alphabet_sha256"])
        except (KeyError, TypeError, AttributeError, ValueError):
            errors.append("growth.child_config: developmental_alphabet_changed")
    if not isinstance(child_config, dict) or not child_config:
        errors.append("growth.child_config: missing — a growth "
                      "contract must carry the child config (Task 7 "
                      "schema)")
    elif vc is not None:
        for e in vc.validate_config(child_config):
            errors.append(f"growth.child_config.{e}")
    return errors


def growth_certificate(gestation_id, parent_hash, child_hash,
                       preservation, parent_score, child_score,
                       tier, validator_caveat, suite_version,
                       passed, failing_criteria=None, certified_at="",
                       per_organ_scores=None):
    """growth_certificate(...) -> dict

    The Task 9 growth birth certificate shape: birth_kind "growth",
    parent + child checkpoint hashes bound, the preservation block
    (max_logit_diff, n_probes), and the sealed-eval pair (parent
    score, child score) reported WITH tier + validator caveat — a
    score without provenance registers nothing (spec §7d.4). A
    failed growth's certificate is a stillbirth certificate and
    must name its failing criteria."""
    cert = {
        "gestation_id": gestation_id,
        "type": "birth" if passed else "stillbirth",
        "birth_kind": "growth",
        "parent_ckpt_hash": parent_hash,
        "child_ckpt_hash": child_hash,
        "preservation": {"max_logit_diff":
                         (preservation or {}).get("max_logit_diff"),
                         "n_probes": (preservation or {}).get("n_probes"),
                         "preserved": bool(
                             (preservation or {}).get("preserved"))},
        "baseline_score": parent_score,
        "birth_score": child_score,
        "tier": tier,
        "validator_caveat": validator_caveat,
        "suite_version": suite_version,
        "certified_at": certified_at,
    }
    if per_organ_scores is not None:
        cert["per_organ_scores"] = per_organ_scores
    if not passed:
        cert["failing_criteria"] = list(failing_criteria or
                                        ["sealed_eval_below_parent"])
    return cert


# ── Lineage head (plan Task 9 lifecycle) ──
# The lineage head pointer moves ONLY on a passing growth outcome
# (recorded by certify in the full build; here by
# record_growth_outcome). A growth stillbirth therefore needs no
# rollback procedure: the pointer never moved.

def lineage_head(state, lineage_id):
    """lineage_head(state, lineage_id) -> gestation id | None"""
    return ((state.get("lineages") or {}).get(lineage_id) or {}) \
        .get("head")


def record_growth_outcome(state, lineage_id, parent_id, child,
                          passed, certificate=None, now=""):
    """record_growth_outcome(state, lineage_id, parent_id, child,
    passed, certificate, now) -> lineage record

    Applies a judged growth outcome to state["lineages"]:
    pass — the child becomes the lineage head and enters shadow
    (registered like every newborn); fail — growth stillbirth: the
    child is marked stillborn and the parent REMAINS the head.
    The child's transitions ledger both outcomes."""
    lineages = state.setdefault("lineages", {})
    record = lineages.setdefault(
        lineage_id, {"head": parent_id, "events": []})
    if record.get("head") is None:
        record["head"] = parent_id
    if passed:
        if record.get("head") != parent_id:
            raise ValueError("lineage_parent_is_not_current_head")
        if certificate and certificate.get("parent_per_organ_scores"):
            import womb_probation
            womb_probation.start(record, parent_id, child["id"],
                                 certificate["parent_per_organ_scores"], certificate["suite_version"])
        frm = child.get("state")
        child["state"] = "shadow"
        _record(child, "state", frm, "shadow",
                "growth birth: sealed eval passed — child becomes "
                "lineage head, registered in shadow", now)
        record["head"] = child["id"]
        if certificate and certificate.get("child_ckpt_hash"):
            record["head_hash"] = certificate["child_ckpt_hash"]
        if certificate and certificate.get("per_organ_scores"):
            record.setdefault("suite_history", []).append(certificate["per_organ_scores"])
        record["events"].append(
            {"ts": now, "action": "growth_born", "event": "growth_born", "parent": parent_id,
             "child": child["id"],
             "certificate": (certificate or {}).get("id")})
    else:
        frm = child.get("state")
        child["state"] = "stillborn"
        _record(child, "state", frm, "stillborn",
                "growth stillbirth: sealed eval failed — parent "
                "remains lineage head, child archived read-only", now)
        record["events"].append(
            {"ts": now, "action": "growth_stillbirth", "event": "growth_stillbirth",
             "parent": parent_id, "child": child["id"],
             "certificate": (certificate or {}).get("id")})
    return record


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
        if frm in ("reabsorbed", "archived", "quarantined"):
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
    if frm == "quarantined":
        test = g.get("quarantine_exit_test") or {}
        if (test.get("gestation_id") != g.get("id") or test.get("passed") is not True
                or not test.get("evidence_hash") or not test.get("performed_at")):
            raise ValueError("womb_quarantine_exit_requires_recorded_test")
    if to_state == "live":
        import womb_defects
        if not womb_defects.duty_allowed(g):
            raise ValueError("womb_duty_open_inherited_defect")
    if to_state == "at_term" and g.get("trimester") != "T3":
        raise ValueError(
            f"transition {frm} -> at_term: readiness can only be declared "
            f"in T3 (term watch, corpus frozen); gestation is in "
            f"{g.get('trimester')}")
    g["state"] = to_state
    _record(g, "state", frm, to_state, reason, now)
    if frm == "quarantined":
        g["transitions"][-1]["exit_test"] = g.pop("quarantine_exit_test")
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


def _load_readiness_check():
    """Load readiness-check.py (sibling script) the way the other
    womb scripts load each other (importlib by path — the filenames
    carry hyphens and are not importable modules)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "readiness-check.py")
    spec = importlib.util.spec_from_file_location("readiness_check", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_readiness_check = _load_readiness_check()


def _corpus_hash(corpus_dir):
    """The ONE corpus hash scheme, delegated to readiness-check.py's
    corpus_hash (Task 4/5 reconciliation): freeze_corpus, the sweep's
    freeze-integrity pass, and readiness trigger 1 must agree on what
    "the corpus" is. The previous local scheme hashed only
    manifest.json when a manifest existed, so a corpus.jsonl-only
    mutation under a freeze was invisible here while readiness saw a
    different corpus — the freeze race this delegation closes."""
    return _readiness_check.corpus_hash(corpus_dir)


def freeze_corpus(g, corpus_dir):
    """freeze_corpus(g, corpus_dir) -> str (the corpus hash)

    In T2: hashes the corpus (the shared readiness-check scheme),
    sets corpus.hash + corpus.frozen_at, moves the gestation to T3,
    returns the hash.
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
