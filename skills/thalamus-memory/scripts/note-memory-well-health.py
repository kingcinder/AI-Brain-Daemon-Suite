"""Consume a Memory Well health notification without touching its ledger."""
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import tempfile

STATUSES = {"current", "missed_capture", "inconsistent_capture",
            "future_capture_timestamp", "capture_evidence_unavailable",
            "monitor_config_invalid", "pending_batch", "verify_failed", "index_stale",
            "ledger_unavailable", "index_unavailable", "verify_stale", "verify_unavailable",
            "verify_unknown", "index_unknown", "receipt_ledger_mismatch"}


def observation(workspace, now):
    if not (workspace / ".memory-well-monitor.json").is_file():
        return {"status": "not_configured", "healthy": False}
    try:
        value = json.loads((workspace / "run/memory-well-monitor.json").read_text(encoding="utf-8"))
        stamp = dt.datetime.fromisoformat(value["checked_at"].replace("Z", "+00:00"))
        age = (now - stamp).total_seconds()
        status = value["status"]
        if status not in STATUSES or type(value["healthy"]) is not bool:
            raise ValueError("invalid observation")
        if value["healthy"] != (status == "current"):
            raise ValueError("inconsistent observation")
        if not 0 <= age <= 3600:
            return {"status": "monitor_receipt_stale", "healthy": False}
        result = {"status": status, "healthy": value["healthy"],
                  "observed_at": stamp.isoformat()}
        if type(value.get("age_seconds")) is int and value["age_seconds"] >= 0:
            result["age_seconds"] = value["age_seconds"]
        return result
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {"status": "monitor_receipt_unavailable", "healthy": False}


def receive(workspace, now):
    # The event is a wake-up, not the source of truth. Re-read the latest
    # committed observation even when an older notification was delayed.
    value = observation(workspace, now)
    value["handled_at"] = now.isoformat()
    path = workspace / "run/memory-well-thalamus.json"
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
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return value


if __name__ == "__main__":
    workspace = pathlib.Path(os.environ["WORKSPACE"])
    observation_receipt = receive(workspace, dt.datetime.now(dt.timezone.utc))
    if os.environ.get("THALAMUS_RECEIPT_ID"):
        expected = {k: observation_receipt[k] for k in ("status", "healthy", "handled_at")}
        subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("delivery-receipts.py")),
                        "ack", os.environ["THALAMUS_RECEIPT_DIR"], os.environ["THALAMUS_RECEIPT_ID"],
                        "thalamus-memory", json.dumps(expected)], check=True)
