#!/usr/bin/env python3
# verify-preservation.py — numerical function-preservation check
# (Womb plan Task 8 Step 4; Review Focus #4).
#
# Protocol, exactly: both models in eval() mode (dropout off), no
# gradient, comparison in fp32 even if training is fp16, a fixed
# probe set of >= 256 diverse prompts, bar max_logit_diff < 1e-4.
# Fewer probes than the minimum is exit 2 (probes_below_minimum),
# never a quiet pass.
#
# The library function verify_preservation() deliberately does NOT
# force eval(): a model left in train() mode is reported as
# preserved: False with reason "train_mode_active". That is what
# makes the protocol's eval-mode step load-bearing — the negative
# control (a train-mode child) must fail, and it fails here, by
# detection, deterministically, not by hoping dropout noise is big
# enough. The CLI is the protocol's runner: it loads checkpoints
# into fresh models and calls .eval() on both, explicitly.
#
# Juno Moneta, 2026-12-01.
import argparse
import importlib.util
import json
import os
import sys

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDATION = os.path.join(HERE, "..", "foundation")
MIN_PROBES = 256
BAR = 1e-4


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fm = _load("foundation_model", os.path.join(FOUNDATION, "model.py"))


def verify_preservation(parent_model, child_model, probes):
    """verify_preservation(parent, child, probes) ->
    {"max_logit_diff": float|None, "n_probes": int,
     "preserved": bool, ...}

    probes: list of token-id sequences (identical inputs to both
    models). The caller owns the eval-mode step (see module header);
    train mode on either side is a failed verification."""
    n = len(probes)
    if n < MIN_PROBES:
        return {"max_logit_diff": None, "n_probes": n,
                "preserved": False, "reason": "probes_below_minimum",
                "minimum": MIN_PROBES}
    if parent_model.training or child_model.training:
        return {"max_logit_diff": None, "n_probes": n,
                "preserved": False, "reason": "train_mode_active",
                "parent_training": parent_model.training,
                "child_training": child_model.training}
    max_diff = 0.0
    with torch.no_grad():
        for start in range(0, n, 64):
            batch = torch.tensor(probes[start:start + 64],
                                 dtype=torch.long)
            lp = parent_model(batch).float()
            lc = child_model(batch).float()
            diff = (lp - lc).abs().max().item()
            max_diff = max(max_diff, diff)
    return {"max_logit_diff": max_diff, "n_probes": n,
            "preserved": bool(max_diff < BAR), "bar": BAR}


def load_model(ckpt_path):
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    model = fm.FoundationLM.from_config(ckpt["config"])
    model.load_state_dict(ckpt["state_dict"])
    return model


def main(argv=None):
    ap = argparse.ArgumentParser(prog="verify-preservation.py")
    ap.add_argument("--parent", required=True)
    ap.add_argument("--child", required=True)
    ap.add_argument("--probes", required=True,
                    help="text file, one probe prompt per line")
    a = ap.parse_args(argv)
    prompts = [ln.rstrip("\n") for ln in open(a.probes) if ln.strip()]
    parent = load_model(a.parent)
    child = load_model(a.child)
    vocab = parent.cfg["vocab_size"]
    probes = [fm.encode_text(p, vocab) for p in prompts]
    if len(probes) < MIN_PROBES:
        print(json.dumps({"max_logit_diff": None, "n_probes": len(probes),
                          "preserved": False,
                          "reason": "probes_below_minimum",
                          "minimum": MIN_PROBES}))
        return 2
    parent.eval()
    child.eval()
    result = verify_preservation(parent, child, probes)
    print(json.dumps(result))
    return 0 if result["preserved"] else 1


if __name__ == "__main__":
    sys.exit(main())
