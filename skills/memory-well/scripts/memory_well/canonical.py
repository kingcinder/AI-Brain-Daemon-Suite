"""Normative Memory Well sha256-v1 canonical JSON profile."""
from __future__ import annotations

import hashlib
import json
from typing import Any

GENESIS = "0" * 64


def _string(value: str) -> str:
    out = ['"']
    for char in value:
        code = ord(char)
        if char == '"':
            out.append('\\"')
        elif char == "\\":
            out.append("\\\\")
        elif code <= 0x1F:
            out.append(f"\\u{code:04x}")
        elif 0xD800 <= code <= 0xDFFF:
            raise ValueError("surrogate code point is not valid canonical UTF-8")
        else:
            out.append(char)
    out.append('"')
    return "".join(out)


def canonical_text(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        raise ValueError("floats are forbidden in sha256-v1 values")
    if isinstance(value, str):
        return _string(value)
    if isinstance(value, list):
        return "[" + ",".join(canonical_text(item) for item in value) + "]"
    if isinstance(value, dict):
        if not all(isinstance(key, str) for key in value):
            raise ValueError("object keys must be strings")
        return "{" + ",".join(
            _string(key) + ":" + canonical_text(value[key])
            for key in sorted(value)
        ) + "}"
    raise ValueError(f"unsupported canonical JSON type: {type(value).__name__}")


def canonical_bytes(value: Any) -> bytes:
    return canonical_text(value).encode("utf-8", errors="strict")


def record_hash(record: dict[str, Any], *, hash_field: str = "hash",
                prev_field: str = "prev_hash") -> str:
    previous = record.get(prev_field)
    if not isinstance(previous, str) or len(previous) != 64:
        raise ValueError(f"{prev_field} must be 64 lowercase hex characters")
    try:
        prefix = bytes.fromhex(previous)
    except ValueError as exc:
        raise ValueError(f"{prev_field} is not hexadecimal") from exc
    if previous != previous.lower() or len(prefix) != 32:
        raise ValueError(f"{prev_field} must be lowercase sha256 hex")
    body = {key: value for key, value in record.items() if key != hash_field}
    return hashlib.sha256(prefix + canonical_bytes(body)).hexdigest()


def line_bytes(value: dict[str, Any]) -> bytes:
    return canonical_bytes(value) + b"\n"
