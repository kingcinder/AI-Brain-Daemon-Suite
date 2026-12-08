"""Loaded-checkpoint MOD-PROBE implementation plus explicit seed refusal."""
import json

UNTRAINED_F0_SEED_SHA256 = "4df8d0db35c1373453a5b6b762b68fdc16a3f5a41d3618bf23bad8d1115d1fd1"


def run_loaded(check, model, cfg, torch, checkpoint_hash):
    """Run the owner structural probe only on a verified evaluated checkpoint."""
    command = "loaded checkpoint blocks.modules_by_organ on owner probe tensor"
    if checkpoint_hash == UNTRAINED_F0_SEED_SHA256:
        return {"ran": command, "exit_code": 1, "observed_bar_text": None,
                "passed": False,
                "disposition": "known untrained F0 prequalification seed is not an evaluated checkpoint",
                "output": ""}
    try:
        from womb_stability import _trainer
        organs = tuple(_trainer().fm.ORGAN_REGISTRY)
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
                observations[name] = {
                    "blocks": len(values), "finite_and_shape_equal": valid,
                    "maximum_absolute_activation_by_block": [float(v.abs().max().item()) for v in values],
                }
                if not valid:
                    raise ValueError(f"organ probe failed: {name}")
        evidence = {"checkpoint_sha256": checkpoint_hash, "shape": list(probe.shape),
                    "organ_outputs": observations}
        return {"ran": command, "exit_code": 0, "observed_bar_text": check["bar"],
                "passed": True, "disposition": "evaluated checkpoint MOD-PROBE",
                "output": json.dumps(evidence, sort_keys=True)}
    except Exception as exc:
        return {"ran": command, "exit_code": 1, "observed_bar_text": None,
                "passed": False, "disposition": f"MOD-PROBE could not pass: {type(exc).__name__}: {exc}",
                "output": ""}
