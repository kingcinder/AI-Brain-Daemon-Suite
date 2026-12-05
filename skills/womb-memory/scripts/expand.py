#!/usr/bin/env python3
# expand.py — function-preserving growth operators (Womb plan Task 8,
# amended by Addendum A Task 7B/§5: module-rank growth is a third
# operator family beside widen/deepen).
#
# Operators (all EXACT at the expansion point — the child computes
# the parent's function before any further training):
#   widen        Net2Net on d_ff: replicate MLP intermediate units
#                per a recorded replication map; divide the outgoing
#                (down-projection) weights by each unit's replication
#                count.
#   deepen       insert blocks whose output projections (attn_out,
#                mlp_down) are zero-initialised: each inserted block
#                computes the identity map.
#   grow_modules zero-initialised rank expansion of named organ
#                modules: new up-projection columns are zero, so the
#                new rank components contribute nothing at expansion.
#
# The replication map and every operator parameter are persisted in
# <child.ckpt>.lineage.json — unrecorded randomness is not allowed;
# the expansion must be replayable from the lineage record alone.
#
# Juno Moneta, 2026-12-01.
import argparse
import hashlib
import importlib.util
import json
import os
import sys

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDATION = os.path.join(HERE, "..", "foundation")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fm = _load("foundation_model", os.path.join(FOUNDATION, "model.py"))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _replication_map(old, new, seed):
    """Round-robin replication: new unit j copies source j % old.
    Deterministic (seed recorded for lineage completeness)."""
    if new < old:
        raise ValueError(f"widening cannot shrink: {old} -> {new}")
    return [j % old for j in range(new)]


def widen_state_dict(sd, parent_cfg, child_cfg, seed=0):
    old_f, new_f = parent_cfg["d_ff"], child_cfg["d_ff"]
    rep = _replication_map(old_f, new_f, seed)
    counts = [rep.count(s) for s in range(old_f)]
    idx = torch.tensor(rep, dtype=torch.long)
    out = dict(sd)
    for i in range(parent_cfg["n_layers"]):
        up_w = f"blocks.{i}.mlp_up.weight"
        up_b = f"blocks.{i}.mlp_up.bias"
        down_w = f"blocks.{i}.mlp_down.weight"
        out[up_w] = sd[up_w].index_select(0, idx)
        out[up_b] = sd[up_b].index_select(0, idx)
        down = sd[down_w].index_select(1, idx)
        divisor = torch.tensor([counts[s] for s in rep],
                               dtype=down.dtype)
        out[down_w] = down / divisor
    return out, {"d_ff": {"from": old_f, "to": new_f,
                          "replication_map": rep,
                          "counts": counts, "seed": seed}}


def deepen_state_dict(sd, parent_cfg, child_cfg, insert_at=None):
    old_n, new_n = parent_cfg["n_layers"], child_cfg["n_layers"]
    if new_n < old_n:
        raise ValueError(f"deepening cannot shrink: {old_n} -> {new_n}")
    n_new = new_n - old_n
    if n_new == 0:
        return dict(sd), {"inserted_blocks": [], "insert_at": insert_at}
    if insert_at is None:
        insert_at = old_n  # append before the final norm
    child = fm.FoundationLM.from_config(child_cfg)
    csd = child.state_dict()
    out = {}
    inserted = []
    for i in range(new_n):
        if insert_at <= i < insert_at + n_new:
            src = None
            inserted.append(i)
        elif i < insert_at:
            src = i
        else:
            src = i - n_new
        for key, val in csd.items():
            prefix = f"blocks.{i}."
            if not key.startswith(prefix):
                continue
            suffix = key[len(prefix):]
            if src is None:
                tensor = val.clone()
                if suffix in ("attn_out.weight", "attn_out.bias",
                              "mlp_down.weight", "mlp_down.bias"):
                    tensor = torch.zeros_like(tensor)
                out[key] = tensor
            else:
                out[key] = sd[f"blocks.{src}.{suffix}"]
    for key, val in sd.items():
        if not key.startswith("blocks."):
            out[key] = val
    return out, {"inserted_blocks": inserted, "insert_at": insert_at}


