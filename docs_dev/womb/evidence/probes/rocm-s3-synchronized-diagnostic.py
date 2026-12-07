"""Reproduce failed S3 workload with HIP launch serialization and phase sync."""
import json
import os
serialization = os.environ.get("WOMB_SERIALIZE_KERNEL", "3")
if serialization == "0":
    os.environ.pop("AMD_SERIALIZE_KERNEL", None)
else:
    os.environ["AMD_SERIALIZE_KERNEL"] = serialization
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "skills" / "womb-memory" / "scripts"))
import torch
import womb_stability
import womb_ledger


def main():
    device, fingerprint, context = womb_stability.rocm_stack()
    trainer = womb_stability._trainer()
    config = trainer.fm.tiny_config(name="F0-qualification", d_model=256,
                                    n_layers=6, n_heads=8, d_ff=896,
                                    vocab_size=32768)
    model = trainer.fm.FoundationLM.from_config(config).to(device)
    optimizer = torch.optim.SGD(model.parameters(), lr=0.01, momentum=0.9, foreach=False)
    batch, weights = trainer._rows_to_batch(
        [{"text": f"Womb stability qualification sequence {i}"} for i in range(64)],
        config["vocab_size"], length=128)
    batch, weights = batch.to(device), weights.to(device)
    torch.cuda.reset_peak_memory_stats(device)
    started = time.monotonic()
    deadline = started + 720
    losses, count, phase = [], 0, "setup"
    error = None
    phase_sync = os.environ.get("WOMB_PHASE_SYNC", "1") != "0"

    def observe(name):
        nonlocal phase
        phase = name
        if phase_sync:
            torch.cuda.synchronize(device)

    try:
        with womb_ledger.exclusive(womb_stability.gpu_lock_path()):
            while time.monotonic() < deadline:
                phase = "training_step"
                loss = trainer.training_step(model, optimizer, batch, weights, observe=observe)
                phase = "end_of_step_sync"
                torch.cuda.synchronize(device)
                losses.append(loss)
                count += 1
    except Exception as exc:
        error = {"type": type(exc).__name__, "message": str(exc),
                 "phase": phase, "step": count + 1, "traceback": traceback.format_exc()}
    result = {"status": "passed" if error is None else "failed", "seconds": time.monotonic() - started,
              "steps": count, "shape": [64, 128], "first_loss": losses[0] if losses else None,
              "last_loss": losses[-1] if losses else None, "error": error,
              "peak_allocated_bytes": torch.cuda.max_memory_allocated(device),
              "peak_reserved_bytes": torch.cuda.max_memory_reserved(device),
              "fingerprint": fingerprint, "context": context,
              "hip_serialization": os.environ.get("AMD_SERIALIZE_KERNEL", "disabled"),
              "phase_sync": phase_sync, "end_step_sync": True}
    mode = "step-sync" if serialization == "0" and not phase_sync else (
        "native" if serialization == "0" else f"serial-{serialization}")
    output = Path(__file__).with_name(Path(__file__).stem + f"-{mode}.json")
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(result, separators=(",", ":")))
    return 0 if error is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
