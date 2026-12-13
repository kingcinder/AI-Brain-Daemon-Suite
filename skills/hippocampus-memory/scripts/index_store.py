"""Serialize hippocampal updates without holding a lock across inference."""
import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time


def atomic(path, value):
    path = Path(path)
    if path.is_symlink():
        raise ValueError("unexpected symlink")
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix="." + path.name + ".",
                                     delete=False, mode="w", encoding="utf-8") as out:
        temp = Path(out.name)
        try:
            json.dump(value, out, ensure_ascii=False, allow_nan=False, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
            out.close()
            os.replace(temp, path)
            fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            temp.unlink(missing_ok=True)


@contextlib.contextmanager
def locked(root):
    lock = root / "run/mnemonic-hippocampus-recall.lock"
    lock.parent.mkdir(exist_ok=True, parents=True)
    with lock.open("a+b") as handle:
        deadline = time.monotonic() + 10
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("index busy")
                time.sleep(.05)
        yield


def digest(value):
    raw = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def by_id(rows):
    if not isinstance(rows, list):
        raise ValueError("expected array")
    result = {}
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key or key in result:
            raise ValueError("missing or duplicate id")
        result[key] = row
    return result


def score(value):
    if type(value) not in (int, float) or not 0 <= value <= 1:
        raise ValueError("invalid importance")
    return value


def summary(item, source):
    if set(item) - {"well_refs"} != {"id", "content", "importance", "keywords"}:
        raise ValueError("invalid summary fields")
    content = item["content"]
    if not isinstance(content, str) or not content.strip() or len(content) > 80:
        raise ValueError("invalid content")
    if not isinstance(item["keywords"], list) or not all(isinstance(k, str) for k in item["keywords"]):
        raise ValueError("invalid keywords")
    score(item["importance"])
    refs = item.get("well_refs", [])
    if not isinstance(refs, list):
        raise ValueError("invalid references")
    if refs:
        # The independent archive reader acquires its own nonblocking lock.
        # Never pass caller-supplied text or extra fields through to the index.
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "memory-well/scripts"))
        try:
            from memory_well.cli import evidence_reference
        finally:
            sys.path.pop(0)
        root = Path(os.environ["WELL_HOME"])
        if not root.is_absolute():
            raise ValueError("invalid archive root")
        for ref in refs:
            if not isinstance(ref, dict) or type(ref.get("seq")) is not int or ref["seq"] <= 0:
                raise ValueError("invalid citation")
            result = evidence_reference(root, ref["seq"], ref["hash"])
            if not result["verified"] or result["reference"] != ref:
                raise ValueError("unverified citation")
    return {**item, "created": source["created"], "domain": source["domain"],
            "category": source["category"], "lastAccessed": str(dt.date.today()),
            "timesReinforced": 1}


NOISE = ("HEARTBEAT_OK", "NO_REPLY", "Exec completed", "function_results",
         "antml:", "sessionId", "Successfully wrote", "Command still running",
         "process still running", "tool:", "status:", "Command exited")


def eligible(row):
    text = row["raw_text"].strip()
    return len(text) >= 20 and not any(token in text for token in NOISE)


