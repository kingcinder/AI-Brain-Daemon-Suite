import importlib.util
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import torch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import womb_blocks as blocks
import womb_bars
import womb_stability as stability


def make_plan(run_id="first", steps=4):
    def row(key):
        return {"row_id": key, "text": f"Fixture lesson {key}"}

    config = blocks.TRAINER.fm.tiny_config(d_model=16, n_layers=1, n_heads=2, d_ff=32, vocab_size=128)
    return {"run_id": run_id, "child": "fixture-child", "config": config,
            "steps": steps, "block_steps": 2, "seed": 309,
            "factors": {"projection": "blocks.0.qkv", "rank": 2, "scale": 0.5},
            "mix": {"corpus_version": "fixture-v1", "categories": {
                "new": [row("new-a"), row("new-b")], "replay": [row("replay")],
                "anchor": [row("anchor-a"), row("anchor-b")]}},
            "probes": ["Different text used for boundary scoring"]}


def test_ladder_recomputes_failed_corrupt_suspended_and_expired(tmp_path):
    passed = {"seconds": 600, "losses": [4.0, 2.0], "probes": []}
    s0 = {"seconds": womb_bars.load_registry()["bars"]["stability"]["S0"]["seconds"],
          "losses": [4.0, 2.0], "probes": []}
    s0_event = stability.record_attempt(tmp_path, "S0", "stack-a", {}, s0)
    for sample, reason in (({**passed, "losses": [4.0, 4.0]}, "loss_did_not_descend"),
                           ({**passed, "losses": [4.0, "bad"]}, "invalid_training_losses"),
                           ({**passed, "seconds": 611}, "invalid_qualification_duration"),
                           ({**passed, "seconds": 599}, "invalid_qualification_duration")):
        event = stability.record_attempt(tmp_path, "S1", "stack-a", {}, sample)
        assert (event["status"], event["reason"]) == ("failed", reason)
    good = stability.record_attempt(tmp_path, "S1", "stack-a", {}, passed)
    assert stability.standing(stability.read_attempts(tmp_path), "stack-a") == "S1"
    assert stability.standing(stability.read_attempts(tmp_path), "stack-b") is None
    reset = stability.record_attempt(tmp_path, "S1", "stack-a", {}, {"suspended": True})
    assert stability.standing([s0_event, good, reset], "stack-a") == "S0"
    corrupt = {**good, "sample": {**passed, "losses": [5.0, 6.0]}}
    with pytest.raises(ValueError, match="stability_evidence_verdict_mismatch"):
        stability.standing([corrupt], "stack-a")


def test_low_rank_starts_as_identity_and_preserves_frozen_weights(tmp_path):
    plan = make_plan()
    torch.manual_seed(plan["seed"])
    baseline = blocks.build_model(plan["config"], None)
    torch.manual_seed(plan["seed"])
    composed = blocks.build_model(plan["config"], plan["factors"])
    probe = torch.tensor([[2, 5, 11]])
    assert torch.equal(baseline(probe), composed(probe))
    out = blocks.run_blocks(plan, tmp_path)
    checkpoint = torch.load(tmp_path / "first" / f"block-{out['step']:012d}.pt", weights_only=True)
    assert out["step"] == 4
    assert checkpoint["state_dict"]["blocks.0.qkv.factor_b"].count_nonzero() > 0
    for name, tensor in baseline.state_dict().items():
        assert torch.equal(tensor, checkpoint["state_dict"][name]), name


def test_gpu_resume_identity_binds_stack_fingerprint_and_rejects_drift(tmp_path, monkeypatch):
    fingerprint_a = "a" * 64
    fingerprint_b = "b" * 64
    monkeypatch.setattr(
        blocks.womb_stability, "rocm_stack",
        lambda: (torch.device("cpu"), fingerprint_a, {}))
    assert blocks._stack_fingerprint("rocm") == fingerprint_a

    base_identity = {"backend": "rocm", "child": "fixture-child"}
    saved_identity = blocks._bind_stack_identity(base_identity, "rocm", fingerprint_a)
    changed_identity = blocks._bind_stack_identity(base_identity, "rocm", fingerprint_b)
    legacy_identity = dict(base_identity)
    run = tmp_path / "run"
    run.mkdir()
    (run / "run.json").write_text(json.dumps({"identity": saved_identity}))

    with pytest.raises(ValueError, match="resume_identity_mismatch"):
        blocks._restore(run, changed_identity)
    with pytest.raises(ValueError, match="resume_identity_mismatch"):
        blocks._restore(run, legacy_identity)
    with pytest.raises(ValueError, match="resume_stack_fingerprint_mismatch"):
        blocks._restore(run, saved_identity)
    with pytest.raises(ValueError, match="training_stack_fingerprint_invalid"):
        blocks._bind_stack_identity(base_identity, "rocm", "not-a-sha256")
    with pytest.raises(ValueError, match="training_stack_fingerprint_changed"):
        blocks._require_stack_match(fingerprint_a, fingerprint_b)

    verified_run = tmp_path / "verified-run"
    verified_run.mkdir()
    (verified_run / "run.json").write_text(json.dumps({
        "identity": saved_identity, "stack_fingerprint_sha": fingerprint_a}))
    (verified_run / "block-000000000001.json").write_text(json.dumps({
        "stack_fingerprint_sha": fingerprint_b}))
    with pytest.raises(ValueError, match="resume_stack_fingerprint_mismatch"):
        blocks._restore(verified_run, saved_identity)

    checkpoint_run = tmp_path / "checkpoint-run"
    checkpoint_run.mkdir()
    config = {}
    mix_hash = "mix-hash"
    config_hash = blocks.digest({"model": config, "factors": None})
    checkpoint_identity = blocks._bind_stack_identity(
        {"backend": "rocm", "child": "fixture-child", "config_hash": config_hash,
         "factors": None, "parent_hash": None, "mix_manifest_hash": mix_hash},
        "rocm", fingerprint_a)
    (checkpoint_run / "run.json").write_text(json.dumps({
        "identity": checkpoint_identity, "stack_fingerprint_sha": fingerprint_a}))
    checkpoint_path = checkpoint_run / "block-000000000001.pt"
    torch.save({"state_dict": {}, "optimizer_state": {}, "rng_state": torch.random.get_rng_state(),
                "step": 1, "cursor": {}, "identity": checkpoint_identity,
                "config": config, "parent_hash": None, "mix_manifest_hash": mix_hash,
                "config_hash": config_hash, "stack_fingerprint_sha": fingerprint_b}, checkpoint_path)
    (checkpoint_run / "block-000000000001.json").write_text(json.dumps({
        "step": 1, "cursor": {}, "checkpoint_hash": blocks.TRAINER.sha256_file(checkpoint_path),
        "stack_fingerprint_sha": fingerprint_a}))
    with pytest.raises(ValueError, match="resume_checkpoint_incomplete"):
        blocks._restore(checkpoint_run, checkpoint_identity)


