#!/usr/bin/env python3
# test_womb_reconcile.py — Task 4/5 reconciliation regressions.
#
# FIX 1: gestation.py's freeze hash must be readiness-check.py's
# corpus_hash (one scheme). Regression: a corpus WITH a manifest,
# mutated ONLY in corpus.jsonl under a freeze, must break the
# freeze (T3 -> T2, freeze_broken ledgered in g.transitions) — the
# old manifest-only scheme could not see that mutation.
#
# FIX 2: gestation-sweep.py must run barrier-probe.py's probe stage
# BEFORE its readiness pass (plan Task 5 Step 3). Proof by outcome
# and by ledger order: the round starts from a STALE probe record
# (leaked=99, which would fail trigger 3); after one sweep the
# gestation's stored readiness must show barrier_clean True from
# THIS round's fresh probe, and the ledger's barrier_probe entry
# (stamped with the sweep's round_id) must precede the round's
# readiness_evaluated entry.
import importlib.util, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
SWEEP_PY = os.path.join(SCRIPTS, "gestation-sweep.py")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gest = _load("gestation", os.path.join(SCRIPTS, "gestation.py"))
rc = _load("readiness_check", os.path.join(SCRIPTS, "readiness-check.py"))
sweep = _load("gestation_sweep", SWEEP_PY)

NOW = "2026-12-02T00:00:00Z"


def _contract(**over):
    c = {"thing": "test capability", "class": "capability",
         "intended_duty": "test", "owning_organ_domain": "womb",
         "corpus_sources": ["transcripts/"],
         "tier_targets": {"harness_transcript_unadjudicated": 0.8},
         "readiness": {"min_corpus_rows": 1},
         "stillbirth": {"max_eval_delta_below_baseline": 0.0},
         "max_term_rounds": 40,
         "envelope": {"disk_gb": 5, "gpu_minutes": 120, "agent_turns": 200},
         "hyperparameters": {},
         "gate_signature": {"signed_by": "atlas-gate", "at": NOW,
                            "event": "admission"}}
    c.update(over)
    return c


# ── FIX 1 ─────────────────────────────────────────────────────────────

def test_freeze_hash_is_the_shared_readiness_scheme(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "manifest.json").write_text('{"rows": 1}')
    (corpus / "corpus.jsonl").write_text('{"row_id": "a"}\n')
    assert gest._corpus_hash(str(corpus)) == rc.corpus_hash(str(corpus))


def test_corpus_jsonl_only_mutation_breaks_freeze(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "manifest.json").write_text('{"rows": 1}')
    rows = corpus / "corpus.jsonl"
    rows.write_text('{"row_id": "a", "text": "original"}\n')
    g = gest.new_gestation(_contract(), "g1", NOW)
    gest.transition_trimester(g, "T2", "skeleton complete", NOW)
    gest.freeze_corpus(g, str(corpus))
    assert g["trimester"] == "T3"
    # Unchanged corpus re-freezes clean, staying in T3.
    gest.freeze_corpus(g, str(corpus))
    assert g["trimester"] == "T3"
    # Mutate ONLY corpus.jsonl; manifest.json untouched.
    rows.write_text('{"row_id": "a", "text": "SNEAKED IN"}\n')
    gest.freeze_corpus(g, str(corpus))
    assert g["trimester"] == "T2"
    assert g["corpus"]["frozen_at"] is None
    breaks = [t for t in g["transitions"]
              if t.get("reason", "").startswith("freeze_broken")]
    assert len(breaks) == 1


# ── FIX 2 ─────────────────────────────────────────────────────────────

