#!/usr/bin/env python3
"""Shared path-safety helpers for the self-mod pipeline.

Single source of truth for:
  * proposal-target path normalization (norm / lexical_rel / canonical_rel)
  * immutable-core matching (is_immutable / resolved_is_immutable)
  * suite-escape resolution (resolve_in_suite)
  * grader/test-harness exclusion (is_grader_path / declared_test_paths)
  * proposal_id / module-name validation (valid_proposal_id /
    valid_module_name) — both become filesystem path components

Used by check-target.sh (the gate) and apply-patch.sh (the writer) so the
two can never disagree about what a path means — the divergence that once
let apply-patch's `lstrip("./")` silently rewrite traversal attempts into
in-suite paths instead of rejecting them.

Both callers run their embedded Python with PYTHONPATH pointed at this
directory (`PYTHONPATH="$(cd "$(dirname "$0")" && pwd)" python3 - ...`)
and `import pathguard`.
"""

import fnmatch
import json
import posixpath
import re
from pathlib import Path


def norm(p: str) -> str:
    """Normalize a proposal target to a suite-relative POSIX path.

    Deliberately NOT lstrip("./"): stripping every leading '.' and '/'
    character would turn "../../etc/passwd" into "etc/passwd", silently
    rewriting traversal attempts into an in-suite path instead of letting the
    suite-escape check reject them. Only leading './' prefixes and leading
    '/' are stripped; leading '..' components are NEVER stripped (they must
    stay visible so the resolve()-based containment check can reject them).
    Idempotent: applying norm twice yields the same result, so callers that
    pre-normalize and then pass the result through resolve_in_suite (which
    normalizes again) stay consistent.
    """
    p = p.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    # Leading '/' is deliberately NOT stripped: an absolute path must stay
    # absolute so the suite-escape check ((suite / rel).relative_to(suite))
    # rejects it instead of silently relocating it inside the suite.
    return p


def load_immutable(path: str | Path) -> list[str]:
    """Read a non-comment, non-blank pattern list from an immutable-paths file."""
    out: list[str] = []
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        out.append(line)
    return out


def is_immutable(rel: str, immutable: list[str]) -> bool:
    """Immutable-core match for a normalized rel path against pattern list.

    Patterns are globs (fnmatch). A pattern ending in '/*' also matches the
    bare directory (e.g. 'core/self-mod/*' matches 'core/self-mod/foo' and
    'core/self-mod'). decide.sh has a hard rule beyond the list.
    """
    # Canonicalize here, not just in callers: is_immutable alone must not
    # be bypassable by //, mid-path ./, x/../, or case spelling (P6 C4).
    rel = lexical_rel(rel).casefold()
    for pat in immutable:
        pat = pat.casefold()
        if pat.endswith("/*"):
            prefix = pat[:-1]  # core/self-mod/
            if rel.startswith(prefix) or rel == pat[:-2]:
                return True
        elif fnmatch.fnmatchcase(rel, pat) or rel == pat:
            return True
    # decide.sh hard match
    if rel.endswith("prefrontal-cortex-memory/scripts/decide.sh"):
        return True
    return False


def resolved_is_immutable(suite: Path, abs_path: Path, immutable: list[str]) -> bool:
    """Immutable check against a RESOLVED absolute path (symlink target).

    resolve() follows symlinks, so writing through a symlink that points at
    an immutable file must be refused even though the user-supplied rel path
    looked benign.
    """
    try:
        rel = abs_path.relative_to(suite.resolve())
    except ValueError:
        return False
    return is_immutable(str(rel), immutable)


def resolve_in_suite(suite: Path, rel: str) -> Path | None:
    """Resolve rel against suite; return the resolved absolute Path, or None
    if the path escapes the suite (.. beyond root, an absolute path, or a
    symlink out). Self-contained: the suite is canonicalized here, so a
    caller passing an unresolved or symlinked suite cannot skew the
    containment comparison."""
    rel = norm(rel)
    suite = suite.resolve()
    try:
        abs_path = (suite / rel).resolve()
        abs_path.relative_to(suite)
        return abs_path
    except ValueError:
        return None


