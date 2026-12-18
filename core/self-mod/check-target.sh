#!/bin/bash
# check-target.sh — Enforce Immutable Core + Capability Registry on proposal targets.
#
# Usage:
#   check-target.sh --suite-root PATH --target REL_PATH [--module NAME]
#   check-target.sh --suite-root PATH --proposal PATH.json
#
# Exit 0 if all targets are allowed; 1 if any rejected. Prints JSON result.
#
# Every path a proposal can write is validated here — not just target_paths:
#   * target_paths / target / targets
#   * files map keys (M6 per-file content)
#   * patch_unified diff headers (the files `patch -p1` actually touches)
# so a proposal cannot smuggle an immutable-core or out-of-suite write
# through a payload field the gate didn't inspect.
#
# Every target is checked in BOTH lexical-canonical form ('..' collapsed)
# and fully resolved form (symlinks followed) — never the raw spelling,
# which let traversal aliases like skills/x/../../core/self-mod/... pass.
# The named module must OWN the target: the target must live under the
# directory of a capability manifest declaring that module (a manifest for
# some other module authorizes nothing). Grader/test-harness files (tests/,
# the verification sweep runner + sealed suite, manifest-declared tests,
# existing capability manifests) are never legal targets. proposal_id and
# module names are validated as single safe path components.

set -euo pipefail

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
SUITE_ROOT=""
TARGET=""
MODULE=""
PROPOSAL=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --suite-root) SUITE_ROOT="$2"; shift 2 ;;
    --target) TARGET="$2"; shift 2 ;;
    --module) MODULE="$2"; shift 2 ;;
    --proposal) PROPOSAL="$2"; shift 2 ;;
    *) shift ;;
  esac
done

SUITE_ROOT="${SUITE_ROOT:-$(cd "$SELF_DIR/../.." && pwd)}"
LIST="$SELF_DIR/immutable-paths.list"

# PYTHONPATH carries this directory so the embedded Python can import the
# shared path-safety module — the single source of truth for normalization,
# immutable matching, and suite-escape checks (also used by apply-patch.sh).
PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 - "$SUITE_ROOT" "$LIST" "$TARGET" "$MODULE" "$PROPOSAL" <<'PY'
import json, sys
from pathlib import Path

import pathguard

suite = Path(sys.argv[1]).resolve()
list_path = Path(sys.argv[2])
target_arg = sys.argv[3] or ""
module_arg = sys.argv[4] or ""
proposal_path = sys.argv[5] or ""

immutable = pathguard.load_immutable(list_path)

targets = []
module = module_arg
prop = None
files_map = {}
new_module = False
proposal_id = None
if proposal_path:
    prop = json.loads(Path(proposal_path).read_text())
    proposal_id = prop.get("proposal_id")
    module = module or prop.get("module") or ""
    tps = prop.get("target_paths") or prop.get("targets") or []
    if isinstance(tps, str):
        tps = [tps]
    targets = list(tps)
    single = prop.get("target") or prop.get("target_path")
    if single:
        targets.append(single)
    fm = prop.get("files")
    files_map = fm if isinstance(fm, dict) else {}
    new_module = bool(prop.get("new_module")) and module != ""
elif target_arg:
    targets = [target_arg]

# ── M6: new-module creation — validate the PROPOSED manifest up front. ─────
# A proposal with new_module:true creates a brand-new skill directory under the
# same gates as patching an existing one. The proposed manifest (from the
# files map, never the live tree) must be schema-valid, name the same module,
# and ship every declared test in the files map — the new module's regression
# harness is REQUIRED before deploy (a declared test that isn't part of the
# proposal would fail the sandbox sweep at evaluate time anyway, so we reject
# it earlier, at the gate).
def _live_module_declares(suite, module):
    """Yield True for each live manifest (skills/*, core/*) declaring
    `module` — a new module may not reuse a live module's name."""
    for _base in ("skills", "core"):
        _root = suite / _base
        if not _root.is_dir():
            continue
        for _man in sorted(_root.glob("*/capability-manifest.json")):
            try:
                _data = json.loads(_man.read_text())
            except Exception:
                continue
            if isinstance(_data, dict) and _data.get("module") == module:
                yield True


