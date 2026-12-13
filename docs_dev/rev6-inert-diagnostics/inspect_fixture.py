"""Exhaustive offline bit fixture. No runtime or third-party imports."""
import hashlib
import itertools
import json

DOMAIN = tuple(itertools.product((0, 1), repeat=3))
EXPECTED = [0, 0, 0, 0, 0, 0, 1, 1]


def encode(row):
    return json.dumps(row, sort_keys=True, separators=(",", ":")).encode("ascii")


def accepts(data, anchor):
    try:
        row = json.loads(data)
        return (hashlib.sha256(data).hexdigest() == anchor
                and set(row) == {"version", "order", "values"}
                and type(row["version"]) is int and row["version"] == 1
                and row["order"] == "x,g,z"
                and all(type(v) is int for v in row["values"])
                and row["values"] == EXPECTED)
    except (TypeError, ValueError, KeyError):
        return False


def measure():
    def compare(fn):
        return sum(fn(x, g, z) != expected for (x, g, z), expected in zip(DOMAIN, EXPECTED))

    original = [x * g for x, g, z in DOMAIN]
    row = {"version": 1, "order": "x,g,z", "values": original}
    payload = encode(row)
    anchor = hashlib.sha256(payload).hexdigest()
    variants = [dict(row, version=2), dict(row, order="z,g,x"), dict(row, values=[0] * 8),
                dict(row, values=[False] * 6 + [True] * 2)]
    checks = {
        "repeat": [compare(lambda x, g, z: x * g) for _ in range(3)],
        "flip_gate": compare(lambda x, g, z: x * (1 - g)),
        "placebo": compare(lambda x, g, z: x * g + 0 * (1 - z)),
        "omit": compare(lambda x, g, z: 0),
        "restore": compare(lambda x, g, z: x * g),
        "substitute": compare(lambda x, g, z: x if g else 0),
        "equal_shape": compare(lambda x, g, z: (x + g) % 2),
        "joint": [compare(lambda x, g, z: x * ((g * left) | (g * right)))
                  for left, right in ((0, 1), (1, 0), (0, 0))],
        "round_trip": accepts(payload, anchor) and encode(json.loads(payload)) == payload,
        "reject_corrupt": all(not accepts(encode(v), hashlib.sha256(encode(v)).hexdigest())
                              for v in variants) and not accepts(payload, "0" * 64),
    }
    passed = checks == {"repeat": [0, 0, 0], "flip_gate": 4, "placebo": 0, "omit": 2,
                        "restore": 0, "substitute": 0, "equal_shape": 6, "joint": [0, 0, 2],
                        "round_trip": True, "reject_corrupt": True}
    return {"passed": passed, "counts_and_checks": checks, "sha256": anchor}


if __name__ == "__main__":
    result = measure()
    print(json.dumps(result, sort_keys=True, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
