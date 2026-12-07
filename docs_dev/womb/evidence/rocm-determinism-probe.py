"""Fresh-process deterministic manual-loop probe on ROCm."""
import hashlib
import json
import torch


def main():
    assert torch.cuda.get_device_name(0) == "AMD Radeon RX 5700 XT"
    torch.manual_seed(20261207)
    model = torch.nn.Sequential(torch.nn.Linear(32, 64), torch.nn.GELU(),
                                torch.nn.Linear(64, 16)).cuda()
    optimizer = torch.optim.SGD(model.parameters(), lr=0.01, momentum=0.9, foreach=False)
    x = torch.randn(8, 32, device="cuda")
    y = torch.randn(8, 16, device="cuda")
    losses = []
    for _ in range(20):
        optimizer.zero_grad(set_to_none=True)
        loss = torch.nn.functional.mse_loss(model(x), y)
        loss.backward()
        optimizer.step()
        losses.append(float(loss.item()))
    torch.cuda.synchronize()
    digest = hashlib.sha256(b"".join(t.detach().cpu().contiguous().numpy().tobytes()
                                      for t in model.parameters())).hexdigest()
    print(json.dumps({"device": torch.cuda.get_device_name(0), "seed": 20261207,
                      "steps": len(losses), "first_loss": losses[0], "last_loss": losses[-1],
                      "parameter_sha256": digest,
                      "deterministic_algorithms": torch.are_deterministic_algorithms_enabled()},
                     sort_keys=True))


if __name__ == "__main__":
    main()