def test_dispatch_refuses_stack_change_since_detach(tmp_path, monkeypatch):
    monkeypatch.setattr(
        blocks.womb_stability, "rocm_stack",
        lambda: (torch.device("cpu"), "b" * 64, {}))
    with pytest.raises(ValueError, match="training_stack_fingerprint_changed"):
        blocks.run_blocks(make_plan(), tmp_path, mode="rocm",
                          expected_stack_fingerprint="a" * 64)


def test_killed_block_never_resumes_until_dispatched(tmp_path):
    plan = make_plan()
    config = tmp_path / "plan.json"
    config.write_text(json.dumps(plan))
    memory = tmp_path / "memory"
    run_store = memory / "womb-training-runs"
    run_store.mkdir(parents=True)
    child_code = ("import json,sys,time; from pathlib import Path; import womb_blocks as w;"
                  "w.run_blocks(json.loads(Path(sys.argv[1]).read_bytes()),sys.argv[2],"
                  "before_commit=lambda step: time.sleep(60) if step == 4 else None)")
    env = dict(os.environ, PYTHONPATH=str(SCRIPTS),
               OMP_NUM_THREADS=str(torch.get_num_threads()))
    with subprocess.Popen([sys.executable, "-c", child_code, str(config), str(run_store)],
                          env=env) as process:
        try:
            deadline = time.monotonic() + 30
            receipt = run_store / "first" / "block-000000000002.json"
            while not receipt.exists() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.05)
            assert receipt.exists()
            # A Windows venv may use a redirector process. Kill the process
            # that actually wrote the block, as verified by its run receipt.
            running = json.loads((run_store / "first" / "run.json").read_bytes())
            assert blocks._process_identity(running["pid"]) == running["process_start"]
            os.kill(running["pid"], signal.SIGTERM)
            process.wait(timeout=30)
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()
    assert not (run_store / "first" / "block-000000000004.pt").exists()
    dead = list(blocks.dead_runs(run_store))
    assert len(dead) == 1 and dead[0]["last_verified_block"]["step"] == 2
    assert not (run_store / "first" / "complete.json").exists()

    round_path = SCRIPTS / "gestation-sweep.py"
    spec = importlib.util.spec_from_file_location("gestation_sweep_t4_fixture", round_path)
    round_script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(round_script)
    round_script.MEM = str(memory)
    round_script.LEDGER_FILE = str(memory / "womb-ledger.jsonl")
    round_script.ledger.clear()
    round_script.notes.clear()
    round_script._training_progress_pass({})
    died = [entry for entry in round_script.ledger if entry["action"] == "training_run_died"]
    assert len(died) == 1 and died[0]["run_id"] == "first"
    assert died[0]["last_verified_block"]["step"] == 2
    assert "TRAINING STOPPED: first requires a new dispatch" in round_script.notes
    assert not (run_store / "first" / "complete.json").exists()

    resumed = blocks.run_blocks({**plan, "run_id": "resume"}, run_store,
                                resume=run_store / "first")
    continuous = blocks.run_blocks({**plan, "run_id": "continuous"}, run_store)
    assert resumed["step"] == continuous["step"] == 4
    assert resumed["probe_loss"] == continuous["probe_loss"]
    for result in ("resume", "continuous"):
        saved = torch.load(run_store / result / "block-000000000004.pt", weights_only=True)
        if result == "resume":
            resume_weights = saved["state_dict"]
        else:
            assert all(torch.equal(tensor, resume_weights[name])
                       for name, tensor in saved["state_dict"].items())


def test_spoofed_first_cycle_and_underfloor_anchor_are_refused(tmp_path):
    plan = make_plan()
    plan["mix"]["categories"]["replay"] = []
    plan["mix"]["replay_exempt"] = "no_prior_corpus"
    plan["mix"]["prior_rows_available"] = 2
    plan["cycle"] = 1
    with pytest.raises(ValueError, match="womb_replay_floor"):
        blocks.run_blocks(plan, tmp_path)
    plan["mix"]["categories"]["anchor"] = []
    with pytest.raises(ValueError, match="womb_anchor_floor"):
        blocks.run_blocks(plan, tmp_path)

