"""Replace one JSON snapshot. The caller must hold its organ's writer lock."""
import json
import os
from pathlib import Path
import tempfile


def publish(path, state):
    path = Path(path)
    if path.is_symlink():
        raise ValueError("unexpected state symlink")
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False,
                                         dir=path.parent, prefix="." + path.name + ".") as out:
            tmp = Path(out.name)
            json.dump(state, out, indent=2, allow_nan=False)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
        fd = os.open(path.parent, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
