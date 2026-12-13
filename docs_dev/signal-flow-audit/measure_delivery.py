"""Isolated sequential PFC write cost and delivery backlog. Linux only."""
import importlib.util
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "delivery", ROOT / "skills/thalamus-memory/scripts/delivery-receipts.py")
delivery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(delivery)
SCRIPT = "scripts/note-uncertainty.sh"
TARGET = "prefrontal-cortex-memory"
HANDLER = ROOT / "skills" / TARGET / SCRIPT
COUNT = 32


def size(root):
    return sum(p.stat().st_size for p in root.rglob("*") if p.is_file())


def measure(root, tracked):
    memory = root / "memory"
    memory.mkdir(parents=True)
    receipts = memory / "thalamus-delivery-receipts"
    env = {"PATH": os.environ["PATH"], "HOME": str(root), "WORKSPACE": str(root)}
    pending = []
    result = {}
    elapsed = []
    with patch.dict(os.environ, env, clear=True):
        if tracked:
            start = time.perf_counter()
            for index in range(COUNT):
                pending.append(delivery.prepare(receipts, "insula-memory", "interoceptive_discrepancy",
                                                TARGET, SCRIPT, json.dumps({"signal_id": str(index)})))
            result["prepare_ms"] = round(1000 * (time.perf_counter() - start), 2)
            result["backlog_before"] = delivery.summarize(receipts)["counts"]
        for index in range(COUNT):
            value = (index + 1) / 100
            args = ["--value", str(value)]
            start = time.perf_counter()
            if tracked:
                if delivery.run(receipts, pending[index], HANDLER, args) != 0:
                    raise RuntimeError("unconfirmed write")
            else:
                subprocess.run(["bash", HANDLER, *args], check=True, timeout=10, stdout=subprocess.DEVNULL)
            elapsed.append(1000 * (time.perf_counter() - start))
            if json.loads((memory / "pfc-uncertainty.json").read_bytes())["interoceptiveDiscrepancy"] != value:
                raise RuntimeError("incorrect state")
        result.update(median_ms=round(statistics.median(elapsed), 2),
                      p95_ms=round(sorted(elapsed)[30], 2), verified_values=COUNT)
        if tracked:
            result["duplicate_claims_refused"] = sum(
                delivery.run(receipts, key, HANDLER, ["--value", "0"]) == 3 for key in pending)
            result["backlog_after"] = delivery.summarize(receipts)["counts"]
            result["receipt_bytes"] = size(receipts)
            delivery.compact(receipts, 4)
            result["bytes_keep_four"] = size(receipts)
    return result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        print(json.dumps({"system": platform.release(), "python": platform.python_version(),
                          "direct": measure(Path(temp) / "direct", False),
                          "tracked": measure(Path(temp) / "tracked", True)}, sort_keys=True))
