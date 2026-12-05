"""A5 batch replay: 77 public flow checks, 20 organ rows, no certificate issuance."""
import argparse
import hashlib
import json
from pathlib import Path
import re

import torch

import womb_alphabet
import womb_bars
import womb_blocks
import womb_development

VERSION = "a5-public-replay/1"
FOUNDATION = Path(__file__).resolve().parents[1] / "foundation"
MAP = FOUNDATION / "child-flow-map.json"
FM = womb_blocks.TRAINER.fm


def sha(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def object_hash(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                     allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_candidate(path, expected_hash, tokenizer, map_hash):
    with path.open("rb") as stream:
        require(sha(stream) == expected_hash, "checkpoint SHA-256 mismatch")
        stream.seek(0)
        artifact = torch.load(stream, map_location="cpu", weights_only=True)
        stream.seek(0)
        require(sha(stream) == expected_hash, "checkpoint changed during load")
    cfg = artifact["config"]
    require(tuple(cfg.get(key) for key in ("d_model", "n_layers", "d_ff", "vocab_size"))
            == (256, 6, 896, 32768), "checkpoint is not full-size F0")
    require(cfg.get("child_flow_map_hash") == map_hash, "checkpoint flow map mismatch")
    require(set(cfg["modules"]) == set(FM.ORGAN_REGISTRY)
            and all(slot.get("enabled") is True for slot in cfg["modules"].values()),
            "checkpoint organ slots incomplete")
    tok, _ = womb_alphabet.load_tokenizer(tokenizer, cfg)
    model = womb_blocks.build_model(cfg, None).eval()
    model.load_state_dict(artifact["state_dict"], strict=True)
    return model, cfg, tok


def replay(model, route):
    router = model.flow_router
    flow = route["id"]
    state = router.new_state("a5-replay")
    payload = {"measured": {"example": 1}}
    event = {"id": "a5-public", "child": "a5-replay", "flow": flow,
             "owner": route["state_owner"], "observed_at": 20,
             "deliver_after": 25, "revision": 1, "record": payload}
    queued, receipt = model.handle_flow(state, event, 20)
    require(receipt["action"] == "deferred", "early delivery")
    require(router.release_ready(queued, 24) == (queued, []), "released before due")
    delivered, receipts = router.release_ready(queued, 25)
    require(len(receipts) == 1, "not exactly one release")
    receipt = receipts[0]
    expected_action = {"append": "appended", "merge": "merged", "replace": "replaced"}
    require(receipt["action"] == expected_action[route["semantics"]]
            and receipt["state_owner"] == route["state_owner"], "action or owner mismatch")
    effects = receipt["effects"]
    require(sorted(e["recipient"] for e in effects) == sorted(route["recipients"]),
            "recipient mismatch")
    key = event["id"] if route["semantics"] == "append" else "snapshot"
    require(delivered["stores"][route["store"]][key]["record"] == payload, "state write mismatch")
    for effect in effects:
        recipient = effect["recipient"]
        require(router.pending_effects(delivered, recipient) == [effect], "outbox mismatch")
        delivered = router.acknowledge(delivered, effect["id"], recipient, "a5-ack")
        require(not router.pending_effects(delivered, recipient), "ack did not clear outbox")
    restored = json.loads(json.dumps(delivered))
    repeated, result = model.handle_flow(restored, event, 26)
    require(result["action"] == "duplicate" and repeated == restored and not result["effects"],
            "duplicate event changed restored state")
    return {"status": "passed"}


def collect(checkpoint=None, expected_hash=None, tokenizer=None, *, fixture=False):
    catalog = json.loads(MAP.read_bytes())
    map_hash = object_hash(catalog)
    routes = catalog["routes"]
    names = tuple(FM.ORGAN_REGISTRY)
    require(len(names) == 20 and len({r["id"] for r in routes}) == len(routes) == 77,
            "expected 20 organs and 77 unique flows")
    mode = ("public_fixture" if fixture else
            "candidate_public_replay" if checkpoint else "inventory_only")
    model = cfg = None
    if fixture:
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(8402)
            cfg = FM.tiny_config(d_model=16, n_layers=1, n_heads=2, d_ff=32,
                                 vocab_size=128, child_flow_map_hash=map_hash,
                                 modules={name: {"enabled": True, "rank": 8}
                                          for name in names})
            model = womb_blocks.build_model(cfg, None).eval()
    elif checkpoint:
        model, cfg, _ = load_candidate(checkpoint, expected_hash, tokenizer, map_hash)
    flow_results = {}
    for route in routes:
        try:
            result = replay(model, route) if model is not None else {"status": "not_run"}
        except (ValueError, KeyError, TypeError, RuntimeError) as exc:
            result = {"status": "failed", "reason": str(exc)}
        flow_results[route["id"]] = result

    organs = {}
    for name in names:
        owned = [route["id"] for route in routes if route["state_owner"] == name]
        incoming = [route["id"] for route in routes if name in route["recipients"]]
        observed = None
        if model is not None:
            with torch.inference_mode():
                probe = torch.linspace(-1, 1, steps=cfg["d_model"]).view(1, 1, -1)
                values = [block.modules_by_organ[name](probe) for block in model.blocks]
                observed = {"blocks": len(values), "finite_and_shape_correct":
                            all(v.shape == probe.shape and torch.isfinite(v).all().item()
                                for v in values)}
        organs[name] = {"owned_flows": owned, "received_flows": incoming,
                        "structural_probe": observed,
                        "held_out": {"status": "not_measured", "score": None,
                                     "suite_version": None, "evidence_hash": None}}

    flow_counts = {status: sum(r["status"] == status for r in flow_results.values())
                   for status in ("passed", "failed", "not_run")}
    structural_failures = [name for name, row in organs.items()
                           if row["structural_probe"] is not None
                           and not row["structural_probe"]["finite_and_shape_correct"]]
    return {"kind": "unsigned_a5_gap_report", "version": VERSION, "mode": mode,
            "bar_registry": womb_bars.identity(womb_bars.load_registry()),
            "evaluated_checkpoint_hash": expected_hash if checkpoint else None,
            "alphabet_hash": womb_development.alphabet(cfg) if checkpoint else None,
            "tokenizer_sha256": cfg["tokenizer_sha256"] if checkpoint else None,
            "child_flow_map_hash": map_hash, "organ_count": len(organs),
            "flow_counts": flow_counts, "flows": flow_results, "organs": organs,
            "structural_failures": structural_failures,
            "qualification": "not_established",
            "qualification_blockers": ([] if checkpoint else ["pinned_f0_checkpoint_not_evaluated"])
            + ["held_out_per_organ_measurements_missing", "independent_review_and_signature_missing"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--checkpoint-sha256")
    parser.add_argument("--tokenizer", type=Path)
    parser.add_argument("--fixture", action="store_true")
    args = parser.parse_args()
    inputs = (args.checkpoint, args.checkpoint_sha256, args.tokenizer)
    if any(inputs) and (args.fixture or not all(inputs)
                        or not re.fullmatch("[0-9a-f]{64}", args.checkpoint_sha256)):
        parser.error("supply checkpoint, its lowercase SHA-256 and tokenizer together, without --fixture")
    try:
        report = collect(*inputs, fixture=args.fixture)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        parser.exit(2, f"A5 batch: {exc}\n")
    print(json.dumps(report, indent=2, allow_nan=False))
    if report["flow_counts"]["failed"] or report["structural_failures"]:
        return 1
    return 0 if args.fixture else 3


if __name__ == "__main__":
    raise SystemExit(main())