def lexical_rel(rel: str) -> str:
    """Lexically canonical suite-relative form: collapse '.'/'..' components
    WITHOUT touching the filesystem (no symlink resolution).

    'skills/x/../../core/self-mod/y' -> 'core/self-mod/y'. This is the form
    immutable/ownership/grader checks must see: matching the raw spelling
    let traversal aliases walk straight past every prefix/glob check while
    still resolving inside the suite. Absolute paths and paths that climb
    above the suite root keep their leading '/' or '../' so containment
    checks still reject them."""
    rel = norm(rel)
    if not rel:
        return rel
    out = posixpath.normpath(rel)
    return "" if out == "." else out


def canonical_rel(suite: Path, rel: str) -> str | None:
    """Fully resolved suite-relative POSIX path, or None if it escapes.

    resolve() follows symlinks and collapses '..', so this names the file
    a write would actually land on — the only form safe to check against
    the immutable list, module ownership, and grader exclusions."""
    resolved = resolve_in_suite(suite, rel)
    if resolved is None:
        return None
    return resolved.relative_to(suite.resolve()).as_posix()


# ── Grader / test-harness exclusion ──────────────────────────────────────────
# A proposal must never modify the machinery that grades it: the top-level
# test harness tree, the verification sweep runner + sealed suite, any test
# a live manifest declares (the sweep executes exactly those), or an
# existing capability-manifest.json (it declares the tests and the
# immutable flag — editing it in the graded proposal would let the proposal
# rewrite its own exam). This is enforcement of the existing gate, not an
# addition to immutable-paths.list: creating a NEW module's manifest/tests
# stays legal (they are not yet any live grader), which check-target
# handles via its new_module path.
GRADER_EXACT = {
    "skills/verification-memory/scripts/run-declared-tests.sh",
    "skills/verification-memory/scripts/run-module-tests.sh",
}
GRADER_PREFIXES = (
    "tests/",
    "skills/verification-memory/sealed-suite/",
)


def declared_test_paths(suite: Path) -> set[str]:
    """Every test path declared by a live capability manifest (skills/* and
    core/*), in lexical-canonical form. Unreadable manifests are skipped
    here; check-target rejects a target whose owning manifest is invalid."""
    out: set[str] = set()
    suite = suite.resolve()
    for base in ("skills", "core"):
        root = suite / base
        if not root.is_dir():
            continue
        for man in sorted(root.glob("*/capability-manifest.json")):
            try:
                data = json.loads(man.read_text())
            except Exception:
                continue
            for t in data.get("tests") or []:
                p = (t or {}).get("path", "") if isinstance(t, dict) else ""
                if p:
                    out.add(lexical_rel(str(p)))
    return out


def is_grader_path(rel: str, declared_tests: set[str] | None = None,
                   *, manifest_is_grader: bool = True) -> bool:
    """True if the (lexical or canonical) rel path names grader machinery.

    manifest_is_grader=False lets apply-patch create a brand-new module's
    manifest (no live manifest exists yet to tamper with); check-target
    keeps it True for existing modules and exempts new_module explicitly.

    Beyond the declared-test list, anything a test runner would pick up
    transitively inside a module is grader machinery: a module's own
    tests/ tree (skills/<mod>/tests/**, core/<mod>/tests/** — declared
    runners shell into these, e.g. run_womb_fixture_tests.sh), and
    pytest-discovered files anywhere under a module (test_*,
    conftest.py, pytest.ini). Editing or planting those rewrites the
    exam just as surely as editing a declared test. The new-module
    exemption is the caller's (check-target's in_new_module path /
    apply-patch's accepted new_module set): a brand-new module's own
    tests are not yet any live grader.
    """
    rel = lexical_rel(rel)
    if not rel:
        return False
    if rel == "tests" or rel.startswith(GRADER_PREFIXES):
        return True
    if rel in GRADER_EXACT:
        return True
    if declared_tests and rel in declared_tests:
        return True
    if manifest_is_grader and posixpath.basename(rel) == "capability-manifest.json":
        return True
    parts = rel.split("/")
    if len(parts) >= 3 and parts[0] in ("skills", "core"):
        # skills/<mod>/tests/** and core/<mod>/tests/** (incl. the dir).
        if parts[2] == "tests":
            return True
        base = parts[-1]
        if base.startswith("test_") or base in ("conftest.py", "pytest.ini"):
            return True
    return False