def apply(root, command, request=None, size=30):
    with locked(root):
        path = root / "memory/index.json"
        queue = root / "memory/pending-memories.json"
        if command == "init":
            if not path.exists():
                atomic(path, dict(version=1, lastUpdated=None, lastProcessedMessageId=None,
                                  decayLastRun=None, memories=[]))
            return {"status": "ready"}
        index = json.loads(path.read_text(encoding="utf-8"))
        rows = by_id(index["memories"])
        if command == "snapshot":
            return {"expected_hash": digest(index), "index": index}
        if command == "consult":
            index["lastConsultedAt"] = dt.datetime.now(dt.timezone.utc).isoformat()
            atomic(path, index)
            return {"status": "consulted"}
        if command == "adjust":
            if set(request) != {"expected_hash", "changes"} or request["expected_hash"] != digest(index):
                raise ValueError("invalid or stale request")
            for key, change in by_id(request["changes"]).items():
                if set(change) != {"id", "importance", "reinforce"} or type(change["reinforce"]) is not bool:
                    raise ValueError("invalid change")
                row = rows[key]
                row["importance"] = score(change["importance"])
                if change["reinforce"]:
                    row["lastAccessed"] = str(dt.date.today())
                    row["timesReinforced"] = row.get("timesReinforced", 1) + 1
            index["lastUpdated"] = dt.datetime.now(dt.timezone.utc).isoformat()
            atomic(path, index)
            return {"status": "adjusted"}
        pending = json.loads(queue.read_text(encoding="utf-8")) if queue.exists() else {"pending": []}
        items = by_id(pending["pending"])
        claim = pending.get("summary_claim")
        receipt = index.get("lastSummaryCommit")
        if claim:
            batch = [items[key] for key in claim["ids"]]
            if digest(batch) != claim["hash"]:
                raise ValueError("claimed signals changed")
            # An interrupted acknowledgement must never reapply the index change.
            if receipt and receipt["token"] == claim["token"]:
                acknowledge(queue, pending, claim)
                claim = None
        if command == "claim":
            if not claim:
                if not 1 <= size <= 500:
                    raise ValueError("invalid batch size")
                choices = [item for item in pending["pending"] if eligible(item)]
                batch = sorted(choices, key=lambda row: row.get("score", .5), reverse=True)[:size]
                if not batch:
                    return {"status": "empty", "retained": len(pending["pending"])}
                claim = {"ids": list(by_id(batch)), "hash": digest(batch),
                         "token": os.urandom(16).hex()}
                pending["summary_claim"] = claim
                atomic(queue, pending)
            return {"status": "claimed", "token": claim["token"], "signals": batch}
        if command != "commit" or set(request) != {"token", "summaries", "skipped"}:
            raise ValueError("invalid commit")
        if receipt and request["token"] == receipt["token"]:
            if receipt["request_hash"] != digest(request):
                raise ValueError("conflicting retry")
            return {"status": "already_committed"}
        if not claim or claim["token"] != request["token"]:
            raise ValueError("stale claim")
        summaries = by_id(request["summaries"])
        skipped = request["skipped"]
        if not isinstance(skipped, list) or len(set(skipped)) != len(skipped):
            raise ValueError("invalid skipped list")
        if (set(summaries) & set(skipped) or set(claim["ids"]) != set(summaries) | set(skipped)
                or set(rows) & set(claim["ids"])):
            raise ValueError("incomplete batch or id conflict")
        for key, item in summaries.items():
            index["memories"].append(summary(item, items[key]))
        index["lastSummaryCommit"] = {"token": claim["token"], "request_hash": digest(request),
                                      "added": len(summaries), "skipped": len(skipped)}
        index["lastUpdated"] = dt.datetime.now(dt.timezone.utc).isoformat()
        atomic(path, index)
        acknowledge(queue, pending, claim)
        return {"status": "committed", "added": len(summaries), "skipped": len(skipped)}


def acknowledge(path, pending, claim):
    done = set(claim["ids"])
    pending["pending"] = [item for item in pending["pending"] if item["id"] not in done]
    del pending["summary_claim"]
    atomic(path, pending)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("init", "snapshot", "consult", "adjust", "claim", "commit"))
    parser.add_argument("--batch-size", type=int, default=30)
    args = parser.parse_args()
    try:
        request = json.load(sys.stdin) if args.command in ("adjust", "commit") else None
        print(json.dumps(apply(Path(os.environ["WORKSPACE"]), args.command, request, args.batch_size)))
    except (ValueError, TypeError, KeyError, OSError, AttributeError, RuntimeError, ImportError) as error:
        sys.exit("Index operation failed: " + type(error).__name__)
