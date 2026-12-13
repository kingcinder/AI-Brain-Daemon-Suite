"""Append-only Womb ledger and read-only reconciliation."""
import argparse
from contextlib import contextmanager
import errno
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

import womb_bars

GENESIS = "0" * 64


def event_name(entry):
    """The ledger record's name, whichever key the writer used.
    Historical writers split on ``event`` vs ``action``; readers must
    accept both. A record carrying both with different values is a
    conflict, never silently one or the other."""
    if not isinstance(entry, dict):
        return None
    action, event = entry.get("action"), entry.get("event")
    if action is not None and event is not None and action != event:
        raise ValueError("ledger_action_event_conflict")
    return action if action is not None else event


def normalize(entry):
    """Copy of a ledger record carrying BOTH ``action`` and ``event``
    (same value), so consumers keyed on either see it. Records with
    neither are returned unchanged."""
    name = event_name(entry)
    if name is None:
        return entry
    return {**entry, "action": name, "event": name}


def _encode(record):
    return json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, *, require_chain=False):
    path = Path(path)
    payload = path.read_bytes() if path.exists() else b""
    previous = GENESIS
    chained = False
    records = []
    for line_no, raw in enumerate(payload.splitlines(keepends=True), 1):
        if not raw.strip():
            if chained:
                raise ValueError(f"ledger_empty_chained_line:{line_no}")
            continue
        try:
            entry = json.loads(raw)
            if not isinstance(entry, dict):
                raise ValueError("ledger_record_not_object")
            carries_hash = "entry_hash" in entry or "previous_hash" in entry
            if carries_hash:
                content = {key: value for key, value in entry.items() if key != "entry_hash"}
                if entry.get("previous_hash") != previous or entry.get("entry_hash") != _sha(_encode(content)):
                    raise ValueError("ledger_chain_broken")
                previous = entry["entry_hash"]
                chained = True
            elif chained:
                raise ValueError("ledger_unchained_tail")
            else:
                # Bind the exact historical prefix without rewriting its records.
                previous = _sha(bytes.fromhex(previous) + raw.rstrip(b"\r\n"))
            records.append(normalize(entry))
        except (ValueError, TypeError) as exc:
            raise ValueError(f"ledger_invalid:{path.name}:{line_no}:{exc}") from exc
    if require_chain and (not path.is_file() or not chained):
        raise ValueError(f"ledger_chain_missing:{path}")
    return records, previous


@contextmanager
def exclusive(path):
    lock = Path(path)
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt

            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def preserve_access(path, descriptor):
    """Keep an existing destination's POSIX ownership, ACL, and mode on replacement."""
    if os.name != "posix":
        return
    previous = path.stat()
    staged = os.fstat(descriptor)
    if (staged.st_uid, staged.st_gid) != (previous.st_uid, previous.st_gid):
        os.fchown(descriptor, previous.st_uid, previous.st_gid)

    if hasattr(os, "getxattr"):
        acl = "system.posix_acl_access"
        try:
            source_attributes = os.listxattr(path)
            staged_attributes = os.listxattr(descriptor)
        except OSError as exc:
            if exc.errno != errno.ENOTSUP:
                raise
        else:
            if acl in source_attributes:
                os.setxattr(descriptor, acl, os.getxattr(path, acl))
            elif acl in staged_attributes:
                os.removexattr(descriptor, acl)

    os.fchmod(descriptor, stat.S_IMODE(previous.st_mode))


def append(path, entries):
    entries = list(entries)
    if not entries:
        return None
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with exclusive(path.with_suffix(".lock")):
        _, previous = read(path)
        payload = path.read_bytes() if path.exists() else b""
        fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as target:
                target.write(payload)
                if payload and not payload.endswith(b"\n"):
                    target.write(b"\n")
                for entry in entries:
                    if "entry_hash" in entry or "previous_hash" in entry:
                        raise ValueError("ledger_reserved_hash_field")
                    content = {**normalize(entry), "previous_hash": previous}
                    previous = _sha(_encode(content))
                    target.write(_encode({**content, "entry_hash": previous}) + b"\n")
                target.flush()
                if path.exists():
                    preserve_access(path, target.fileno())
                os.fsync(target.fileno())
            os.replace(tmp, path)
        finally:
            Path(tmp).unlink(missing_ok=True)
    return previous


def reconcile(local_ledger, locations):
    expected = womb_bars.identity(womb_bars.load_registry())
    local = Path(local_ledger).resolve()
    _, local_head = read(local, require_chain=True)
    findings = []
    observed = {"local": {"ledger_head": local_head, "bar_registry": expected}}
    used = {local}
    for label in ("off_machine", "versioned_remote"):
        try:
            location = Path(locations[label]).resolve()
            ledger = location / "womb-ledger.jsonl"
            if ledger.resolve() in used:
                raise ValueError("duplicate_paper_location")
            used.add(ledger.resolve())
            _, head = read(ledger, require_chain=True)
            registry = womb_bars.identity(womb_bars.load_registry(location / "bar-registry.json"))
            observed[label] = {"ledger_head": head, "bar_registry": registry}
            if head != local_head:
                findings.append({"location": label, "reason": "ledger_head_diverged",
                                 "local": local_head, "observed": head})
            if registry != expected:
                findings.append({"location": label, "reason": "bar_registry_diverged"})
        except (OSError, ValueError, KeyError, TypeError) as exc:
            findings.append({"location": label, "reason": "paper_verification_failed", "detail": str(exc)})
    return {"ok": not findings, "observed": observed, "findings": findings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--off-machine", required=True, type=Path)
    parser.add_argument("--versioned-remote", required=True, type=Path)
    args = parser.parse_args()
    try:
        verdict = reconcile(args.ledger, {"off_machine": args.off_machine,
                                          "versioned_remote": args.versioned_remote})
    except (OSError, ValueError) as exc:
        verdict = {"ok": False, "findings": [{"location": "local", "reason": str(exc)}]}
    print(json.dumps({"check": "womb_ledger_chain_integrity", **verdict}))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

