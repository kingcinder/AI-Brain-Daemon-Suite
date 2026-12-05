"""Assemble a founder from content-verified tensor sources and Womb inputs."""
import hashlib
from pathlib import Path

import torch

PROTECTED = ("inherited_reward.", "flow_router.")
import womb_development
from womb_stability import _trainer


def _file_hash(path):
    with Path(path).open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def assemble(config, loin, womb, *, fixture=False):
    if "inherited_reward" not in config or config.get("fixture_vocab") and not fixture:
        raise ValueError("founder_control_layout_missing")
    if not fixture and (config["d_model"], config["n_layers"], config["d_ff"], config["vocab_size"]) != (
            256, 6, 896, 32768):
        raise ValueError("founder_f0_shape_invalid")
    if config.get("tied_embeddings", True) is not True or config.get("positions", "rope") != "rope":
        raise ValueError("founder_alphabet_invalid")
    if type(womb.get("seed")) is not int or not 0 <= womb["seed"] < 2 ** 63:
        raise ValueError("founder_womb_seed_invalid")
    gain = womb.get("embedding_gain")
    if type(gain) not in (int, float) or not 0 < gain <= 2:
        raise ValueError("founder_womb_gain_invalid")
    rules = loin.get("tensors")
    if not isinstance(rules, dict) or not rules:
        raise ValueError("founder_missing_tensor_rules")
    trainer = _trainer()
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(womb["seed"])
        model = trainer.fm.FoundationLM.from_config(config)
    target = model.state_dict()
    if set(rules) != set(target):
        raise ValueError("founder_tensor_rules_incomplete")
    original_routes = {name: value.clone() for name, value in target.items() if name.startswith("flow_router.")}
    opened = {}
    frozen = set()
    with torch.no_grad():
        for name, rule in rules.items():
            method = rule.get("method")
            tensor = target[name]
            if method == "inherit":
                path = Path(rule["source_path"])
                pin = rule["source_sha256"]
                key = (path.resolve(), pin)
                if key not in opened:
                    if _file_hash(path) != pin:
                        raise ValueError("founder_parent_checkpoint_hash_mismatch")
                    opened[key] = torch.load(path, map_location="cpu", weights_only=True)["state_dict"]
                inherited = opened[key][rule["source_tensor"]]
                if "slice" in rule:
                    inherited = inherited[tuple(slice(*extent) for extent in rule["slice"])]
                if inherited.shape != tensor.shape or inherited.dtype != tensor.dtype:
                    raise ValueError(f"founder_source_tensor_layout_mismatch:{name}")
                tensor.copy_(inherited)
            elif method == "womb_seed" and not name.startswith(PROTECTED):
                pass
            else:
                raise ValueError(f"founder_tensor_initialization_invalid:{name}")
            if rule.get("trainable") is False:
                frozen.add(name)
            elif rule.get("trainable") is not True or name.startswith(PROTECTED):
                raise ValueError(f"founder_control_tensor_must_be_frozen:{name}")
        for name in target:
            if name.startswith("flow_router.") and not torch.equal(target[name], original_routes[name]):
                raise ValueError(f"founder_inherited_flow_buffer_mismatch:{name}")
        if rules["embed.weight"]["method"] == "womb_seed":
            target["embed.weight"].mul_(gain)
    model.load_state_dict(target)
    for name, parameter in model.named_parameters():
        if name in frozen:
            parameter.requires_grad_(False)
    model.eval()
    with torch.no_grad():
        logits = model(torch.tensor([[1, 2, 3]]))
        if not torch.isfinite(logits).all():
            raise ValueError("founder_language_forward_invalid")
    return model, {"alphabet_hash": womb_development.alphabet(config),
                   "parameters": sum(parameter.numel() for parameter in model.parameters()),
                   "protected_buffers": sorted(name for name in target if name.startswith(PROTECTED)),
                   "frozen_tensors": sorted(frozen),
                   "initialization": {"loin": loin, "womb": womb}}

