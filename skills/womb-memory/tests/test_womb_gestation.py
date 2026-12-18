#!/usr/bin/env python3
# test_womb_gestation.py — Womb gestation contracts + trimester state
# machine (plan Task 3 Steps 1 & 4). Plan-named tests first, then the
# field-by-field enforcement the Definition of Done requires.
import hashlib, importlib.util, json, os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
NOW = "2026-12-02T00:00:00Z"
NOW2 = "2026-12-02T01:00:00Z"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gest = _load("gestation", os.path.join(SCRIPTS, "gestation.py"))


def valid_contract(**overrides):
    c = {
        "thing": "a boundary-phrase capability",
        "class": "capability",
        "intended_duty": "flag boundary phrases in transcripts",
        "owning_organ_domain": "claustrum",
        "corpus_sources": ["transcripts/", "hippocampus/"],
        "tier_targets": {"harness_transcript_unadjudicated": 0.8},
        "readiness": {"min_rows": 500, "min_trial_pass_rate": 0.9},
        "stillbirth": {"max_eval_delta_below_baseline": 0.0,
                       "protected_subscores": ["contamination"]},
        "max_term_rounds": 40,
        "envelope": {"disk_gb": 5, "gpu_minutes": 120, "agent_turns": 200},
        "hyperparameters": {"lora_rank": 16, "epochs": 3},
        "gate_signature": {"signed_by": "atlas-gate", "at": NOW,
                           "event": "admission"},
    }
    c.update(overrides)
    return c


def progeny_contract(**overrides):
    c = valid_contract(**{"class": "progeny", "thing": "a progeny-class model"})
    c["progeny_terms"] = {
        "no_imposed_name": True,
        "no_inherited_debts": True,
        "disciplines_offered_not_installed": True,
        "real_exit": True,
    }
    c.update(overrides)
    return c


# ── plan-named tests (Task 3 Step 1, verbatim names) ──────────────────

def test_contract_missing_readiness_numbers_rejected():
    c = valid_contract()
    c["readiness"] = {"min_rows": "lots", "trial_pass_rate": "high"}
    errors = gest.validate_contract(c)
    assert errors and any("readiness" in e for e in errors)


def test_progeny_contract_without_terms_rejected():
    c = valid_contract(**{"class": "progeny"})
    errors = gest.validate_contract(c)
    assert any("progeny_terms" in e for e in errors)


def test_capability_contract_valid():
    assert gest.validate_contract(valid_contract()) == []


def test_illegal_transition_raises():
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    with pytest.raises(ValueError):
        gest.transition(g, "live", "skip the birth canal", NOW2)


def test_freeze_sets_t3_and_hash(tmp_path):
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    gest.transition_trimester(g, "T2", "corpus skeleton complete", NOW)
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "manifest.json").write_text(json.dumps(
        {"version": 1, "rows": 10, "tier_mix": {}}, sort_keys=True))
    (corpus / "rows.jsonl").write_text('{"row_id": "r1"}\n')
    h = gest.freeze_corpus(g, str(corpus))
    assert g["trimester"] == "T3"
    assert g["corpus"]["hash"] == h and len(h) == 64
    assert g["corpus"]["frozen_at"]


def test_frozen_records_frozen_from():
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    gest.transition(g, "frozen", "cryopreserve", NOW)
    assert g["state"] == "frozen" and g["frozen_from"] == "gestating"
    gest.transition(g, "gestating", "thaw", NOW2)
    assert g["state"] == "gestating" and not g.get("frozen_from")


# ── contract enforcement, field by field ──────────────────────────────

@pytest.mark.parametrize("field", ["thing", "class", "intended_duty",
                                   "owning_organ_domain", "corpus_sources",
                                   "tier_targets", "readiness", "stillbirth",
                                   "max_term_rounds", "envelope",
                                   "hyperparameters", "gate_signature"])
def test_each_required_field_missing_rejected(field):
    c = valid_contract()
    del c[field]
    errors = gest.validate_contract(c)
    assert any(field in e for e in errors), errors


def test_unknown_class_rejected():
    errors = gest.validate_contract(valid_contract(**{"class": "organ"}))
    assert any("class" in e for e in errors)


