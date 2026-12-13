"""One durable pending append per bus, serialized by an advisory writer lock."""
import contextlib
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile


def sync_parent(path):
    fd = os.open(path.parent, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(path, data):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
            temp = Path(out.name)
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
        sync_parent(path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def marker(stream, offset):
    st = os.fstat(stream.fileno())
    if st.st_size < offset:
        return None
    start = max(0, offset - 4096)
    stream.seek(start)
    return [st.st_dev, st.st_ino, offset, hashlib.sha256(stream.read(offset - start)).hexdigest()]


def recover(stream, journal):
    intent = json.loads(journal.read_bytes())
    offset = intent["before"][2]
    if marker(stream, offset) != intent["before"]:
        raise ValueError("pending signal belongs to a different log generation")
    record = intent["record"].encode("utf-8")
    if (not record.endswith(b"\n") or record.count(b"\n") != 1
            or hashlib.sha256(record).hexdigest() != intent["sha256"]):
        raise ValueError("invalid pending append")
    partial = stream.read(len(record) + 1)
    if not record.startswith(partial):
        raise ValueError("conflicting tail requires reconciliation")
    if partial != record:
        stream.seek(0, os.SEEK_END)
        stream.write(record[len(partial):])
        stream.flush()
    os.fsync(stream.fileno())
    journal.unlink()
    sync_parent(journal)


@contextlib.contextmanager
def writer(path):
    journal = path.with_suffix(".pending")
    with path.with_suffix(".lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if journal.exists() and not path.exists():
            raise ValueError("log missing with pending intent")
        with path.open("a+b") as stream:
            if journal.exists():
                recover(stream, journal)
            yield stream, journal


def append(path, event):
    if not isinstance(event, dict):
        raise ValueError("signal must be an object")
    data = json.dumps(event, allow_nan=False, sort_keys=True, separators=(",", ":")) + "\n"
    with writer(path) as (stream, journal):
        offset = stream.seek(0, os.SEEK_END)
        if offset:
            stream.seek(offset - 1)
            if stream.read(1) != b"\n":
                raise ValueError("unowned incomplete signal tail")
        intent = {"before": marker(stream, offset), "record": data,
                  "sha256": hashlib.sha256(data.encode()).hexdigest()}
        replace(journal, json.dumps(intent).encode())
        recover(stream, journal)


def start(stream, checkpoint):
    if not checkpoint.exists():
        return 0, 0
    lines = checkpoint.read_text().splitlines()
    count = int(lines[0])
    if count < 0 or len(lines) > 2:
        raise ValueError("invalid signal cursor")
    if len(lines) == 2:
        saved = json.loads(lines[1])
        offset = saved[2]
        if marker(stream, offset) == saved:
            return count, offset
        # Rotation or truncation. Never skip a new log based on an old line count.
        return 0, 0
    stream.seek(0)
    for _ in range(count):
        if not stream.readline().endswith(b"\n"):
            return 0, 0
    return count, stream.tell()


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("missing signal timestamp")
    instant = datetime.fromisoformat(value.removesuffix("Z") + ("+00:00" if value.endswith("Z") else ""))
    if instant.tzinfo is None:
        raise ValueError("signal timestamp requires an offset")
    return instant


def scan(path, checkpoint, pending, *, limit=None, kind=None, signal=None, since=None):
    # Snapshot the end under the writer lock, then release it before emitting
    # events. A recipient may itself publish to this bus.
    with writer(path) as (stream, _):
        initial = marker(stream, stream.seek(0, os.SEEK_END))
        count, offset = (0, 0) if since else start(stream, checkpoint)
        reader = os.fdopen(os.dup(stream.fileno()), "rb")
    with reader:
        reader.seek(offset)
        emitted = 0
        while offset < initial[2] and (limit is None or emitted < limit):
            raw = reader.readline(initial[2] - offset)
            if not raw.endswith(b"\n"):
                break
            count += 1
            offset += len(raw)
            if not raw.strip():
                continue
            event = json.loads(raw)
            if not isinstance(event, dict):
                raise ValueError("invalid signal row")
            body = event.get("envelope", event)
            if not isinstance(body, dict):
                raise ValueError("invalid signal envelope")
            if (kind and body.get("type") != kind) or (signal and body.get("signal") != signal):
                continue
            if since and timestamp(body.get("ts")) < since:
                continue
            sys.stdout.buffer.write(raw)
            emitted += 1
        sys.stdout.buffer.flush()
        if marker(reader, initial[2]) != initial:
            raise ValueError("signal log changed during scan")
        cursor = marker(reader, offset)
    if pending:
        replace(pending, (str(count) + "\n" + json.dumps(cursor) + "\n").encode())


def commit(path, checkpoint, pending):
    data = pending.read_bytes()
    saved = json.loads(data.splitlines()[1])
    with writer(path) as (stream, _):
        if marker(stream, saved[2]) != saved:
            raise ValueError("signal log changed before cursor commit")
        replace(checkpoint, data)


def transition(path, event, stage, result=None):
    """Claim before effects. An interrupted claim requires human review."""
    envelope = event.get("envelope", {})
    if not isinstance(envelope, dict):
        raise ValueError("invalid envelope")
    if "signal_id" not in envelope and "signal_id" not in event:
        return None  # No safe deduplication key on legacy rows.
    key = envelope.get("signal_id", event.get("signal_id"))
    if (not isinstance(key, str) or not key.strip() or len(key) > 256
            or event.get("signal_id", key) != key):
        raise ValueError("invalid signal identity")
    if "\n" in key or "\r" in key:
        raise ValueError("invalid multiline identity")
    payload = json.dumps(event, allow_nan=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode()).hexdigest()
    root = path.parent / ".signal-effects"
    root.mkdir(mode=0o700, exist_ok=True)
    sync_parent(root)
    record = root / (hashlib.sha256(key.encode()).hexdigest() + ".json")
    with (root / ".lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = json.loads(record.read_bytes()) if record.exists() else {"digest": digest}
        if not isinstance(state, dict) or not isinstance(state.get("digest"), str):
            # Non-dict / digest-less effect state is corruption, not a
            # claim: fail cleanly instead of TypeError/KeyError noise.
            raise ValueError("corrupt effect record: not an object with a digest; "
                             "move it aside manually after inspecting it")
        # The earlier ID-only journal was written before dispatch and cannot
        # certify the payload or its outcome. Preserve it and refuse replay.
        legacy = path.parent / ".scored-signal-ids"
        if result is None and stage not in state and legacy.exists():
            with legacy.open(encoding="utf-8") as stream:
                if any(line.rstrip("\r\n") == key for line in stream):
                    raise ValueError("legacy signal requires reconciliation")
        if state["digest"] != digest:
            raise ValueError("conflicting signal identity")
        if result is None:
            if stage in state:
                if state[stage] is None:
                    raise ValueError("unconfirmed effect needs reconciliation")
                return state[stage]
        elif stage not in state or state[stage] is not None:
            raise ValueError("missing pending claim")
        state[stage] = result
        replace(record, json.dumps(state, allow_nan=False).encode())
    return None


def abandon(path, event, stage="gate"):
    """Operator reconciliation for an unconfirmed (null) claim.

    A claim left at null means the process died (or dispatch failed)
    between claim and finish; transition() refuses replay forever.
    Abandoning is the explicit human decision that the effect did not
    complete and the signal may be processed again: it removes only the
    null stage entry, keeping the digest (and any other stages), so a
    re-submitted identical event can claim fresh while a conflicting
    payload under the same id still conflicts. The event must match the
    recorded digest exactly — abandoning some other payload is refused.
    A corrupt effect record cannot be abandoned this way; move it aside
    manually after inspecting it.

    OPERATOR-ONLY / liveness caveat: never invoke this from a daemon,
    cron job, or auto-repair path. A null claim may belong to a gate
    process that is still alive and about to finish; abandoning it
    under a live claim lets a resubmission claim fresh and dispatch a
    second time alongside the original. Only abandon after confirming
    no live gate process could still complete the claim. Abandon does
    not requeue or redispatch the signal — resubmission is a separate,
    deliberate operator step.
    """
    if stage not in ("gate", "ingress"):
        raise ValueError("invalid abandon stage")
    envelope = event.get("envelope", {})
    if not isinstance(envelope, dict):
        raise ValueError("invalid envelope")
    if "signal_id" not in envelope and "signal_id" not in event:
        raise ValueError("signal has no identity to abandon")
    key = envelope.get("signal_id", event.get("signal_id"))
    if (not isinstance(key, str) or not key.strip() or len(key) > 256
            or event.get("signal_id", key) != key
            or "\n" in key or "\r" in key):
        raise ValueError("invalid signal identity")
    payload = json.dumps(event, allow_nan=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode()).hexdigest()
    root = path.parent / ".signal-effects"
    record = root / (hashlib.sha256(key.encode()).hexdigest() + ".json")
    if not record.exists():
        raise ValueError("no effect record to abandon")
    with (root / ".lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = json.loads(record.read_bytes())
        if not isinstance(state, dict) or not isinstance(state.get("digest"), str):
            # Non-dict effect state (list/str/number/null on disk) used
            # to die here with an uncaught AttributeError traceback.
            raise ValueError("corrupt effect record: not an object with a digest; "
                             "move it aside manually after inspecting it")
        if state.get("digest") != digest:
            raise ValueError("conflicting signal identity")
        if state.get(stage) is not None or stage not in state:
            raise ValueError("no unconfirmed claim to abandon")
        del state[stage]
        replace(record, json.dumps(state, allow_nan=False).encode())
    return {"abandoned": stage, "signal_id": key}


def main():
    mode, name, *args = sys.argv[1:]
    path = Path(name)
    if mode == "append":
        append(path, json.load(sys.stdin))
    elif mode in ("gate-begin", "gate-finish"):
        event = json.load(sys.stdin)
        if not isinstance(event, dict):
            raise ValueError("invalid signal")
        prior = transition(path, event, "gate", json.loads(args[0]) if args else None)
        if prior is not None:
            print(json.dumps(prior))
    elif mode == "gate-abandon":
        # OPERATOR-ONLY reconciliation of a gate:null claim — never call
        # from automation, and only once no live gate process could
        # still finish the claim (see abandon's liveness caveat).
        event = json.load(sys.stdin)
        if not isinstance(event, dict):
            raise ValueError("invalid signal")
        print(json.dumps(abandon(path, event)))
    elif mode == "recover":
        with writer(path):
            pass
    elif mode == "scan":
        scan(path, Path(args[0]), Path(args[1]))
    elif mode == "commit":
        commit(path, Path(args[0]), Path(args[1]))
    elif mode == "subscribe":
        filename, maximum, kind, signal, since, advance = args
        checkpoint = Path(filename)
        if checkpoint.name == "thalamus-gate" or checkpoint.name.endswith((".reader.lock", ".next")):
            raise ValueError("reserved checkpoint")
        if int(maximum) <= 0:
            raise ValueError("invalid poll limit")
        with checkpoint.with_name(checkpoint.name + ".reader.lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            pending = checkpoint.with_name(checkpoint.name + ".next") if advance == "true" else None
            scan(path, checkpoint, pending, limit=int(maximum), kind=kind, signal=signal, since=timestamp(since) if since else None)
            if pending:
                commit(path, checkpoint, pending)
                pending.unlink()
    else:
        raise ValueError("unknown operation")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, IndexError) as error:
        # Include the reason: gate.sh dead-letters semantic-poison bus
        # lines with this text as the operator alert. All ValueError
        # messages raised above are static strings (no signal content).
        sys.exit("signal bus operation failed: " + type(error).__name__
                 + ": " + str(error))
