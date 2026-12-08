"""Fail-closed CPU runner for versioned A5 per-organ scoring suites."""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path


SHA256 = re.compile(r"^[0-9a-f]{64}$")


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _json(path, name, errors):
    if path is None:
        errors.append(f"{name}: missing path")
        return None
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        errors.append(f"{name}: unreadable or invalid JSON ({exc})")
        return None
    if not isinstance(value, dict):
        errors.append(f"{name}: expected JSON object")
        return None
    return value


def validate_inputs(checkpoint, checkpoint_sha256, tokenizer, suites_path, eligibility_path):
    errors = []
    paths = (("checkpoint", checkpoint), ("tokenizer", tokenizer),
             ("organ_suites", suites_path), ("tier_eligibility_manifest", eligibility_path))
    for name, path in paths:
        if path is None or not Path(path).is_file():
            errors.append(f"{name}: missing file")
    if not isinstance(checkpoint_sha256, str) or not SHA256.fullmatch(checkpoint_sha256):
        errors.append("checkpoint_sha256: missing or malformed expected hash")
    if checkpoint is not None and Path(checkpoint).is_file() and isinstance(checkpoint_sha256, str) and SHA256.fullmatch(checkpoint_sha256):
        if file_hash(checkpoint) != checkpoint_sha256:
            errors.append("checkpoint_sha256: hash mismatch")
    suites = _json(suites_path, "organ_suites", errors) if suites_path and Path(suites_path).is_file() else None
    eligibility = _json(eligibility_path, "tier_eligibility_manifest", errors) if eligibility_path and Path(eligibility_path).is_file() else None
    if tokenizer and Path(tokenizer).is_file():
        tok_hash = file_hash(tokenizer)
        try:
            tok_doc = json.loads(Path(tokenizer).read_text(encoding="utf-8"))
            if not isinstance(tok_doc, dict):
                errors.append("tokenizer: expected JSON object")
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            tok_hash = None
            errors.append(f"tokenizer: unreadable or invalid JSON ({exc})")
    else:
        tok_hash = None
    suite_hash = file_hash(suites_path) if suites_path and Path(suites_path).is_file() else None
    if suites is not None:
        _validate_suites(suites, eligibility, errors)
    if eligibility is not None:
        required_manifest = {"tier_eligible_tokens", "eligible_example_ids", "checkpoint_sha256",
                             "tokenizer_sha256", "organ_suites_sha256"}
        if set(eligibility) != required_manifest:
            errors.append("tier_eligibility_manifest: unexpected or missing fields")
        expected = {"checkpoint_sha256": checkpoint_sha256, "tokenizer_sha256": tok_hash,
                    "organ_suites_sha256": suite_hash}
        for key, actual in expected.items():
            if eligibility.get(key) != actual:
                errors.append(f"tier_eligibility_manifest.{key}: hash mismatch or missing")
        if type(eligibility.get("tier_eligible_tokens")) is not int or eligibility["tier_eligible_tokens"] <= 0:
            errors.append("tier_eligibility_manifest.tier_eligible_tokens: must be positive")
        if not isinstance(eligibility.get("eligible_example_ids"), list) or not eligibility["eligible_example_ids"]:
            errors.append("tier_eligibility_manifest.eligible_example_ids: missing or empty")
        elif any(not isinstance(value, str) or not value.strip()
                 for value in eligibility["eligible_example_ids"]):
            errors.append("tier_eligibility_manifest.eligible_example_ids: IDs must be nonblank strings")
    return errors, suites, eligibility, tok_hash


def _validate_suites(suites, eligibility, errors):
    if set(suites) != {"schema_version", "suites"}:
        errors.append("organ_suites: unexpected or missing top-level fields")
    if suites.get("schema_version") != 1 or not isinstance(suites.get("suites"), list):
        errors.append("organ_suites: expected schema_version 1 and suites array")
        return
    rows = suites["suites"]
    names = [row.get("organ") for row in rows if isinstance(row, dict)]
    if len(rows) != 20 or len(names) != 20 or len(set(names)) != 20:
        errors.append("organ_suites.suites: must define 20 unique organs")
    raw_eligible = eligibility.get("eligible_example_ids", []) if isinstance(eligibility, dict) else []
    eligible = {value for value in raw_eligible if isinstance(value, str)}
    all_ids = set()
    for row in rows:
        if not isinstance(row, dict):
            errors.append("organ_suites.suites: entry must be object")
            continue
        if set(row) != {"organ", "suite_version", "floor", "examples"}:
            errors.append("organ_suites.suites: unexpected or missing fields")
        organ, version, floor, examples = (row.get("organ"), row.get("suite_version"),
                                           row.get("floor"), row.get("examples"))
        if not isinstance(organ, str) or not organ.strip(): errors.append("organ_suites.organ: missing")
        if not isinstance(version, str) or not version.strip(): errors.append(f"organ_suites.{organ}.suite_version: missing")
        if type(floor) not in (int, float) or not math.isfinite(floor): errors.append(f"organ_suites.{organ}.floor: invalid")
        if not isinstance(examples, list) or not examples: 
            errors.append(f"organ_suites.{organ}.examples: missing or empty")
            continue
        for case in examples:
            if isinstance(case, dict) and set(case) != {"id", "prompt", "expected"}:
                errors.append(f"organ_suites.{organ}.examples: unexpected or missing fields")
            if not isinstance(case, dict) or not isinstance(case.get("id"), str) or not case["id"].strip() or not isinstance(case.get("prompt"), str) or not case["prompt"].strip() or not isinstance(case.get("expected"), str) or not case["expected"].strip():
                errors.append(f"organ_suites.{organ}.examples: each case needs id, prompt, expected")
                continue
            if case["id"] in all_ids: errors.append(f"organ_suites.examples: duplicate id {case['id']}")
            all_ids.add(case["id"])
            if case["id"] not in eligible: errors.append(f"tier_eligibility_manifest: example not eligible: {case['id']}")


