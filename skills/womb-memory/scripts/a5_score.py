"""Fail-closed runner for owner-defined A5 battery fractions (contract v2)."""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

SHA256 = re.compile(r"^[0-9a-f]{64}$")
UNTRAINED_F0_SEED_SHA256 = "4df8d0db35c1373453a5b6b762b68fdc16a3f5a41d3618bf23bad8d1115d1fd1"
INSTRUMENT_PATH = re.compile(r"(?:^|[ ;+])((?:skills|memory)/[A-Za-z0-9_./-]+\.(?:sh|py|json|jsonl|log|md))")


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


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


def validate_inputs(checkpoint, checkpoint_sha256, tokenizer, suites_path,
                    eligibility_path, contract_version=2):
    errors = []
    if contract_version != 2:
        errors.append("contract_version: v1 scoring refused; A5 measures owner battery fractions under v2")
    paths = (("checkpoint", checkpoint), ("tokenizer", tokenizer),
             ("organ_suites", suites_path), ("tier_eligibility_manifest", eligibility_path))
    for name, path in paths:
        if path is None or not Path(path).is_file():
            errors.append(f"{name}: missing file" + (" (0 tier-eligible tokens established)" if name == "tier_eligibility_manifest" else ""))
    if not isinstance(checkpoint_sha256, str) or not SHA256.fullmatch(checkpoint_sha256):
        errors.append("checkpoint_sha256: missing or malformed expected hash")
    checkpoint_hash = None
    if checkpoint and Path(checkpoint).is_file():
        checkpoint_hash = file_hash(checkpoint)
        if checkpoint_hash == UNTRAINED_F0_SEED_SHA256:
            errors.append("checkpoint: known untrained F0 prequalification seed is not an evaluated checkpoint")
        if isinstance(checkpoint_sha256, str) and SHA256.fullmatch(checkpoint_sha256) and checkpoint_hash != checkpoint_sha256:
            errors.append("checkpoint_sha256: hash mismatch")
    suites = _json(suites_path, "organ_suites", errors) if suites_path and Path(suites_path).is_file() else None
    eligibility = _json(eligibility_path, "tier_eligibility_manifest", errors) if eligibility_path and Path(eligibility_path).is_file() else None
    tok_hash = None
    if tokenizer and Path(tokenizer).is_file():
        tok_hash = file_hash(tokenizer)
        try:
            tok_doc = json.loads(Path(tokenizer).read_text(encoding="utf-8"))
            if not isinstance(tok_doc, dict):
                errors.append("tokenizer: expected JSON object")
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            tok_hash = None
            errors.append(f"tokenizer: unreadable or invalid JSON ({exc})")
    suite_hash = file_hash(suites_path) if suites_path and Path(suites_path).is_file() else None
    if suites is not None:
        _validate_suites(suites, errors)
    if eligibility is not None:
        required = {"tier_eligible_tokens", "checkpoint_sha256", "tokenizer_sha256", "organ_suites_sha256"}
        if set(eligibility) != required:
            errors.append("tier_eligibility_manifest: unexpected or missing fields")
        expected = {"checkpoint_sha256": checkpoint_sha256, "tokenizer_sha256": tok_hash,
                    "organ_suites_sha256": suite_hash}
        for key, actual in expected.items():
            if eligibility.get(key) != actual:
                errors.append(f"tier_eligibility_manifest.{key}: hash mismatch or missing")
        count = eligibility.get("tier_eligible_tokens")
        if type(count) is not int or count <= 0:
            errors.append("tier_eligibility_manifest.tier_eligible_tokens: must be positive")
    return errors, suites, eligibility, tok_hash