NEW_MOD_MANIFEST = None  # validated manifest dict once accepted
NEW_MOD_REJECT = None    # (target, reason) if the proposed manifest is invalid
if new_module:
    man_rel = f"skills/{module}/capability-manifest.json"
    if not pathguard.valid_module_name(module):
        NEW_MOD_REJECT = (man_rel, "invalid_module")
    elif ((suite / "skills" / module).is_dir() and any(
            q.is_file() for q in (suite / "skills" / module).rglob("*"))) \
            or ((suite / "core" / module).is_dir() and any(
            q.is_file() for q in (suite / "core" / module).rglob("*"))) \
            or any(_live_module_declares(suite, module)):
        # new_module must be actually new: claiming it for an existing
        # module (or an existing manifest-less directory with files, such
        # as skills/immune-system-memory) would bypass live checks with a
        # proposed manifest of the proposer's own writing. The name must
        # not collide with ANY live module either — minting
        # skills/<name> when core/<name> (or another directory's
        # manifest) already declares <name> would create a second,
        # proposer-owned owner for a live module name.
        NEW_MOD_REJECT = (man_rel, "new_module_already_exists")
    elif man_rel not in files_map:
        NEW_MOD_REJECT = (man_rel, "new_module_missing_manifest")
    else:
        try:
            cand = json.loads(files_map[man_rel])
        except Exception as e:
            NEW_MOD_REJECT = (man_rel, f"new_module_invalid_manifest_json: {e}")
        else:
            errs = []
            if cand.get("schema") != 1:
                errs.append("schema_not_1")
            if cand.get("immutable") is not False:
                errs.append("manifest_immutable_not_false")
            if cand.get("module") != module:
                errs.append(f"module_mismatch:{cand.get('module')}!= {module}")
            tests = cand.get("tests") or []
            if not isinstance(tests, list) or len(tests) < 1:
                errs.append("tests_min_items_1")
            else:
                for t in tests:
                    tp = (t or {}).get("path", "")
                    if not tp:
                        continue
                    # A declared test becomes grader machinery once the
                    # module lands, so its path gets the same discipline:
                    # inside the suite, not immutable, and either the new
                    # module's own test or the shared tests/ harness.
                    tp_lex = pathguard.lexical_rel(str(tp))
                    if (tp_lex.startswith("/") or tp_lex == ".."
                            or tp_lex.startswith("../")
                            or pathguard.is_immutable(tp_lex, immutable)
                            or not (tp_lex.startswith(f"skills/{module}/")
                                    or tp_lex.startswith("tests/"))):
                        errs.append(f"declared_test_not_shipped:{tp}")
                    # A declared test must be shippable: either it comes in the
                    # proposal's files map, or it already exists in the suite.
                    elif tp not in files_map and not (suite / tp_lex).is_file():
                        errs.append(f"declared_test_not_shipped:{tp}")
            if errs:
                NEW_MOD_REJECT = (man_rel, "new_module_invalid_manifest:" + ",".join(errs))
            else:
                NEW_MOD_MANIFEST = cand


# ── Live manifest registry: ownership is per manifest ─────────────────────
# A module owns exactly the directory containing a capability manifest that
# declares it (skills/<dir>/ or core/<dir>/). Naming a module authorizes
# targets under its own directory only — previously any valid module name
# authorized any non-immutable file in the suite (brain-daemon.sh, tests/,
# the grader, other modules), because the manifest was looked up by module
# name and never compared against the target.
MANIFESTS = []  # {path, rel, dir, data, error}
for _base in ("skills", "core"):
    _root = suite / _base
    if not _root.is_dir():
        continue
    for _man in sorted(_root.glob("*/capability-manifest.json")):
        _entry = {"path": _man, "rel": _man.relative_to(suite).as_posix(),
                  "dir": _man.parent.relative_to(suite).as_posix(),
                  "data": None, "error": None}
        try:
            _entry["data"] = json.loads(_man.read_text())
        except Exception as e:
            _entry["error"] = str(e)
        MANIFESTS.append(_entry)

