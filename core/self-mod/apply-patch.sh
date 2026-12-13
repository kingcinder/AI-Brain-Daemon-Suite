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
import json, sys, base64, subprocess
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


targets = prop.get("target_paths") or prop.get("targets") or []
if prop.get("target"):
    targets = [prop["target"]] + list(targets)
if not targets:
    print(json.dumps({"ok": False, "error": "no targets"}))
    sys.exit(1)

applied = []
if prop.get("patch_unified"):
    patch_text = prop["patch_unified"]
    # Gate the diff BEFORE applying: every header path must resolve inside the
    # suite and must not be immutable. This closes the patch_unified bypass
    # (patch -p1 applies whatever the diff says, ignoring target_paths).
    bad = []
    for pt in pathguard.patch_targets(patch_text):
        reason = _reject_reason(pt)
        if reason is not None:
            bad.append({"target": pt, "reason": reason})
    if bad:
        print(json.dumps({"ok": False, "error": "patch_unified_target_rejected", "rejected": bad}))
        sys.exit(1)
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
    if p.returncode != 0:
        print(json.dumps({"ok": False, "error": "patch_failed", "stderr": p.stderr[-2000:]}))
        sys.exit(1)
    print(json.dumps({"ok": True, "mode": "unified_diff", "targets": targets}))
    sys.exit(0)

files_map = prop.get("files")
content = prop.get("content")
if content is None and prop.get("content_b64"):
    content = base64.b64decode(prop["content_b64"]).decode("utf-8")
if content is None and not isinstance(files_map, dict):
    print(json.dumps({"ok": False, "error": "no content, files, or patch_unified"}))
    sys.exit(1)


def _write(rel, body):
    """Write one file body to `rel` inside the suite. Refuses anything that
    resolves outside the suite or onto an Immutable Core path (checked on the
    RESOLVED path, so a symlink pointing at an immutable file is refused)."""
    rel = pathguard.norm(rel)
    reason = _reject_reason(rel)
    if reason is not None:
        print(json.dumps({"ok": False, "error": f"{reason}: {rel}"}))
        sys.exit(1)
    dest = (suite / rel).resolve()
    if dry:
        applied.append(rel)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(body if body.endswith("\n") else body + "\n", newline="\n")
    applied.append(rel)


if isinstance(files_map, dict) and files_map:
    # M6: per-file map — write each declared path with its own body. The
    # `targets` list still names the primary/checked paths (manifest first).
    for rel, body in files_map.items():
        _write(str(rel), str(body))
    print(json.dumps({"ok": True, "mode": "file_write_files", "applied": applied, "dry_run": dry}))
    sys.exit(0)

# Single-content write to each target (typically one primary file)
for rel in targets:
    _write(rel, content)

print(json.dumps({"ok": True, "mode": "file_write", "applied": applied, "dry_run": dry}))
PY
