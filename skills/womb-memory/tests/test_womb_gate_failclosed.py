#!/usr/bin/env python3
# test_womb_gate_failclosed.py — perfection round 2, crew B (finding 3):
# womb gates must not read vacuous evidence as term/admission.
#   * empty corpus + {} gate signature + midwife dissent + flat
#     self-reported trial numbers must NOT read at_term (each alone
#     also blocks, against an otherwise-valid gestation);
#   * placenta fails closed without sealed fingerprints;
#   * tier="" (or missing/blank) never admits;
#   * "human:anyone" is forgeable — human tiers need an explicit
#     allowlist/config naming the attestor, else fail closed.
import copy
import importlib.util
import json
import os
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
NOW = "2026-12-01T00:00:00Z"
TIER = "harness_transcript_unadjudicated"


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SCRIPTS, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pf = _load("placenta_filter", "placenta-filter.py")
rc = _load("readiness_check", "readiness-check.py")

FP = [pf.shingle_hashes("a sealed passage that no fixture row resembles at all")]
PREFIXES = ["transcripts/"]


def _row(**over):
    row = {"row_id": "r1", "text": "ordinary training sentence here now",
           "source": "transcripts/x.jsonl", "validator": "atlas", "tier": TIER}
    row.update(over)
    return row


# ── Placenta: fingerprints / tier / human allowlist ─────────────────

def test_placenta_fails_closed_without_fingerprints():
    for fingerprints in ([], [set()], set(), None):
        d = pf.filter_rows([_row()], fingerprints, PREFIXES)[0]
        assert d["decision"] == "quarantine", (fingerprints, d)
        assert d["reason"] == "sealed_fingerprints_missing", d
    # One empty group among real ones is still an incomplete screen.
    d = pf.filter_rows([_row()], FP + [set()], PREFIXES)[0]
    assert d["decision"] == "quarantine" and \
        d["reason"] == "sealed_fingerprints_missing", d
    # With a real screen the same row admits (control).
    d = pf.filter_rows([_row()], FP, PREFIXES)[0]
    assert d["decision"] == "admit", d


def test_placenta_unstated_tier_never_admits():
    for tier in ("", "   ", None):
        d = pf.filter_rows([_row(tier=tier)], FP, PREFIXES)[0]
        assert d["decision"] == "refuse", (tier, d)
        assert d["reason"] == "tier_unstated", d
    row = _row()
    del row["tier"]
    d = pf.filter_rows([row], FP, PREFIXES)[0]
    assert d["decision"] == "refuse" and d["reason"] == "tier_unstated", d


def test_placenta_human_anyone_forgeable_without_allowlist():
    for validator in ("human:anyone", "human:dither", "human", "human/anyone"):
        d = pf.filter_rows([_row(validator=validator, tier="human_gold")],
                           FP, PREFIXES, human_allowlist=[])[0]
        assert d["decision"] == "quarantine", (validator, d)
        assert d["reason"] == "human_attestor_not_allowlisted", d
    # No allowlist configured at all (and no owner config in env).
    d = pf.filter_rows([_row(validator="human:anyone", tier="human_gold")],
                       FP, PREFIXES)[0]
    assert d["decision"] == "quarantine", d


def test_placenta_human_tier_admits_only_allowlisted_attestor():
    d = pf.filter_rows([_row(validator="human:dither", tier="human_gold")],
                       FP, PREFIXES, human_allowlist=["dither"])[0]
    assert d["decision"] == "admit" and d["tier"] == "human_gold", d
    # Allowlist naming someone else does not cover this attestor.
    d = pf.filter_rows([_row(validator="human:anyone", tier="human_gold")],
                       FP, PREFIXES, human_allowlist=["dither"])[0]
    assert d["decision"] == "quarantine", d
    # Bare "human" names nobody, so no allowlist can cover it.
    d = pf.filter_rows([_row(validator="human", tier="human_gold")],
                       FP, PREFIXES, human_allowlist=["human"])[0]
    assert d["decision"] == "quarantine", d
    # Non-human tiers are unaffected by the absence of an allowlist.
    d = pf.filter_rows([_row()], FP, PREFIXES, human_allowlist=[])[0]
    assert d["decision"] == "admit", d


def test_placenta_human_allowlist_from_owner_config(tmp_path, monkeypatch):
    row = _row(validator="human:dither", tier="human_gold")
    monkeypatch.setenv("WOMB_HUMAN_ALLOWLIST", "dither, reviewer-2")
    assert pf.filter_rows([row], FP, PREFIXES)[0]["decision"] == "admit"
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST")
    config = tmp_path / "allowlist.json"
    config.write_text(json.dumps({"human_attestors": ["human:dither"]}))
    monkeypatch.setenv("WOMB_HUMAN_ALLOWLIST_FILE", str(config))
    assert pf.filter_rows([row], FP, PREFIXES)[0]["decision"] == "admit"
    # Configured but unreadable/invalid config fails closed.
    config.write_text("{not json and not names either: [")
    monkeypatch.setenv("WOMB_HUMAN_ALLOWLIST_FILE", str(tmp_path / "missing.json"))
    assert pf.filter_rows([row], FP, PREFIXES)[0]["decision"] == "quarantine"


