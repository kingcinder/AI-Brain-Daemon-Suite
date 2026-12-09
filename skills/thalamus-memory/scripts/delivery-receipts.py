#!/usr/bin/env python3
"""Durable per-recipient dispatch receipts. No automatic replay of uncertain effects."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid

def write(path, row):
    fd, name = tempfile.mkstemp(prefix=".receipt-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as handle:
            json.dump(row, handle, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def prepare(directory, source, signal, target, script, raw):
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    receipt = uuid.uuid4().hex
    write(root / (receipt + ".json"), {
        "id": receipt, "source": source, "signal": signal, "target": target,
        "script": script, "signal_sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "status": "pending", "prepared_at": time.time()
    })
    return receipt

def run(directory, receipt, path, args):
    root = Path(directory)
    if uuid.UUID(hex=receipt).hex != receipt:
        raise ValueError("invalid receipt")
    entry = root / (receipt + ".json")
    # An exclusive claim prevents two workers from running one receipt.
    # A crashed claim is intentionally not replayed automatically.
    try:
        fd = os.open(root / (receipt + ".claim"), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        return 3
    os.close(fd)
    row = json.loads(entry.read_text())
    if row["status"] != "pending":
        return 3
    row.update(status="running", started_at=time.time())
    write(entry, row)
    if not os.path.isfile(path) or not os.access(path, os.X_OK):
        row.update(status="unavailable", exit_code=None)
    else:
        try:
            result = subprocess.run(["bash", path, *args], stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            row.update(status="handler_exited_ok" if result.returncode == 0 else "handler_failed",
                       exit_code=result.returncode)
        except OSError:
            row.update(status="launch_failed", exit_code=None)
    row["finished_at"] = time.time()
    row["elapsed_seconds"] = row["finished_at"] - row["started_at"]
    write(entry, row)
    return 0 if row["status"] == "handler_exited_ok" else 1

def main(argv):
    mode, directory, *rest = argv
    if mode == "prepare":
        print(prepare(directory, *rest))
        return 0
    if mode == "run":
        receipt, path, *args = rest
        return run(directory, receipt, path, args)
    raise ValueError("unknown receipt operation")

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
