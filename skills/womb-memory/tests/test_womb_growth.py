#!/usr/bin/env python3
# test_womb_growth.py — Womb plan Task 9 Steps 1 & 4: growth as a
# Womb event. Contract validation (F4 refused, parent hash bound),
# the birth-run foundation branch (preservation gate sits between
# expansion and any dispatch — a verification refusal files NO
# birth record and invokes NO training), the lineage-head rule,
# and the growth certificate shape.
import hashlib
import shutil
import importlib.util
import json
import os
import subprocess
import sys

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
FOUNDATION = os.path.join(HERE, "..", "foundation")
NOW = "2026-12-02T00:00:00Z"
PARENT_HASH = "a" * 64


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gest = _load("gestation", os.path.join(SCRIPTS, "gestation.py"))
fm = _load("foundation_model", os.path.join(FOUNDATION, "model.py"))


def child_config(**overrides):
    cfg = fm.tiny_config(fixture_vocab=True,
                         growth={"parent": "gest-parent",
                                 "event": "widen", "target_params": 0})
    cfg.update(overrides)
    return cfg


def foundation_contract(**growth_overrides):
    growth = {"parent_gestation": "gest-parent",
              "parent_ckpt_hash": PARENT_HASH,
              "child_config": child_config(),
              "target_step": "F1",
              "corpus_sources": ["open-corpus"],
              "readiness": {"min_rows": 100},
              "stillbirth": {"eval_below_parent": True}}
    growth.update(growth_overrides)
    return {
        "thing": "foundation growth F0 -> F1",
        "class": "foundation",
        "intended_duty": "grow the foundation lineage one rung",
        "owning_organ_domain": "womb",
        "corpus_sources": ["open-corpus"],
        "tier_targets": {"machine_judged_not_human_gold": 0.5},
        "readiness": {"min_rows": 100, "min_trial_pass_rate": 0.9},
        "stillbirth": {"eval_below_parent": True},
        "max_term_rounds": 40,
        "envelope": {"disk_gb": 5, "gpu_minutes": 600, "agent_turns": 50},
        "hyperparameters": {"lr": 0.001},
        "gate_signature": {"signed_by": "atlas-gate", "at": NOW,
                           "event": "admission"},
        "growth": growth,
    }


def test_f4_growth_contract_refused():
    errors = gest.validate_contract(foundation_contract(target_step="F4"))
    assert any("requires_hardware_not_owned" in e for e in errors), errors
    errors5 = gest.validate_contract(foundation_contract(target_step="F5"))
    assert any("requires_hardware_not_owned" in e for e in errors5)


def test_growth_contract_requires_parent_hash():
    c = foundation_contract()
    del c["growth"]["parent_ckpt_hash"]
    errors = gest.validate_contract(c)
    assert any("parent_ckpt_hash" in e for e in errors), errors
    ok = gest.validate_contract(foundation_contract())
    assert ok == [], ok


def test_growth_certificate_shape():
    cert = gest.growth_certificate(
        "gest-child", PARENT_HASH, "b" * 64,
        {"max_logit_diff": 2.3e-05, "n_probes": 256, "preserved": True},
        parent_score=19, child_score=21,
        tier="machine_judged_not_human_gold",
        validator_caveat="dataset accuracy UNKNOWN",
        suite_version="sealed-v1", passed=True, certified_at=NOW,
        per_organ_scores={"thalamus-memory": 0.5})
    assert cert["birth_kind"] == "growth"
    assert cert["parent_ckpt_hash"] == PARENT_HASH
    assert cert["child_ckpt_hash"] == "b" * 64
    assert cert["preservation"]["max_logit_diff"] == 2.3e-05
    assert cert["preservation"]["n_probes"] == 256
    assert cert["baseline_score"] == 19 and cert["birth_score"] == 21
    assert cert["tier"] and cert["validator_caveat"]
    assert cert["per_organ_scores"]["thalamus-memory"] == 0.5
    failed = gest.growth_certificate(
        "gest-child", PARENT_HASH, "b" * 64,
        {"max_logit_diff": 0.0, "n_probes": 256, "preserved": True},
        parent_score=19, child_score=17,
        tier="machine_judged_not_human_gold",
        validator_caveat="dataset accuracy UNKNOWN",
        suite_version="sealed-v1", passed=False, certified_at=NOW)
    assert failed["type"] == "stillbirth"
    assert failed["failing_criteria"]


