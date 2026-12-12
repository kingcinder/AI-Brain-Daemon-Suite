"""Read-only capture monitor; invoke independently of ingestion."""
import argparse
import datetime as dt
import json
import os
import pathlib

UTC = dt.timezone.utc

def assess(root: pathlib.Path, max_age_seconds: int, now: dt.datetime) -> dict:
    if max_age_seconds <= 0:
        raise ValueError("capture age budget must be positive")
    try:
        status = json.loads((root / "state/capture-status.json").read_text(encoding="utf-8"))
        watermark = json.loads((root / "state/capture-watermarks/conversation-wire-sweep.json").read_text(encoding="utf-8"))
        stamp = dt.datetime.fromisoformat(status["updated_at"].replace("Z", "+00:00"))
        age = (now - stamp).total_seconds()
        if (status["status"] != "captured"
                or not isinstance(status["run"], str) or not status["run"].strip()
                or status["run"] != watermark["last_run"]
                or type(status["last_seq"]) is not int or status["last_seq"] < 0
                or type(watermark["last_seq"]) is not int
                or status["last_seq"] != watermark["last_seq"]
                or status["updated_at"] != watermark["updated_at"]):
            return {"status": "inconsistent_capture", "healthy": False}
        if age < 0:
            return {"status": "future_capture_timestamp", "healthy": False}
        return {"status": "current" if age <= max_age_seconds else "missed_capture",
                "healthy": age <= max_age_seconds, "age_seconds": int(age)}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {"status": "capture_evidence_unavailable", "healthy": False}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-age-seconds", required=True, type=int)
    args = parser.parse_args()
    if args.max_age_seconds <= 0:
        parser.error("capture age budget must be positive")
    root = pathlib.Path(os.environ.get("WELL_HOME", "/home/hatch/workspace/memory-well"))
    result = assess(root, args.max_age_seconds, dt.datetime.now(UTC))
    print(json.dumps(result, sort_keys=True))
    return 0 if result["healthy"] else 2

if __name__ == "__main__":
    raise SystemExit(main())
