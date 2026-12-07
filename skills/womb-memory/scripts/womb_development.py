"""Derive developmental stages and the lineage clock from measured records."""
import hashlib
import json
import math
from pathlib import Path

import womb_bars

STAGES = ("founded", "differentiating", "functional", "mature")
FIXED = ("positions", "vocab_size", "d_model", "n_heads", "rope_theta", "tokenizer_sha256",
         "block_type", "tied_embeddings", "router", "memory", "reward_head", "inherited_reward",
         "child_flow_map_hash")


def alphabet(config):
    parts = {key: config.get(key) for key in FIXED}
    parts["module_slots"] = sorted((config.get("modules") or {}).keys())
    return hashlib.sha256(json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def require_alphabet(parent, child, expected):
    if alphabet(parent) != expected or alphabet(child) != expected:
        raise ValueError("developmental_alphabet_changed")


def _numeric(value):
    return type(value) in (int, float) and math.isfinite(value)


def _stages(lineage, records):
    organs = lineage.get("organ_slots") or []
    floors = lineage.get("organ_floors") or {}
    observed = lineage.get("suite_history") or []
    counted = {organ for record in records if record.get("verified") is True
               for organ, count in (record.get("targeted_rows") or {}).items()
               if type(count) is int and count > 0}
    stages, current = {}, {}
    for organ in sorted(set(organs)):
        scores = [record.get(organ) for record in observed]
        stage = "founded"
        if scores and _numeric(scores[-1]):
            current[organ] = scores[-1]
            if organ in counted:
                stage = "differentiating"
                floor = floors.get(organ)
                if _numeric(floor) and scores[-1] >= floor:
                    stage = "functional"
                    last = scores[-3:]
                    if len(last) == 3 and all(value == scores[-1] for value in last):
                        stage = "mature"
        stages[organ] = stage
    return stages, current


def _router_entropy(shares):
    if (not isinstance(shares, dict) or len(shares) < 2
            or not all(_numeric(v) and v >= 0 for v in shares.values())):
        return None
    total = sum(shares.values())
    if total <= 0:
        return None
    probs = [v / total for v in shares.values() if v > 0]
    return -sum(p * math.log(p) for p in probs) / math.log(len(shares))


def lineage_vector(lineage, *, tokens, expansions, environment):
    bars = womb_bars.load_registry()["bars"]
    cycles = lineage.get("trained_consolidations") or []
    receipts = [row for row in cycles if row.get("verified") is True]
    stages, scores = _stages(lineage, receipts)
    window = bars["growth"]["saturation_cycles"]
    losses = (lineage.get("loss_history") or [])[-(window + 1):]
    improvements = None
    if len(losses) == window + 1 and all(_numeric(loss) and loss > 0 for loss in losses):
        improvements = [(a - b) / a for a, b in zip(losses, losses[1:])]
    threshold = bars["preservation"]["max_logit_diff"]
    verified = sum(1 for record in expansions if record.get("preserved") is True
                   and _numeric(record.get("max_logit_diff"))
                   and 0 <= record["max_logit_diff"] < threshold
                   and record.get("negative_control") is True)
    last_mix = (receipts[-1].get("mix") or {}) if receipts else {}
    return {"substrate_mass": tokens, "capacity_saturation": improvements,
            "differentiation": {"functional_or_mature": sum(STAGES.index(s) >= 2 for s in stages.values()),
                                "slot_count": len(stages),
                                "minimum_suite_score": min(scores.values()) if scores and len(scores) == len(stages) else None},
            "integration": {"router_entropy": _router_entropy(lineage.get("router_activation_shares")),
                            "thalamus_routing_accuracy": scores.get("thalamus-memory")},
            "experience_depth": {"cycles": len(receipts), "replay": last_mix.get("replay_fraction"),
                                 "anchor": last_mix.get("anchor_fraction")},
            "preservation": {"verified": verified, "total": len(expansions)},
            "environment": environment, "module_stages": stages}


def read_counted_tokens(corpus_root, lineage_id):
    path = Path(corpus_root) / "lineages" / lineage_id / "counted-token-manifest.json"
    if not path.is_file():
        return None
    try:
        with path.open(encoding="utf-8") as source:
            manifest = json.load(source)
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(manifest, dict):
        return None
    lots = manifest.get("admitted_token_counts")
    if (not isinstance(lots, dict) or not lots
            or not all(isinstance(key, str) and len(key) == 64
                       and all(character in "0123456789abcdef" for character in key)
                       and type(n) is int and n >= 0
                       for key, n in lots.items())):
        return None
    return sum(lots.values())


def starvation(lineage, *, met, round_number, period):
    beginning = lineage.get("g1_unmet_since_round")
    if met is True:
        lineage.pop("g1_unmet_since_round", None)
        return False
    if met is False:
        if type(beginning) is not int or beginning > round_number:
            lineage["g1_unmet_since_round"] = beginning = round_number
        return type(period) is int and period > 0 and round_number - beginning >= period
    return False