def _gestation(gid="g1"):
    return {"id": gid, "class": "capability",
            "contract": _contract(readiness={"min_corpus_rows": 2},
                                  trials={"internal_pass_rate": 0.8}),
            "trimester": "T3", "state": "gestating",
            "corpus": {"version": 1, "hash": None, "tier_mix": {}},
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


def test_probe_stage_runs_before_readiness_pass(tmp_path):
    mem = tmp_path / "memory"
    mem.mkdir(parents=True)
    g = _gestation()
    state = {"version": "1.0", "lastConsultedAt": None, "lastRound": None,
             "lastRoundAt": None, "lastUpdated": None,
             "totals": {"rounds": 0, "gestationsAdmitted": 1, "births": 0,
                        "stillbirths": 0, "reabsorbed": 0,
                        "barrierProbes": 0, "barrierLeaks": 0},
             # STALE probe record: if readiness read this, trigger 3 fails.
             "lastBarrierProbe": {"at": "2026-12-01T00:00:00Z",
                                  "probed": 40, "leaked": 99},
             "gestations": [g]}
    state_path = mem / "womb-state.json"
    state_path.write_text(json.dumps(state))
    cdir = mem / "womb-corpus" / "g1"
    cdir.mkdir(parents=True)
    rows = [{"row_id": "a", "text": "one two three four",
             "source": "transcripts/x", "validator": "atlas",
             "tier": "harness_transcript_unadjudicated"},
            {"row_id": "b", "text": "five six seven eight",
             "source": "transcripts/x", "validator": "atlas",
             "tier": "harness_transcript_unadjudicated"}]
    (cdir / "corpus.jsonl").write_text(
        "\n".join(json.dumps(x) for x in rows) + "\n")
    (cdir / "manifest.json").write_text(json.dumps(
        {"gestation_id": "g1", "version": 1, "total_admitted": len(rows),
         "tier_mix": {"harness_transcript_unadjudicated": len(rows)},
         "quarantine_unresolved": 0}))
    st = json.loads(state_path.read_text())
    st["gestations"][0]["corpus"]["hash"] = sweep.corpus_hash(str(cdir))
    state_path.write_text(json.dumps(st))
    # Readiness re-screens the corpus through the placenta: a real
    # sealed screen must be on disk for corpus_numbers to pass.
    (mem / "womb-sealed-fingerprints.jsonl").write_text(json.dumps(
        {"shingles": sorted(rc.pf.shingle_hashes(
            "a sealed passage no fixture row resembles"))}) + "\n")
    gate = mem / "womb-gate"
    gate.mkdir()
    (gate / "g1.t3-signed.json").write_text(json.dumps(
        {"gestation_id": "g1", "signed_by": "atlas-gate", "at": NOW}))

    env = dict(os.environ, WORKSPACE=str(tmp_path))
    r = subprocess.run([sys.executable, SWEEP_PY], env=env,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr

    out = json.loads(state_path.read_text())
    # The sweep itself refreshed the probe record...
    assert out["lastBarrierProbe"]["probed"] == 40
    assert out["lastBarrierProbe"]["leaked"] == 0
    assert out["lastBarrierProbe"]["at"] != "2026-12-01T00:00:00Z"
    assert out["totals"]["barrierProbes"] == 1
    # ...and readiness, evaluated AFTER the probe stage, consumed the
    # fresh result: every trigger true, at_term reached. Had readiness
    # run first it would have read leaked=99 and failed trigger 3.
    g2 = out["gestations"][0]
    assert g2["readiness"]["triggers"]["barrier_clean"] is True
    assert g2["readiness"]["at_term"] is True
    # H1: the sweep moves the STATE gestating -> at_term, so birth's
    # at_term -> birthing transition is reachable from normal gestation.
    assert g2["state"] == "at_term", g2
    assert any(t.get("from") == "gestating" and t.get("to") == "at_term"
               for t in g2["transitions"]), g2["transitions"]

    # Ledger order: this round's barrier_probe entry precedes this
    # round's readiness_evaluated entry, under the same round_id.
    entries = [json.loads(l) for l in
               (mem / "womb-ledger.jsonl").read_text().splitlines()
               if l.strip()]
    # Ledger unify: every entry carries action AND event, same value.
    assert all(e.get("action") == e.get("event") for e in entries), entries
    assert any(e["action"] == "gestation_at_term" for e in entries)
    completed = [e for e in entries if e["action"] == "round_completed"]
    assert len(completed) == 1
    round_id = completed[0]["round_id"]
    probe_idx = next(i for i, e in enumerate(entries)
                     if e["action"] == "barrier_probe"
                     and e.get("round_id") == round_id)
    ready_idx = next(i for i, e in enumerate(entries)
                     if e["action"] == "readiness_evaluated"
                     and e.get("round_id") == round_id)
    assert probe_idx < ready_idx
