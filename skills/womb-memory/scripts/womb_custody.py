"""Offline preflight for operator-supervised post-birth custody.

This module does not launch a model, grant permissions, move files, or attest
OS isolation. The operator must independently enforce and verify those controls.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(memory, member, candidate):
    """Check that a separately staged checkpoint matches a certified founder."""
    if not isinstance(member, str) or not ID.fullmatch(member):
        raise ValueError("invalid_member")
    memory = Path(memory).resolve(strict=True)
    candidate = Path(candidate).resolve(strict=True)
    if not candidate.is_file() or candidate.is_relative_to(memory):
        raise ValueError("candidate_must_be_outside_womb_memory")
    state = json.loads((memory / "womb-state.json").read_bytes())
    matches = [g for g in state.get("gestations", []) if g.get("id") == member]
    if len(matches) != 1 or matches[0].get("state") != "shadow":
        raise ValueError("member_not_certified_shadow")
    births = memory / "womb-births"
    certificate = json.loads((births / f"{member}.certificate.json").read_bytes())
    record = json.loads((births / f"{member}.birth-record.json").read_bytes())
    if (certificate.get("gestation_id") != member
            or certificate.get("type") != "birth"
            or certificate.get("birth_kind") != "fraternal_founder"
            or certificate.get("registered_state") != "shadow"
            or record.get("gestation_id") != member
            or record.get("status") != "completed"):
        raise ValueError("founder_birth_evidence_invalid")
    original = Path(record["artifact"]).resolve(strict=True)
    if candidate.samefile(original):
        raise ValueError("candidate_aliases_original")
    expected = certificate.get("child_ckpt_hash")
    if not expected or digest(original) != expected or digest(candidate) != expected:
        raise ValueError("checkpoint_hash_mismatch")
    lineage = (state.get("lineages") or {}).get(member, {})
    if lineage.get("head") != member or lineage.get("head_hash") != expected:
        raise ValueError("founder_head_mismatch")
    return {"member": member, "checkpoint_sha256": expected,
            "candidate_integrity_verified": True, "custody_transferred": False,
            "runtime_authorized": False, "isolation_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory", type=Path, required=True)
    parser.add_argument("--member", required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = verify(args.memory, args.member, args.candidate)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"candidate_integrity_verified": False, "reason": str(exc)}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