def _validate_suites(suites, errors):
    if set(suites) != {"schema_version", "suites"}:
        errors.append("organ_suites: unexpected or missing top-level fields")
    if type(suites.get("schema_version")) is not int or suites.get("schema_version") != 2 or not isinstance(suites.get("suites"), list):
        errors.append("organ_suites: expected schema_version 2 and suites array")
        return
    rows = suites["suites"]
    names = [row.get("organ") for row in rows if isinstance(row, dict)]
    if len(rows) != 20 or len(names) != 20 or len(set(names)) != 20:
        errors.append("organ_suites.suites: must define 20 unique organs")
    for row in rows:
        if not isinstance(row, dict):
            errors.append("organ_suites.suites: entry must be object")
            continue
        if set(row) != {"organ", "suite_version", "floor", "checks"}:
            errors.append("organ_suites.suites: unexpected or missing fields")
        organ, version, floor, checks = (row.get("organ"), row.get("suite_version"),
                                         row.get("floor"), row.get("checks"))
        if not isinstance(organ, str) or not organ.strip(): errors.append("organ_suites.organ: missing")
        if not isinstance(version, str) or not version.strip(): errors.append(f"organ_suites.{organ}.suite_version: missing")
        if type(floor) not in (int, float) or not math.isfinite(floor): errors.append(f"organ_suites.{organ}.floor: invalid")
        if not isinstance(checks, list) or not checks:
            errors.append(f"organ_suites.{organ}.checks: missing or empty")
            continue
        organ_ids = set()
        for check in checks:
            if not isinstance(check, dict) or set(check) != {"id", "instrument", "bar", "measures", "status"}:
                errors.append(f"organ_suites.{organ}.checks: each check must have exactly id, instrument, bar, measures, status")
                continue
            if any(not isinstance(check[k], str) or not check[k].strip() for k in ("id", "instrument", "bar", "measures", "status")):
                errors.append(f"organ_suites.{organ}.checks: check fields must be nonblank strings")
                continue
            if check["id"] in organ_ids:
                errors.append(f"organ_suites.{organ}.checks: duplicate id {check['id']}")
            organ_ids.add(check["id"])


def dry_run(**kwargs):
    errors, _, _, _ = validate_inputs(**kwargs)
    return errors


def _run_instrument(check, project_root):
    """Read a named state file; leave scripts to their owner driver or scratch fixture."""
    instrument = check["instrument"]
    match = INSTRUMENT_PATH.search(instrument)
    if not match:
        return {"ran": None, "exit_code": None, "observed_bar_text": None,
                "passed": False, "disposition": "instrument path not machine-resolvable",
                "output": ""}
    rel = Path(match.group(1))
    source = (project_root / rel).resolve()
    if not source.is_file() or project_root.resolve() not in source.parents:
        return {"ran": str(rel), "exit_code": None, "observed_bar_text": None,
                "passed": False, "disposition": "instrument file missing or outside project root",
                "output": ""}
    suffix = source.suffix.lower()
    if suffix in (".json", ".jsonl", ".log", ".md"):
        try:
            output = source.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            return {"ran": str(rel), "exit_code": None, "observed_bar_text": None,
                    "passed": False, "disposition": f"instrument read failed: {exc}", "output": ""}
        found = check["bar"] if check["bar"] in output else None
        return {"ran": f"read {rel}", "exit_code": 0, "observed_bar_text": found,
                "passed": found is not None, "disposition": "file observed; literal bar match only",
                "output": output[-12000:]}
    # Script execution requires a dedicated read-only/scratch harness. Never run an
    # owner instrument directly against live memory from this generic scorer.
    return {"ran": str(rel), "exit_code": None, "observed_bar_text": None,
            "passed": False, "disposition": "script requires its owner driver or scratch fixture; not run by generic scorer",
            "output": ""}


