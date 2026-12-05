#!/usr/bin/env python3
# test_womb_foundation_config.py — Womb plan Task 7 Steps 1 & 5:
# the growth-first config schema and its recomputed estimates.
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDATION = os.path.join(HERE, "..", "foundation")


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(FOUNDATION, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vc = _load("validate_config", "validate_config.py")

F0 = {"name": "F0-seed", "d_model": 256, "n_layers": 6, "n_heads": 8,
      "d_ff": 896, "vocab_size": 32768, "context": 2048,
      "rope_theta": 10000.0,
      "growth": {"parent": None, "event": "seed", "target_params": 12000000}}


def test_seed_config_validates():
    cfg = dict(F0, params_estimate=vc.compute_params(F0))
    assert vc.validate_config(cfg) == []
    estimate = vc.compute_params(F0)
    assert abs(estimate - 12_000_000) / 12_000_000 < 0.10, estimate


def test_vocab_is_fixed_32768():
    cfg = dict(F0, vocab_size=16000)
    errors = vc.validate_config(cfg)
    assert any("vocab_size" in e for e in errors), errors


def test_learned_position_table_rejected():
    cfg = dict(F0, positions="learned_absolute")
    errors = vc.validate_config(cfg)
    assert any("positions" in e for e in errors), errors


def test_params_estimate_recomputed():
    cfg = dict(F0, params_estimate=999)
    errors = vc.validate_config(cfg)
    assert any("params_estimate" in e for e in errors), errors
    # And the recomputation matches the real built model, exactly.
    fm = _load("foundation_model", "model.py")
    tiny = fm.tiny_config()
    model = fm.FoundationLM.from_config(tiny)
    actual = sum(p.numel() for p in model.parameters())
    assert vc.compute_params(tiny) == actual


def test_f4_f5_marked_hardware_unavailable():
    for step in ("F4", "F5"):
        assert vc.LADDER[step]["requires_hardware_not_owned"] is True
    for step in ("F0", "F1", "F2", "F3"):
        assert vc.LADDER[step]["requires_hardware_not_owned"] is False
