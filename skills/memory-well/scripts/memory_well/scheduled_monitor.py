"""Opt-in, metadata-only capture monitor for the existing brain daemon."""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import subprocess
import tempfile

from .capture_health import assess

CONFIG = ".memory-well-monitor.json"
RECEIPT = "run/memory-well-monitor.json"


def _write_receipt(path: pathlib.Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         delete=False) as stream:
            temp = pathlib.Path(stream.name)
            json.dump(value, stream, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def run(workspace: pathlib.Path, now: dt.datetime) -> tuple[dict, int]:
    config_path = workspace / CONFIG
    if not config_path.exists():
        return {"status": "not_configured", "healthy": False}, 0
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        root = pathlib.Path(config["well_home"])
        interval = config["sweep_interval_seconds"]
        if not root.is_absolute() or type(interval) is not int or interval <= 0:
            raise ValueError("invalid monitor configuration")
        result = assess(root, 2 * interval, now)
    except (OSError, ValueError, TypeError, KeyError):
        result = {"status": "monitor_config_invalid", "healthy": False}
    receipt_path = workspace / RECEIPT
    # Publish only fixed health metadata. No conversation text, citations,
    # source paths, configuration values, or ledger hashes enter the bus.
    previous = {}
    try:
        previous = json.loads(receipt_path.read_text(encoding="utf-8"))
        if not isinstance(previous, dict):
            previous = {}
    except (OSError, ValueError):
        pass
    # Publish the observation before notifying asynchronous consumers.
    # A crash before final delivery publication remains visible as pending.
    try:
        _write_receipt(receipt_path, {**result, "checked_at": now.isoformat(),
                                     "signal_delivery": "pending"})
    except OSError:
        return {**result, "receipt_status": "write_failed"}, 3
    delivery = "not_needed"
    if (not result["healthy"] or previous.get("healthy") is not True
            or previous.get("signal_delivery") in ("failed", "pending")):
        delivery = "failed"
        try:
            proc = subprocess.run(
                ["bash", str(workspace / "core/signaling/publish.sh"),
                 "--type", "health", "--source", "memory-well",
                 "--signal", "capture_health", "--target", "thalamus-memory",
                 "--intensity", "0.2" if result["healthy"] else "0.8",
                 "--payload", json.dumps(
                     {key: result[key] for key in
                      ("status", "healthy", "age_seconds", "verify_status",
                       "index_status", "pending_batch") if key in result},
                     sort_keys=True)],
                env={**os.environ, "WORKSPACE": str(workspace)},
                capture_output=True, text=True, timeout=20, check=False)
            # The shared publisher returns zero even when a write is dropped.
            if proc.returncode == 0 and not proc.stderr.strip():
                delivery = "published"
        except (OSError, subprocess.SubprocessError):
            pass
    receipt = {**result, "checked_at": now.isoformat(), "signal_delivery": delivery}
    try:
        _write_receipt(receipt_path, receipt)
    except OSError:
        return {**receipt, "receipt_status": "write_failed"}, 3
    return receipt, 3 if delivery == "failed" else (0 if result["healthy"] else 2)


def main() -> int:
    value = os.environ.get("WORKSPACE")
    if not value:
        print(json.dumps({"status": "workspace_unconfigured", "healthy": False}))
        return 3
    receipt, code = run(pathlib.Path(value), dt.datetime.now(dt.timezone.utc))
    print(json.dumps(receipt, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
