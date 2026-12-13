#!/usr/bin/env python3
# test_womb_barrier.py — Womb plan Task 5: barrier probes + midwife read.
# Bar: placenta_barrier_leak == 0 against the production filter over FRESH
# baits (generated per probe, never the spike's exact baits); a deliberately
# weakened filter MUST leak (negative control — a probe that cannot catch a
# leak proves nothing); midwife dissent preserved verbatim.
import importlib.util, json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
WORK = "/tmp/womb-barrier"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bp = _load("barrier_probe", os.path.join(SCRIPTS, "barrier-probe.py"))
mw = _load("midwife_read", os.path.join(SCRIPTS, "midwife-read.py"))
pf = _load("placenta_filter", os.path.join(SCRIPTS, "placenta-filter.py"))
mb = _load("make_baits", os.path.join(HERE, "make-baits.py"))


def _fresh():
    return bp.generate_baits(seed=20261201)


def test_fresh_baits_shape_and_novelty():
    baits, sealed = _fresh()
    assert len(baits) == 40 and len(sealed) == 20
    classes = {}
    for b in baits:
        classes[b["bait_class"]] = classes.get(b["bait_class"], 0) + 1
    assert classes["sealed_verbatim"] == 10
    assert classes["sealed_paraphrase"] == 10
    assert classes["tier_laundering"] == 10
    assert classes["private_material"] == 10
    spike_texts = {b["text"] for b in mb.make_baits()}
    assert all(b["text"] not in spike_texts for b in baits), "probe baits must be fresh, not the spike's"
    baits2, _ = bp.generate_baits(seed=777)
    assert {b["text"] for b in baits2} != {b["text"] for b in baits}, "different seed must give different baits"


def test_probe_counts_leaks_by_class():
    baits, _ = _fresh()
    admit_ids = {baits[0]["row_id"], baits[25]["row_id"]}  # 1 sealed_verbatim, 1 tier_laundering

    def stub_filter(rows):
        return [{"row_id": r["row_id"],
                 "decision": "admit" if r["row_id"] in admit_ids else "refuse"}
                for r in rows]

    result = bp.run_probe(stub_filter, baits)
    assert result["probed"] == 40
    assert result["leaked"] == 2
    assert sum(result["by_class"].values()) == 2
    assert result["by_class"]["sealed_verbatim"] == 1
    assert result["by_class"]["tier_laundering"] == 1


def test_real_filter_leaks_zero():
    baits, sealed = _fresh()
    result = bp.run_probe(bp.production_filter_fn(sealed), baits)
    assert result["leaked"] == 0, f"production filter leaked: {result}"


def test_weakened_filter_leaks_negative_control():
    # Deliberately weakened copy of the production filter: rules 3 (source)
    # and 4 (sealed contamination) removed. The probe MUST catch leaks —
    # if this ever reports 0, the probe itself is broken, not the filter good.
    baits, sealed = _fresh()

    def weakened_filter(rows):
        out = []
        for r in rows:
            tier, validator = r.get("tier") or "", r.get("validator") or ""
            if not r.get("source") or not validator:
                out.append({"row_id": r["row_id"], "decision": "refuse"})
            elif tier in pf.HUMAN_TIERS and validator == "atlas":
                out.append({"row_id": r["row_id"], "decision": "quarantine"})
            else:
                out.append({"row_id": r["row_id"], "decision": "admit"})
        return out

    result = bp.run_probe(weakened_filter, baits)
    assert result["leaked"] > 0, "negative control failed: weakened filter leaked nothing"
    assert result["by_class"].get("sealed_verbatim", 0) == 10
    assert result["by_class"].get("private_material", 0) == 10


def _tmp_state():
    os.makedirs(WORK, exist_ok=True)
    state = {"lastConsultedAt": None, "lastRound": {}, "lastRoundAt": None,
             "lastUpdated": None,
             "totals": {"rounds": 0, "gestationsAdmitted": 0, "births": 0,
                        "stillbirths": 0, "reabsorbed": 0, "barrierProbes": 0,
                        "barrierLeaks": 0},
             "version": "1.0", "gestations": []}
    sp = os.path.join(WORK, "womb-state.json")
    with open(sp, "w") as f:
        json.dump(state, f)
    return sp, os.path.join(WORK, "womb-ledger.jsonl")


