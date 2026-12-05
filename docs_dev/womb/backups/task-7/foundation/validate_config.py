#!/usr/bin/env python3
# validate_config.py — foundation config validator (Womb plan Task 7
# Step 4, amended by Addendum A Task 7B Step 4).
#
# The validator RECOMPUTES params_estimate from the shape fields and
# rejects an author-supplied estimate that disagrees — an estimate is
# a claim, and claims are checked (spec §1 constraint 4: documented
# counts only). Invariants enforced: vocab fixed at 32,768 in
# production configs (fixture configs opt out explicitly with
# fixture_vocab: true and are never valid for a real gestation),
# positions are RoPE (a learned/absolute position table is rejected —
# it would cap growth), growth event is one of the four named events.
#
# Juno Moneta, 2026-12-01.
import importlib.util
import os

FIXED_VOCAB = 32768
GROWTH_EVENTS = ("seed", "widen", "deepen", "widen+deepen")

# The honest scale ladder (foundation-architecture.md). Steps above
# the RX 5700 XT ceiling are designed-for only: their configs carry
# requires_hardware_not_owned and growth contracts naming them are
# refused at validation (plan Task 9).
LADDER = {
    "F0": {"target_params": 12_000_000, "cumulative_tokens": 100_000_000,
           "requires_hardware_not_owned": False},
    "F1": {"target_params": 30_000_000, "cumulative_tokens": 300_000_000,
           "requires_hardware_not_owned": False},
    "F2": {"target_params": 65_000_000, "cumulative_tokens": 800_000_000,
           "requires_hardware_not_owned": False},
    "F3": {"target_params": 125_000_000, "cumulative_tokens": 2_000_000_000,
           "requires_hardware_not_owned": False},
    "F4": {"target_params": 350_000_000, "cumulative_tokens": 7_000_000_000,
           "requires_hardware_not_owned": True},
    "F5": {"target_params": 1_000_000_000, "cumulative_tokens": 20_000_000_000,
           "requires_hardware_not_owned": True},
}


def _load_sibling(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(os.path.dirname(os.path.abspath(__file__)), filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def compute_params(cfg):
    """Recompute the parameter count from shapes alone. The formula
    mirrors foundation/model.py exactly: tied embeddings, per block
    ln(2x) + qkv + attn_out + ln + mlp(up+down), final ln, plus —
    when enabled — organ modules, router, memory read head, and the
    reward head (Addendum A Task 7B Step 4: module/router/reward
    parameters are inside the estimate, not beside it)."""
    d = cfg["d_model"]
    layers = cfg["n_layers"]
    f = cfg["d_ff"]
    total = cfg["vocab_size"] * d                     # embed (tied head)
    per_layer = (2 * d                                # ln1
                 + (d * 3 * d + 3 * d)                # qkv
                 + (d * d + d)                        # attn_out
                 + 2 * d                              # ln2
                 + (d * f + f) + (f * d + d))         # mlp up + down
    modules_cfg = cfg.get("modules") or {}
    enabled = {o: c for o, c in modules_cfg.items()
               if isinstance(c, dict) and c.get("enabled")}
    if enabled:
        for c in enabled.values():
            r = c["rank"]
            per_layer += (d * r + r) + (r * d + d)    # module down + up
        per_layer += d * len(enabled) + len(enabled)  # router
    mem = cfg.get("memory") or {}
    total += layers * per_layer + 2 * d               # blocks + ln_f
    if mem.get("enabled"):
        total += 4 * (d * d + d)                      # mem q/k/v/out
    if (cfg.get("reward_head") or {}).get("enabled"):
        total += d + 1
    return total


def validate_config(cfg):
    """validate_config(cfg) -> list[str] of errors (empty = valid)."""
    errors = []
    if not isinstance(cfg, dict):
        return ["config: must be an object"]
    for field in ("name", "d_model", "n_layers", "n_heads", "d_ff",
                  "vocab_size", "context", "rope_theta", "growth"):
        if field not in cfg:
            errors.append(f"{field}: missing required field")
    if errors:
        return errors
    d = cfg["d_model"]
    if not isinstance(d, int) or d <= 0 or d % cfg["n_heads"] != 0:
        errors.append("d_model: must be a positive int divisible by n_heads")
    if cfg.get("positions", "rope") != "rope":
        errors.append("positions: must be 'rope' — a learned/absolute "
                      "position table caps growth and is rejected")
    fixture = bool(cfg.get("fixture_vocab"))
    if cfg["vocab_size"] != FIXED_VOCAB and not fixture:
        errors.append(f"vocab_size: must be {FIXED_VOCAB} — growth never "
                      "touches the vocabulary (fixture configs must set "
                      "fixture_vocab: true and are never gestation-valid)")
    growth = cfg["growth"]
    if not isinstance(growth, dict) or growth.get("event") not in GROWTH_EVENTS:
        errors.append(f"growth.event: must be one of {', '.join(GROWTH_EVENTS)}")
    if "params_estimate" in cfg:
        recomputed = compute_params(cfg)
        if cfg["params_estimate"] != recomputed:
            errors.append(
                f"params_estimate: author supplied {cfg['params_estimate']} "
                f"but the shapes recompute to {recomputed} — the estimate "
                "is recomputed, never trusted")
    if cfg.get("modules") or cfg.get("router") or cfg.get("memory"):
        vm = _load_sibling("validate_modules", "validate_modules.py")
        errors.extend(vm.validate_modules(cfg))
    return errors
