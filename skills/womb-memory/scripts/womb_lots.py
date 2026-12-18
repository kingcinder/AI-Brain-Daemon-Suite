"""Write and recount immutable feedstock lots, and verify intake membership."""
import argparse
from collections import Counter
import errno
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import sys
import tempfile

HASH = re.compile(r"[a-f0-9]{64}")
REQUIRED_ROW_FIELDS = ("row_id", "source", "validator", "tier", "text")


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _restore_inherited_acl_mode(path):
    """Restore the default ACL's permissions after mkdtemp's private 0700 mode."""
    if os.name != "posix" or not hasattr(os, "getxattr"):
        return
    try:
        raw = os.getxattr(path, "system.posix_acl_default")
    except OSError as exc:
        unavailable = {errno.ENODATA, errno.ENOTSUP, getattr(errno, "ENOATTR", errno.ENODATA)}
        if exc.errno in unavailable:
            return
        raise
    endian = "<" if sys.byteorder == "little" else ">"
    entry = struct.Struct(endian + "HHI")
    if len(raw) < 4 or (len(raw) - 4) % entry.size or int.from_bytes(raw[:4], sys.byteorder) != 2:
        raise ValueError("lot_default_acl_invalid")
    permissions = {}
    for offset in range(4, len(raw), entry.size):
        tag, perms, _ = entry.unpack_from(raw, offset)
        if tag in (0x01, 0x04, 0x10, 0x20):
            permissions[tag] = perms
    if 0x01 not in permissions or 0x04 not in permissions or 0x20 not in permissions:
        raise ValueError("lot_default_acl_base_entries_missing")
    group = permissions.get(0x10, permissions[0x04])
    special = stat.S_IMODE(Path(path).stat().st_mode) & 0o7000
    mode = special | ((permissions[0x01] & 0x7) << 6) | ((group & 0x7) << 3) | (permissions[0x20] & 0x7)
    os.chmod(path, mode)


def _rows(payload):
    return [json.loads(line) for line in payload.splitlines() if line.strip()]


def _count(rows):
    for row in rows:
        if (not isinstance(row, dict) or "lot_hash" in row
                or not all(isinstance(row.get(key), str) and row[key].strip()
                           for key in REQUIRED_ROW_FIELDS)):
            raise ValueError("lot_row_invalid: row ID, provenance, attestation, tier and text required")
    if len({row["row_id"] for row in rows}) != len(rows):
        raise ValueError("lot_duplicate_row_id")
    return dict(Counter(row["tier"] for row in rows))


def _comparison(expected, extracted):
    if type(expected) is not int or expected < 0:
        raise ValueError("lot_expected_rows_invalid")
    if extracted < expected:
        return "SHORTFALL"
    return "OVERCOUNT" if extracted > expected else "MATCH"


def write_lot(root, rows, *, source, contract, expected, revision=None, intake_date=None):
    if not all(isinstance(value, str) and value.strip() for value in (source, contract)):
        raise ValueError("lot_source_and_contract_required")
    rows = list(rows)
    tiers = _count(rows)
    payload = b"".join(_encode(row) + b"\n" for row in rows)
    timestamp = intake_date or datetime.now(timezone.utc).date().isoformat()
    manifest = {
        "version": 1,
        "source": source,
        "source_revision": revision,
        "admitting_contract": contract,
        "intake_date": timestamp,
        "expected_rows": expected,
        "extracted_rows": len(rows),
        "recount": _comparison(expected, len(rows)),
        "tier_counts": tiers,
        "files": {"rows.jsonl": _sha(payload)},
    }
    lot_hash = _sha(_encode(manifest))
    manifest["lot_hash"] = lot_hash
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    target = root / lot_hash
    if not target.exists():
        stage = Path(tempfile.mkdtemp(prefix=".lot-", dir=root))
        try:
            for filename, data in (("rows.jsonl", payload), ("manifest.json", _encode(manifest) + b"\n")):
                with (stage / filename).open("xb") as output:
                    output.write(data)
                    output.flush()
                    os.fsync(output.fileno())
            # mkdtemp uses 0700, which can mask inherited named-reader ACLs to ---.
            _restore_inherited_acl_mode(stage)
            try:
                stage.rename(target)
            except OSError:
                if not target.is_dir():
                    raise
        finally:
            if stage.exists():
                shutil.rmtree(stage)
    return recount_lot(root, lot_hash)[0]


