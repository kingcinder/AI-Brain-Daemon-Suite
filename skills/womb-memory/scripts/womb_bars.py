"""Shared constitutional bars and independently recomputable reader receipts."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "bar-registry.json"
PIN = "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"


class BarRegistryError(ValueError):
    """A constitutional bar or reader receipt could not be verified."""


def _content_hash(registry):
    content = {key: value for key, value in registry.items() if key != "sha256"}
    data = json.dumps(content, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def encode_with_hash(registry):
    return json.dumps({**registry, "sha256": _content_hash(registry)}, indent=2) + "\n"


def load_registry(path=None):
    try:
        registry = json.loads(Path(path or REGISTRY_PATH).read_text(encoding="utf-8"))
        measured = _content_hash(registry)
        expected = registry["sha256"]
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
        raise BarRegistryError(f"bar_registry_unreadable: {exc}") from exc
    if measured != expected or measured != PIN:
        raise BarRegistryError(
            f"bar_registry_hash_mismatch: expected constitutional pin {PIN}, "
            f"header {expected}, recomputed {measured}"
        )
    return registry


def identity(registry):
    return {key: registry[key] for key in ("version", "sha256")}


def require_identity(registry, receipt, reader):
    if receipt != identity(registry):
        raise BarRegistryError(
            f"bar_registry_reader_mismatch: {reader} reported {receipt!r}, "
            f"heartbeat/gate registry measures {identity(registry)!r}"
        )


def check_agreement(state):
    registry = load_registry()
    require_identity(registry, (state.get("lastRound") or {}).get("bar_registry"), "sweep")
    for gestation in state.get("gestations", []):
        if gestation.get("trimester") == "T3":
            require_identity(registry, (gestation.get("readiness") or {}).get("bar_registry"),
                             f"gate {gestation.get('id')}")
    return identity(registry)


def barrier_clean(registry, probe, now=None):
    bar = registry["bars"]["barrier"]
    try:
        recorded = datetime.fromisoformat(probe["at"].replace("Z", "+00:00"))
        age = ((now or datetime.now(timezone.utc)) - recorded).total_seconds()
    except (KeyError, ValueError, TypeError, AttributeError):
        return False
    count, leaks = probe.get("probed"), probe.get("leaked")
    return (type(count) is int and count == bar["bait_count"]
            and type(leaks) is int and 0 <= leaks <= bar["maximum_leaks"]
            and 0 <= age <= bar["maximum_age_hours"] * 3600)


def main():
    parser = argparse.ArgumentParser(description="Recompute womb bar-hash agreement.")
    parser.add_argument("--state", required=True, type=Path)
    args = parser.parse_args()
    try:
        agreement = check_agreement(json.loads(args.state.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(json.dumps({"check": "womb_bar_hash_agreement", "ok": False, "reason": str(exc)}))
        return 1
    print(json.dumps({"check": "womb_bar_hash_agreement", "ok": True, **agreement}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

