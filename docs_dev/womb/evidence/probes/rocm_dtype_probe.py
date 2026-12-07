"""One bounded ROCm dtype probe per fresh process."""
import json
import sys
import torch


def main(kind):
    assert torch.cuda.get_device_name(0) == "AMD Radeon RX 5700 XT"
    device = torch.device("cuda:0")
    dtype = torch.float16 if kind == "fp16" else torch.bfloat16
    torch.manual_seed(991)
    model = torch.nn.Linear(32, 16).to(device=device, dtype=torch.float32)
    optimizer = torch.optim.SGD(model.parameters(), lr=0.01)
    x = torch.randn(4, 32, device=device)
    y = torch.randn(4, 16, device=device)
    before = model.weight.detach().clone()
    optimizer.zero_grad(set_to_none=True)
    with torch.autocast(device_type="cuda", dtype=dtype):
        loss = torch.nn.functional.mse_loss(model(x), y)
    loss.backward()
    optimizer.step()
    torch.cuda.synchronize(device)
    out = {"kind": kind, "dtype": str(dtype), "loss": float(loss.item()),
           "finite": bool(torch.isfinite(loss)),
           "weight_update": float((model.weight-before).abs().max().item()),
           "device": torch.cuda.get_device_name(0)}
    print(json.dumps(out, sort_keys=True))
    assert out["finite"] and out["weight_update"] > 0


if __name__ == "__main__":
    main(sys.argv[1])
