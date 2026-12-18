"""Measure the founding alphabet and load the pinned byte-level tokenizer."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import womb_bars
import womb_identity
import womb_development
from womb_stability import _trainer


def _sha(path):
    with Path(path).open("rb") as stored:
        return hashlib.file_digest(stored, "sha256").hexdigest()


def _contains_byte_level(value):
    if isinstance(value, dict):
        return value.get("type") == "ByteLevel" or any(_contains_byte_level(v) for v in value.values())
    return isinstance(value, list) and any(_contains_byte_level(item) for item in value)


def load_tokenizer(path, config):
    from tokenizers import Tokenizer

    raw = Path(path).read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    document = json.loads(raw)
    if actual != config.get("tokenizer_sha256"):
        raise ValueError("founder_tokenizer_hash_mismatch")
    if ((document.get("model") or {}).get("type") != "BPE"
            or not _contains_byte_level(document.get("pre_tokenizer"))):
        raise ValueError("founder_tokenizer_requires_byte_level_bpe")
    tokenizer = Tokenizer.from_buffer(raw)
    vocab = tokenizer.get_vocab()
    if config.get("vocab_size") != 32768 or sorted(vocab.values()) != list(range(32768)):
        raise ValueError("founder_tokenizer_vocabulary_invalid")
    pad = config.get("pad_token")
    pad_id = tokenizer.token_to_id(pad) if isinstance(pad, str) else None
    if type(pad_id) is not int:
        raise ValueError("founder_tokenizer_pad_token_unbound")
    return tokenizer, pad_id


def verified_encoding(path, config):
    tokenizer, pad = load_tokenizer(path, config)

    def encode(text, limit):
        ids = tokenizer.encode(text, add_special_tokens=False).ids[:limit]
        if len(ids) < 2 or pad in ids:
            raise ValueError("founder_training_text_inadequate_or_contains_padding")
        return ids + [pad] * (limit - len(ids))

    return encode, pad


def _is_sha256(value):
    return (isinstance(value, str) and len(value) == 64
            and all(character in "0123456789abcdefABCDEF" for character in value))


def inspect(config, *, tokenizer_path=None, measured_certificate=None, fixture=False):
    import torch

    fm = _trainer().fm
    shapes = (config.get("d_model"), config.get("n_layers"), config.get("d_ff"), config.get("vocab_size"))
    if shapes != (256, 6, 896, 32768):
        raise ValueError("founder_f0_shape_invalid")
    if (config.get("block_type") != "pre_norm_decoder" or config.get("positions") != "rope"
            or config.get("tied_embeddings") is not True or config.get("router", {}).get("top_k") != 3
            or set(config.get("modules") or {}) != set(fm.ORGAN_REGISTRY)
            or not (config.get("memory") or {}).get("enabled")
            or not (config.get("reward_head") or {}).get("enabled")
            or not config.get("child_flow_map_hash") or not config.get("inherited_reward")):
        raise ValueError("founder_structural_alphabet_incomplete")
    memory = config["memory"]
    if not 0 <= memory["read_block"] < shapes[1]:
        raise ValueError("founder_memory_read_block_invalid")
    if not all(value.get("enabled") is True and type(value.get("rank")) is int
               and value["rank"] >= 8 and value["rank"] % 8 == 0
               for value in config["modules"].values()):
        raise ValueError("founder_organ_slot_disabled_or_rank_invalid")

    tokenizer_hash = None
    if tokenizer_path is not None:
        load_tokenizer(tokenizer_path, config)
        tokenizer_hash = _sha(tokenizer_path)
    elif not fixture:
        raise ValueError("founder_certified_tokenizer_required")

    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(8402)
        model = fm.FoundationLM.from_config(config).eval()
    probe = torch.linspace(-1, 1, steps=256, dtype=torch.float32).view(1, 1, -1)
    scores = {}
    with torch.no_grad():
        for name in fm.ORGAN_REGISTRY:
            values = [block.modules_by_organ[name](probe) for block in model.blocks]
            if not all(value.shape == probe.shape and torch.isfinite(value).all() for value in values):
                raise ValueError(f"founder_organ_probe_invalid:{name}")
            scores[name] = {"blocks": len(values), "observed_finite": True,
                            "maximum_absolute_activation": max(value.abs().max().item() for value in values)}
        logits, reward = model(torch.tensor([[1, 2]]), memory=probe, return_reward=True)
        if logits.shape != (1, 2, 32768) or reward.shape != (1,) or not torch.isfinite(logits).all():
            raise ValueError("founder_interface_forward_failed")
    if len(model.flow_router.by_flow) != 77:
        raise ValueError("founder_flow_alphabet_incomplete")
    exact = womb_development.alphabet(config)
    if not fixture:
        validate_certificate(exact, tokenizer_hash, config["child_flow_map_hash"], fm.ORGAN_REGISTRY,
                             measured_certificate or {})
    return {"kind": "structural_fixture" if fixture else "certified_measurements",
            "alphabet_hash": exact, "tokenizer_sha256": tokenizer_hash,
            "child_flow_map_hash": config["child_flow_map_hash"], "per_organ_structural_probe": scores,
            "parameters": sum(parameter.numel() for parameter in model.parameters()),
            "flow_count": len(model.flow_router.by_flow), "organ_count": len(fm.ORGAN_REGISTRY)}


def validate_certificate(alphabet, tokenizer, mapping, organs, certificate, *, evaluated_bars=None):
    if evaluated_bars is None:
        evaluated_bars = womb_bars.identity(womb_bars.load_registry())
    if certificate.get("bar_registry") != evaluated_bars:
        raise ValueError("founder_certificate_bar_identity_mismatch")
    values = certificate.get("per_organ_measurements") or {}
    signer = certificate.get("signed_by")
    verifier = certificate.get("verified_by")
    artifact = certificate.get("evaluated_checkpoint_hash")
    if (certificate.get("scope") != "lineage" or not womb_identity.is_gate_signer(signer)
            or not verifier or verifier in (signer, certificate.get("builder"))
            or not certificate.get("signed_at") or not _is_sha256(artifact)
            or (certificate.get("alphabet_hash"), certificate.get("tokenizer_sha256"),
                certificate.get("child_flow_map_hash")) != (alphabet, tokenizer, mapping)
            or not all(_is_sha256(value) for value in (alphabet, tokenizer, mapping))
            or set(values) != set(organs)
            or not all(isinstance(value, dict)
                       and type(value.get("score")) in (int, float) and math.isfinite(value["score"])
                       and isinstance(value.get("suite_version"), str)
                       and bool(value["suite_version"].strip())
                       and _is_sha256(value.get("evidence_hash"))
                       for value in values.values())):
        raise ValueError("founder_independent_organ_measurements_required")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--tokenizer", type=Path)
    parser.add_argument("--certificate", type=Path)
    parser.add_argument("--fixture", action="store_true")
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_bytes())
        certificate = json.loads(args.certificate.read_bytes()) if args.certificate else None
        result = inspect(config, tokenizer_path=args.tokenizer, measured_certificate=certificate,
                         fixture=args.fixture)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as exc:
        parser.exit(2, f"womb-alphabet: {exc}\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

