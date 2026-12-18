#!/bin/bash
# apply-patch.sh — Apply a proposal's file payload into a target tree (suite root).
#
# Proposal fields:
#   target_paths: [rel path, ...]  (first is primary)
#   content: full new file body (UTF-8 text)
#   OR content_b64: base64 body
#   OR files: { "rel/path": "file body", ... }  (M6: per-file content — needed
#      when a proposal creates a brand-new module: manifest + scripts + tests
#      each carry distinct bodies)
#   OR patch_unified: unified diff (applied with patch -p1)
#
# Usage:
#   apply-patch.sh --suite-root PATH --proposal PATH.json [--dry-run]
#
# This script re-runs check-target itself before writing (never trust a
# caller to have run it): module ownership, manifest minting, and
# new-module name collisions are enforced here, and every actual write
# must be in the gate's canonical accepted set. It additionally refuses
# (defense-in-depth, never skippable):
#   * any write that resolves outside the suite (path traversal, incl. via
#     symlinks), and
#   * any write to an Immutable Core path (from immutable-paths.list),
#     including through a symlink that resolves onto an immutable file, and
#   * patch_unified diffs whose headers name a file outside the suite or an
#     immutable path — checked on the RESOLVED path (traversal aliases and
#     symlinks included), not the header spelling, and
#   * any write to grader/test-harness machinery, and proposals whose
#     proposal_id is not a single safe path component.
# Ownership is not caller-optional: skipping check-target must not let a
# proposal write another module's files or mint a capability manifest
# for an existing manifest-less directory (which would grant itself
# ownership). The gate re-check below is that enforcement.

set -euo pipefail

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
SUITE_ROOT=""
PROPOSAL=""
DRY=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --suite-root) SUITE_ROOT="$2"; shift 2 ;;
    --proposal) PROPOSAL="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    *) shift ;;
  esac
done

[ -n "$SUITE_ROOT" ] && [ -f "$PROPOSAL" ] || {
  echo "Usage: $0 --suite-root PATH --proposal PATH.json" >&2
  exit 2
}

# PYTHONPATH carries this directory so the embedded Python can import the
# shared path-safety module — the same one check-target.sh uses, so the two
# can never disagree about what a path means.
PYTHONPATH="$SELF_DIR${PYTHONPATH:+:$PYTHONPATH}" python3 - "$SUITE_ROOT" "$PROPOSAL" "$DRY" "$SELF_DIR" <<'PY'
import json, sys, base64, subprocess, os, stat, tempfile
from pathlib import Path

import pathguard

suite = Path(sys.argv[1]).resolve()
prop = json.loads(Path(sys.argv[2]).read_text())
dry = sys.argv[3] == "1"
self_dir = Path(sys.argv[4])

# Defense-in-depth immutable list: prefer the suite-relative list (present in
# the live tree and in every sandbox copy), fall back to the script's own.
# FAIL CLOSED: if no list is found anywhere, refuse to write at all — an
# absent immutable-paths.list must never degrade to "nothing is immutable".
IMMUTABLE = []
IMMUTABLE_SRC = None
for cand in (suite / "core" / "self-mod" / "immutable-paths.list",
             self_dir / "immutable-paths.list"):
    if cand.is_file():
        IMMUTABLE_SRC = cand
        IMMUTABLE = pathguard.load_immutable(cand)
        break
if IMMUTABLE_SRC is None:
    print(json.dumps({"ok": False, "error": "immutable-paths.list not found — refusing to write (fail closed)"}))
    sys.exit(1)

if prop.get("proposal_id") is not None and not pathguard.valid_proposal_id(prop.get("proposal_id")):
    print(json.dumps({"ok": False, "error": "invalid_proposal_id"}))
    sys.exit(1)

# Grader machinery (declared tests etc.) is never a legal write target,
# even for a caller that skipped check-target.
DECLARED_TESTS = pathguard.declared_test_paths(suite)

