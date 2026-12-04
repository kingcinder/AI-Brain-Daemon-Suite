#!/usr/bin/env python3
# test_womb_expansion.py — Womb plan Task 8 Steps 1 & 5:
# function-preserving growth operators, verified numerically,
# including the train-mode negative control. These tests RUN the
# expansion on tiny CPU configs; nothing is mocked.
import hashlib
import importlib.util
import json
import os

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
FOUNDATION = os.path.join(HERE, "..", "foundation")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fm = _load("foundation_model", os.path.join(FOUNDATION, "model.py"))
expand_mod = _load("expand", os.path.join(SCRIPTS, "expand.py"))
vp = _load("verify_preservation",
           os.path.join(SCRIPTS, "verify-preservation.py"))


def _parent(tmp_path, **overrides):
    torch.manual_seed(42)
    cfg = fm.tiny_config(**overrides)
    model = fm.FoundationLM.from_config(cfg)
    path = str(tmp_path / "parent.ckpt")
    torch.save({"config": cfg, "state_dict": model.state_dict()}, path)
    return cfg, path


def _expand_and_verify(tmp_path, parent_cfg, parent_path, child_cfg):
    out = str(tmp_path / "child.ckpt")
    lineage = expand_mod.expand(parent_path, parent_cfg, child_cfg, out)
    parent = vp.load_model(parent_path)
    child = vp.load_model(out)
    parent.eval()
    child.eval()
    probes = fm.fixture_probes(256, vocab_size=child_cfg["vocab_size"])
    result = vp.verify_preservation(parent, child, probes)
    return out, lineage, result


def test_widen_preserves_function(tmp_path):
    parent_cfg, parent_path = _parent(tmp_path)
    child_cfg = fm.tiny_config(
        d_ff=384, growth={"parent": "fixture", "event": "widen",
                          "target_params": 0})
    _, _, result = _expand_and_verify(tmp_path, parent_cfg, parent_path,
                                      child_cfg)
    assert result["n_probes"] == 256
    assert result["preserved"] is True, result
    assert result["max_logit_diff"] < 1e-4, result


def test_deepen_preserves_function(tmp_path):
    parent_cfg, parent_path = _parent(tmp_path)
    child_cfg = fm.tiny_config(
        n_layers=3, growth={"parent": "fixture", "event": "deepen",
                            "target_params": 0})
    _, lineage, result = _expand_and_verify(
        tmp_path, parent_cfg, parent_path, child_cfg)
    assert lineage["inserted_blocks"] == [2]
    assert result["preserved"] is True, result
    assert result["max_logit_diff"] < 1e-4, result


def test_widen_plus_deepen_preserves(tmp_path):
    parent_cfg, parent_path = _parent(tmp_path)
    child_cfg = fm.tiny_config(
        d_ff=384, n_layers=4,
        growth={"parent": "fixture", "event": "widen+deepen",
                "target_params": 0})
    _, _, result = _expand_and_verify(tmp_path, parent_cfg, parent_path,
                                      child_cfg)
    assert result["preserved"] is True, result
    assert result["max_logit_diff"] < 1e-4, result


def test_lineage_record_binds_hashes(tmp_path):
    parent_cfg, parent_path = _parent(tmp_path)
    child_cfg = fm.tiny_config(
        d_ff=384, growth={"parent": "fixture", "event": "widen",
                          "target_params": 0})
    out, lineage, _ = _expand_and_verify(tmp_path, parent_cfg,
                                         parent_path, child_cfg)
    def sha(p):
        return hashlib.sha256(open(p, "rb").read()).hexdigest()
    assert lineage["parent_hash"] == sha(parent_path)
    assert lineage["child_hash_at_expansion"] == sha(out)
    on_disk = json.load(open(out + ".lineage.json"))
    assert on_disk["parent_hash"] == lineage["parent_hash"]
    assert on_disk["replication_maps"]["from"] == 256
    assert on_disk["replication_maps"]["to"] == 384


def test_train_mode_child_fails_verification(tmp_path):
    # Negative control (Review Focus #4): a child left in train()
    # mode with dropout active must NOT pass — the protocol's
    # eval-mode step is load-bearing.
    parent_cfg, parent_path = _parent(tmp_path, dropout=0.2)
    child_cfg = fm.tiny_config(
        d_ff=384, dropout=0.2,
        growth={"parent": "fixture", "event": "widen",
                "target_params": 0})
    out = str(tmp_path / "child.ckpt")
    expand_mod.expand(parent_path, parent_cfg, child_cfg, out)
    parent = vp.load_model(parent_path)
    child = vp.load_model(out)
    parent.eval()
    child.train()  # the defect under test
    probes = fm.fixture_probes(256, vocab_size=512)
    result = vp.verify_preservation(parent, child, probes)
    assert result["preserved"] is False, result
    assert result["reason"] == "train_mode_active", result
    # And the same pair passes once the protocol's eval step runs.
    child.eval()
    result2 = vp.verify_preservation(parent, child, probes)
    assert result2["preserved"] is True, result2


def test_probes_below_minimum_refused(tmp_path):
    parent_cfg, parent_path = _parent(tmp_path)
    model = vp.load_model(parent_path)
    model.eval()
    result = vp.verify_preservation(model, model,
                                    fm.fixture_probes(100, 512))
    assert result["preserved"] is False
    assert result["reason"] == "probes_below_minimum"