def test_placenta_no_source_prefixes_fails_closed():
    for prefixes in ([], None):
        d = pf.filter_rows([_row()], FP, prefixes)[0]
        assert d["decision"] == "refuse", (prefixes, d)
        assert d["reason"] == "feedstock_contract_sources_missing", d


# ── Readiness: vacuous evidence must not read at_term ───────────────

def _valid_gestation(tmp_path):
    """An otherwise-valid T3 gestation: every trigger true. Mutations
    of this fixture isolate each vacuous-evidence hole."""
    mem = tmp_path / "memory"
    cdir = mem / "womb-corpus" / "g1"
    cdir.mkdir(parents=True)
    rows = [{"row_id": "a", "text": "one two three four",
             "source": "transcripts/x", "validator": "atlas", "tier": TIER},
            {"row_id": "b", "text": "five six seven eight",
             "source": "transcripts/x", "validator": "atlas", "tier": TIER}]
    (cdir / "corpus.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n")
    (cdir / "manifest.json").write_text(json.dumps(
        {"gestation_id": "g1", "version": 1, "total_admitted": len(rows),
         "tier_mix": {TIER: len(rows)}, "quarantine_unresolved": 0}))
    # The placenta re-screen at readiness needs a real sealed screen
    # on disk; without it corpus_numbers correctly fails closed.
    (mem / "womb-sealed-fingerprints.jsonl").write_text(
        json.dumps({"shingles": sorted(FP[0])}) + "\n")
    gate = mem / "womb-gate"
    gate.mkdir(parents=True)
    (gate / "g1.t3-signed.json").write_text(json.dumps(
        {"gestation_id": "g1", "signed_by": "atlas-gate", "at": NOW}))
    g = {"id": "g1", "class": "capability", "trimester": "T3",
         "state": "gestating",
         "contract": {"thing": "test", "class": "capability",
                      "intended_duty": "test", "owning_organ_domain": "womb",
                      "corpus_sources": ["transcripts/"],
                      "tier_targets": {TIER: 1.0},
                      "readiness": {"min_corpus_rows": 2},
                      "trials": {"internal_pass_rate": 0.8},
                      "stillbirth": {}, "max_term_rounds": 10,
                      "envelope": {"disk_gb": 10, "gpu_minutes": 60,
                                   "agent_turns": 100},
                      "hyperparameters": {}},
         "corpus": {"version": 1, "hash": rc.corpus_hash(str(cdir)),
                    "tier_mix": {TIER: len(rows)}},
         "readiness": {},
         "envelope": {"disk_gb": 10, "gpu_minutes": 60, "agent_turns": 100,
                      "used": {"disk_gb": 0, "gpu_minutes": 0,
                               "agent_turns": 0}},
         "trials": {"measured_by": "trial-verifier-1", "at": NOW,
                    "metrics": {"internal_pass_rate": 0.9}},
         "midwife": {"reader": "verifier-1", "at": NOW,
                     "verdict": "concur", "notes": ""},
         "baseline_eval": None, "created_at": NOW,
         "transitions": [], "rounds_seen": 0}
    state = {"gestations": [g],
             "lastBarrierProbe": {"at": datetime.now(timezone.utc).isoformat(),
                                  "probed": 40, "leaked": 0}}
    return mem, g, state


def _evaluate(mem, g, state):
    return rc.evaluate_gestation(g, state, str(mem))


def test_valid_gestation_reads_at_term_control(tmp_path):
    mem, g, state = _valid_gestation(tmp_path)
    out = _evaluate(mem, g, state)
    assert out["at_term"] is True and all(out["triggers"].values()), out


def test_empty_corpus_never_at_term(tmp_path):
    mem, g, state = _valid_gestation(tmp_path)
    cdir = mem / "womb-corpus" / "g1"
    (cdir / "corpus.jsonl").write_text("")
    (cdir / "manifest.json").write_text(json.dumps(
        {"gestation_id": "g1", "version": 1, "total_admitted": 0,
         "tier_mix": {}, "quarantine_unresolved": 0}))
    g = copy.deepcopy(g)
    g["corpus"]["hash"] = rc.corpus_hash(str(cdir))  # hash honestly matches
    out = _evaluate(mem, g, state)
    assert out["at_term"] is False, out
    assert out["triggers"]["corpus_frozen"] is False, out
    assert out["triggers"]["corpus_numbers"] is False, out


