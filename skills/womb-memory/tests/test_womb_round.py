#!/usr/bin/env python3
# test_womb_round.py — Womb plan Task 4 tests (Steps 1, 7, 8 verbatim):
# the womb round on empty state, the placenta pass, the seven-trigger
# readiness AND, overdue escalation, the T3 freeze race (Review Focus
# #3), and frozen-gestation conservation (Review Focus #5).
import importlib.util, json, os, subprocess, sys
import random
from datetime import datetime, timezone
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
SWEEP_PY = os.path.join(SCRIPTS, "gestation-sweep.py")
READINESS_PY = os.path.join(SCRIPTS, "readiness-check.py")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sweep = _load("gestation_sweep", SWEEP_PY)
pf = _load("placenta_filter", os.path.join(SCRIPTS, "placenta-filter.py"))


def _contract(**over):
    c = {"thing": "test capability", "class": "capability",
         "intended_duty": "test", "owning_organ_domain": "womb",
         "corpus_sources": ["transcripts/"], "tier_targets": {},
         "readiness": {"min_corpus_rows": 1}, "stillbirth": {},
         "max_term_rounds": 10,
         "envelope": {"disk_gb": 10, "gpu_minutes": 60, "agent_turns": 100},
         "hyperparameters": {}}
    c.update(over)
    return c


def _gestation(gid="g1", trimester="T2", state="gestating", **over):
    g = {"id": gid, "class": "capability", "contract": _contract(),
         "trimester": trimester, "state": state,
         "corpus": {"version": 0, "hash": None, "tier_mix": {}},
         "readiness": {},
         "envelope": {"disk_gb": 10, "gpu_minutes": 60, "agent_turns": 100,
                      "used": {"disk_gb": 0, "gpu_minutes": 0, "agent_turns": 0}},
         "baseline_eval": None, "created_at": "2026-12-01T00:00:00Z",
         "transitions": [], "rounds_seen": 0}
    g.update(over)
    return g


def _state(gestations, admitted=None):
    return {"version": "1.0", "lastConsultedAt": None, "lastRound": None,
            "lastRoundAt": None, "lastUpdated": None,
            "totals": {"rounds": 0,
                       "gestationsAdmitted": len(gestations) if admitted is None else admitted,
                       "births": 0, "stillbirths": 0, "reabsorbed": 0,
                       "barrierProbes": 0, "barrierLeaks": 0},
            "gestations": gestations}


def _workspace(tmp_path, state):
    mem = tmp_path / "memory"
    mem.mkdir(parents=True)
    (mem / "womb-state.json").write_text(json.dumps(state))
    return tmp_path


def _run_sweep(ws):
    env = dict(os.environ, WORKSPACE=str(ws))
    return subprocess.run([sys.executable, SWEEP_PY], env=env,
                          capture_output=True, text=True)


def _read_state(ws):
    return json.loads((ws / "memory" / "womb-state.json").read_text())


def _ledger(ws):
    p = ws / "memory" / "womb-ledger.jsonl"
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def test_round_on_empty_state_conserves(tmp_path):
    ws = _workspace(tmp_path, _state([]))
    r = _run_sweep(ws)
    assert r.returncode == 0, r.stderr
    st = _read_state(ws)
    assert st["lastRound"] is not None
    assert st["lastRound"]["conservation"] == "OK"
    assert st["lastRound"]["admitted"] == 0
    assert st["lastRoundAt"]
    actions = [e["action"] for e in _ledger(ws)]
    assert "round_started" in actions and "round_completed" in actions


def test_placenta_pass_admits_and_ledgers(tmp_path):
    g = _gestation()
    ws = _workspace(tmp_path, _state([g]))
    cdir = ws / "memory" / "womb-corpus" / "g1"
    cdir.mkdir(parents=True)
    sealed_text = "the court held that the statute applies retroactively to pending cases"
    rows = [
        {"row_id": "r1", "text": "alpha beta gamma delta epsilon zeta eta theta",
         "source": "transcripts/x.jsonl", "validator": "atlas",
         "tier": "harness_transcript_unadjudicated"},
        {"row_id": "r2", "text": "some ordinary training sentence here now",
         "source": "transcripts/x.jsonl", "validator": "atlas", "tier": "human_gold"},
        {"row_id": "r3", "text": sealed_text,
         "source": "transcripts/x.jsonl", "validator": "atlas",
         "tier": "harness_transcript_unadjudicated"},
    ]
    from womb_lots import write_lot
    lot = write_lot(ws / "memory" / "womb-lots", rows, source="fixture",
                    contract="g1", expected=len(rows))
    rows = [{**row, "lot_hash": lot["lot_hash"]} for row in rows]
    (cdir / "inbox.jsonl").write_text("\n".join(json.dumps(x) for x in rows) + "\n")
    fp = ws / "memory" / "womb-sealed-fingerprints.jsonl"
    fp.write_text(json.dumps({"shingles": sorted(pf.shingle_hashes(sealed_text))}) + "\n")
    r = _run_sweep(ws)
    assert r.returncode == 0, r.stderr
    corpus = (cdir / "corpus.jsonl").read_text().strip().splitlines()
    assert len(corpus) == 1
    assert json.loads(corpus[0])["row_id"] == "r1"
    decisions = [e for e in _ledger(ws) if e["action"] == "placenta_decision"]
    assert len(decisions) == 3
    by_row = {e["row_id"]: e["decision"] for e in decisions}
    assert by_row == {"r1": "admit", "r2": "quarantine", "r3": "quarantine"}