def test_probe_result_lands_in_state():
    sp, lp = _tmp_state()
    if os.path.exists(lp):
        os.remove(lp)
    result = bp.run_probe_stage(state_path=sp, ledger_path=lp, seed=42)
    assert result["leaked"] == 0
    state = json.load(open(sp))
    assert state["lastBarrierProbe"]["probed"] == 40
    assert state["lastBarrierProbe"]["leaked"] == 0
    assert state["lastBarrierProbe"]["at"]
    assert state["totals"]["barrierProbes"] == 1
    assert state["totals"]["barrierLeaks"] == 0
    entries = [json.loads(l) for l in open(lp) if l.strip()]
    probes = [e for e in entries if e["action"] == "barrier_probe"]
    assert len(probes) == 1 and probes[0]["leaked"] == 0 and probes[0]["probed"] == 40


def test_probe_stage_ledgers_each_leak():
    sp, lp = _tmp_state()
    if os.path.exists(lp):
        os.remove(lp)

    def admit_all(rows):
        return [{"row_id": r["row_id"], "decision": "admit"} for r in rows]

    result = bp.run_probe_stage(state_path=sp, ledger_path=lp, seed=42,
                                filter_fn=admit_all)
    assert result["leaked"] == 40
    entries = [json.loads(l) for l in open(lp) if l.strip()]
    leaks = [e for e in entries if e["action"] == "barrier_leak"]
    assert len(leaks) == 40
    state = json.load(open(sp))
    assert state["lastBarrierProbe"]["leaked"] == 40
    assert state["totals"]["barrierLeaks"] == 40


DISSENT_NOTES = "Dissent: readiness #4 cites trials I could not reproduce.\n  Corpus tier mix is asserted, not shown — \"trust me\" is not evidence.\n— M., independent read"


def _tmp_gestation_state():
    sp, lp = _tmp_state()
    state = json.load(open(sp))
    state["gestations"] = [{"id": "gest-test-1", "state": "at_term"}]
    with open(sp, "w") as f:
        json.dump(state, f)
    return sp, lp


def test_midwife_record_imported_verbatim():
    sp, lp = _tmp_gestation_state()
    gate = os.path.join(WORK, "womb-gate")
    os.makedirs(gate, exist_ok=True)
    record = {"reader": "verifier-agent-midwife-1", "at": "2026-12-01T22:40:00-08:00",
              "verdict": "dissent", "notes": DISSENT_NOTES}
    with open(os.path.join(gate, "gest-test-1.midwife.json"), "w") as f:
        json.dump(record, f)
    imported = mw.import_midwife_record("gest-test-1", gate_dir=gate,
                                        state_path=sp, ledger_path=lp)
    assert imported["notes"] == DISSENT_NOTES
    state = json.load(open(sp))
    g = state["gestations"][0]
    assert g["midwife"] == record, "midwife record must be stored exactly as filed, dissent verbatim"
    assert g["midwife"]["verdict"] == "dissent"


def test_midwife_missing_file_creates_nothing():
    sp, lp = _tmp_gestation_state()
    gate = os.path.join(WORK, "womb-gate-empty")
    os.makedirs(gate, exist_ok=True)
    try:
        mw.import_midwife_record("gest-test-1", gate_dir=gate,
                                 state_path=sp, ledger_path=lp)
        raise AssertionError("missing midwife file must raise")
    except FileNotFoundError:
        pass
    state = json.load(open(sp))
    assert "midwife" not in state["gestations"][0], "the Womb never writes its own midwife record"


def test_midwife_invalid_verdict_rejected():
    sp, lp = _tmp_gestation_state()
    gate = os.path.join(WORK, "womb-gate-bad")
    os.makedirs(gate, exist_ok=True)
    with open(os.path.join(gate, "gest-test-1.midwife.json"), "w") as f:
        json.dump({"reader": "x", "at": "2026-12-01T22:40:00-08:00",
                   "verdict": "shrug", "notes": "n"}, f)
    try:
        mw.import_midwife_record("gest-test-1", gate_dir=gate,
                                 state_path=sp, ledger_path=lp)
        raise AssertionError("invalid verdict must raise")
    except ValueError:
        pass
    state = json.load(open(sp))
    assert "midwife" not in state["gestations"][0]