def test_growth_stillbirth_keeps_parent_head():
    state = {"gestations": [],
             "lineages": {"lin": {"head": "gest-parent", "events": []}}}
    child = {"id": "gest-child", "state": "birthing", "transitions": []}
    gest.record_growth_outcome(state, "lin", "gest-parent", child,
                               passed=False, now=NOW)
    assert gest.lineage_head(state, "lin") == "gest-parent"
    assert child["state"] == "stillborn"


# ── birth-run.sh foundation branch ──

def _corpus_hash(cdir):
    h = hashlib.sha256()
    for name in ("corpus.jsonl", "manifest.json"):
        p = os.path.join(cdir, name)
        if os.path.exists(p):
            h.update(name.encode())
            h.update(b"\0")
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()


def _birth_fixture(tmp_path, probes_lines):
    ws = tmp_path / "ws"
    mem = ws / "memory"
    gid = "gest-growth-1"
    cdir = mem / "womb-corpus" / gid
    cdir.mkdir(parents=True)
    rows = [{"row_id": f"r{i}", "tier": "machine_judged_not_human_gold",
             "text": f"growth corpus row number {i} here",
             "source": "open-corpus/row", "validator": "juno"}
            for i in range(5)]
    (cdir / "corpus.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows))
    (cdir / "manifest.json").write_text(json.dumps(
        {"gestation_id": gid, "version": 1, "total_admitted": len(rows),
         "tier_mix": {"machine_judged_not_human_gold": 5},
         "quarantine_unresolved": 0}))
    frozen = _corpus_hash(str(cdir))

    torch.manual_seed(7)
    parent_cfg = fm.tiny_config()
    parent = fm.FoundationLM.from_config(parent_cfg)
    parent_ckpt = str(tmp_path / "parent.ckpt")
    torch.save({"config": parent_cfg,
                "state_dict": parent.state_dict()}, parent_ckpt)
    probes = tmp_path / "probes.txt"
    probes.write_text("".join(
        f"probe prompt number {i} for preservation\n"
        for i in range(probes_lines)))
    contract = foundation_contract(
        parent_ckpt=parent_ckpt, parent_config=parent_cfg,
        child_config=child_config(d_ff=384), probes=str(probes))
    # Genuinely at term: birth re-evaluates all seven triggers fresh
    # (incl. placenta re-screen) and refuses stored-only readiness.
    contract["readiness"] = {"min_rows": 5}
    contract["trials"] = {"internal_pass_rate": 0.8}
    g = {"id": gid, "class": "foundation", "state": "at_term",
         "trimester": "T3", "contract": contract,
         "readiness": {},
         "midwife": {"reader": "independent-fixture-reader", "at": NOW,
                     "verdict": "concur"},
         "trials": {"measured_by": "trial-verifier-1", "at": NOW,
                    "metrics": {"internal_pass_rate": 0.9}},
         "envelope": {"disk_gb": 5, "gpu_minutes": 600, "agent_turns": 50,
                      "used": {"disk_gb": 0, "gpu_minutes": 0,
                               "agent_turns": 0}},
         "corpus": {"version": 1, "hash": frozen,
                    "tier_mix": {"machine_judged_not_human_gold": 5}},
         "transitions": []}
    from datetime import datetime, timezone
    state = {"gestations": [g], "totals": {"gestationsAdmitted": 1,
                                           "rounds": 1},
             "lastBarrierProbe": {
                 "at": datetime.now(timezone.utc).isoformat(),
                 "probed": 40, "leaked": 0},
             "version": 1}
    rc = _load("readiness_check", os.path.join(SCRIPTS, "readiness-check.py"))
    (mem / "womb-sealed-fingerprints.jsonl").write_text(json.dumps(
        {"shingles": sorted(rc.pf.shingle_hashes(
            "a sealed passage no fixture row resembles"))}) + "\n")
    gate = mem / "womb-gate"
    gate.mkdir()
    (gate / f"{gid}.t3-signed.json").write_text(json.dumps(
        {"gestation_id": gid, "signed_by": "juno-gate", "at": NOW}))
    g["readiness"] = rc.evaluate_gestation(g, state, str(mem),
                                           round_id="round_fixture")
    assert g["readiness"]["at_term"], g["readiness"]
    (mem / "womb-state.json").write_text(json.dumps(state))
    (gate / f"{gid}.birth-signed.json").write_text(json.dumps(
        {"gestation_id": gid, "signed_by": "atlas-gate", "at": NOW,
         "readiness_round": "round_fixture"}))
    env = dict(os.environ, WORKSPACE=str(ws),
               WOMB_PYTHON=sys.executable, WOMB_PROBES=str(probes),
               WOMB_CODYPX_EXEC="/nonexistent/codypc-exec",
               WOMB_PROBE_TIMEOUT="5")
    return ws, gid, env


def _is_gnu_bash(candidate):
    try:
        result = subprocess.run([candidate, "--version"], capture_output=True,
                                text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0 and "GNU bash" in result.stdout


def _bash_executable():
    candidates = [os.environ.get("WOMB_BASH"), shutil.which("bash")]
    if os.name == "nt":
        msys_root = os.environ.get("MSYS2_ROOT", r"C:\msys64")
        program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        candidates.extend((os.path.join(msys_root, "usr", "bin", "bash.exe"),
                           os.path.join(program_files, "Git", "bin", "bash.exe"),
                           os.path.join(program_files, "Git", "usr", "bin", "bash.exe")))
    seen = set()
    for candidate in candidates:
        if candidate and candidate not in seen:
            seen.add(candidate)
            if _is_gnu_bash(candidate):
                return candidate
    raise RuntimeError("GNU Bash is required for birth-run tests; set WOMB_BASH "
                       "or install MSYS2/Git for Windows")


def _path_for_bash(path, bash_executable):
    if os.name != "nt":
        return path
    bash_dir = os.path.dirname(bash_executable)
    cygpath_candidates = (os.path.join(bash_dir, "cygpath.exe"),
                          os.path.join(bash_dir, "..", "usr", "bin", "cygpath.exe"),
                          os.path.join(bash_dir, "..", "bin", "cygpath.exe"))
    cygpath = next((os.path.normpath(p) for p in cygpath_candidates
                    if os.path.isfile(p)), None)
    if cygpath is None:
        raise RuntimeError(f"cygpath.exe is required beside {bash_executable}")
    result = subprocess.run([cygpath, "-u", path], capture_output=True,
                            text=True, timeout=5)
    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError(f"cygpath failed to convert {path!r}")
    return result.stdout.strip()


def _run_birth(ws, gid, env):
    bash = _bash_executable()
    script = _path_for_bash(os.path.join(SCRIPTS, "birth-run.sh"), bash)
    test_env = dict(env)
    if os.name == "nt":
        test_env["PATH"] = (os.path.dirname(bash) + os.pathsep
                            + test_env.get("PATH", ""))
    return subprocess.run(
        [bash, script, gid],
        capture_output=True, text=True, env=test_env, timeout=300)


def test_bash_discovery_rejects_wsl_launcher(monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *_args, **_kwargs:
                        subprocess.CompletedProcess(
                            args=[], returncode=0,
                            stdout="Windows Subsystem for Linux\n", stderr=""))

    assert not _is_gnu_bash("wsl-bash-launcher")


def test_preservation_failure_blocks_training(tmp_path):
    # Probes below the 256 minimum: verify-preservation REFUSES.
    # The branch must exit at the preservation gate — no birth
    # record, no dispatch, no training invocation of any kind.
    ws, gid, env = _birth_fixture(tmp_path, probes_lines=10)
    r = _run_birth(ws, gid, env)
    assert r.returncode == 5, (r.returncode, r.stdout, r.stderr)
    assert "PRESERVATION FAILED" in r.stderr, r.stderr
    births = ws / "memory" / "womb-births"
    assert not (births / f"{gid}.birth-record.json").exists()
    assert not (births / f"{gid}.dispatch.json").exists()
    ledger = (ws / "memory" / "womb-ledger.jsonl").read_text()
    assert "growth_preservation_failed" in ledger


def test_preservation_pass_then_preflight_fails_closed(tmp_path):
    # A genuinely preserved child passes the gate (ledgered), then
    # the shared pre-flight fails closed on the unreachable codypc
    # route — exit 2, still no dispatch. The gate order is proven:
    # preservation BEFORE pre-flight, both before any training.
    ws, gid, env = _birth_fixture(tmp_path, probes_lines=256)
    r = _run_birth(ws, gid, env)
    assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
    ledger = (ws / "memory" / "womb-ledger.jsonl").read_text()
    assert "growth_preservation_verified" in ledger, ledger
    births = ws / "memory" / "womb-births"
    assert not (births / f"{gid}.dispatch.json").exists()