DECLARED_TESTS = set()
for _entry in MANIFESTS:
    for _t in (_entry["data"] or {}).get("tests") or []:
        _p = (_t or {}).get("path", "") if isinstance(_t, dict) else ""
        if _p:
            DECLARED_TESTS.add(pathguard.lexical_rel(str(_p)).casefold())


def owning_manifest(rel: str):
    """Manifest whose directory contains rel (strictly under it), or None."""
    for entry in MANIFESTS:
        if rel.startswith(entry["dir"] + "/"):
            return entry
    return None


def patch_unified_targets(diff: str):
    """Single source of truth lives in pathguard.patch_targets (the same
    module apply-patch.sh uses) — a duplicate here is exactly the kind of
    divergence that once let a bypass through. It returns the `-p1` form of
    every `+++`/`---` header (one leading component stripped), which is what
    `patch -p1` actually writes, and skips /dev/null placeholders."""
    return pathguard.patch_targets(diff)


rejected = []
accepted = []

# proposal_id / module become filesystem path components downstream
# (proposals/<id>.json, backups/<id>/, skills/<module>/); reject traversal
# spellings at the gate instead of letting each consumer re-derive safety.
if proposal_path and not pathguard.valid_proposal_id(proposal_id):
    rejected.append({"target": None, "reason": "invalid_proposal_id",
                     "source": "proposal_id"})
if module and not pathguard.valid_module_name(module):
    rejected.append({"target": None, "reason": "invalid_module",
                     "source": "module"})


def check_rel(raw: str, source: str):
    # Check the path a write would actually land on, in both spellings that
    # matter: lexical-canonical ('..' collapsed, what patch/content writes
    # name) and fully resolved (symlinks followed). The raw spelling is
    # never checked — aliases must not change the verdict.
    # Windows-unsafe spellings (ADS colon, trailing dot/space, reserved
    # device stem) alias or vanish on NTFS — reject on the raw spelling
    # before any canonicalization can hide them (C10).
    unsafe = pathguard.windows_unsafe_reason(raw)
    if unsafe is not None:
        rejected.append({"target": raw, "reason": unsafe, "source": source})
        return
    lex = pathguard.lexical_rel(raw)
    canon = pathguard.canonical_rel(suite, raw)
    if canon is None or lex.startswith("/") or lex == ".." or lex.startswith("../"):
        rejected.append({"target": lex or raw, "reason": "outside_suite_root", "source": source})
        return
    for form in {lex, canon}:
        if pathguard.is_immutable(form, immutable) or form == "core/self-mod" \
                or form.startswith("core/self-mod/"):
            rejected.append({"target": canon, "reason": "immutable_core", "source": source})
            return
    new_mod_dir = f"skills/{module}/" if module else None
    if new_module and NEW_MOD_REJECT is not None and new_mod_dir \
            and lex.startswith(new_mod_dir) and canon.startswith(new_mod_dir):
        # The proposed manifest itself is invalid/existing: report that,
        # not a downstream grader_target for its manifest/tests.
        rejected.append({"target": canon, "reason": NEW_MOD_REJECT[1], "source": source})
        return
    in_new_module = bool(new_module and NEW_MOD_MANIFEST is not None
                         and lex.startswith(new_mod_dir)
                         and canon.startswith(new_mod_dir))
    if not in_new_module:
        # Grader/test-harness files are never legal targets (see
        # pathguard.is_grader_path). A valid new module's own manifest and
        # tests are exempt: they are not yet any live grader.
        for form in {lex, canon}:
            if pathguard.is_grader_path(form, DECLARED_TESTS):
                rejected.append({"target": canon, "reason": "grader_target", "source": source})
                return
    # M6: a brand-new module has no manifest in the live tree yet — its files
    # (manifest, scripts, tests) all live under skills/<module>/ and are
    # accepted iff the proposed manifest validated above.
    if in_new_module:
        accepted.append({"target": canon, "module": module,
                         "manifest": f"skills/{module}/capability-manifest.json",
                         "new_module": True, "source": source})
        return
    if module:
        if not pathguard.valid_module_name(module):
            rejected.append({"target": canon, "reason": "invalid_module", "source": source})
            return
        owned = [e for e in MANIFESTS
                 if (e["data"] or {}).get("module") == module]
        if not owned:
            if NEW_MOD_REJECT is not None:
                rejected.append({"target": canon, "reason": NEW_MOD_REJECT[1], "source": source})
            elif owning_manifest(canon) is not None:
                # Target belongs to a different module than the one named.
                rejected.append({"target": canon, "reason": "module_does_not_own_target", "source": source})
            else:
                rejected.append({"target": canon, "reason": "missing_capability_manifest", "source": source})
            return
        # Both spellings must land inside a directory this module owns:
        # lexical form is what gets named, resolved form is what gets
        # written through symlinks.
        man = next((e for e in owned if canon.startswith(e["dir"] + "/")), None)
        if man is None or not any(lex.startswith(e["dir"] + "/") for e in owned):
            rejected.append({"target": canon, "reason": "module_does_not_own_target", "source": source})
            return
    else:
        man = owning_manifest(canon)
        if man is None:
            if NEW_MOD_REJECT is not None:
                rejected.append({"target": canon, "reason": NEW_MOD_REJECT[1], "source": source})
            else:
                rejected.append({"target": canon, "reason": "missing_capability_manifest", "source": source})
            return
        if not lex.startswith(man["dir"] + "/"):
            rejected.append({"target": canon, "reason": "module_does_not_own_target", "source": source})
            return
    if man["error"] is not None:
        rejected.append({"target": canon, "reason": f"invalid_manifest: {man['error']}", "source": source})
        return
    m = man["data"]
    if m.get("immutable") is not False:
        rejected.append({"target": canon, "reason": "manifest_immutable_not_false", "source": source})
        return
    if m.get("schema") != 1:
        rejected.append({"target": canon, "reason": "manifest_schema_not_1", "source": source})
        return
    accepted.append({"target": canon, "module": m.get("module"), "manifest": man["rel"], "source": source})