# ── Authoritative gate re-check (ownership / manifest minting) ──────────────
# Run check-target on this exact proposal against this exact suite and
# require ok. A caller that skipped the gate (or ran it against a
# different tree, or mutated the proposal afterwards) gets no write:
# module-spoofed targets, manifests minted for existing directories,
# and new-module names colliding with a live module all reject here.
# Fail closed if the gate script is absent.
_check = self_dir / "check-target.sh"
if not _check.is_file():
    print(json.dumps({"ok": False, "error": "check-target.sh not found — refusing to write (fail closed)"}))
    sys.exit(1)
_gate = subprocess.run(
    ["bash", str(_check), "--suite-root", str(suite),
     "--proposal", sys.argv[2]],
    capture_output=True, text=True)
try:
    _gate_out = json.loads(_gate.stdout)
except Exception:
    _gate_out = {}
if _gate.returncode != 0 or _gate_out.get("ok") is not True:
    print(json.dumps({"ok": False, "error": "check_target_rejected",
                      "rejected": _gate_out.get("rejected") or [],
                      "stderr": _gate.stderr[-1000:]}))
    sys.exit(1)
ACCEPTED = {a.get("target") for a in _gate_out.get("accepted") or []
            if isinstance(a, dict) and a.get("target")}
# A valid new module's own manifest/tests are grader-shaped but not yet
# any live grader; the gate flags exactly those accepted entries.
NEW_MODULE_ACCEPTED = {a.get("target") for a in _gate_out.get("accepted") or []
                       if isinstance(a, dict) and a.get("new_module")}


def _reject_reason(rel):
    """None if rel may be written, else the rejection reason. Both the
    lexical-canonical spelling and the fully resolved path must be safe:
    aliases ('skills/x/../../core/self-mod/...') and symlinks onto
    immutable/grader files are refused, not just literal spellings."""
    unsafe = pathguard.windows_unsafe_reason(rel)
    if unsafe is not None:
        return unsafe
    lex = pathguard.lexical_rel(rel)
    canon = pathguard.canonical_rel(suite, rel)
    if canon is None or lex.startswith("/") or lex == ".." or lex.startswith("../"):
        return "outside_suite_root"
    for form in {lex, canon}:
        if pathguard.is_immutable(form, IMMUTABLE) or form == "core/self-mod" \
                or form.startswith("core/self-mod/"):
            return "immutable_core"
    # Every write must be one the gate accepted, in canonical form.
    if canon not in ACCEPTED:
        return "not_in_accepted_targets"
    if canon in NEW_MODULE_ACCEPTED:
        # Gate-validated new module: its manifest/tests are not yet a
        # live grader (immutable/containment above still applied).
        return None
    # An existing capability manifest is grader config; creating a new
    # module's manifest (none exists yet) stays legal.
    manifest_is_grader = (suite / canon).is_file()
    for form in {lex, canon}:
        if pathguard.is_grader_path(form, DECLARED_TESTS,
                                    manifest_is_grader=manifest_is_grader):
            return "grader_target"
    return None


# ── Payload validation + transactional write machinery (C10/C11) ──────────
# No payload reaches the tree unvalidated: non-string / empty / NUL /
# lone-surrogate / oversized bodies reject BEFORE any write (previously
# empty truncated the target, 20MB was written, 123/None were coerced to
# "123\n"/"None\n", and a bad second file left the first written).
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 8 * 1024 * 1024
MAX_FILES = 64


def _fail(error, **kw):
    print(json.dumps({"ok": False, "error": error, **kw}))
    sys.exit(1)


def _validate_body(body, label, allow_empty=False):
    """Return normalized text (single trailing newline, as before) or fail.
    Empty/whitespace-only bodies reject when they would truncate an
    existing file; creating a brand-new empty file stays legal."""
    if not isinstance(body, str):
        _fail("payload_not_string", target=label)
    if not body.strip() and not allow_empty:
        _fail("payload_empty_would_truncate", target=label)
    if body == "":
        return ""
    if "\x00" in body:
        _fail("payload_contains_nul", target=label)
    try:
        raw = body.encode("utf-8")  # strict: lone surrogates reject here
    except UnicodeEncodeError:
        _fail("payload_not_utf8_encodable", target=label)
    if len(raw) > MAX_FILE_BYTES:
        _fail("payload_too_large", target=label, size=len(raw),
              max_bytes=MAX_FILE_BYTES)
    return body if body.endswith("\n") else body + "\n"


