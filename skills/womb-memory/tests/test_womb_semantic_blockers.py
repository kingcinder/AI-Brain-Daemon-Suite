#!/usr/bin/env python3
# test_womb_semantic_blockers.py — Crew E2 semantic blockers:
#  1. birth re-evaluates readiness fresh (stored at_term never trusted,
#     divergence/staleness/dissent/quarantine refuse); sweep transitions
#     gestating -> at_term and regresses at_term -> gestating.
#  2. readiness re-screens every corpus row through the placenta.
#  3. human-attestor allowlist config home is wired through production
#     callers and its hash recorded.
#  4. transient sealed-screen absence defers rows (inbox retained, no
#     quarantine, no version bump) instead of poisoning gestation.
import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
sys.path.insert(0, SCRIPTS)

TIER = "ai_adjudicated_candidate_not_human_gold"
NOW = "2026-12-01T00:00:00Z"


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SCRIPTS, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pf = _load("placenta_filter", "placenta-filter.py")
rc = _load("readiness_check", "readiness-check.py")
bp = _load("barrier_probe", "barrier-probe.py")
cons = _load("consolidate", "consolidate.py")
import womb_admission as admission
from womb_lots import write_lot


def _sealed(mem):
    (mem / "womb-sealed-fingerprints.jsonl").write_text(json.dumps(
        {"shingles": sorted(pf.shingle_hashes(
            "a sealed passage no fixture row resembles at all"))}) + "\n")


def _row(rid="r1", **over):
    row = {"row_id": rid, "text": f"fixture training row {rid} words here",
           "source": "transcripts/x", "validator": "juno", "tier": TIER}
    row.update(over)
    return row


def _gestation(gid="g1", trimester="T3", state="gestating", rows=None,
               tier=TIER):
    rows = rows if rows is not None else [_row("a"), _row("b")]
    return {"id": gid, "class": "capability", "trimester": trimester,
            "state": state,
            "contract": {"thing": "t", "class": "capability",
                         "intended_duty": "t", "owning_organ_domain": "womb",
                         "corpus_sources": ["transcripts/"],
                         "tier_targets": {tier: 1.0},
                         "readiness": {"min_corpus_rows": len(rows)},
                         "trials": {"internal_pass_rate": 0.8},
                         "stillbirth": {}, "max_term_rounds": 10,
                         "envelope": {"disk_gb": 10, "gpu_minutes": 60,
                                      "agent_turns": 100},
                         "hyperparameters": {}},
            "corpus": {"version": 1, "hash": None, "tier_mix": {tier: len(rows)}},
            "readiness": {},
            "envelope": {"disk_gb": 10, "gpu_minutes": 60, "agent_turns": 100,
                         "used": {"disk_gb": 0, "gpu_minutes": 0,
                                  "agent_turns": 0}},
            "trials": {"measured_by": "trial-verifier-1", "at": NOW,
                       "metrics": {"internal_pass_rate": 0.9}},
            "midwife": {"reader": "verifier-1", "at": NOW,
                        "verdict": "concur", "notes": ""},
            "baseline_eval": None, "created_at": NOW,
            "transitions": [], "rounds_seen": 0}, rows


