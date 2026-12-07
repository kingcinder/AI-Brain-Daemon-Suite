"""Bounded, disposable ROCm smoke proof for the RX 5700 XT."""
import hashlib
import json
import math
from pathlib import Path

import torch


EXPECTED_DEVICE = "AMD Radeon RX 5700 XT"
MATMUL_MAX_ABS_ERROR = 1e-4


def main():
    device_count = torch.cuda.device_count()
    assert device_count == 1, f"expected one compute device, got {device_count}"
    device_name = torch.cuda.get_device_name(0)
    assert device_name == EXPECTED_DEVICE, f"wrong device: {device_name}"
    device = torch.device("cuda:0")

    torch.manual_seed(42006)
    a = torch.randn(64, 64, dtype=torch.float32)
    b = torch.randn(64, 64, dtype=torch.float32)
    expected = a @ b
    actual = (a.to(device) @ b.to(device)).cpu()
    max_abs_error = (actual - expected).abs().max().item()
    matmul_pass = math.isfinite(max_abs_error) and max_abs_error <= MATMUL_MAX_ABS_ERROR

    torch.manual_seed(42007)
    model = torch.nn.Linear(16, 8).to(device)
    optimizer = torch.optim.SGD(model.parameters(), lr=0.01)
    x = torch.randn(4, 16, device=device)
    y = torch.randn(4, 8, device=device)
    before = model.weight.detach().clone()
    optimizer.zero_grad(set_to_none=True)
    loss_before = torch.nn.functional.mse_loss(model(x), y)
    loss_before.backward()
    optimizer.step()
    torch.cuda.synchronize(device)
    loss_after = torch.nn.functional.mse_loss(model(x), y)
    change = (model.weight.detach() - before).abs().max().item()
    train_pass = all(math.isfinite(v) for v in (loss_before.item(), loss_after.item(), change)) and change > 0

    summary = {
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "tests": {
            "fp32_matmul": {"max_abs_error_allowed": MATMUL_MAX_ABS_ERROR, "passed": bool(matmul_pass)},
            "fp32_sgd_step": {"finite_loss_required": True, "nonzero_weight_update_required": True, "passed": bool(train_pass)},
        },
    }
    output = {
        "device_name": device_name,
        "torch_version": torch.__version__,
        "torch_hip_version": torch.version.hip,
        "max_abs_error": max_abs_error,
        "loss_before": loss_before.item(),
        "loss_after": loss_after.item(),
        "max_weight_change": change,
        "summary": summary,
    }
    print(json.dumps(output, sort_keys=True, separators=(",", ":")))
    if not (matmul_pass and train_pass):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