def _fsync_dir(d):
    try:
        fd = os.open(str(d), os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass


def _dest_state(dest):
    """Snapshot (bytes, mode) of an existing regular file, None if absent.
    FIFO/device/dir/socket targets reject (a FIFO hung apply forever);
    hardlinked targets reject (writing in place through a hardlink
    overwrote immutable check-target.sh — confirmed, stream 4)."""
    try:
        st = os.lstat(dest)
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(st.st_mode):
        _fail("target_not_regular_file", target=str(dest))
    if st.st_nlink > 1:
        _fail("target_hardlinked", target=str(dest), nlink=st.st_nlink)
    return (dest.read_bytes(), stat.S_IMODE(st.st_mode))


def _atomic_write(dest, raw, mode):
    """Temp file in the destination directory + fsync + os.replace:
    readers never see a torn file, and rename breaks any hardlink alias
    instead of writing through it. Same-dir temp keeps replace atomic."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(dest.parent),
                               prefix=".apply-patch.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    _fsync_dir(dest.parent)


def _rollback(snapshots):
    """Restore every snapshotted dest (None = did not exist -> remove).
    Best-effort per file; returns list of rollback errors."""
    errs = []
    for dest, state in reversed(snapshots):
        try:
            if state is None:
                try:
                    os.unlink(dest)
                except FileNotFoundError:
                    pass
                _fsync_dir(dest.parent)
            else:
                _atomic_write(dest, state[0], state[1])
        except Exception as e:  # keep restoring the rest
            errs.append(f"{dest}: {e}")
    return errs


targets = prop.get("target_paths") or prop.get("targets") or []
if prop.get("target"):
    targets = [prop["target"]] + list(targets)
if not isinstance(targets, list) or not all(
        isinstance(t, str) and t for t in targets):
    _fail("targets_not_string_list")
if not targets:
    print(json.dumps({"ok": False, "error": "no targets"}))
    sys.exit(1)

applied = []
if prop.get("patch_unified") is not None:
    patch_text = prop["patch_unified"]
    if not isinstance(patch_text, str) or not patch_text.strip():
        _fail("patch_unified_not_nonempty_string")
    try:
        _patch_len = len(patch_text.encode("utf-8"))
    except UnicodeEncodeError:
        _fail("patch_unified_not_utf8_encodable")
    if "\x00" in patch_text or _patch_len > MAX_TOTAL_BYTES:
        _fail("patch_unified_invalid_or_too_large")
    # Gate the diff BEFORE applying: every header path must resolve inside the
    # suite and must not be immutable. This closes the patch_unified bypass
    # (patch -p1 applies whatever the diff says, ignoring target_paths).
    try:
        _patch_pts = pathguard.patch_targets(patch_text)
    except ValueError as e:
        _fail("patch_unified_target_rejected",
              rejected=[{"target": None, "reason": str(e)}])
    if not _patch_pts:
        _fail("patch_unified_no_targets")
    bad = []
    for pt in _patch_pts:
        reason = _reject_reason(pt)
        if reason is not None:
            bad.append({"target": pt, "reason": reason})
    if bad:
        print(json.dumps({"ok": False, "error": "patch_unified_target_rejected", "rejected": bad}))
        sys.exit(1)
    # Precheck + snapshot every file patch will touch: patch writes in
    # place, so hardlink/FIFO targets must reject before it runs, and a
    # failed/killed-midway patch must be rolled back to the exact prior
    # bytes instead of leaving a partial tree (C11).
    _snap = []
    _seen_dest = set()
    for pt in _patch_pts:
        _dest = (suite / pathguard.lexical_rel(pt)).resolve()
        if _dest in _seen_dest:
            continue
        _seen_dest.add(_dest)
        _snap.append((_dest, _dest_state(_dest)))
    if dry:
        print(json.dumps({"ok": True, "dry_run": True, "mode": "unified_diff", "targets": targets}))
        sys.exit(0)
    p = subprocess.run(
        ["patch", "-p1", "--forward", "--batch"],
        input=patch_text,
        text=True,
        cwd=str(suite),
        capture_output=True,
    )
    # Remove patch litter for gated targets either way.
    for _dest, _state in _snap:
        for _suffix in (".rej", ".orig"):
            try:
                os.unlink(str(_dest) + _suffix)
            except OSError:
                pass
    if p.returncode != 0:
        _errs = _rollback(_snap)
        print(json.dumps({"ok": False, "error": "patch_failed",
                          "stderr": p.stderr[-2000:],
                          "rolled_back": not _errs,
                          "rollback_errors": _errs}))
        sys.exit(1)
    print(json.dumps({"ok": True, "mode": "unified_diff", "targets": targets}))
    sys.exit(0)

files_map = prop.get("files")
content = prop.get("content")
if content is None and prop.get("content_b64") is not None:
    _b64 = prop["content_b64"]
    if not isinstance(_b64, str):
        _fail("content_b64_not_string")
    try:
        content = base64.b64decode(_b64, validate=True).decode("utf-8")
    except Exception:
        _fail("content_b64_invalid")
if files_map is not None and not isinstance(files_map, dict):
    _fail("files_not_object")
if content is None and not files_map:
    print(json.dumps({"ok": False, "error": "no content, files, or patch_unified"}))
    sys.exit(1)

# Build + validate the ENTIRE write set before touching the tree:
# gate verdict, payload shape/size, duplicate destinations, and
# FIFO/hardlink state of every destination. Only then write, each file
# via temp+rename, rolling every prior file back on any failure — a
# multi-file apply is all-or-nothing, never a partial live tree (C11).
if files_map:
    _items = list(files_map.items())
    _mode = "file_write_files"
else:
    _items = [(rel, content) for rel in targets]
    _mode = "file_write"
if len(_items) > MAX_FILES:
    _fail("too_many_files", count=len(_items), max_files=MAX_FILES)
_plan = []          # (rel, dest, raw_bytes, mode, snapshot_state)
_seen_dest = set()
_total = 0
for _rel, _body in _items:
    if not isinstance(_rel, str) or not _rel:
        _fail("target_not_string", target=repr(_rel)[:120])
    _rel = pathguard.norm(_rel)
    _reason = _reject_reason(_rel)
    if _reason is not None:
        print(json.dumps({"ok": False, "error": f"{_reason}: {_rel}"}))
        sys.exit(1)
    _dest = (suite / _rel).resolve()
    if _dest in _seen_dest:
        _fail("duplicate_target", target=_rel)
    _seen_dest.add(_dest)
    _state = _dest_state(_dest)  # rejects FIFO/dir/hardlink pre-write
    _text = _validate_body(_body, _rel, allow_empty=_state is None)
    _raw = _text.encode("utf-8")
    _total += len(_raw)
    if _total > MAX_TOTAL_BYTES:
        _fail("payload_total_too_large", max_bytes=MAX_TOTAL_BYTES)
    _plan.append((_rel, _dest, _raw,
                  _state[1] if _state else 0o644, _state))
if dry:
    print(json.dumps({"ok": True, "mode": _mode,
                      "applied": [p[0] for p in _plan], "dry_run": True}))
    sys.exit(0)
_snapshots = [(p[1], p[4]) for p in _plan]
try:
    for _rel, _dest, _raw, _fmode, _state in _plan:
        _atomic_write(_dest, _raw, _fmode)
        applied.append(_rel)
except Exception as e:
    _errs = _rollback(_snapshots)
    print(json.dumps({"ok": False, "error": f"apply_failed_rolled_back: {e}",
                      "applied_before_failure": applied,
                      "rolled_back": not _errs,
                      "rollback_errors": _errs}))
    sys.exit(1)
print(json.dumps({"ok": True, "mode": _mode, "applied": applied, "dry_run": dry}))
PY
