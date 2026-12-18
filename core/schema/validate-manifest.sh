#!/bin/bash
# validate-manifest.sh — Validate Capability Registry manifests (Phase 2).
#
# Usage:
#   validate-manifest.sh <manifest.json>
#   validate-manifest.sh --all          # all skills/*/ + core/*/ capability-manifest.json
# Exit 0 if all valid.
#
# Validation is real schema validation: the embedded Python loads
# core/capability-registry.schema.json and enforces it (types, const, enum,
# pattern, required, items, minItems, uniqueItems, additionalProperties) —
# previously the schema path was passed in and never read, so e.g.
# mnemonic-membrane's string-form dependencies passed while violating the
# schema's object form. Semantic checks the schema cannot express run on
# top: immutable agreement with immutable-paths.list, side_effects 'none'
# exclusivity, declared-test existence, and (in --all) module uniqueness
# plus dependency resolution/version satisfaction across the registry.
# Stdlib only — no jsonschema dependency for CI or the deployed tree.

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SCHEMA="$ROOT/core/capability-registry.schema.json"

validate() {
  # $1 = manifest path, or --all
  python3 - "$1" "$SCHEMA" "$ROOT" <<'PY'
import glob
import json
import re
import sys
from pathlib import Path

target, schema_path, root = sys.argv[1], sys.argv[2], Path(sys.argv[3]).resolve()
schema = json.loads(Path(schema_path).read_text())


def type_ok(value, t):
    if t == "object":
        return isinstance(value, dict)
    if t == "array":
        return isinstance(value, list)
    if t == "string":
        return isinstance(value, str)
    if t == "boolean":
        return isinstance(value, bool)
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return True


def validate_schema(value, sch, where, errs):
    """Enforce the JSON-Schema subset capability-registry.schema.json uses.
    Unknown keywords fail closed: silently ignoring a schema rule is how
    the old validator passed an invalid manifest."""
    known = {"$schema", "title", "description", "default", "type", "const",
             "enum", "pattern", "required", "properties", "items",
             "minItems", "uniqueItems", "additionalProperties"}
    for kw in sch:
        if kw not in known:
            errs.append(f"{where}: unsupported schema keyword {kw!r} "
                        "(validator must be extended, not bypassed)")
    if "const" in sch and value != sch["const"]:
        errs.append(f"{where}: must be {sch['const']!r}, got {value!r}")
    if "enum" in sch and value not in sch["enum"]:
        errs.append(f"{where}: {value!r} not in {sch['enum']}")
    t = sch.get("type")
    if t and not type_ok(value, t):
        errs.append(f"{where}: expected {t}, got {type(value).__name__} {value!r:.80}")
        return
    if t == "string" and "pattern" in sch:
        if not re.search(sch["pattern"], value):
            errs.append(f"{where}: {value!r} does not match {sch['pattern']}")
    if t == "array":
        if "minItems" in sch and len(value) < sch["minItems"]:
            errs.append(f"{where}: {len(value)} items, minItems {sch['minItems']}")
        if sch.get("uniqueItems") and len({json.dumps(v, sort_keys=True)
                                           for v in value}) != len(value):
            errs.append(f"{where}: items must be unique")
        if "items" in sch:
            for i, item in enumerate(value):
                validate_schema(item, sch["items"], f"{where}[{i}]", errs)
    if t == "object":
        for k in sch.get("required", []):
            if k not in value:
                errs.append(f"{where}: missing required field {k}")
        props = sch.get("properties", {})
        if sch.get("additionalProperties") is False:
            for k in value:
                if k not in props:
                    errs.append(f"{where}: additional property {k!r} not allowed")
        for k, sub in props.items():
            if k in value:
                validate_schema(value[k], sub, f"{where}.{k}", errs)


def immutable_patterns():
    list_path = root / "core" / "self-mod" / "immutable-paths.list"
    try:
        return [ln.strip() for ln in list_path.read_text().splitlines()
                if ln.strip() and not ln.strip().startswith("#")]
    except OSError:
        return []


def validate_one(path):
    """Return (manifest_or_None, errors)."""
    try:
        m = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError) as e:
        return None, [f"unreadable/invalid JSON: {e}"]
    errs = []
    validate_schema(m, schema, "manifest", errs)
    if not isinstance(m, dict):
        return None, errs
    # immutable must agree with core/self-mod/immutable-paths.list, the
    # enforcement source of truth. A manifest in a wholly-immutable
    # directory (e.g. core/gate/*, core/executive/*) declares
    # capabilities/tests for the verification sweep only: it must say
    # immutable:true, and check-target.sh still rejects every file under
    # it as a self-mod target. Everywhere else — including a manifest
    # outside the suite — immutable must be false, so a mutable module
    # cannot claim immutability and an immutable one cannot claim
    # modifiability.
    try:
        rel_dir = Path(path).resolve().parent.relative_to(root).as_posix()
    except ValueError:
        rel_dir = None
    dir_immutable = bool(rel_dir) and any(
        p in (rel_dir, rel_dir + "/*", rel_dir + "/**")
        for p in immutable_patterns())
    if dir_immutable:
        if m.get("immutable") is not True:
            errs.append("immutable must be true (directory is wholly in "
                        "core/self-mod/immutable-paths.list)")
    elif m.get("immutable") is not False:
        errs.append("immutable must be false (directory is not wholly in "
                    "core/self-mod/immutable-paths.list)")
    side = m.get("side_effects")
    if isinstance(side, list):
        if not side:
            errs.append("side_effects empty — use ['none'] if pure")
        elif "none" in side and len(side) > 1:
            errs.append("side_effects 'none' must be the only entry")
    # Declared tests must exist under the suite root: a declared-but-missing
    # test is a verification sweep that silently proves nothing.
    for item in m.get("tests") or []:
        if isinstance(item, dict) and isinstance(item.get("path"), str):
            if not (root / item["path"]).is_file():
                errs.append(f"declared test does not exist: {item['path']}")
    return m, errs