def score(**kwargs):
    errors, suites, eligibility, tok_hash = validate_inputs(**kwargs)
    if errors:
        raise ValueError("\n".join(errors))
    # Verify checkpoint artifact and MOD-PROBE binding before any measurement.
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
    model_hash = kwargs["checkpoint_sha256"]
    project_root = Path(__file__).resolve().parents[3]
    measurements = {}
    per_check_evidence = {}
    for suite in suites["suites"]:
        outcomes = []
        for check in suite["checks"]:
            if check["id"] == "MOD-PROBE":
                outcome = _mod_probe(check, model, cfg, torch, model_hash)
            elif check["status"] != "runnable_now":
                outcome = {"ran": None, "exit_code": None, "observed_bar_text": None,
                           "passed": False, "disposition": f"not runnable at scoring time: {check['status']}", "output": ""}
            else:
                outcome = _run_instrument(check, project_root)
            evidence = {"id": check["id"], "instrument": check["instrument"], "bar": check["bar"],
                        "outcome": 1 if outcome["passed"] else 0, **outcome}
            outcomes.append(evidence)
        score_value = sum(item["outcome"] for item in outcomes) / len(outcomes)
        per_check_evidence[suite["organ"]] = outcomes
        if not math.isfinite(score_value):
            raise ValueError(f"{suite['organ']}: null or non-finite score refused")
        measurements[suite["organ"]] = {"score": score_value, "suite_version": suite["suite_version"],
                                         "evidence_hash": canonical_hash(outcomes)}
    if len(measurements) != 20:
        raise ValueError("per_organ_measurements: incomplete")
    bindings = {"checkpoint": kwargs["checkpoint_sha256"], "tokenizer": tok_hash,
                "suite": file_hash(kwargs["suites_path"]), "eligibility": file_hash(kwargs["eligibility_path"])}
    if (file_hash(kwargs["checkpoint"]) != bindings["checkpoint"]
            or file_hash(kwargs["tokenizer"]) != bindings["tokenizer"]
            or file_hash(kwargs["suites_path"]) != bindings["suite"]
            or file_hash(kwargs["eligibility_path"]) != bindings["eligibility"]):
        raise ValueError("scoring_input_changed_during_run")
    return {"scope": "lineage", "contract_version": 2, "evaluated_checkpoint_hash": bindings["checkpoint"],
            "tokenizer_sha256": bindings["tokenizer"], "organ_suites_sha256": bindings["suite"],
            "tier_eligibility_manifest_sha256": bindings["eligibility"],
            "tier_eligible_tokens": eligibility["tier_eligible_tokens"],
            "per_organ_measurements": measurements, "per_check_evidence": per_check_evidence,
            "signed_by": None, "signed_at": None,
            "verified_by": None}


def _mod_probe(check, model, cfg, torch, checkpoint_hash):
    """Replay owner structural probe against the loaded evaluated checkpoint."""
    try:
        from womb_stability import _trainer
        fm = _trainer().fm
        organs = tuple(fm.ORGAN_REGISTRY)
        if (len(model.blocks) != 6 or set(cfg.get("modules") or {}) != set(organs)
                or not all(cfg["modules"][name].get("enabled") is True
                           and type(cfg["modules"][name].get("rank")) is int
                           and cfg["modules"][name]["rank"] >= 8
                           and cfg["modules"][name]["rank"] % 8 == 0 for name in organs)):
            raise ValueError("owner config slot checks failed")
        probe = torch.linspace(-1, 1, steps=256, dtype=torch.float32).view(1, 1, -1)
        observations = {}
        with torch.inference_mode():
            for name in organs:
                values = [block.modules_by_organ[name](probe) for block in model.blocks]
                valid = all(tuple(value.shape) == tuple(probe.shape) and bool(torch.isfinite(value).all())
                            for value in values)
                observations[name] = {"blocks": len(values), "finite_and_shape_equal": valid,
                                      "maximum_absolute_activation_by_block": [float(v.abs().max().item()) for v in values]}
                if not valid:
                    raise ValueError(f"organ probe failed: {name}")
        evidence = {"checkpoint_sha256": checkpoint_hash, "shape": list(probe.shape),
                    "organ_outputs": observations}
        return {"ran": "loaded checkpoint blocks.modules_by_organ on owner probe tensor",
                "exit_code": 0, "observed_bar_text": check["bar"], "passed": True,
                "disposition": "evaluated checkpoint MOD-PROBE", "output": json.dumps(evidence, sort_keys=True)}
    except Exception as exc:
        return {"ran": "loaded checkpoint blocks.modules_by_organ on owner probe tensor", "exit_code": 1,
                "observed_bar_text": None, "passed": False,
                "disposition": f"MOD-PROBE could not pass: {type(exc).__name__}: {exc}", "output": ""}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract-version", type=int, default=2)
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
              "eligibility_path": args.tier_eligibility, "contract_version": args.contract_version}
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
