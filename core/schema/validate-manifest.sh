#!/bin/bash
# validate-manifest.sh — Validate Capability Registry manifests (Phase 2).
#
# Usage:
#   validate-manifest.sh <manifest.json>
#   validate-manifest.sh --all          # all skills/*/ + core/*/ capability-manifest.json
# Exit 0 if all valid.

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SCHEMA="$ROOT/core/capability-registry.schema.json"

validate_one() {
  local f="$1"
  if [ ! -f "$f" ]; then
    echo "FAIL: not found: $f" >&2
    return 1
  fi
  python3 - "$f" "$SCHEMA" "$ROOT" <<'PY'
import json, sys
from pathlib import Path
path, schema_path, root = sys.argv[1], sys.argv[2], Path(sys.argv[3]).resolve()
m = json.loads(open(path).read())
required = ["schema","module","version","capabilities","inputs","outputs","side_effects","dependencies","tests","immutable"]
errs = []
for k in required:
    if k not in m:
        errs.append(f"missing field {k}")
if m.get("schema") != 1:
    errs.append("schema must be 1")
# immutable must agree with core/self-mod/immutable-paths.list, the
# enforcement source of truth. A manifest in a wholly-immutable directory
# (e.g. core/gate/*) declares capabilities/tests for the verification
# sweep only: it must say immutable:true, and check-target.sh still
# rejects every file under it as a self-mod target (immutable-paths
# first, then manifest_immutable_not_false). Everywhere else — including
# a manifest outside the suite — immutable must be false, so a mutable
# module cannot claim immutability and an immutable one cannot claim
# modifiability.
try:
    rel_dir = Path(path).resolve().parent.relative_to(root).as_posix()
except ValueError:
    rel_dir = None
dir_immutable = False
if rel_dir:
    list_path = root / "core" / "self-mod" / "immutable-paths.list"
    try:
        patterns = [ln.strip() for ln in list_path.read_text().splitlines()
                    if ln.strip() and not ln.strip().startswith("#")]
    except OSError:
        patterns = []
    dir_immutable = any(p in (rel_dir, rel_dir + "/*", rel_dir + "/**")
                        for p in patterns)
if dir_immutable:
    if m.get("immutable") is not True:
        errs.append("immutable must be true (directory is wholly in "
                    "core/self-mod/immutable-paths.list)")
elif m.get("immutable") is not False:
    errs.append("immutable must be false (directory is not wholly in "
                "core/self-mod/immutable-paths.list)")
if not isinstance(m.get("tests"), list) or len(m.get("tests") or []) < 1:
    errs.append("tests must have minItems 1")
side = m.get("side_effects") or []
allowed_side = {"writes_shared_state","spawns_inference","modifies_locks","network_io","filesystem_write","none"}
for s in side:
    if s not in allowed_side:
        errs.append(f"invalid side_effect: {s}")
if not side:
    errs.append("side_effects empty — use ['none'] if pure")
if side and "none" not in side and len(side)==0:
    errs.append("none required when empty")
# version semver-ish
import re
if not re.match(r"^\d+\.\d+\.\d+$", str(m.get("version",""))):
    errs.append("version must match N.N.N")
for item in m.get("inputs") or []:
    for k in ("name","type","source"):
        if k not in item:
            errs.append(f"input missing {k}")
    if item.get("type") not in ("state_file","inference_call","scalar","event","queue"):
        errs.append(f"bad input type {item.get('type')}")
for item in m.get("outputs") or []:
    for k in ("name","type","target"):
        if k not in item:
            errs.append(f"output missing {k}")
    if item.get("type") not in ("state_write","log_entry","scalar","event","queue_entry"):
        errs.append(f"bad output type {item.get('type')}")
if errs:
    print(f"FAIL: {path}")
    for e in errs:
        print(f"  - {e}")
    sys.exit(1)
print(f"PASS: {path} (module={m['module']} v{m['version']})")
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
  fail=0
  for f in "$ROOT"/skills/*/capability-manifest.json "$ROOT"/core/*/capability-manifest.json; do
    [ -f "$f" ] || continue
    validate_one "$f" || fail=1
  done
  exit $fail
fi

if [ -z "${1:-}" ]; then
  echo "Usage: $0 <manifest.json> | --all" >&2
  exit 2
fi
validate_one "$1"
