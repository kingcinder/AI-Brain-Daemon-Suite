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
from .verify import _anchor_digest

ZERO = "0" * 64


def inspect(root: pathlib.Path, state: pathlib.Path, interval: int,
            now: dt.datetime) -> dict:
    started = time.monotonic()
    checks = {}
    counts = {}
    head = ZERO
    try:
        if type(interval) is not int or interval <= 0 or now.tzinfo is None:
            raise ValueError("invalid input")
        if not root.is_dir():
            raise FileNotFoundError("well missing")
        with whole_run_lock(root):
            count = 0
            # Compare ordered index keys with the ledger while scanning it.
            # Matching counts and cached metadata alone can mask a stale row.
            indexed_keys = hashlib.sha256()
            ledger_keys = hashlib.sha256()
            with (root / "ledger.jsonl").open("rb") as stream:
                for line in stream:
                    row = json.loads(line)
                    count += 1
                    if row["seq"] != count or not re.fullmatch("[0-9a-f]{64}", row["hash"]):
                        raise ValueError("invalid sequence or hash")
                    head = row["hash"]
                    ledger_keys.update(f"{count}:{head}\n".encode("ascii"))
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
                indexed = 0
                for seq, digest in db.execute("SELECT seq, hash FROM turns ORDER BY seq"):
                    indexed_keys.update(f"{seq}:{digest}\n".encode("ascii"))
                    indexed += 1
                meta = dict(db.execute("SELECT key,value FROM meta"))
                counts["index_records"] = indexed
                checks["index_matches"] = (indexed == count and
                    indexed_keys.digest() == ledger_keys.digest() and
                    meta.get("ledger_head_seq") == str(count) and
                    meta.get("record_count") == str(count) and
                    meta.get("ledger_head_hash") == head)
            finally:
                db.close()
            checks["capture_current"] = assess(root, 2 * interval, now, state_dir=state)["healthy"]
            # Check the latest anchor. Historical linkage remains the full verifier's job.
            anchor_path, status_path = state / "anchors.jsonl", state / "status.json"
            external = all(not p.resolve().is_relative_to(root.resolve())
                           for p in (state, anchor_path, status_path))
            checks["external_anchor_present"] = (
                external and anchor_path.is_file() and anchor_path.stat().st_size > 0)
            if not checks["external_anchor_present"] or not status_path.is_file():
                raise ValueError("missing external evidence")
            with anchor_path.open("rb") as stream:
                stream.seek(max(0, anchor_path.stat().st_size - 8192))
                tail = stream.read(8192)
                if not tail.endswith(b"\n"):
                    raise ValueError("incomplete anchor")
                anchor = json.loads(tail[:-1].rsplit(b"\n", 1)[-1])
            status = json.loads(status_path.read_text(encoding="utf-8"))
            checks["anchor_matches"] = (
                type(anchor["head_seq"]) is int and anchor["head_seq"] == count
                and anchor["head_hash"] == head
                and anchor["run_id"] == status["last_run_id"]
                and anchor["anchored_at"] == status["last_full_at"]
                and anchor["anchor_hash"] == _anchor_digest(anchor))
            checks["full_verification_current"] = (
                status.get("last_status") == "PASS"
                and status.get("last_full_status") == "PASS"
                and type(status.get("verified_head_seq")) is int
                and status.get("verified_head_seq") == count
                and status.get("verified_head_hash") == head)
    except RuntimeError as exc:
        if str(exc) != "another memory-well ingest/reindex/verify holds ledger.lock":
            raise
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
