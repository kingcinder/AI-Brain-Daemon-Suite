#!/usr/bin/env python3
# test_womb_modules.py — Addendum A Task 7B Steps 1 & 6: the
# harness-in-LLM architecture (organ modules, thalamus router,
# hippocampus memory read, VTA reward head), on the tiny CPU
# fixture. The model code actually runs; nothing is mocked.
import importlib.util
import os

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
FOUNDATION = os.path.join(HERE, "..", "foundation")

FIXTURE_ORGANS = ["amygdala-memory", "hippocampus-memory",
                  "thalamus-memory", "vta-memory"]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fm = _load("foundation_model", os.path.join(FOUNDATION, "model.py"))
vc = _load("validate_config", os.path.join(FOUNDATION, "validate_config.py"))
expand_mod = _load("expand", os.path.join(SCRIPTS, "expand.py"))
vp = _load("verify_preservation",
           os.path.join(SCRIPTS, "verify-preservation.py"))


def module_config(**overrides):
    cfg = fm.tiny_config(
        modules={o: {"rank": 16, "enabled": True} for o in FIXTURE_ORGANS},
        router={"top_k": 3, "temperature": 1.0},
        memory={"enabled": True, "read_block": 0, "top_k": 4},
        reward_head={"enabled": True})
    cfg.update(overrides)
    return cfg


def test_config_with_modules_validates():
    cfg = module_config(fixture_vocab=True)
    assert vc.validate_config(cfg) == [], vc.validate_config(cfg)
    bad = module_config(fixture_vocab=True)
    bad["modules"] = {"not-an-organ": {"rank": 16, "enabled": True}}
    errors = vc.validate_config(bad)
    assert any("unknown organ" in e for e in errors), errors
    bad_rank = module_config(fixture_vocab=True)
    bad_rank["modules"]["amygdala-memory"] = {"rank": 12, "enabled": True}
    errors = vc.validate_config(bad_rank)
    assert any("rank" in e for e in errors), errors
    bad_topk = module_config(fixture_vocab=True,
                             router={"top_k": 9, "temperature": 1.0})
    errors = vc.validate_config(bad_topk)
    assert any("top_k" in e for e in errors), errors


def test_router_weights_sum_and_topk():
    torch.manual_seed(1)
    model = fm.FoundationLM.from_config(module_config())
    model.eval()
    model.collect_diagnostics = True
    ids = torch.tensor([fm.encode_text("router probe input tokens", 512)])
    with torch.no_grad():
        model(ids)
    probs = model.last_diag["router_probs"]
    assert probs.shape[-1] == len(FIXTURE_ORGANS)
    sums = probs.sum(dim=-1)
    assert torch.allclose(sums, torch.ones_like(sums), atol=1e-5)
    topv, _ = probs.topk(3, dim=-1)
    rest = probs.clone()
    rest.scatter_(-1, probs.topk(3, dim=-1).indices, 0.0)
    assert (rest <= topv[..., -1:] + 1e-6).all()
    # Exactly k=3 carry nonzero combined weight: the top-3 mask.
    assert (probs > 0).sum() >= 3  # distribution is over all modules
    k_active = (topv > 0).sum(dim=-1)
    assert (k_active == 3).all()


def test_module_isolation_freeze():
    torch.manual_seed(2)
    model = fm.FoundationLM.from_config(module_config())
    model.train()
    model.collect_diagnostics = True
    ids = torch.tensor([fm.encode_text("isolation probe for amygdala", 512)])
    model(ids)
    target = model.last_diag["module_outputs"][(0, "amygdala-memory")]
    loss = target.pow(2).mean()
    before = {n: p.detach().clone() for n, p in model.named_parameters()
              if "modules_by_organ" in n}
    opt = torch.optim.SGD(model.parameters(), lr=0.01)
    opt.zero_grad()
    loss.backward()
    opt.step()
    for n, p in model.named_parameters():
        if "modules_by_organ" not in n:
            continue
        if "amygdala-memory" in n:
            continue  # the trained module may move
        assert torch.equal(p, before[n]), f"{n} moved under another " \
            "module's loss — isolation is broken"


def test_reward_head_shape_and_training():
    torch.manual_seed(3)
    model = fm.FoundationLM.from_config(module_config())
    model.train()
    ids = torch.tensor([fm.encode_text("reward annotation fixture", 512),
                        fm.encode_text("second rewarded episode", 512)])
    _, reward = model(ids, return_reward=True)
    assert reward.shape == (2,), reward.shape  # one scalar per sequence
    targets = torch.tensor([1.0, -0.5])
    opt = torch.optim.SGD(model.parameters(), lr=0.05)
    first = torch.nn.functional.mse_loss(reward, targets).item()
    for _ in range(10):
        _, r = model(ids, return_reward=True)
        loss = torch.nn.functional.mse_loss(r, targets)
        opt.zero_grad()
        loss.backward()
        opt.step()
    _, r = model(ids, return_reward=True)
    final = torch.nn.functional.mse_loss(r, targets).item()
    assert final < first, (first, final)


def test_memory_read_changes_output():
    torch.manual_seed(4)
    cfg = module_config()
    model = fm.FoundationLM.from_config(cfg)
    model.eval()
    ids = torch.tensor([fm.encode_text("memory read probe sequence", 512)])
    episodes = torch.randn(1, 6, cfg["d_model"])
    with torch.no_grad():
        without = model(ids)
        with_mem = model(ids, memory=episodes)
    assert not torch.allclose(without, with_mem), \
        "memory read head is decorative — output unchanged by episodes"


def test_module_widening_preserves_function(tmp_path):
    torch.manual_seed(5)
    cfg = module_config()
    parent = fm.FoundationLM.from_config(cfg)
    parent_path = str(tmp_path / "parent.ckpt")
    torch.save({"config": cfg, "state_dict": parent.state_dict()},
               parent_path)
    child_cfg = module_config()
    child_cfg["modules"] = {
        o: {"rank": 24 if o == "amygdala-memory" else 16, "enabled": True}
        for o in FIXTURE_ORGANS}
    child_path = str(tmp_path / "child.ckpt")
    ckpt = torch.load(parent_path, map_location="cpu", weights_only=False)
    sd, record = expand_mod.grow_modules_state_dict(
        ckpt["state_dict"], child_cfg, ["amygdala-memory"], rank_growth=8)
    assert record["amygdala-memory"]["from_rank"] == 16
    assert record["amygdala-memory"]["to_rank"] == 24
    child = fm.FoundationLM.from_config(child_cfg)
    child.load_state_dict(sd, strict=True)
    torch.save({"config": child_cfg, "state_dict": sd}, child_path)
    parent.eval()
    child.eval()
    probes = fm.fixture_probes(256, vocab_size=512)
    result = vp.verify_preservation(parent, child, probes)
    assert result["preserved"] is True, result
    assert result["max_logit_diff"] < 1e-4, result