def dry_run(**kwargs):
    errors, _, _, _ = validate_inputs(**kwargs)
    return errors


def score(**kwargs):
    errors, suites, eligibility, tok_hash = validate_inputs(**kwargs)
    if errors:
        raise ValueError("\n".join(errors))
    eligibility_hash = file_hash(kwargs["eligibility_path"])
    suites_hash = file_hash(kwargs["suites_path"])
    import torch
    from womb_alphabet import load_tokenizer
    from womb_blocks import build_model
    artifact = torch.load(kwargs["checkpoint"], map_location="cpu", weights_only=True)
    if file_hash(kwargs["checkpoint"]) != kwargs["checkpoint_sha256"]:
        raise ValueError("checkpoint_sha256: file changed during load")
    cfg = artifact["config"]
    if cfg.get("tokenizer_sha256") != tok_hash:
        raise ValueError("checkpoint.config.tokenizer_sha256: hash mismatch")
    tokenizer, _ = load_tokenizer(kwargs["tokenizer"], cfg)
    model = build_model(cfg, None).eval()
    model.load_state_dict(artifact["state_dict"], strict=True)
    measurements = {}
    for suite in suites["suites"]:
        values = []
        evidence = []
        for case in suite["examples"]:
            prefix = tokenizer.encode(case["prompt"], add_special_tokens=False).ids
            target = tokenizer.encode(case["expected"], add_special_tokens=False).ids
            if not prefix or not target:
                raise ValueError(f"{suite['organ']}: prompt or expected encodes empty")
            ids = torch.tensor([prefix + target], dtype=torch.long)
            with torch.inference_mode():
                logits = model(ids)[0, len(prefix) - 1:len(prefix) + len(target) - 1]
                log_probs = torch.log_softmax(logits.float(), dim=-1)
                token_scores = log_probs.gather(-1, torch.tensor([target]).T).squeeze(-1)
            if not torch.isfinite(token_scores).all():
                raise ValueError(f"{suite['organ']}: non-finite score")
            values.extend(token_scores.tolist())
            evidence.append({"id": case["id"], "token_count": len(target),
                             "mean_log_probability": float(token_scores.mean().item())})
        if not values:
            raise ValueError(f"{suite['organ']}: null score refused")
        value = sum(values) / len(values)
        if not math.isfinite(value):
            raise ValueError(f"{suite['organ']}: null or non-finite score refused")
        measurements[suite["organ"]] = {"score": value, "suite_version": suite["suite_version"],
                                         "evidence_hash": canonical_hash(evidence)}
    if len(measurements) != 20 or set(measurements) != set(row["organ"] for row in suites["suites"]):
        raise ValueError("per_organ_measurements: incomplete")
    if (file_hash(kwargs["checkpoint"]) != kwargs["checkpoint_sha256"]
            or file_hash(kwargs["tokenizer"]) != tok_hash
            or file_hash(kwargs["suites_path"]) != suites_hash
            or file_hash(kwargs["eligibility_path"]) != eligibility_hash):
        raise ValueError("scoring_input_changed_during_run")
    return {"scope": "lineage", "evaluated_checkpoint_hash": kwargs["checkpoint_sha256"],
            "tokenizer_sha256": tok_hash, "organ_suites_sha256": file_hash(kwargs["suites_path"]),
            "tier_eligibility_manifest_sha256": file_hash(kwargs["eligibility_path"]),
            "tier_eligible_tokens": eligibility["tier_eligible_tokens"],
            "per_organ_measurements": measurements, "signed_by": None, "signed_at": None,
            "verified_by": None}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--checkpoint-sha256")
    parser.add_argument("--tokenizer", type=Path)
    parser.add_argument("--organ-suites", type=Path)
    parser.add_argument("--tier-eligibility", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    kwargs = {"checkpoint": args.checkpoint, "checkpoint_sha256": args.checkpoint_sha256,
              "tokenizer": args.tokenizer, "suites_path": args.organ_suites,
              "eligibility_path": args.tier_eligibility}
    if args.dry_run:
        errors = dry_run(**kwargs)
        print("\n".join(errors) if errors else "ready: all scoring inputs validated")
        return 2 if errors else 0
    if args.output is None:
        print("output: missing path", file=sys.stderr)
        return 2
    try:
        result = score(**kwargs)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, ImportError) as exc:
        print(f"a5-score: REFUSED\n{exc}", file=sys.stderr)
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