# ── Identifier validation ────────────────────────────────────────────────────
# proposal_id is interpolated into filesystem paths across the pipeline
# (proposals/<id>.json, backups/<id>/, deploys/<id>.json), so it must be a
# single safe path component: no separators, no '..', no leading dot/dash.
# Existing ids (prop_<hex>, prop_demo_ok, test-prop-1, c1) all match.
_PROPOSAL_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+)*$")
_MODULE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


def valid_proposal_id(pid) -> bool:
    return (isinstance(pid, str) and 0 < len(pid) <= 128
            and _PROPOSAL_ID_RE.match(pid) is not None)


def valid_module_name(name) -> bool:
    """Module names become path components (skills/<module>/...); same
    single-component discipline as proposal_id, minus dots."""
    return (isinstance(name, str) and 0 < len(name) <= 128
            and _MODULE_RE.match(name) is not None)


def patch_targets(diff: str) -> list[str]:
    """Extract the file paths a unified diff will touch (the `+++`/`---`
    headers), normalized the way `patch -p1` actually resolves them: strip
    exactly ONE leading path component (git's `a/`/`b/` prefixes are just
    that first component), and /dev/null (new-file / deletion placeholders)
    is skipped.

    Stripping the single leading component is what `patch -p1` does to every
    header — a git-style `a/core/foo` lands on `core/foo`, and a non-git
    header like `x/core/concurrency/semaphore.sh` would land on
    `core/concurrency/semaphore.sh`. Gating only the literal header path
    would let the non-git spelling sneak an immutable/out-of-suite write
    past the gate while patch happily writes the stripped target."""
    import re

    out = []
    for line in diff.splitlines():
        m = re.match(r"^[+-]{3}\s+(\S+)", line)
        if not m:
            continue
        p = m.group(1)
        if p in ("/dev/null",):
            continue
        # `patch -p1`: strip one leading component (git a/ b/ included).
        p1 = p.split("/", 1)[1] if "/" in p else p
        if not p1:
            # Header like "--- a/" — no real filename; patch itself rejects
            # empty names, so skip it rather than resolve the suite root.
            continue
        out.append(p1)
    return out


# ── Proposal content hash (approval/evaluation binding, P6 C2) ──────────
# Volatile bookkeeping fields are excluded: evaluation stamps status/
# scores/evaluation onto the stored proposal, and that stamping must not
# change the hash of the content that was evaluated. Store-ingress-owned
# fields (created_at/origin/class — overwritten by proposal-store.sh add,
# never proposer-chosen) are excluded for the same reason: the raw file a
# proposer handed in and the stored record legitimately differ in exactly
# those fields, and the stamp must bind the *content* both share.
# Approval-shaped fields are excluded because they are stripped at ingress
# and never authorize anything in the shell pipeline. Everything else —
# module, targets, files map, patch, description, source — is bound.
_VOLATILE_PROPOSAL_KEYS = frozenset({
    "status", "scores", "evaluation", "updated_at", "content_hash",
    "approval", "approvals", "approver", "gate", "gate_requirement",
    "verified_hash", "provenance",
    "created_at", "origin", "class", "proposal_class",
})


def proposal_content_hash(prop: dict) -> str:
    """SHA-256 of the canonical JSON of a proposal's content fields."""
    import hashlib

    bound = {k: v for k, v in prop.items()
             if k not in _VOLATILE_PROPOSAL_KEYS}
    blob = json.dumps(bound, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()
