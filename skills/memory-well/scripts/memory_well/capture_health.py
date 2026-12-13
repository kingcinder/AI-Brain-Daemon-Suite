"""Read-only capture monitor; invoke independently of ingestion.

Age is measured from the sweep's own timestamp, not from when ingest
happened to run: ingesting an old sweep late must not look like a
fresh capture. Verify/index/pending state is surfaced alongside, and
positive evidence of failure (a FAIL verification, a stale index, an
unfinished staged batch) makes the result unhealthy instead of being
masked by a current capture receipt. So does evidence that the well
cannot be proven sound: a corrupt/missing ledger behind a receipt
claiming records, a receipt whose last_seq does not match the ledger
head, a PASS that is not current for the head, or a corrupt/unreadable
verify or index state. Verify/index that have simply never run do not
gate a genuinely empty/new well (receipt and head both at genesis);
once records exist, never-run verify/index is unproven, not healthy.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import sqlite3

UTC = dt.timezone.utc


def _ledger_head(root: pathlib.Path) -> tuple[int, str] | None:
    ledger = root / "ledger.jsonl"
    try:
        with ledger.open("rb") as stream:
            stream.seek(0, os.SEEK_END)
            size = stream.tell()
            if not size:
                return 0, "0" * 64
            chunk = 65536
            while True:
                stream.seek(max(0, size - chunk))
                lines = [line for line in stream.read().splitlines()
                         if line.strip()]
                if not lines:
                    return None
                try:
                    row = json.loads(lines[-1])
                    break
                except ValueError:
                    if chunk >= size:
                        raise
                    chunk *= 4  # last line longer than the tail window
            return int(row["seq"]), str(row["hash"])
    except (OSError, ValueError, TypeError, KeyError):
        return None


def _verify_index_state(root: pathlib.Path,
                        state_dir: pathlib.Path | None = None) -> dict:
    """Metadata-only verify/index state; never raises, never reads text."""
    state: dict = {"verify_status": "unknown", "index_status": "unknown",
                   "pending_batch": False}
    try:
        staging = root / "manifests" / "staging"
        state["pending_batch"] = staging.exists() and any(
            staging.glob("*.pending.json"))
    except OSError:
        pass
    ledger = root / "ledger.jsonl"
    head = _ledger_head(root)
    if head is not None:
        state["ledger_head_seq"] = head[0]
        state["ledger_status"] = "empty" if head[0] == 0 else "present"
    else:
        # Missing is distinguishable from corrupt: a missing ledger
        # behind a genesis receipt is a new well, while a present but
        # unreadable/unparseable ledger is corruption evidence.
        try:
            state["ledger_status"] = "corrupt" if ledger.exists() else "missing"
        except OSError:
            state["ledger_status"] = "corrupt"
    # Verify publishes to WELL_STATE when set (external anchors), else
    # root/state; read the same place verify/cli use, or a current
    # external PASS would read as never-run here.
    status_path = (state_dir if state_dir is not None else pathlib.Path(
        os.environ.get("WELL_STATE", root / "state"))) / "status.json"
    if status_path.exists():
        try:
            status = json.loads(status_path.read_text(encoding="utf-8"))
            last = status.get("last_status") if isinstance(status, dict) else None
            if last not in ("PASS", "FAIL"):
                raise ValueError("verify status has no PASS/FAIL verdict")
            state["verify_status"] = last
            verified_seq = status.get("verified_head_seq")
            if type(verified_seq) is int:
                state["verified_head_seq"] = verified_seq
            # A verdict that cannot be tied to the current head is not
            # current, whether the seq/hash differ or were never
            # recorded; only an exact head match proves currency.
            state["verify_current"] = bool(
                head is not None and type(verified_seq) is int
                and verified_seq == head[0]
                and status.get("verified_head_hash") == head[1])
        except (OSError, ValueError, TypeError, AttributeError):
            state["verify_status"] = "unavailable"
            state["verify_current"] = False
    index = root / "index.sqlite"
    if index.exists() and head is not None:
        try:
            with sqlite3.connect(f"file:{index}?mode=ro", uri=True) as db:
                meta = dict(db.execute(
                    "SELECT key, value FROM meta WHERE key IN "
                    "('ledger_head_seq', 'ledger_head_hash')"))
            indexed_seq = int(meta.get("ledger_head_seq", "-1"))
            state["index_head_seq"] = indexed_seq
            state["index_status"] = (
                "current" if indexed_seq == head[0]
                and meta.get("ledger_head_hash") == head[1] else "stale")
        except (sqlite3.Error, ValueError, TypeError):
            state["index_status"] = "unavailable"
    elif index.exists():
        state["index_status"] = "unavailable"
    return state

def assess(root: pathlib.Path, max_age_seconds: int, now: dt.datetime,
           state_dir: pathlib.Path | None = None) -> dict:
    if max_age_seconds <= 0:
        raise ValueError("capture age budget must be positive")
    extra = _verify_index_state(root, state_dir)
    try:
        status = json.loads((root / "state/capture-status.json").read_text(encoding="utf-8"))
        watermark = json.loads((root / "state/capture-watermarks/conversation-wire-sweep.json").read_text(encoding="utf-8"))
        # Age from the sweep timestamp. Receipts written before it was
        # recorded cannot prove capture recency and are inconsistent,
        # not fresh-by-ingest-time.
        sweep_raw = status.get("sweep_time_utc")
        if not isinstance(sweep_raw, str) \
                or sweep_raw != watermark.get("sweep_time_utc"):
            return {"status": "inconsistent_capture", "healthy": False, **extra}
        stamp = dt.datetime.fromisoformat(sweep_raw.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=UTC)
        age = (now - stamp).total_seconds()
        if (status["status"] != "captured"
                or not isinstance(status["run"], str) or not status["run"].strip()
                or status["run"] != watermark["last_run"]
                or type(status["last_seq"]) is not int or status["last_seq"] < 0
                or type(watermark["last_seq"]) is not int
                or status["last_seq"] != watermark["last_seq"]
                or status["updated_at"] != watermark["updated_at"]):
            return {"status": "inconsistent_capture", "healthy": False, **extra}
        if age < 0:
            return {"status": "future_capture_timestamp", "healthy": False,
                    "age_seconds": int(age), **extra}
        result = {"status": "current" if age <= max_age_seconds else "missed_capture",
                  "healthy": age <= max_age_seconds, "age_seconds": int(age),
                  **extra}
        # A current capture must not mask a failed verification, a
        # stale index, or an unfinished batch -- nor corruption or
        # unproven state. Never-run verify/index (files absent) is
        # excused only on an empty/new well: genesis receipt and no
        # ledger records. Anything else unknown/unavailable, a PASS
        # that is not current for the head, a corrupt ledger, or a
        # receipt/head mismatch is degraded, never green.
        if result["healthy"]:
            receipt_seq = status["last_seq"]
            head_seq = extra.get("ledger_head_seq")
            established = receipt_seq > 0 or bool(head_seq)
            if extra["pending_batch"]:
                result.update(status="pending_batch", healthy=False)
            elif extra["verify_status"] == "FAIL":
                result.update(status="verify_failed", healthy=False)
            elif extra["index_status"] == "stale":
                result.update(status="index_stale", healthy=False)
            elif extra["ledger_status"] == "corrupt" or (
                    extra["ledger_status"] == "missing" and receipt_seq > 0):
                result.update(status="ledger_unavailable", healthy=False)
            elif extra["index_status"] == "unavailable":
                result.update(status="index_unavailable", healthy=False)
            elif extra["verify_status"] == "PASS" \
                    and extra.get("verify_current") is not True:
                result.update(status="verify_stale", healthy=False)
            elif extra["verify_status"] == "unavailable":
                result.update(status="verify_unavailable", healthy=False)
            elif extra["verify_status"] == "unknown" and established:
                result.update(status="verify_unknown", healthy=False)
            elif extra["index_status"] == "unknown" and established:
                result.update(status="index_unknown", healthy=False)
            elif head_seq is not None and receipt_seq != head_seq:
                result.update(status="receipt_ledger_mismatch",
                              healthy=False)
            elif head_seq is None and receipt_seq > 0:
                result.update(status="receipt_ledger_mismatch",
                              healthy=False)
        return result
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {"status": "capture_evidence_unavailable", "healthy": False,
                **extra}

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