# ── Build the full set of paths this proposal could write ─────────────────
check_list = []
seen = set()


def add_check(rel: str, source: str):
    rel = pathguard.norm(rel)
    if rel in seen:
        return
    seen.add(rel)
    check_list.append((rel, source))


for t in targets:
    add_check(str(t), "target_paths")
if isinstance(files_map, dict):
    for k in files_map:
        add_check(str(k), "files_map")
if prop and prop.get("patch_unified"):
    if not isinstance(prop["patch_unified"], str):
        rejected.append({"target": None, "reason": "patch_unified_not_string",
                         "source": "patch_unified"})
    else:
        try:
            _pts = patch_unified_targets(prop["patch_unified"])
        except ValueError as e:
            # C-quoted/escaped header: gate/patch parser differential.
            rejected.append({"target": None, "reason": str(e),
                             "source": "patch_unified"})
            _pts = []
        for pt in _pts:
            add_check(pt, "patch_unified")

for rel, source in check_list:
    check_rel(rel, source)

if new_module and NEW_MOD_REJECT is not None and \
        not any(r.get("reason") == NEW_MOD_REJECT[1] for r in rejected):
    # Belt-and-braces: a rejected proposed manifest must fail the gate even
    # if every target slipped through some other accept path above.
    rejected.append({"target": NEW_MOD_REJECT[0], "reason": NEW_MOD_REJECT[1]})
ok = len(rejected) == 0 and len(accepted) > 0
if len(check_list) == 0:
    ok = False
    rejected.append({"target": None, "reason": "no_targets"})

out = {
    "ok": ok,
    "accepted": accepted,
    "rejected": rejected,
    "module": module or None,
}
print(json.dumps(out, indent=2))
sys.exit(0 if ok else 1)
PY