def test_empty_gate_signature_never_at_term(tmp_path):
    mem, g, state = _valid_gestation(tmp_path)
    (mem / "womb-gate" / "g1.t3-signed.json").write_text("{}")
    out = _evaluate(mem, g, state)
    assert out["at_term"] is False, out
    assert out["triggers"]["gate_signature"] is False, out
    # Wrong signer / wrong gestation / no timestamp also sign nothing.
    for rec in ({"gestation_id": "g1", "signed_by": "anyone", "at": NOW},
                {"gestation_id": "other", "signed_by": "atlas-gate", "at": NOW},
                {"gestation_id": "g1", "signed_by": "atlas-gate"}):
        (mem / "womb-gate" / "g1.t3-signed.json").write_text(json.dumps(rec))
        out = _evaluate(mem, g, state)
        assert out["triggers"]["gate_signature"] is False, (rec, out)
        assert out["at_term"] is False, (rec, out)


def test_midwife_dissent_blocks_term(tmp_path):
    mem, g, state = _valid_gestation(tmp_path)
    g = copy.deepcopy(g)
    g["midwife"]["verdict"] = "dissent"
    out = _evaluate(mem, g, state)
    assert out["at_term"] is False, out
    assert out["triggers"]["midwife_read"] is False, out


def test_self_reported_trial_never_at_term(tmp_path):
    mem, g, state = _valid_gestation(tmp_path)
    for trials in ({"internal_pass_rate": 0.9},          # flat self-report
                   {"measured_by": "atlas", "at": NOW,    # the Womb itself
                    "metrics": {"internal_pass_rate": 0.9}},
                   {"measured_by": "atlas-gate", "at": NOW,
                    "metrics": {"internal_pass_rate": 0.9}},
                   {"measured_by": "".join(map(chr, (106, 117, 110, 111))), "at": NOW,  # legacy author
                    "metrics": {"internal_pass_rate": 0.9}},
                   {"metrics": {"internal_pass_rate": 0.9}}):  # anonymous
        g2 = copy.deepcopy(g)
        g2["trials"] = trials
        out = _evaluate(mem, g2, state)
        assert out["triggers"]["trials_met"] is False, (trials, out)
        assert out["at_term"] is False, (trials, out)


def test_audit_probe_combination_never_at_term(tmp_path):
    # Finding 3 verbatim: empty corpus + {} signature + dissent +
    # self-reported trial read at_term True. It must not.
    mem, g, state = _valid_gestation(tmp_path)
    cdir = mem / "womb-corpus" / "g1"
    (cdir / "corpus.jsonl").write_text("")
    (cdir / "manifest.json").write_text("{}")
    (mem / "womb-gate" / "g1.t3-signed.json").write_text("{}")
    g = copy.deepcopy(g)
    g["corpus"]["hash"] = rc.corpus_hash(str(cdir))
    g["contract"]["readiness"] = {}
    g["contract"]["tier_targets"] = {}
    g["midwife"]["verdict"] = "dissent"
    g["trials"] = {"internal_pass_rate": 0.9}
    out = _evaluate(mem, g, state)
    assert out["at_term"] is False, out
    for trigger in ("corpus_frozen", "corpus_numbers", "trials_met",
                    "midwife_read", "gate_signature"):
        assert out["triggers"][trigger] is False, (trigger, out)


def test_vacuous_contract_numbers_never_at_term(tmp_path):
    mem, g, state = _valid_gestation(tmp_path)
    for mutate in (
            lambda c: c["readiness"].update(min_corpus_rows=0),
            lambda c: c.update(readiness={}),
            lambda c: c.update(tier_targets={}),
            lambda c: c.update(tier_targets={"": 1.0}),
            lambda c: c.update(trials={"internal_pass_rate": 0})):
        g2 = copy.deepcopy(g)
        mutate(g2["contract"])
        out = _evaluate(mem, g2, state)
        assert out["at_term"] is False, out


def test_unlabelled_corpus_row_blocks_numbers(tmp_path):
    mem, g, state = _valid_gestation(tmp_path)
    cdir = mem / "womb-corpus" / "g1"
    rows = [json.loads(line) for line in
            (cdir / "corpus.jsonl").read_text().splitlines()]
    rows[0]["tier"] = ""
    (cdir / "corpus.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n")
    g = copy.deepcopy(g)
    g["corpus"]["hash"] = rc.corpus_hash(str(cdir))
    out = _evaluate(mem, g, state)
    assert out["triggers"]["corpus_numbers"] is False, out
    assert out["at_term"] is False, out


def test_unrecorded_envelope_use_is_not_zero_use(tmp_path):
    mem, g, state = _valid_gestation(tmp_path)
    g = copy.deepcopy(g)
    del g["envelope"]["used"]
    out = _evaluate(mem, g, state)
    assert out["triggers"]["envelope_healthy"] is False, out
    assert out["at_term"] is False, out
