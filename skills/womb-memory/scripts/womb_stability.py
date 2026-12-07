"""ROCm-first stability ladder; DirectML is explicit legacy fallback only."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import uuid
import warnings

import womb_bars
import womb_ledger

GATES = ("S0", "S1", "S2", "S3", "S4")
HERE = Path(__file__).resolve().parent
COMBINED_S3_S4_AUTH = (HERE.parents[2] / "docs_dev" / "womb" / "evidence"
                       / "rocm-s3-s4-combined-owner-authorization-2026-12-07.json")
COMBINED_S3_S4_AUTH_SHA256 = "13d0d13a4f43f6a0ceb6fb9f0d9a1b2e649a1a8bbbcf5e42766707e2e25a70cb"


def gpu_lock_path():
    return Path(os.environ["LOCALAPPDATA"]) / "Womb" / "gpu-device.lock"


def _digest(path):
    with Path(path).open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def _windows_inventory():
    if sys.platform != "win32":
        raise RuntimeError("GPU qualification requires Windows")
    command = """$ErrorActionPreference='Stop'
[pscustomobject]@{
  host_name=$env:COMPUTERNAME
  user_name=$env:USERNAME
  cpu=@(Get-CimInstance Win32_Processor | ForEach-Object Name)
  video=@(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion)
  serving=@(Get-Process | Where-Object ProcessName -Match '^(ollama|llama-server|llama-cli|koboldcpp|lm-studio)$' | ForEach-Object ProcessName)
} | ConvertTo-Json -Compress -Depth 4"""
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                            check=True, capture_output=True, text=True, timeout=30)
    return json.loads(result.stdout)


EXPECTED_DIRECTML_HOST = "desktop-d5ebt8p"


def _matches_directml_identity(census, target):
    cards = {card["Name"]: card["DriverVersion"] for card in census["video"]}
    return (census["host_name"].casefold() == EXPECTED_DIRECTML_HOST
            and census["user_name"].casefold() == "cody"
            and any("Ryzen 7 3700X" in cpu for cpu in census["cpu"])
            and any("Quadro K600" in card for card in cards)
            and "RX 5700 XT" in target and target in cards)


def directml_stack():
    import torch
    import torch_directml

    census = _windows_inventory()
    cards = {card["Name"]: card["DriverVersion"] for card in census["video"]}
    target = torch_directml.device_name(1).rstrip("\0") if torch_directml.device_count() > 1 else ""
    if not _matches_directml_identity(census, target):
        raise RuntimeError("directml_identity_failed")
    if census["serving"]:
        raise RuntimeError(f"directml_serving_moratorium: {census['serving']}")
    dml = importlib.metadata.version("torch-directml")
    if torch.__version__.split("+")[0] != "2.4.1" or dml not in ("0.2.5", "0.2.5.dev240914"):
        raise RuntimeError(f"directml_stack_unqualified: torch={torch.__version__}, directml={dml}")
    environment = Path(sys.prefix)
    if environment.name.casefold() != "dml-venv" or not (environment / "pyvenv.cfg").is_file():
        raise RuntimeError("directml_requires_dml_venv")
    packages = {}
    for dist in importlib.metadata.distributions():
        name = dist.metadata["Name"]
        record = dist.read_text("RECORD") or ""
        packages[name] = [dist.version, hashlib.sha256(record.encode()).hexdigest()]
    stack = {"host": census["host_name"], "device": target, "device_index": 1,
             "driver": cards[target], "python": platform.python_version(),
             "venv": str(environment.resolve()), "venv_config": _digest(environment / "pyvenv.cfg"),
             "packages": packages}
    fingerprint = hashlib.sha256(json.dumps(stack, sort_keys=True).encode()).hexdigest()
    return torch_directml.device(1), fingerprint, {
        key: stack[key] for key in ("host", "device", "device_index", "driver", "python", "venv")
    } | {"torch": str(torch.__version__), "torch_directml": dml}


def rocm_stack():
    """Return (device, fingerprint, context) after checking the live ROCm host."""
    if sys.platform != "win32":
        raise RuntimeError("rocm_qualification_requires_windows")
    import torch

    census = _windows_inventory()
    if census["host_name"].casefold() != "desktop-d5ebt8p":
        raise RuntimeError("rocm_host_identity_failed")
    if census["user_name"].casefold() != "cody":
        raise RuntimeError("rocm_user_identity_failed")
    if not any("Ryzen 7 3700X" in cpu for cpu in census["cpu"]):
        raise RuntimeError("rocm_cpu_identity_failed")
    if not any("Quadro K600" in card["Name"] for card in census["video"]):
        raise RuntimeError("rocm_display_gpu_identity_failed")
    cards = {card["Name"]: card["DriverVersion"] for card in census["video"]}
    device_name = "AMD Radeon RX 5700 XT"
    if device_name not in cards or not torch.cuda.is_available():
        raise RuntimeError("rocm_target_device_unavailable")
    if torch.cuda.device_count() != 1 or torch.cuda.get_device_name(0) != device_name:
        raise RuntimeError("rocm_compute_device_identity_failed")
    hip = torch.version.hip
    props = torch.cuda.get_device_properties(0)
    arch = getattr(props, "gcnArchName", "")
    if not hip or not arch.startswith("gfx1010"):
        raise RuntimeError(f"rocm_stack_unqualified: hip={hip}, arch={arch}")
    if census["serving"]:
        raise RuntimeError(f"rocm_serving_moratorium: {census['serving']}")
    fingerprint_path = HERE.parents[2] / "docs_dev" / "womb" / "evidence" / "rocm-stack-fingerprint.json"
    expected = json.loads(fingerprint_path.read_text(encoding="utf-8"))
    live = {
        "device_name": device_name,
        "device_arch": arch,
        "driver_version": cards[device_name],
        "torch_version": str(torch.__version__),
        "torch_hip_version": str(hip),
    }
    for key, value in live.items():
        if expected.get(key) != value:
            raise RuntimeError(f"rocm_fingerprint_mismatch:{key}")
    fingerprint = hashlib.sha256(json.dumps(expected, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    context = {**live, "host": census["host_name"], "hip_sdk": expected["hip_version"],
               "python": platform.python_version(), "venv": sys.prefix,
               "fingerprint_file": str(fingerprint_path)}
    return torch.device("cuda:0"), fingerprint, context


def assess(gate, sample):
    registry = womb_bars.load_registry()
    minimum = registry["bars"]["stability"][gate]["seconds"]
    if sample.get("suspended") is True or sample.get("device_reset") is True:
        return "reset", "device_reset_or_removed"
    if sample.get("error"):
        return "failed", sample["error"]
    duration = sample.get("seconds")
    if (type(duration) not in (int, float) or not math.isfinite(duration)
            or not minimum <= duration <= minimum + 10):
        return "failed", "invalid_qualification_duration"
    losses = sample.get("losses")
    if (not isinstance(losses, list) or len(losses) < 2
            or not all(type(loss) in (int, float) and math.isfinite(loss) and loss >= 0 for loss in losses)):
        return "failed", "invalid_training_losses"
    if losses[-1] >= losses[0]:
        return "failed", "loss_did_not_descend"
    if gate in ("S3", "S4"):
        probes = sample.get("probes")
        if (not isinstance(probes, list) or len(probes) < 2
                or not all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= probes[0]
                           for v in probes)):
            return "failed", "probe_stability_unproven"
    return "passed", "qualified"


def _owner_s3_s4_equivalence(event, fingerprint, registry):
    try:
        authorization_bytes = COMBINED_S3_S4_AUTH.read_bytes()
        if hashlib.sha256(authorization_bytes).hexdigest() != COMBINED_S3_S4_AUTH_SHA256:
            return False
        authorization = json.loads(authorization_bytes)
        authorized_at = datetime.fromisoformat(authorization["authorized_at_utc"].replace("Z", "+00:00"))
        event_at = datetime.fromisoformat(event["at"].replace("Z", "+00:00"))
        sample = event["sample"]
        requirements = authorization["receipt_requirements"]
        scope = authorization["scope"]
        duration = sample.get("seconds")
        shape = sample.get("qualification_shape") or {}
        return (
            event.get("gate") == requirements["gate"] == "S3"
            and event.get("status") == requirements["status"] == "passed"
            and event.get("reason") == requirements["reason"] == "qualified"
            and event_at > authorized_at
            and event.get("fingerprint") == fingerprint == scope["fingerprint"]
            and event.get("context", {}).get("host") == scope["host"]
            and event.get("context", {}).get("device_name") == scope["device_name"]
            and event.get("context", {}).get("device_arch") == scope["device_arch"]
            and event.get("bar_registry") == womb_bars.identity(registry)
            and type(duration) in (int, float)
            and requirements["minimum_seconds"] <= duration <= requirements["maximum_seconds"]
            and shape.get("batch_size") == requirements["batch_size"]
            and shape.get("sequence_length") == requirements["sequence_length"]
            and sample.get("gpu_sync") == requirements["gpu_sync"]
            and assess("S3", sample) == ("passed", "qualified")
        )
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return False


def standing(events, fingerprint):
    passed = []
    for event in events:
        if event.get("fingerprint") != fingerprint:
            continue
        registry = womb_bars.load_registry()
        receipt = event.get("bar_registry") or {}
        if type(receipt.get("version")) is int and receipt["version"] < registry["version"]:
            continue
        womb_bars.require_identity(registry, receipt, "stability evidence")
        gate = event["gate"]
        outcome, reason = assess(gate, event["sample"])
        if (outcome, reason) != (event["status"], event["reason"]):
            raise ValueError("stability_evidence_verdict_mismatch")
        index = GATES.index(gate)
        if outcome == "reset":
            passed = passed[:index]
        elif outcome == "passed" and index == len(passed):
            passed.append(gate)
            if gate == "S3" and _owner_s3_s4_equivalence(event, fingerprint, registry):
                passed.append("S4")
    return passed[-1] if passed else None


def read_attempts(directory):
    paths = sorted(Path(directory).glob("*.stability.json"))
    return [json.loads(path.read_text(encoding="utf-8")) for path in paths]


def _trainer():
    spec = importlib.util.spec_from_file_location("foundation_trainer", HERE / "train-foundation.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def measure(gate, device, config=None, batch_size=8, sequence_length=32,
            sync_rocm_each_step=False):
    import torch

    trainer = _trainer()
    config = config or trainer.fm.tiny_config(name="F0-qualification", d_model=256,
                                              n_layers=6, n_heads=8, d_ff=896,
                                              vocab_size=32768)
    torch.manual_seed(4819)
    model = trainer.fm.FoundationLM.from_config(config).to(device)
    optimizer = torch.optim.SGD(model.parameters(), lr=0.01, momentum=0.9, foreach=False)
    batch, weights = trainer._rows_to_batch(
        [{"text": f"Womb stability qualification sequence {index}"} for index in range(batch_size)],
        config["vocab_size"], length=sequence_length)
    probes, probe_weights = trainer._rows_to_batch(
        [{"text": f"Held-out continuity observation {index}"} for index in range(max(4, batch_size // 4))],
        config["vocab_size"], length=sequence_length)
    batch, weights, probes, probe_weights = (tensor.to(device)
                                           for tensor in (batch, weights, probes, probe_weights))
    duration = womb_bars.load_registry()["bars"]["stability"][gate]["seconds"]
    started = time.monotonic()
    samples, probe_scores = [], []
    count, next_sample = 0, 0
    sample = {"losses": samples, "probes": probe_scores,
              "model_config": config, "batch_shape": list(batch.shape)}
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings("error", message=r".*(?:fall back|fallback).*CPU.*")
            while time.monotonic() - started < duration:
                loss = trainer.training_step(model, optimizer, batch, weights)
                if sync_rocm_each_step:
                    torch.cuda.synchronize(device)
                count += 1
                elapsed = time.monotonic() - started
                if elapsed >= next_sample:
                    samples.append(loss)
                    next_sample = elapsed + 15
                    if gate in ("S3", "S4"):
                        model.eval()
                        with torch.no_grad():
                            probe_scores.append(trainer.language_loss(model, probes, probe_weights).item())
                        model.train()
            if count > 1:
                samples.append(loss)
    except Exception as exc:
        sample["error"] = f"{type(exc).__name__}: {exc}"
        detail = str(exc).casefold()
        sample["suspended"] = any(value in detail for value in
                                  ("suspended", "device removed", "device reset",
                                   "dxgi_error_device_hung", "timeout detection and recovery", "tdr",
                                   "hiperrorlaunchfailure", "launch failure"))
    sample.update(seconds=time.monotonic() - started, steps=count)
    return sample


def record_attempt(directory, gate, fingerprint, context, sample):
    outcome, reason = assess(gate, sample)
    event = {
        "gate": gate, "status": outcome, "reason": reason, "sample": sample,
        "fingerprint": fingerprint, "context": context,
        "bar_registry": womb_bars.identity(womb_bars.load_registry()),
        "at": datetime.now(timezone.utc).isoformat(),
    }
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{time.time_ns()}-{uuid.uuid4().hex[:8]}.stability.json"
    staging = path.with_suffix(".tmp")
    with staging.open("x", encoding="utf-8") as target:
        json.dump(event, target, allow_nan=False, indent=2)
        target.flush()
        os.fsync(target.fileno())
    staging.replace(path)
    return event


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--attempt", choices=GATES)
    parser.add_argument("--config", type=Path, help="Exact proposed model config")
    parser.add_argument("--stack", choices=("rocm", "directml"), default="rocm")
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--sequence-length", type=int, default=128)
    args = parser.parse_args()
    fingerprint, context = None, {}
    try:
        stack = rocm_stack if args.stack == "rocm" else directml_stack
        device, fingerprint, context = stack()
        prior = standing(read_attempts(args.evidence), fingerprint)
        if not args.attempt:
            print(json.dumps({"held": prior, "fingerprint": fingerprint, "context": context}))
            return 0 if prior else 2
        index = GATES.index(args.attempt)
        if index and (prior is None or GATES.index(prior) < index - 1):
            raise RuntimeError("stability_preceding_gate_unqualified")
        config = json.loads(args.config.read_text(encoding="utf-8")) if args.config else None
        if args.batch_size < 1 or args.sequence_length < 2:
            raise ValueError("qualification_shape_invalid")
        with womb_ledger.exclusive(gpu_lock_path()):
            sample = measure(args.attempt, device, config, args.batch_size, args.sequence_length,
                             sync_rocm_each_step=args.stack == "rocm")
            sample["qualification_shape"] = {"batch_size": args.batch_size,
                                             "sequence_length": args.sequence_length}
            sample["gpu_sync"] = "after_each_training_step" if args.stack == "rocm" else "framework_default"
    except Exception as exc:
        if not args.attempt:
            parser.exit(2, f"womb-stability: {exc}\n")
        sample = {"error": f"{type(exc).__name__}: {exc}"}
    if args.attempt:
        event = record_attempt(args.evidence, args.attempt, fingerprint, context, sample)
        print(json.dumps(event))
        return 0 if event["status"] == "passed" else 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