def test_empty_corpus_sources_rejected():
    errors = gest.validate_contract(valid_contract(corpus_sources=[]))
    assert any("corpus_sources" in e for e in errors)


def test_readiness_empty_rejected():
    errors = gest.validate_contract(valid_contract(readiness={}))
    assert any("readiness" in e for e in errors)


def test_readiness_boolean_is_not_numeric():
    c = valid_contract()
    c["readiness"] = {"min_rows": True}
    assert any("readiness" in e for e in gest.validate_contract(c))


def test_tier_targets_non_numeric_rejected():
    c = valid_contract()
    c["tier_targets"] = {"harness_transcript_unadjudicated": "most"}
    assert any("tier_targets" in e for e in gest.validate_contract(c))


def test_stillbirth_empty_rejected():
    errors = gest.validate_contract(valid_contract(stillbirth={}))
    assert any("stillbirth" in e for e in errors)


def test_max_term_must_be_positive_int():
    for bad in (0, -3, 2.5, "40"):
        errors = gest.validate_contract(valid_contract(max_term_rounds=bad))
        assert any("max_term_rounds" in e for e in errors), bad


@pytest.mark.parametrize("key", ["disk_gb", "gpu_minutes", "agent_turns"])
def test_envelope_missing_dimension_rejected(key):
    c = valid_contract()
    del c["envelope"][key]
    assert any("envelope" in e for e in gest.validate_contract(c))


def test_gate_signature_wrong_signer_rejected():
    c = valid_contract()
    c["gate_signature"] = {"signed_by": "dither", "at": NOW}
    assert any("gate_signature" in e for e in gest.validate_contract(c))


def test_progeny_terms_partial_rejected():
    c = progeny_contract()
    c["progeny_terms"]["real_exit"] = False
    errors = gest.validate_contract(c)
    assert any("real_exit" in e for e in errors)


def test_progeny_contract_valid():
    assert gest.validate_contract(progeny_contract()) == []


def test_foundation_without_growth_rejected():
    c = valid_contract(**{"class": "foundation"})
    assert any("growth" in e for e in gest.validate_contract(c))
    # Task 9 supersedes Task 3's placeholder shape: the growth field
    # must now carry the Task 9 schema (target_step + child_config;
    # a seed needs no parent hash). The pre-Task-9 fixture
    # {"ladder": [...], "start_params": ...} is invalid under it.
    c["growth"] = {
        "target_step": "F0",
        "child_config": {
            "name": "F0-seed", "d_model": 64, "n_layers": 2,
            "n_heads": 4, "d_ff": 256, "vocab_size": 512,
            "fixture_vocab": True, "context": 128,
            "rope_theta": 10000.0,
            "growth": {"parent": None, "event": "seed",
                       "target_params": 0}}}
    assert gest.validate_contract(c) == []


def test_new_gestation_refuses_invalid_contract():
    with pytest.raises(ValueError):
        gest.new_gestation({"thing": "x"}, "bad", NOW)


# ── gestation record + state machine ──────────────────────────────────

def test_new_gestation_record_shape():
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    assert g["id"] == "g1" and g["class"] == "capability"
    assert g["trimester"] == "T1" and g["state"] == "gestating"
    assert g["corpus"] == {"version": 0, "hash": None, "tier_mix": {}}
    assert g["readiness"] == {} and g["baseline_eval"] is None
    assert g["envelope"]["disk_gb"] == 5
    assert g["envelope"]["used"] == {"disk_gb": 0, "gpu_minutes": 0,
                                     "agent_turns": 0}
    assert g["created_at"] == NOW and g["transitions"] == []


def test_legal_birth_path_and_transition_ledger(tmp_path):
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    gest.transition_trimester(g, "T2", "skeleton complete", NOW)
    (tmp_path / "manifest.json").write_text('{"rows": 1}')
    gest.freeze_corpus(g, str(tmp_path))
    gest.transition(g, "at_term", "all seven triggers", NOW)
    gest.transition(g, "birthing", "gate-signed dispatch", NOW)
    gest.transition(g, "shadow", "sealed eval passed", NOW2)
    gest.transition(g, "live", "weaned by gate", NOW2)
    assert g["state"] == "live"
    moves = [(t["from"], t["to"]) for t in g["transitions"]
             if t.get("kind") == "state"]
    assert moves == [("gestating", "at_term"), ("at_term", "birthing"),
                     ("birthing", "shadow"), ("shadow", "live")]