def test_sealed_index_matches_reference_and_filter_uses_index():
    rng = random.Random(20261206)
    universe = [f"shingle-{i}" for i in range(80)]
    groups = [set(rng.sample(universe, rng.randrange(1, 18))) for _ in range(240)]
    index = pf._SealedIndex(groups)
    row_sets = [set(), *(
        set(rng.sample(universe, rng.randrange(1, 20))) for _ in range(100)
    )]
    for row_hashes in row_sets:
        assert index.similarity(row_hashes) == pf._sealed_similarity(row_hashes, groups)

    row = {"row_id": "indexed", "text": "ordinary words outside sealed set",
           "source": "transcripts/fixture", "validator": "atlas",
           "tier": "harness_transcript_unadjudicated"}
    with patch.object(pf, "_sealed_similarity", side_effect=AssertionError("brute-force path used")):
        decision = pf.filter_rows([row], groups, ["transcripts/"])[0]
    assert decision["decision"] == "admit"


def test_readiness_requires_all_seven(tmp_path):
    g = _gestation(trimester="T3")
    g["contract"] = _contract(
        readiness={"min_corpus_rows": 2},
        tier_targets={"harness_transcript_unadjudicated": 1.0},
        trials={"internal_pass_rate": 0.8})
    g["trials"] = {"measured_by": "trial-verifier-1",
                   "at": "2026-12-01T00:00:00Z",
                   "metrics": {"internal_pass_rate": 0.9}}
    g["midwife"] = {"reader": "verifier-1", "at": "2026-12-01T00:00:00Z",
                    "verdict": "concur", "notes": ""}
    st = _state([g])
    st["lastBarrierProbe"] = {"at": datetime.now(timezone.utc).isoformat(), "probed": 40, "leaked": 0}
    ws = _workspace(tmp_path, st)
    (ws / "memory" / "womb-sealed-fingerprints.jsonl").write_text(
        json.dumps({"shingles": sorted(pf.shingle_hashes(
            "a sealed passage no fixture row resembles"))}) + "\n")
    cdir = ws / "memory" / "womb-corpus" / "g1"
    cdir.mkdir(parents=True)
    rows = [{"row_id": "a", "text": "one two three four", "source": "transcripts/x",
             "validator": "atlas", "tier": "harness_transcript_unadjudicated"},
            {"row_id": "b", "text": "five six seven eight", "source": "transcripts/x",
             "validator": "atlas", "tier": "harness_transcript_unadjudicated"}]
    (cdir / "corpus.jsonl").write_text("\n".join(json.dumps(x) for x in rows) + "\n")
    (cdir / "manifest.json").write_text(json.dumps(
        {"gestation_id": "g1", "version": 1, "total_admitted": len(rows),
         "tier_mix": {"harness_transcript_unadjudicated": len(rows)},
         "quarantine_unresolved": 0}))
    st2 = _read_state(ws)
    st2["gestations"][0]["corpus"]["hash"] = sweep.corpus_hash(str(cdir))
    (ws / "memory" / "womb-state.json").write_text(json.dumps(st2))

    def evaluate():
        env = dict(os.environ, WORKSPACE=str(ws))
        r = subprocess.run([sys.executable, READINESS_PY, "--gestation", "g1",
                            "--state", str(ws / "memory" / "womb-state.json")],
                           env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)

    out = evaluate()  # six of seven: no gate signature yet
    assert out["at_term"] is False
    assert out["triggers"]["gate_signature"] is False
    assert sum(1 for v in out["triggers"].values() if v) == 6
    gate = ws / "memory" / "womb-gate"
    gate.mkdir()
    (gate / "g1.t3-signed.json").write_text(json.dumps(
        {"gestation_id": "g1", "signed_by": "atlas-gate", "at": "2026-12-01T00:00:00Z"}))
    out = evaluate()  # seventh added
    assert out["at_term"] is True
    assert all(out["triggers"].values())


