"""Metadata-only recovery preflight; not a substitute for full verification."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import sqlite3
import time

from .capture_health import assess
from .locking import whole_run_lock

ZERO = "0" * 64


def inspect(root: pathlib.Path, state: pathlib.Path, interval: int,
            now: dt.datetime) -> dict:
    started = time.monotonic()
    checks = {}
    counts = {}
    head = ZERO
    try:
        if interval <= 0 or now.tzinfo is None:
            raise ValueError("invalid input")
        if not root.is_dir():
            raise FileNotFoundError("well missing")
        with whole_run_lock(root):
            count = 0
            with (root / "ledger.jsonl").open("rb") as stream:
                for line in stream:
                    row = json.loads(line)
                    count += 1
                    if row["seq"] != count or not re.fullmatch("[0-9a-f]{64}", row["hash"]):
                        raise ValueError("invalid sequence or hash")
                    head = row["hash"]
            counts["ledger_records"] = count
            checks["ledger_nonempty"] = count > 0
            last = None
            with (root / "manifests/INDEX.jsonl").open("rb") as stream:
                for line in stream:
                    last = json.loads(line)
            if last is None or not re.fullmatch("[A-Za-z0-9_-]+", last["batch_id"]):
                raise ValueError("invalid batch index")
            raw = (root / "manifests" / ("batch-" + last["batch_id"] + ".json")).read_bytes()
            manifest = json.loads(raw)
            seq_range = manifest["seq_range"]
            checks["batch_head_matches"] = (
                hashlib.sha256(raw).hexdigest() == last["manifest_sha256"]
                and manifest["batch_id"] == last["batch_id"]
                and last["head_hash_after"] == manifest["hash_range"]["head_hash_after"] == head
                and (seq_range is None or seq_range["last"] == count))
            checks["no_pending_batch"] = not any(
                (root / "manifests/staging").glob("*.pending.json"))
            db = sqlite3.connect((root / "index.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
            try:
                indexed = db.execute("SELECT COUNT(*) FROM turns").fetchone()[0]
                meta = dict(db.execute("SELECT key,value FROM meta"))
                counts["index_records"] = indexed
                checks["index_matches"] = (indexed == count and
                    meta.get("ledger_head_seq") == str(count) and
                    meta.get("record_count") == str(count) and
                    meta.get("ledger_head_hash") == head)
            finally:
                db.close()
            checks["capture_current"] = assess(root, 2 * interval, now)["healthy"]
            # Require a separate state directory and a nonempty existing anchor.
            # The independent full verifier, not this preflight, validates its chain.
            external = not state.resolve().is_relative_to(root.resolve())
            checks["external_anchor_present"] = (
                external and (state / "anchors.jsonl").is_file()
                and (state / "anchors.jsonl").stat().st_size > 0)
            status = json.loads((state / "status.json").read_text(encoding="utf-8"))
            checks["full_verification_current"] = (
                status.get("last_status") == "PASS"
                and status.get("last_full_status") == "PASS"
                and status.get("verified_head_seq") == count
                and status.get("verified_head_hash") == head)
    except RuntimeError:
        return {"status": "DEFERRED", "reason": "ledger_lock_busy",
                "duration_seconds": round(time.monotonic() - started, 3)}
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, AttributeError):
        checks["evidence_readable"] = False
    else:
        checks["evidence_readable"] = True
    return {"status": "PASS" if checks and all(checks.values()) else "FAIL",
            "mode": "head_and_counts_not_full_chain_verification", "checks": checks,
            **counts, "ledger_head_hash": head,
            "duration_seconds": round(time.monotonic() - started, 3)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=pathlib.Path, required=True)
    parser.add_argument("--state", type=pathlib.Path, required=True)
    parser.add_argument("--sweep-interval-seconds", type=int, required=True)
    args = parser.parse_args()
    if args.sweep_interval_seconds <= 0:
        parser.error("sweep interval must be positive")
    result = inspect(args.root, args.state, args.sweep_interval_seconds,
                     dt.datetime.now(dt.timezone.utc))
    print(json.dumps(result, sort_keys=True))
    return {"PASS": 0, "FAIL": 2, "DEFERRED": 3}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
