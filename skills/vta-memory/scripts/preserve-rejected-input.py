#!/usr/bin/env python3
"""Append an exact semantically rejected VTA input to a hash-chained store.

The judging caller must invoke this only after recording a rejected verdict,
passing the exact source text and the complete judged record as JSON files.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-file", required=True,
                        help="UTF-8 file containing exact rejected input text")
    parser.add_argument("--judged-record", required=True,
                        help="JSON file containing the complete rejected verdict")
    parser.add_argument("--store", help="Defaults to WORKSPACE/memory/vta-rejected-inputs.jsonl")
    args = parser.parse_args()

    workspace = Path(os.environ.get("WORKSPACE", str(Path.home() / ".openclaw/workspace")))
    store = Path(args.store) if args.store else workspace / "memory/vta-rejected-inputs.jsonl"
    try:
        input_bytes = Path(args.input_file).read_bytes()
        input_text = input_bytes.decode("utf-8", errors="strict")
        judged_bytes = Path(args.judged_record).read_bytes()
        judged = json.loads(judged_bytes)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"cannot read valid UTF-8 input and judged record: {exc}")
    if not isinstance(judged, dict) or judged.get("verdict") != "rejected":
        fail("judged record must be an object with verdict='rejected'")

    previous = "0" * 64
    if store.exists():
        try:
            rows = store.read_bytes().splitlines()
            for number, raw in enumerate(rows, 1):
                if not raw:
                    fail(f"blank row in rejected-input store at line {number}")
                row = json.loads(raw)
                claimed = row.pop("entry_hash", None)
                if row.get("previous_hash") != previous:
                    fail(f"broken previous_hash at rejected-input line {number}")
                actual = hashlib.sha256(canonical(row)).hexdigest()
                if claimed != actual:
                    fail(f"broken entry_hash at rejected-input line {number}")
                previous = actual
        except (OSError, json.JSONDecodeError) as exc:
            fail(f"cannot verify rejected-input store: {exc}")

    body = {
        "schema": "vta-rejected-input-v1",
        "previous_hash": previous,
        "judged_record_sha256": hashlib.sha256(canonical(judged)).hexdigest(),
        "input_sha256": hashlib.sha256(input_bytes).hexdigest(),
        "input_text": input_text,
    }
    entry_hash = hashlib.sha256(canonical(body)).hexdigest()
    store.parent.mkdir(parents=True, exist_ok=True)
    # One encoded JSON line per append. Never rewrite or truncate existing rows.
    with store.open("ab") as output:
        output.write(canonical({**body, "entry_hash": entry_hash}) + b"\n")
        output.flush()
        os.fsync(output.fileno())
    print(json.dumps({"store": str(store), "input_sha256": body["input_sha256"],
                      "judged_record_sha256": body["judged_record_sha256"],
                      "entry_hash": entry_hash}, sort_keys=True))


if __name__ == "__main__":
    main()