def recount_lot(root, lot_hash):
    if not isinstance(lot_hash, str) or not HASH.fullmatch(lot_hash):
        raise ValueError("lot_hash_invalid")
    directory = Path(root) / lot_hash
    manifest = json.loads((directory / "manifest.json").read_bytes())
    if not isinstance(manifest, dict) or manifest.get("lot_hash") != lot_hash:
        raise ValueError("lot_manifest_invalid")
    measured = _sha(_encode({key: value for key, value in manifest.items() if key != "lot_hash"}))
    if measured != lot_hash:
        raise ValueError("lot_manifest_hash_mismatch")
    payload = (directory / "rows.jsonl").read_bytes()
    if manifest["files"] != {"rows.jsonl": _sha(payload)}:
        raise ValueError("lot_file_hash_mismatch")
    rows = _rows(payload)
    if (manifest["tier_counts"] != _count(rows) or manifest["extracted_rows"] != len(rows)
            or manifest["recount"] != _comparison(manifest["expected_rows"], len(rows))):
        raise ValueError("lot_recount_mismatch")
    return manifest, rows


class LotIntake:
    def __init__(self, root, contract, recalled=()):
        self.root = root
        self.contract = contract
        self.recalled = set(recalled)
        self.cache = {}

    def refusal(self, row):
        lot_hash = row.get("lot_hash")
        if not lot_hash:
            return "feedstock_unlotted"
        if not isinstance(lot_hash, str) or not HASH.fullmatch(lot_hash):
            return "feedstock_lot_invalid"
        source_lot = row.get("source_lot_hash")
        if source_lot is not None and (not isinstance(source_lot, str) or not HASH.fullmatch(source_lot)):
            return "feedstock_source_lot_invalid"
        if lot_hash in self.recalled or source_lot in self.recalled:
            return "feedstock_lot_recalled"
        if lot_hash not in self.cache:
            try:
                manifest, rows = recount_lot(self.root, lot_hash)
                if manifest["admitting_contract"] != self.contract:
                    self.cache[lot_hash] = "feedstock_lot_wrong_contract"
                else:
                    self.cache[lot_hash] = {_sha(_encode(record)) for record in rows}
            except (OSError, ValueError, KeyError, TypeError):
                self.cache[lot_hash] = "feedstock_lot_invalid"
        loaded = self.cache[lot_hash]
        if isinstance(loaded, str):
            return loaded
        try:
            measured = _sha(_encode({key: value for key, value in row.items() if key != "lot_hash"}))
        except (TypeError, ValueError):
            return "feedstock_lot_row_mismatch"
        return None if measured in loaded else "feedstock_lot_row_mismatch"


def recalls(memory):
    path = Path(memory) / "womb-ledger.jsonl"
    if not path.exists():
        return set()
    return {row["lot_hash"] for row in _rows(path.read_bytes())
            if row.get("action", row.get("event")) == "lot_recalled"
            and row.get("lot_hash")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True, type=Path)
    subcommands = parser.add_subparsers(dest="command", required=True)
    create = subcommands.add_parser("create")
    create.add_argument("--rows", type=Path, required=True)
    create.add_argument("--source", required=True)
    create.add_argument("--contract", required=True)
    create.add_argument("--expected", type=int, required=True)
    create.add_argument("--revision")
    recount = subcommands.add_parser("recount")
    recount.add_argument("lot_hash")
    args = parser.parse_args()
    try:
        if args.command == "create":
            manifest = write_lot(args.store, _rows(args.rows.read_bytes()), source=args.source,
                                 contract=args.contract, expected=args.expected, revision=args.revision)
        else:
            manifest, _ = recount_lot(args.store, args.lot_hash)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f"womb-lots: {exc}\n")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

