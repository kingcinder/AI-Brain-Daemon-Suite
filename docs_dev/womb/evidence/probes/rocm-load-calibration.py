"""Short GPU-load and peak-memory check for qualification shape selection."""
import json
import time
import torch
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "skills" / "womb-memory" / "scripts"))
import womb_stability


def main():
    device, fingerprint, context = womb_stability.rocm_stack()
    batch_size, sequence_length = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (32, 128)
    trainer = womb_stability._trainer()
    cfg = trainer.fm.tiny_config(name="ROCm-load-calibration", d_model=256,
                                 n_layers=6, n_heads=8, d_ff=896, vocab_size=32768)
    model = trainer.fm.FoundationLM.from_config(cfg).to(device)
    optimizer = torch.optim.SGD(model.parameters(), lr=0.01, momentum=0.9, foreach=False)
    rows = [{"text": f"ROCm qualification calibration example {i}"} for i in range(batch_size)]
    ids, weights = trainer._rows_to_batch(rows, cfg["vocab_size"], length=sequence_length)
    ids, weights = ids.to(device), weights.to(device)
    torch.cuda.reset_peak_memory_stats(device)
    start = time.monotonic()
    losses = []
    while time.monotonic() - start < 60:
        losses.append(trainer.training_step(model, optimizer, ids, weights))
    torch.cuda.synchronize(device)
    print(json.dumps({"fingerprint": fingerprint, "context": context,
                      "batch_shape": list(ids.shape), "steps": len(losses),
                      "first_loss": losses[0], "last_loss": losses[-1],
                      "peak_allocated_bytes": torch.cuda.max_memory_allocated(device),
                      "peak_reserved_bytes": torch.cuda.max_memory_reserved(device),
                      "seconds": time.monotonic()-start}, sort_keys=True))


if __name__ == "__main__":
    main()
