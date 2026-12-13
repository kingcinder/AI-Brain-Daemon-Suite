"""Shared filesystem lock only; no ledger parsing or canonicalization."""
from __future__ import annotations

import contextlib
import os
import pathlib
from typing import Iterator

try:
    import fcntl
except ImportError:
    fcntl = None
    import msvcrt

@contextlib.contextmanager
def whole_run_lock(root: pathlib.Path, *, wait: bool = False) -> Iterator[None]:
    root.mkdir(parents=True, exist_ok=True)
    path = root / "ledger.lock"
    handle = path.open("a+b")
    try:
        if fcntl is not None:
            flags = fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB)
            fcntl.flock(handle.fileno(), flags)
        else:
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK, 1)
    except (BlockingIOError, OSError):
        handle.close()
        raise RuntimeError("another memory-well ingest/reindex/verify holds ledger.lock")
    try:
        yield
    finally:
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        else:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        handle.close()

