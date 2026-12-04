#!/usr/bin/env python3
# validate_modules.py — harness-in-LLM config rules (Addendum A
# Task 7B Step 4). Enforces: organ names subset of the 20-name
# registry; module rank >= 8 and a multiple of 8; router top_k <=
# number of enabled modules; memory read_block < n_layers.
#
# Juno Moneta, 2026-12-01.
import importlib.util
import os


def _registry():
    spec = importlib.util.spec_from_file_location(
        "foundation_model",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.ORGAN_REGISTRY


def validate_modules(cfg):
    """validate_modules(cfg) -> list[str] of errors (empty = valid)."""
    errors = []
    registry = set(_registry())
    modules = cfg.get("modules") or {}
    if not isinstance(modules, dict):
        return ["modules: must be an object keyed by organ name"]
    enabled = []
    for organ, mc in modules.items():
        if organ not in registry:
            errors.append(f"modules.{organ}: unknown organ — names must "
                          "come from the 20-organ registry")
            continue
        if not isinstance(mc, dict):
            errors.append(f"modules.{organ}: must be an object with "
                          "rank + enabled")
            continue
        if mc.get("enabled"):
            enabled.append(organ)
            rank = mc.get("rank")
            if not isinstance(rank, int) or rank < 8 or rank % 8 != 0:
                errors.append(f"modules.{organ}.rank: must be an int "
                              f">= 8 and a multiple of 8, got {rank!r}")
    router = cfg.get("router") or {}
    if router:
        top_k = router.get("top_k", 3)
        if enabled and top_k > len(enabled):
            errors.append(f"router.top_k: {top_k} exceeds the number of "
                          f"enabled modules ({len(enabled)})")
    memory = cfg.get("memory") or {}
    if memory.get("enabled"):
        rb = memory.get("read_block")
        if not isinstance(rb, int) or rb < 0 or rb >= cfg.get("n_layers", 0):
            errors.append(f"memory.read_block: must be an int in "
                          f"[0, n_layers), got {rb!r}")
    return errors