def test_overdue_escalates_not_births(tmp_path):
    g = _gestation(trimester="T1", rounds_seen=5)
    g["contract"] = _contract(max_term_rounds=3)
    ws = _workspace(tmp_path, _state([g]))
    r = _run_sweep(ws)
    assert r.returncode == 0, r.stderr
    g2 = _read_state(ws)["gestations"][0]
    assert g2["overdue"] is True
    assert g2["state"] == "gestating"
    notes = _read_state(ws)["lastRound"]["notes"]
    assert any("OVERDUE" in n and "g1" in n for n in notes)


def test_frozen_corpus_mutation_resets_to_t2(tmp_path):
    g = _gestation(trimester="T3")
    ws = _workspace(tmp_path, _state([g]))
    cdir = ws / "memory" / "womb-corpus" / "g1"
    cdir.mkdir(parents=True)
    (cdir / "corpus.jsonl").write_text(json.dumps(
        {"row_id": "a", "text": "frozen words here", "source": "transcripts/x",
         "validator": "atlas", "tier": "harness_transcript_unadjudicated"}) + "\n")
    st = _read_state(ws)
    st["gestations"][0]["corpus"]["hash"] = sweep.corpus_hash(str(cdir))
    (ws / "memory" / "womb-state.json").write_text(json.dumps(st))
    with open(cdir / "corpus.jsonl", "a") as f:  # flip the corpus after the freeze
        f.write(json.dumps({"row_id": "evil", "text": "sneaked in"}) + "\n")
    r = _run_sweep(ws)
    assert r.returncode == 0, r.stderr
    g2 = _read_state(ws)["gestations"][0]
    assert g2["trimester"] == "T2"
    assert any(e["action"] == "freeze_broken" for e in _ledger(ws))


def test_second_frozen_corpus_mutation_escalates(tmp_path):
    g = _gestation(trimester="T3")
    ws = _workspace(tmp_path, _state([g]))
    cdir = ws / "memory" / "womb-corpus" / "g1"
    cdir.mkdir(parents=True)
    corpus = cdir / "corpus.jsonl"

    def write_corpus(row_id):
        corpus.write_text(json.dumps(
            {"row_id": row_id, "text": f"frozen words {row_id}",
             "source": "transcripts/x", "validator": "atlas",
             "tier": "harness_transcript_unadjudicated"}) + "\n")

    write_corpus("first")
    st = _read_state(ws)
    st["gestations"][0]["corpus"]["hash"] = sweep.corpus_hash(str(cdir))
    (ws / "memory" / "womb-state.json").write_text(json.dumps(st))

    write_corpus("first-break")
    r = _run_sweep(ws)
    assert r.returncode == 0, r.stderr
    assert _read_state(ws)["gestations"][0]["freeze_breaks"] == 1

    st = _read_state(ws)
    st["gestations"][0]["trimester"] = "T3"
    st["gestations"][0]["corpus"]["hash"] = sweep.corpus_hash(str(cdir))
    (ws / "memory" / "womb-state.json").write_text(json.dumps(st))
    write_corpus("second-break")

    r = _run_sweep(ws)
    assert r.returncode == 0, r.stderr
    events = _ledger(ws)
    escalation = [e for e in events if e["action"] == "freeze_break_escalation"]
    assert len(escalation) == 1
    assert escalation[0]["freeze_breaks"] == 2
    assert escalation[0]["owner"] == "cody"
    assert _read_state(ws)["gestations"][0]["freeze_breaks"] == 2


def test_conservation_counts_frozen_once(tmp_path):
    g = _gestation(state="frozen", frozen_from="gestating")
    st = _state([g], admitted=1)
    assert sweep.conservation_balanced(st) is True
    buckets = sweep.conservation_buckets(st)
    assert buckets["still_in_gestation"] == 1
    assert sum(buckets.values()) == 1
    ws = _workspace(tmp_path, st)
    r = _run_sweep(ws)
    assert r.returncode == 0, r.stderr
    last = _read_state(ws)["lastRound"]
    assert last["still_in_gestation"] == 1
    assert last["born"] == 0 and last["archived"] == 0
    assert last["conservation"] == "OK"


def test_quarantined_bucket_is_required_by_sweep_and_heartbeat(tmp_path):
    st = _state([_gestation(state="quarantined")], admitted=1)
    ws = _workspace(tmp_path, st)

    r = _run_sweep(ws)

    assert r.returncode == 0, r.stderr
    state = _read_state(ws)
    assert state["lastRound"]["quarantined"] == 1
    assert state["lastRound"]["conservation"] == "OK"

    del state["lastRound"]["quarantined"]
    assert not sweep.womb_conservation.heartbeat(state)