def grow_modules_state_dict(sd, cfg, grow_modules, rank_growth=8, seed=0):
    """Zero-initialised rank expansion for named organ modules in
    every block: new down-projection rows are seeded-random (and
    inert), new up-projection columns are ZERO — the new components
    contribute exactly nothing at the expansion point."""
    gen = torch.Generator().manual_seed(seed)
    out = dict(sd)
    record = {}
    for i in range(cfg["n_layers"]):
        for organ in grow_modules:
            down_w = f"blocks.{i}.modules_by_organ.{organ}.down.weight"
            down_b = f"blocks.{i}.modules_by_organ.{organ}.down.bias"
            up_w = f"blocks.{i}.modules_by_organ.{organ}.up.weight"
            if down_w not in sd:
                raise ValueError(f"grow_modules: {organ} is not an "
                                 f"enabled module in block {i}")
            old_r = sd[down_w].shape[0]
            d = sd[down_w].shape[1]
            new_rows = torch.randn(rank_growth, d, generator=gen) * 0.02
            out[down_w] = torch.cat([sd[down_w], new_rows], dim=0)
            out[down_b] = torch.cat(
                [sd[down_b], torch.zeros(rank_growth)], dim=0)
            out[up_w] = torch.cat(
                [sd[up_w], torch.zeros(d, rank_growth)], dim=1)
            record.setdefault(organ, {"from_rank": old_r,
                                      "to_rank": old_r + rank_growth,
                                      "seed": seed})
    return out, record


def expand(parent_ckpt, parent_cfg, child_cfg, out_path,
           grow_modules=None, rank_growth=8, seed=0):
    """expand(...) -> lineage dict. Applies operators in the plan's
    order: widen, then deepen, then module growth. Verifies the
    expanded state dict loads strictly into the child architecture
    before writing anything."""
    out_path = os.fspath(out_path)
    ckpt = torch.load(parent_ckpt, map_location="cpu", weights_only=True)
    sd = ckpt["state_dict"] if isinstance(ckpt, dict) and \
        "state_dict" in ckpt else ckpt
    if parent_cfg.get("inherited_reward") != child_cfg.get("inherited_reward"):
        raise ValueError("growth_inherited_reward_controls_changed")
    if parent_cfg.get("child_flow_map_hash") != child_cfg.get("child_flow_map_hash"):
        raise ValueError("growth_inherited_flow_map_changed")
    sd = {name: tensor.clone() if name.startswith(("inherited_reward.", "flow_router.")) else tensor.float()
          for name, tensor in sd.items()}
    lineage_ops = {}
    event = (child_cfg.get("growth") or {}).get("event", "seed")
    if event in ("widen", "widen+deepen") or \
            child_cfg["d_ff"] != parent_cfg["d_ff"]:
        sd, lineage_ops["widen"] = widen_state_dict(
            sd, parent_cfg, child_cfg, seed=seed)
    if event in ("deepen", "widen+deepen") or \
            child_cfg["n_layers"] != parent_cfg["n_layers"]:
        sd, lineage_ops["deepen"] = deepen_state_dict(
            sd, parent_cfg, child_cfg)
    if grow_modules:
        sd, lineage_ops["grow_modules"] = grow_modules_state_dict(
            sd, child_cfg, grow_modules, rank_growth=rank_growth, seed=seed)
    child = fm.FoundationLM.from_config(child_cfg)
    child.load_state_dict(sd, strict=True)
    checkpoint = {"config": child_cfg, "state_dict": sd}
    if isinstance(ckpt, dict) and "state_dict" in ckpt:
        for field in ("event_state", "initial_episode_state", "flow_state"):
            if field in ckpt:
                checkpoint[field] = ckpt[field]
    torch.save(checkpoint, out_path)
    lineage = {
        "parent_hash": sha256_file(parent_ckpt),
        "child_hash_at_expansion": sha256_file(out_path),
        "parent_config": parent_cfg,
        "child_config": child_cfg,
        "operators": lineage_ops,
        "replication_maps": (lineage_ops.get("widen") or {}).get("d_ff"),
        "inserted_blocks": (lineage_ops.get("deepen") or {}).get(
            "inserted_blocks", []),
        "expanded_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
    }
    with open(out_path + ".lineage.json", "w") as f:
        json.dump(lineage, f, indent=1)
    return lineage


def main(argv=None):
    ap = argparse.ArgumentParser(prog="expand.py")
    ap.add_argument("--parent", required=True)
    ap.add_argument("--parent-config", required=True)
    ap.add_argument("--child-config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--grow-modules", default="")
    ap.add_argument("--rank-growth", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    parent_cfg = json.load(open(a.parent_config))
    child_cfg = json.load(open(a.child_config))
    lineage = expand(a.parent, parent_cfg, child_cfg, a.out,
                     grow_modules=[s for s in a.grow_modules.split(",")
                                   if s],
                     rank_growth=a.rank_growth, seed=a.seed)
    print(json.dumps({"parent_hash": lineage["parent_hash"],
                      "child_hash_at_expansion":
                      lineage["child_hash_at_expansion"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
