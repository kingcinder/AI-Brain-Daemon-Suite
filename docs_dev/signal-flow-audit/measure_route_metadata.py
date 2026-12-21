"""Bounded receipt preparation measurements on registered synthetic routes.

Measures metadata only. Windows substitutes fsync and directory handles;
those timings cannot establish POSIX durability or dispatch performance.
"""
import importlib.util
import json
import os
from pathlib import Path
import platform
import statistics
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "delivery", ROOT / "skills/thalamus-memory/scripts/delivery-receipts.py")
delivery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(delivery)
spec = importlib.util.spec_from_file_location("routes", Path(__file__).with_name("route_inventory.py"))
routes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(routes)
COUNT = 12
CASES = [("insula-memory", "interoceptive_discrepancy"),
         ("acc-error-memory", "critical_pattern"), ("memory-well", "capture_health")]


def measure(root, source, signal, targets):
    elapsed, duplicates = [], 0
    for index in range(COUNT):
        raw = json.dumps({"signal_id": f"fixture-{index}", "payload": {"value": index}})
        for target, script in targets:
            start = time.perf_counter()
            key = delivery.prepare(root, source, signal, target, script, raw)
            elapsed.append(1000 * (time.perf_counter() - start))
            duplicates += delivery.prepare(root, source, signal, target, script, raw) == key
    summary = delivery.summarize(root)
    expected = COUNT * len(targets)
    if summary["counts"].get("pending") != expected or duplicates != expected:
        raise RuntimeError("unexpected receipt count or identity")
    sizes = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
    return {"source": source, "signal": signal, "fanout": len(targets), "events": COUNT,
            "prepared": expected, "duplicate_prepares_same_id": duplicates,
            "median_ms": round(statistics.median(elapsed), 3),
            "p95_ms": round(sorted(elapsed)[max(0, (95 * len(elapsed) + 99) // 100 - 1)], 3),
            "pending": summary["counts"]["pending"], "bytes": sizes}


def main():
    entries = routes.inventory()["entries"]
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        sentinel = base / "sync-placeholder"
        sentinel.touch()
        original_open = os.open
        def open_fixture(path, flags, *args, **kwargs):
            if os.name == "nt" and os.path.isdir(path):
                return original_open(sentinel, os.O_RDONLY)
            return original_open(path, flags, *args, **kwargs)
        sync = os.fsync if os.name != "nt" else lambda fd: None
        with patch.object(os, "open", open_fixture), patch.object(os, "fsync", sync):
            results = []
            for index, (source, signal) in enumerate(CASES):
                targets = [(r["handler"].split("/", 1)[0], r["handler"].split("/", 1)[1])
                           for r in entries if (r["source"], r["signal"]) == (source, signal)]
                if not targets:
                    raise RuntimeError("missing registered route")
                results.append(measure(base / str(index), source, signal, targets))
        print(json.dumps({"scope": "receipt preparation only; no dispatch or live budget",
                          "fsync": "substituted" if os.name == "nt" else "real",
                          "platform": platform.system(), "python": platform.python_version(),
                          "results": results}, sort_keys=True))


if __name__ == "__main__":
    main()
