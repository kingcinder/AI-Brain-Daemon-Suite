#!/usr/bin/env python3
"""Append one source JSONL record byte-for-byte to the VTA judgment queue."""

import argparse
import os
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-file", type=Path)
    parser.add_argument("--store", required=True, type=Path)
    args = parser.parse_args()

    payload = args.input_file.read_bytes() if args.input_file else sys.stdin.buffer.read()
    if not payload:
        return 0

    args.store.parent.mkdir(parents=True, exist_ok=True)
    with args.store.open("ab") as store:
        if hasattr(os, "lockf"):
            os.lockf(store.fileno(), os.F_LOCK, 0)
        store.write(payload)
        store.flush()
        os.fsync(store.fileno())
        if hasattr(os, "lockf"):
            os.lockf(store.fileno(), os.F_ULOCK, 0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