def version_tuple(v):
    return tuple(int(x) for x in v.split("."))


def constraint_ok(constraint, version):
    m = re.match(r"^(>=|<=|>|<|==|=|~=)?(\d+\.\d+\.\d+)$", constraint)
    if not m:
        return False
    op, want = m.group(1) or "==", version_tuple(m.group(2))
    have = version_tuple(version)
    return {">=": have >= want, "<=": have <= want, ">": have > want,
            "<": have < want, "==": have == want, "=": have == want,
            "~=": have >= want and have[:2] == want[:2]}[op]


if target == "--all":
    paths = sorted(glob.glob(str(root / "skills" / "*" / "capability-manifest.json"))
                   + glob.glob(str(root / "core" / "*" / "capability-manifest.json")))
    if not paths:
        print("FAIL: no capability manifests found", file=sys.stderr)
        sys.exit(1)
    fail = 0
    registry = {}
    manifests = {}
    for path in paths:
        m, errs = validate_one(path)
        if errs:
            fail = 1
            print(f"FAIL: {path}")
            for e in errs:
                print(f"  - {e}")
        else:
            print(f"PASS: {path} (module={m['module']} v{m['version']})")
        if isinstance(m, dict) and isinstance(m.get("module"), str):
            manifests[path] = m
            # Module uniqueness: a registry keyed by module name silently
            # collides on duplicates (executive-function was declared by
            # both skills/executive-function and core/executive).
            if m["module"] in registry:
                fail = 1
                print(f"FAIL: duplicate module {m['module']!r}: "
                      f"{registry[m['module']]} and {path}")
            else:
                registry[m["module"]] = path
    # Dependency resolution: every declared dependency must name a real
    # module whose version satisfies the constraint.
    by_module = {m["module"]: m for m in manifests.values()}
    for path, m in manifests.items():
        for dep in m.get("dependencies") or []:
            if not isinstance(dep, dict):
                continue  # schema error already reported above
            name = dep.get("module")
            if name not in by_module:
                fail = 1
                print(f"FAIL: {path}: dependency {name!r} does not resolve "
                      "to any manifest module")
            elif not constraint_ok(str(dep.get("version_constraint", "")),
                                   str(by_module[name].get("version", ""))):
                fail = 1
                print(f"FAIL: {path}: dependency {name} "
                      f"{dep.get('version_constraint')} not satisfied by "
                      f"v{by_module[name].get('version')}")
            if name == m.get("module"):
                fail = 1
                print(f"FAIL: {path}: module depends on itself")
    sys.exit(fail)

m, errs = validate_one(target)
if errs:
    print(f"FAIL: {target}")
    for e in errs:
        print(f"  - {e}")
    sys.exit(1)
print(f"PASS: {target} (module={m['module']} v{m['version']})")
PY
}

if [ "${1:-}" = "--all" ]; then
  # Snapshot pushes cannot carry file modes: a clean checkout lands
  # most scripts at 100644, and the daemon job-table check that runs
  # after this gate requires direct job scripts to be executable.
  # Restore exec bits for this checkout (same restore the skill unit
  # suite performs); later gate steps inherit them.
  find "$ROOT" \( -name '*.sh' -o -name '*.py' \) -not -path '*/.git/*' -exec chmod +x {} + 2>/dev/null || true
  chmod +x "$ROOT"/bin/* "$ROOT"/skills/memory-well/bin/* 2>/dev/null || true
  validate --all
  exit $?
fi

if [ -z "${1:-}" ]; then
  echo "Usage: $0 <manifest.json> | --all" >&2
  exit 2
fi
if [ ! -f "$1" ]; then
  echo "FAIL: not found: $1" >&2
  exit 1
fi
validate "$1"