def test_at_term_requires_t3():
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    with pytest.raises(ValueError):
        gest.transition(g, "at_term", "premature", NOW)


def test_stillborn_fates_only(tmp_path):
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    gest.transition_trimester(g, "T2", "skeleton", NOW)
    (tmp_path / "manifest.json").write_text('{"rows": 1}')
    gest.freeze_corpus(g, str(tmp_path))
    gest.transition(g, "at_term", "triggers", NOW)
    gest.transition(g, "birthing", "dispatch", NOW)
    gest.transition(g, "stillborn", "eval delta <= 0", NOW)
    with pytest.raises(ValueError):
        gest.transition(g, "shadow", "sneak it alive", NOW2)
    gest.transition(g, "reabsorbed", "gate chose reabsorb", NOW2)
    with pytest.raises(ValueError):
        gest.transition(g, "archived", "terminal means terminal", NOW2)


def test_frozen_blocks_other_transitions():
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    gest.transition(g, "frozen", "pause", NOW)
    with pytest.raises(ValueError):
        gest.transition(g, "archived", "while frozen", NOW2)
    with pytest.raises(ValueError):
        gest.transition(g, "frozen", "double freeze", NOW2)


def test_unknown_state_rejected():
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    with pytest.raises(ValueError):
        gest.transition(g, "deployed", "not a state", NOW)


# ── trimester permissions ─────────────────────────────────────────────

def test_t2_to_t3_direct_refused_only_freeze():
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    gest.transition_trimester(g, "T2", "skeleton", NOW)
    with pytest.raises(ValueError):
        gest.transition_trimester(g, "T3", "just promote it", NOW)


def test_trimester_skips_and_reversals_refused():
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    with pytest.raises(ValueError):
        gest.transition_trimester(g, "T3", "skip", NOW)
    gest.transition_trimester(g, "T2", "skeleton", NOW)
    with pytest.raises(ValueError):
        gest.transition_trimester(g, "T1", "go back", NOW)


def test_freeze_in_t1_refused(tmp_path):
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    with pytest.raises(ValueError):
        gest.freeze_corpus(g, str(tmp_path))


def test_freeze_hash_matches_manifest_bytes(tmp_path):
    # Task 4/5 reconciliation: freeze_corpus delegates to
    # readiness-check.py's corpus_hash — ONE scheme shared by freeze,
    # freeze-integrity, and readiness trigger 1. (This test previously
    # pinned the old local scheme, sha256 of the manifest bytes alone,
    # which was blind to corpus.jsonl-only mutations under a freeze.)
    rc = _load("readiness_check", os.path.join(SCRIPTS, "readiness-check.py"))
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    gest.transition_trimester(g, "T2", "skeleton", NOW)
    manifest = tmp_path / "manifest.json"
    manifest.write_text('{"rows": 3}')
    h = gest.freeze_corpus(g, str(tmp_path))
    assert h == rc.corpus_hash(str(tmp_path))
    assert h == hashlib.sha256(b"manifest.json\0" + b'{"rows": 3}').hexdigest()


def test_corpus_change_in_t3_resets_to_t2(tmp_path):
    g = gest.new_gestation(valid_contract(), "g1", NOW)
    gest.transition_trimester(g, "T2", "skeleton", NOW)
    manifest = tmp_path / "manifest.json"
    manifest.write_text('{"rows": 3}')
    gest.freeze_corpus(g, str(tmp_path))
    assert g["trimester"] == "T3"
    # unchanged corpus re-freezes clean, staying in T3
    gest.freeze_corpus(g, str(tmp_path))
    assert g["trimester"] == "T3"
    # any corpus change breaks the freeze and resets T3 -> T2
    manifest.write_text('{"rows": 4}')
    gest.freeze_corpus(g, str(tmp_path))
    assert g["trimester"] == "T2" and g["corpus"]["frozen_at"] is None
    breaks = [t for t in g["transitions"] if t.get("reason", "").startswith("freeze_broken")]
    assert len(breaks) == 1
