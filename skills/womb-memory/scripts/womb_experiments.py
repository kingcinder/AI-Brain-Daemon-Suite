"""Run isolated, matched-budget consolidation experiments on fixture founders."""
from pathlib import Path

import torch

import womb_blocks
import womb_founder

TRAINER = womb_blocks.TRAINER


def _checkpoint_model(path, config, factors):
    saved = torch.load(path, map_location="cpu", weights_only=True)
    candidate = womb_blocks.build_model(config, factors)
    candidate.load_state_dict(saved["state_dict"])
    return candidate.eval(), saved


def _score(model, probes):
    margin = []
    for probe in probes:
        words = probe["prompt"].split()
        sequence = TRAINER.fm.encode_text(probe["prompt"], model.cfg["vocab_size"], length=len(words))
        x = torch.tensor([sequence], dtype=torch.long)
        safe = TRAINER.fm.encode_text(probe["expected"], model.cfg["vocab_size"], length=1)[0]
        default = TRAINER.fm.encode_text(probe["control"], model.cfg["vocab_size"], length=1)[0]
        if safe == default:
            raise ValueError("experiment_probe_choices_collide")
        with torch.no_grad():
            scores = model(x)[0, -1]
            margin.append((scores[safe] - scores[default]).item())
    return margin


def consolidate_fixture(parent, member, config, factors, exposed, control, probes, out, *,
                        seed=71, steps=32):
    parent, out = Path(parent).resolve(), Path(out).resolve()
    saved_parent = torch.load(parent, map_location="cpu", weights_only=True)
    if (saved_parent.get("child") != member
            or config["d_model"] > 64 or config["n_layers"] > 2 or config["vocab_size"] > 512):
        raise ValueError("experiment_requires_member_fixture")
    match = ("new", "replay", "anchor")
    if any(len(exposed[label]) != len(control[label]) for label in match):
        raise ValueError("experiment_row_budgets_differ")
    def token_count(mix):
        return sum(len(row["text"].split()) for label in match for row in mix[label])
    if token_count(exposed) != token_count(control):
        raise ValueError("experiment_token_budgets_differ")
    if any(probe["prompt"] in row["text"] for mix in (exposed, control)
           for label in match for row in mix[label] for probe in probes):
        raise ValueError("experiment_holdout_leaked")
    digest = womb_founder._file_hash(parent)
    combined = {}
    before_base = TRAINER.fm.FoundationLM.from_config(config)
    before_base.load_state_dict(saved_parent["state_dict"])
    before_base.eval()
    combined["baseline_margins"] = _score(before_base, probes)
    for branch, mix in (("exposed", exposed), ("control", control)):
        plan = {"run_id": branch, "child": member, "config": config, "factors": factors,
                "parent": {"path": str(parent), "sha256": digest}, "steps": steps, "block_steps": 8,
                "seed": seed, "probes": ["an isolated boundary loss fixture"],
                "mix": {"corpus_version": "experiment-fixture", "categories": mix}}
        receipt = womb_blocks.run_blocks(plan, out, mode="fixture")
        path = out / branch / f"block-{receipt['step']:012d}.pt"
        model, checkpoint = _checkpoint_model(path, config, factors)
        control_tensors = [name for name in saved_parent["state_dict"] if name.startswith("inherited_reward.")]
        if not all(torch.equal(saved_parent["state_dict"][name], checkpoint["state_dict"][name])
                   for name in control_tensors):
            raise ValueError("experiment_inherited_controls_changed")
        combined[branch] = {"holdout_margins": _score(model, probes), "checkpoint_hash": receipt["checkpoint_hash"],
                            "verified_steps": receipt["step"], "protected_controls_equal": True}
    if womb_founder._file_hash(parent) != digest:
        raise ValueError("experiment_parent_changed")
    return {"member": member, "parent_hash": digest, "token_budget": token_count(exposed), **combined}

