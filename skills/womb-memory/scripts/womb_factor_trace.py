"""Durable ATen operator trace for the single-step low-rank coverage probe."""
import argparse
from collections.abc import Mapping
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import warnings

import torch
from torch.utils._python_dispatch import TorchDispatchMode

import womb_bars
import womb_blocks
import womb_ledger
import womb_stability
import womb_wiring


def _tensors(value):
    if isinstance(value, torch.Tensor):
        yield value
    elif isinstance(value, Mapping):
        for item in value.values():
            yield from _tensors(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _tensors(item)


class Trace(TorchDispatchMode):
    def __init__(self, stream, *, synchronize=False):
        super().__init__()
        self.stream = stream
        self.synchronize = synchronize
        self.stage = "prepare"
        self.operation = 0

    def emit(self, state, **detail):
        value = {"at": datetime.now(timezone.utc).isoformat(), "state": state, **detail}
        self.stream.write(json.dumps(value, separators=(",", ":")) + "\n")
        self.stream.flush()

    def mark(self, stage):
        self.stage = stage
        self.emit("stage", stage=stage)

    def __torch_dispatch__(self, func, types, args=(), kwargs=None):
        kwargs = kwargs or {}
        self.operation += 1
        device_inputs = [{"shape": list(tensor.shape), "dtype": str(tensor.dtype),
                          "device": str(tensor.device)} for tensor in _tensors((args, kwargs))]
        operation = {"number": self.operation, "operator": str(func), "stage": self.stage}
        self.emit("started", **operation, tensors=device_inputs)
        phase = "dispatch"
        try:
            result = func(*args, **kwargs)
            if self.synchronize:
                phase = "readback"
                for tensor in _tensors(result):
                    if tensor.device.type != "cpu":
                        tensor.detach().cpu()
        except (RuntimeError, UserWarning, NotImplementedError) as exc:
            self.emit("failed", **operation, phase=phase, error=str(exc))
            os.fsync(self.stream.fileno())
            raise
        self.emit("returned", **operation)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", required=True, type=Path)
    parser.add_argument("--directml", action="store_true")
    parser.add_argument("--rocm", action="store_true")
    parser.add_argument("--memory", type=Path)
    parser.add_argument("--synchronize", action="store_true")
    args = parser.parse_args()
    device = torch.device("cpu")
    scope = {"device": str(device), "kind": "cpu_fixture"}
    if (args.directml or args.rocm) and not args.memory:
        parser.error("GPU tracing requires the factory memory store")
    with args.trace.open("x", encoding="utf-8") as stream:
        trace = Trace(stream, synchronize=args.synchronize)
        try:
            if args.directml or args.rocm:
                root = Path(__file__).resolve().parents[3]
                freeze = womb_wiring.require_frozen_alphabet(root, args.memory)
                with womb_ledger.exclusive(womb_stability.gpu_lock_path()), warnings.catch_warnings():
                    warnings.filterwarnings("error", message=r".*(?:fall back|fallback).*CPU.*")
                    stack = womb_stability.rocm_stack if args.rocm else womb_stability.directml_stack
                    device, fingerprint, context = stack()
                    scope = {"device": str(device), "kind": "device_diagnostic", "context": context,
                             "fingerprint": fingerprint, "alphabet": freeze}
                    trace.emit("probe_started", **scope)
                    with trace:
                        report = womb_blocks.factor_op_coverage(device, observe=trace.mark)
            else:
                trace.emit("probe_started", **scope)
                with trace:
                    report = womb_blocks.factor_op_coverage(device, observe=trace.mark)
        except (OSError, ValueError, RuntimeError, UserWarning, NotImplementedError) as exc:
            trace.emit("probe_failed", **scope, error=str(exc))
            os.fsync(stream.fileno())
            if scope["kind"] == "device_diagnostic" and any(
                signal in str(exc).lower() for signal in ("suspended", "device removed", "device hung")
            ):
                store = args.memory / "womb-stability"
                held = womb_stability.standing(womb_stability.read_attempts(store), scope["fingerprint"])
                womb_stability.record_attempt(
                    store, held or "S1", scope["fingerprint"], scope["context"],
                    {"suspended": True, "operation": "low_rank_operator_trace", "error": str(exc),
                     "trace_path": str(args.trace)}
                )
            parser.exit(2, f"womb-factor-trace: {exc}\n")
        trace.emit("probe_passed", **scope, verdict=report, bar_registry=womb_bars.identity(womb_bars.load_registry()))
        os.fsync(stream.fileno())
    print(json.dumps({"trace": str(args.trace), "operators": trace.operation, "scope": scope, "verdict": report}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