def _workspace(tmp_path, g, rows, *, sealed=True, gate=True):
    mem = tmp_path / "memory"
    cdir = mem / "womb-corpus" / g["id"]
    cdir.mkdir(parents=True)
    (cdir / "corpus.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows))
    tier_mix = {}
    for r in rows:
        tier_mix[r["tier"]] = tier_mix.get(r["tier"], 0) + 1
    (cdir / "manifest.json").write_text(json.dumps(
        {"gestation_id": g["id"], "version": 1, "total_admitted": len(rows),
         "tier_mix": tier_mix, "quarantine_unresolved": 0}))
    g["corpus"]["hash"] = rc.corpus_hash(str(cdir))
    if sealed:
        _sealed(mem)
    if gate:
        (mem / "womb-gate").mkdir(parents=True, exist_ok=True)
        (mem / "womb-gate" / f"{g['id']}.t3-signed.json").write_text(
            json.dumps({"gestation_id": g["id"], "signed_by": "juno-gate",
                        "at": NOW}))
    state = {"version": "1.0", "lastRound": None,
             "lastBarrierProbe": {
                 "at": datetime.now(timezone.utc).isoformat(),
                 "probed": 40, "leaked": 0},
             "totals": {"rounds": 0, "gestationsAdmitted": 1, "births": 0,
                        "stillbirths": 0, "reabsorbed": 0,
                        "barrierProbes": 0, "barrierLeaks": 0},
             "gestations": [g]}
    (mem / "womb-state.json").write_text(json.dumps(state))
    return tmp_path, mem, state


def _run_sweep(ws):
    env = dict(os.environ, WORKSPACE=str(ws))
    env.pop("WOMB_HUMAN_ALLOWLIST", None)
    env.pop("WOMB_HUMAN_ALLOWLIST_FILE", None)
    r = subprocess.run([sys.executable,
                        os.path.join(SCRIPTS, "gestation-sweep.py")],
                       env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads((ws / "memory" / "womb-state.json").read_text())


def _ledger(mem):
    p = mem / "womb-ledger.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] \
        if p.exists() else []


# ── 1. Sweep transitions both ways ───────────────────────────────────

def test_sweep_transitions_gestating_to_at_term_and_regresses(tmp_path,
                                                              monkeypatch):
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST", raising=False)
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST_FILE", raising=False)
    g, rows = _gestation()
    ws, mem, _ = _workspace(tmp_path, g, rows)
    st = _run_sweep(ws)
    g1 = st["gestations"][0]
    assert g1["readiness"]["at_term"] is True, g1["readiness"]
    assert g1["state"] == "at_term", g1["state"]
    assert g1["readiness"]["corpus_hash"] == g1["corpus"]["hash"]
    assert g1["readiness"]["placenta_rescreen"]["all_admit"] is True
    # Midwife dissent after reaching term regresses the state.
    st["gestations"][0]["midwife"]["verdict"] = "dissent"
    (mem / "womb-state.json").write_text(json.dumps(st))
    st = _run_sweep(ws)
    g1 = st["gestations"][0]
    assert g1["readiness"]["at_term"] is False
    assert g1["state"] == "gestating", g1["state"]
    actions = [e["action"] for e in _ledger(mem)]
    assert "gestation_state_transition" in actions


# ── 2. Readiness placenta re-screen ──────────────────────────────────

def test_readiness_rescreens_corpus_rows(tmp_path, monkeypatch):
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST", raising=False)
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST_FILE", raising=False)
    # Human-tier row with a forgeable attestor smuggled into the corpus:
    # manifest reconciles, provenance stated — re-screen must refuse.
    rows = [_row("a"), _row("b", tier="human_gold",
                            validator="human:anyone")]
    g, _ = _gestation(rows=rows, tier=TIER)
    g["contract"]["tier_targets"] = {TIER: 1, "human_gold": 1}
    ws, mem, state = _workspace(tmp_path, g, rows)
    out = rc.evaluate_gestation(g, state, str(mem))
    assert out["triggers"]["corpus_numbers"] is False, out
    assert out["at_term"] is False
    assert out["placenta_rescreen"]["non_admit"] == [
        {"row_id": "b", "decision": "quarantine",
         "reason": "human_attestor_not_allowlisted"}]
    # No sealed screen at all: also not at term (fail closed).
    (mem / "womb-sealed-fingerprints.jsonl").unlink()
    out = rc.evaluate_gestation(g, state, str(mem))
    assert out["placenta_rescreen"]["sealed_fingerprints_available"] is False
    assert out["triggers"]["corpus_numbers"] is False


def test_readiness_rescreen_admits_allowlisted_human_via_config_home(
        tmp_path, monkeypatch):
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST", raising=False)
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST_FILE", raising=False)
    rows = [_row("a", tier="human_gold", validator="human:cody"),
            _row("b", tier="human_gold", validator="human:cody")]
    g, _ = _gestation(rows=rows, tier="human_gold")
    ws, mem, state = _workspace(tmp_path, g, rows)
    out = rc.evaluate_gestation(g, state, str(mem))
    assert out["at_term"] is False  # no allowlist configured anywhere
    (mem / "womb-human-allowlist.json").write_text(
        json.dumps({"human_attestors": ["cody"]}))
    out = rc.evaluate_gestation(g, state, str(mem))
    assert out["at_term"] is True, out
    ident = out["placenta_rescreen"]["human_allowlist"]
    assert ident["count"] == 1 and "config_home" in ident["source"]
    assert ident["sha256"] == pf.human_allowlist_hash({"cody"})


# ── 1. Birth fresh re-evaluation / divergence ────────────────────────

def _birth_fixture(tmp_path, monkeypatch):
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST", raising=False)
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST_FILE", raising=False)
    g, rows = _gestation(state="at_term")
    ws, mem, state = _workspace(tmp_path, g, rows)
    g["readiness"] = rc.evaluate_gestation(g, state, str(mem),
                                           round_id="round_test")
    assert g["readiness"]["at_term"] is True, g["readiness"]
    (mem / "womb-state.json").write_text(json.dumps(state))
    (mem / "womb-gate" / "g1.birth-signed.json").write_text(json.dumps(
        {"gestation_id": "g1", "signed_by": "juno-gate", "at": NOW,
         "readiness_round": "round_test"}))
    return ws, mem, state


def _run_birth(ws):
    env = dict(os.environ, WORKSPACE=str(ws), WOMB_CODYPX_EXEC="/bin/false")
    env.pop("WOMB_HUMAN_ALLOWLIST", None)
    env.pop("WOMB_HUMAN_ALLOWLIST_FILE", None)
    return subprocess.run(["bash", os.path.join(SCRIPTS, "birth-run.sh"), "g1"],
                          env=env, capture_output=True, text=True)


def test_birth_reverifies_fresh_and_refuses_dissent_divergence(
        tmp_path, monkeypatch):
    ws, mem, state = _birth_fixture(tmp_path, monkeypatch)
    # Control: genuinely at term -> passes refusal stage, fails
    # pre-flight (routes down) with exit 2, not exit 3.
    r = _run_birth(ws)
    assert r.returncode == 2, r.stderr
    # Dissent recorded after stored readiness: fresh evaluation must
    # refuse despite stored at_term=true.
    state["gestations"][0]["midwife"]["verdict"] = "dissent"
    (mem / "womb-state.json").write_text(json.dumps(state))
    r = _run_birth(ws)
    assert r.returncode == 3, r.stderr
    assert "readiness_diverged" in r.stderr and "dissent" in r.stderr
    assert any(e.get("event") == "birth_refused"
               and e.get("reason") == "readiness_diverged"
               for e in _ledger(mem))


def test_birth_refuses_quarantine_and_stale_and_allowlist_divergence(
        tmp_path, monkeypatch):
    ws, mem, state = _birth_fixture(tmp_path, monkeypatch)
    cdir = mem / "womb-corpus" / "g1"
    (cdir / "quarantine.jsonl").write_text(json.dumps(_row("q")) + "\n")
    r = _run_birth(ws)
    assert r.returncode == 3 and "readiness_diverged" in r.stderr, r.stderr
    (cdir / "quarantine.jsonl").unlink()
    # Stale stored evaluation.
    state["gestations"][0]["readiness"]["evaluated_at"] = (
        datetime.now(timezone.utc) - timedelta(days=3)).strftime(
            "%Y-%m-%dT%H:%M:%SZ")
    (mem / "womb-state.json").write_text(json.dumps(state))
    r = _run_birth(ws)
    assert r.returncode == 3 and "stale" in r.stderr, r.stderr
    # Allowlist swapped after readiness was stored.
    state["gestations"][0]["readiness"] = rc.evaluate_gestation(
        state["gestations"][0], state, str(mem), round_id="round_test")
    (mem / "womb-state.json").write_text(json.dumps(state))
    (mem / "womb-human-allowlist.json").write_text('["someone-else"]')
    r = _run_birth(ws)
    assert r.returncode == 3 and "allowlist changed" in r.stderr, r.stderr


def test_birth_refuses_gestating_state_even_if_stored_at_term(
        tmp_path, monkeypatch):
    ws, mem, state = _birth_fixture(tmp_path, monkeypatch)
    state["gestations"][0]["state"] = "gestating"
    (mem / "womb-state.json").write_text(json.dumps(state))
    r = _run_birth(ws)
    assert r.returncode == 3
    assert "gestation_not_at_term_state" in r.stderr


# ── 4. Transient screen absence defers ───────────────────────────────

def test_sweep_defers_inbox_without_screen_then_admits(tmp_path,
                                                       monkeypatch):
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST", raising=False)
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST_FILE", raising=False)
    g, _ = _gestation(trimester="T2", state="gestating")
    g["corpus"] = {"version": 3, "hash": None, "tier_mix": {}}
    ws, mem, state = _workspace(tmp_path, g, [], sealed=False)
    cdir = mem / "womb-corpus" / "g1"
    (cdir / "corpus.jsonl").unlink()
    (cdir / "manifest.json").unlink()
    rows = [_row("r1"), _row("r2")]
    lot = write_lot(mem / "womb-lots", rows, source="fixture",
                    contract="g1", expected=len(rows))
    rows = [{**r, "lot_hash": lot["lot_hash"]} for r in rows]
    (cdir / "inbox.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows))
    st = _run_sweep(ws)
    g1 = st["gestations"][0]
    # Retained, not quarantined; version untouched; no corpus rows.
    assert len((cdir / "inbox.jsonl").read_text().splitlines()) == 2
    assert not (cdir / "quarantine.jsonl").exists() or \
        (cdir / "quarantine.jsonl").read_text() == ""
    assert g1["corpus"]["version"] == 3
    actions = [e["action"] for e in _ledger(mem)]
    assert actions.count("placenta_deferred") == 2
    assert "placenta_decision" not in actions
    # Screen restored: next round admits, bumps exactly once.
    _sealed(mem)
    st = _run_sweep(ws)
    g1 = st["gestations"][0]
    assert g1["corpus"]["version"] == 4
    assert len((cdir / "corpus.jsonl").read_text().splitlines()) == 2
    assert (cdir / "inbox.jsonl").read_text() == ""
    manifest = json.loads((cdir / "manifest.json").read_text())
    assert manifest["human_allowlist"]["sha256"] == \
        pf.human_allowlist_hash(set())


def test_consolidate_defers_without_screen(tmp_path, monkeypatch):
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST", raising=False)
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST_FILE", raising=False)
    mem = tmp_path / "memory"
    mem.mkdir(parents=True)
    (mem / "womb-state.json").write_text(json.dumps(
        {"gestations": [], "totals": {"gestationsAdmitted": 0}}))
    corpus_root = str(mem / "womb-corpus")
    exp = mem / "womb-corpus" / "experience"
    exp.mkdir(parents=True)
    row = {"row_id": "exp-1", "text": "lived experience row words here",
           "source": "hippocampus-memory:x", "validator": "hippocampus-memory",
           "tier": "harness_transcript_unadjudicated"}
    lot = write_lot(mem / "womb-lots", [row], source="fixture",
                    contract="factory-experience", expected=1)
    (exp / "inbox.jsonl").write_text(
        json.dumps({**row, "lot_hash": lot["lot_hash"]}) + "\n")
    result = cons.consolidate(str(mem / "womb-state.json"), corpus_root,
                              "2026-12-02T03:00:00Z")
    assert result["deferred_rows"] >= 1, result
    assert result["corpus_version"] == ""
    assert "exp-1" in (exp / "inbox.jsonl").read_text()
    assert not (exp / "v1").exists()
    assert result["human_allowlist"]["count"] == 0


def test_admission_defers_without_screen_and_records_allowlist(
        tmp_path, monkeypatch):
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST", raising=False)
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST_FILE", raising=False)
    contract = {"thing": "t", "class": "capability", "intended_duty": "t",
                "owning_organ_domain": "womb",
                "tier_targets": {"human_gold": 1.0},
                "corpus_sources": ["fixture:"],
                "readiness": {"min_corpus_rows": 1},
                "stillbirth": {"delta": "<=0"},
                "max_term_rounds": 10, "hyperparameters": {},
                "envelope": {"disk_gb": 1, "gpu_minutes": 15,
                             "agent_turns": 10},
                "gate_signature": {"signed_by": "juno-gate", "at": NOW}}
    row = {"row_id": "h1", "text": "human adjudicated lesson words here",
           "source": "fixture:lesson", "validator": "human:cody",
           "tier": "human_gold"}
    lot = write_lot(tmp_path / "womb-lots", [row], source="fixture",
                    contract="member", expected=1)
    # No sealed screen: counsel defers (named), does not quarantine-judge.
    report = admission.counsel(tmp_path, "member", contract,
                               [lot["lot_hash"]], "fixture-verifier")
    assert report["verdict"] == "refuse"
    assert any("admission_screen_deferred" in f or
               "admission_screen_unavailable" in f
               for f in report["findings"]), report["findings"]
    # Screen + config-home allowlist: human tier admits, hash recorded.
    _sealed(tmp_path)
    (tmp_path / "womb-human-allowlist.json").write_text('["cody"]')
    report = admission.counsel(tmp_path, "member", contract,
                               [lot["lot_hash"]], "fixture-verifier")
    assert report["verdict"] == "admit", report["findings"]
    assert report["human_allowlist"]["sha256"] == \
        pf.human_allowlist_hash({"cody"})
    assert "config_home" in report["human_allowlist"]["source"]


# ── 3. Barrier probe records allowlist identity ──────────────────────

def test_barrier_probe_records_allowlist_identity(tmp_path, monkeypatch):
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST", raising=False)
    monkeypatch.delenv("WOMB_HUMAN_ALLOWLIST_FILE", raising=False)
    mem = tmp_path / "memory"
    mem.mkdir(parents=True)
    (mem / "womb-human-allowlist.json").write_text('["cody"]')
    state_path = mem / "womb-state.json"
    state_path.write_text(json.dumps({"totals": {}}))
    result = bp.run_probe_stage(state_path=str(state_path),
                                ledger_path=str(mem / "womb-ledger.jsonl"),
                                seed=42)
    assert result["leaked"] == 0
    assert result["human_allowlist"]["sha256"] == \
        pf.human_allowlist_hash({"cody"})
    state = json.loads(state_path.read_text())
    assert state["lastBarrierProbe"]["human_allowlist"]["count"] == 1
    assert any(e["action"] == "barrier_probe"
               and e["human_allowlist"]["count"] == 1
               for e in _ledger(mem))
