#!/usr/bin/env python3
"""Durable per-recipient dispatch receipts. No automatic replay of uncertain effects."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid

# Explicit recipient-owned acknowledgements are currently implemented for these routes.
ACK_TARGETS = {
    ('prefrontal-cortex-memory', 'scripts/note-uncertainty.sh'): 'pfc-uncertainty.json',
    ('hippocampus-memory', 'scripts/note-salience.sh'): 'salience-hints.json',
    ('thalamus-memory', 'scripts/note-memory-well-health.sh'): 'memory-well-thalamus.json',
    ('vta-memory', 'scripts/log-reward.sh'): 'reward-state.json',
    ('vta-memory', 'scripts/decay-drive.sh'): 'reward-state.json',
    ('insula-memory', 'scripts/update-state.sh'): 'interoceptive-state.json',
    ('amygdala-memory', 'scripts/update-state.sh'): 'emotional-state.json',
}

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

def bind_event(root, event_id, source, signal, digest):
    """Bind one producer identity before fan-out. Store no payload or raw ID."""
    events = root / "events"
    events.mkdir(exist_ok=True)
    key = hashlib.sha256(event_id.encode()).hexdigest()
    entry = events / (key + ".json")
    binding = {"source": source, "signal": signal, "signal_sha256": digest}
    fd, name = tempfile.mkstemp(prefix=".event-", dir=events)
    os.close(fd)
    try:
        write(Path(name), binding)
        try:
            os.link(name, entry)
        except FileExistsError:
            if json.loads(entry.read_text()) != binding:
                raise ValueError("event identity reused with different content")
        directory = os.open(events, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        os.unlink(name)


def prepare(directory, source, signal, target, script, raw):
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    event = json.loads(raw)
    if not isinstance(event, dict) or not isinstance(event.get("envelope", event), dict):
        raise ValueError("invalid signal envelope")
    envelope = event.get("envelope", event)
    event_id = envelope.get("signal_id", event.get("signal_id"))
    if ("signal_id" in envelope or "signal_id" in event) and (
            not isinstance(event_id, str) or not event_id.strip() or len(event_id) > 256
            or event.get("signal_id", event_id) != event_id):
        raise ValueError("invalid signal identity")
    digest = hashlib.sha256(json.dumps(event, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    if isinstance(event_id, str) and event_id:
        bind_event(root, event_id, source, signal, digest)
        identity = json.dumps([event_id, source, signal, target, script], separators=(",", ":"))
        receipt = uuid.uuid5(uuid.NAMESPACE_URL, "thalamus-delivery:" + identity).hex
    else:
        # Never collapse distinct legacy events merely because their payloads match.
        receipt = uuid.uuid4().hex
        event_id = None
    entry = root / (receipt + ".json")
    row = {"id": receipt, "source": source, "signal": signal, "target": target,
           "identity": "producer" if event_id else "legacy_unidentified",
           "script": script, "event_id": event_id, "signal_sha256": digest,
           "status": "pending", "prepared_at": time.time()}
    # Link a completely written record into place, never overwrite an existing
    # pending/running/completed receipt. This also handles concurrent prepares.
    fd, name = tempfile.mkstemp(prefix=".prepare-", dir=root)
    os.close(fd)
    try:
        write(Path(name), row)
        try:
            os.link(name, entry)
        except FileExistsError:
            prior = json.loads(entry.read_text())
            if prior["signal_sha256"] != digest:
                raise ValueError("event identity reused with different content")
        directory = os.open(root, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        os.unlink(name)
    return receipt

def acknowledge(directory, receipt, target, expected_json):
    root = Path(directory)
    if uuid.UUID(hex=receipt).hex != receipt:
        raise ValueError("invalid receipt")
    entry = root / (receipt + ".json")
    row = json.loads(entry.read_text())
    if row["id"] != receipt or row["status"] != "running" or row["target"] != target:
        raise ValueError("acknowledgement target or state mismatch")
    state_name = ACK_TARGETS.get((target, row["script"]))
    if state_name is None:
        raise ValueError("route does not support application acknowledgement")
    state_path = (root.parent.parent / "run" if target == "thalamus-memory" else root.parent) / state_name
    raw = state_path.read_bytes()
    state = json.loads(raw)
    expected = json.loads(expected_json)
    if target == "amygdala-memory":
        valid = (state.get("lastDeliveryId") == receipt and set(expected) == {"label", "intensity"}
                 and type(expected["intensity"]) in (int, float) and 0 <= expected["intensity"] <= 1
                 and all(state["recentEmotions"][0].get(k) == v for k, v in expected.items()))
    elif target == "vta-memory":
        valid = (state.get("lastDeliveryId") == receipt
                 and type(expected.get("drive")) in (int, float)
                 and 0 <= expected["drive"] <= 1 and state.get("drive") == expected["drive"])
        if row["script"] == "scripts/log-reward.sh":
            valid = (valid and set(expected) == {"drive", "type", "expectedAfter"}
                     and state["recentRewards"][0]["type"] == expected["type"]
                     and state["expectedReward"][expected["type"]] == expected["expectedAfter"]
                     and state["recentRPE"][0]["expectedAfter"] == expected["expectedAfter"])
        else:
            valid = valid and set(expected) == {"drive"}
    elif target == "insula-memory":
        valid = (state.get("lastDeliveryId") == receipt and set(expected) == {"label", "count"}
                 and state["recentSignals"][-1]["label"] == expected["label"]
                 and type(expected["count"]) is int and expected["count"] > 0
                 and state["stats"]["totalSignalsLogged"] == expected["count"])
    elif target == "thalamus-memory":
        valid = (set(expected) == {"status", "healthy", "handled_at"}
                 and type(expected["healthy"]) is bool
                 and state.get("healthy") is expected["healthy"]
                 and all(state.get(k) == v for k, v in expected.items()))
    elif target == "prefrontal-cortex-memory":
        valid = (set(expected) == {"interoceptiveDiscrepancy"}
                 and state.get("interoceptiveDiscrepancy") == expected["interoceptiveDiscrepancy"])
    else:
        valid = (set(expected) == {"emotion", "salience"}
                 and bool(state.get("hints"))
                 and all(state["hints"][0].get(k) == v for k, v in expected.items()))
    if not valid:
        raise ValueError("recipient state does not match expected application")
    # Acknowledge only after the recipient's replaced snapshot is durable.
    with state_path.open("rb") as stream:
        os.fsync(stream.fileno())
    parent_fd = os.open(state_path.parent, os.O_RDONLY)
    try:
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)
    # Called by recipient while its own state lock is still held.
    write(root / (receipt + ".ack"), {
        "id": receipt, "target": target, "state": state_name,
        "signal_sha256": row["signal_sha256"],
        "state_sha256": hashlib.sha256(raw).hexdigest(),
        "expected": expected, "acknowledged_at": time.time(),
    })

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
    # Persist the exclusive claim before a recipient may have side effects.
    # If durability cannot be established, fail closed and leave it inspectable.
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    directory_fd = os.open(root, os.O_RDONLY)
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)
    row = json.loads(entry.read_text())
    if row["id"] != receipt or row["status"] != "pending":
        return 3
    if (root / (receipt + ".ack")).exists():
        row.update(status="application_unconfirmed", exit_code=None)
        write(entry, row)
        return 1
    row.update(status="running", started_at=time.time())
    write(entry, row)
    if not os.path.isfile(path) or not os.access(path, os.X_OK):
        row.update(status="unavailable", exit_code=None)
    else:
        try:
            env = os.environ.copy()
            for key in ("THALAMUS_RECEIPT_DIR", "THALAMUS_RECEIPT_ID", "THALAMUS_RECEIPT_HELPER"):
                env.pop(key, None)
            expected_ack = (row["target"], row["script"]) in ACK_TARGETS
            if expected_ack:
                if root.parent.name == "memory" and root.name == "thalamus-delivery-receipts":
                    for alias in ("WORKSPACE", "OPENCLAW_WORKSPACE", "BRAIN_WORKSPACE"):
                        env[alias] = str(root.resolve().parent.parent)
                env.update(THALAMUS_RECEIPT_DIR=str(root.resolve()),
                           THALAMUS_RECEIPT_ID=receipt,
                           THALAMUS_RECEIPT_HELPER=str(Path(__file__).resolve()))
            result = subprocess.run(["bash", path, *args], stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
            row.update(status="handler_exited_ok" if result.returncode == 0 else "handler_failed",
                       exit_code=result.returncode)
            if result.returncode == 0 and expected_ack:
                ack_path = root / (receipt + ".ack")
                try:
                    ack = json.loads(ack_path.read_text())
                    if (ack["id"] != receipt or ack["target"] != row["target"]
                            or ack["state"] != ACK_TARGETS[row["target"], row["script"]]
                            or ack["signal_sha256"] != row["signal_sha256"]
                            or len(bytes.fromhex(ack["state_sha256"])) != 32
                            or not row["started_at"] <= ack["acknowledged_at"] <= time.time()):
                        raise ValueError("acknowledgement mismatch")
                    row.update(status="application_acknowledged", application=ack)
                except (OSError, ValueError, KeyError, TypeError):
                    row["status"] = "application_unconfirmed"
        except OSError:
            row.update(status="launch_failed", exit_code=None)
    row["finished_at"] = time.time()
    row["elapsed_seconds"] = row["finished_at"] - row["started_at"]
    write(entry, row)
    return 0 if row["status"] in {"handler_exited_ok", "application_acknowledged"} else 1

def summarize(directory, stale_seconds=300):
    """Read-only health summary; does not replay or change any recipient."""
    root = Path(directory)
    now = time.time()
    counts = {}
    unresolved = []
    for entry in sorted(root.glob("*.json")):
        try:
            row = json.loads(entry.read_text())
            status = row["status"]
            if (status not in {"pending", "running", "handler_failed", "launch_failed", "unavailable",
                               "handler_exited_ok", "application_acknowledged", "application_unconfirmed"}
                    or row["id"] != entry.stem or uuid.UUID(hex=row["id"]).hex != row["id"]):
                raise ValueError("invalid status")
            age = now - float(row.get("started_at", row["prepared_at"]))
            if not math.isfinite(age) or age < 0:
                raise ValueError("invalid timestamp")
            counts[status] = counts.get(status, 0) + 1
            if status in {"handler_failed", "launch_failed", "unavailable", "application_unconfirmed"} or (
                    status in {"pending", "running"} and age >= stale_seconds):
                unresolved.append({"id": row["id"], "target": row["target"], "status": status,
                                   "age_seconds": round(age, 2),
                                   "claim_present": (root / (row["id"] + ".claim")).is_file(),
                                   "recovery": ("operator_review" if (root / (row["id"] + ".claim")).is_file()
                                                else "unclaimed_review")})
        except (OSError, ValueError, KeyError, TypeError):
            counts["unreadable"] = counts.get("unreadable", 0) + 1
            unresolved.append({"id": entry.stem, "status": "unreadable"})
    return {"counts": counts, "unresolved": unresolved, "stale_seconds": stale_seconds}

def main(argv):
    mode, directory, *rest = argv
    if mode == "status":
        report = summarize(directory, int(rest[0]) if rest else 300)
        print(json.dumps(report, sort_keys=True))
        return 1 if report["unresolved"] else 0
    if mode == "prepare":
        print(prepare(directory, *rest))
        return 0
    if mode == "ack":
        acknowledge(directory, *rest)
        return 0
    if mode == "run":
        receipt, path, *args = rest
        return run(directory, receipt, path, args)
    raise ValueError("unknown receipt operation")

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
