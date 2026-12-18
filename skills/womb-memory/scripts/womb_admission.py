"""Blocking counselor and independent singleton admission for the Womb."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import tempfile

import gestation
import womb_bars
import womb_identity
import womb_ledger
from womb_lots import LotIntake, recalls, recount_lot

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("placenta_filter", HERE / "placenta-filter.py")
placenta = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(placenta)

ROLES = {"HOLDING", "ANALYSIS", "ORDER", "FACTS", "BACKGROUND", "PROCEDURAL_HISTORY",
         "STANDARD_OF_REVIEW", "OTHER"}
FINAL = {"adjudicated", "resolved", "final", "accepted", "verified", "complete",
         "completed", "approved"}
DENIED_SOURCES = {"op:11253319", "op:2715357", "op:3150680"}


def _digest(data):
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _now():
    return datetime.now(timezone.utc).isoformat()


def _screen_resolution(row):
    fields = row.get("payload") or {}
    state = fields.get("adjudication_status")
    conditions = {
        "final_label_invalid": fields.get("final_label") in ROLES,
        "adjudication_not_final": isinstance(state, str) and state.casefold() in FINAL,
        "passage_not_linked": bool(fields.get("passage_id") and row.get("text", "").strip()),
        "source_quarantined": bool(fields.get("source_id")) and fields["source_id"] not in DENIED_SOURCES,
        "source_provenance_incomplete": all(fields.get(key) for key in
                                             ("source_db", "source_table", "source_row_id")),
    }
    return [name for name, ok in conditions.items() if not ok]


def counsel(memory, member, contract, manifests, reviewer, *, at=None,
            human_allowlist=None, allowlist_config_path=None):
    if not isinstance(reviewer, str) or not reviewer.strip() or womb_identity.is_gate_identity(reviewer):
        raise ValueError("counselor_requires_independent_reviewer")
    memory = Path(memory)
    allowlist = placenta.allowlist_identity(
        human_allowlist, config_path=allowlist_config_path, mem_dir=memory)
    registry = womb_bars.load_registry()
    contract_hash, manifest_hash = _digest(contract), _digest(manifests)
    findings = list(gestation.validate_contract(contract))
    dry_run = []
    if not isinstance(manifests, list) or not manifests or len(manifests) != len(set(manifests or [])):
        findings.append("admission_lot_manifest_required")
    else:
        try:
            fingerprints = placenta.load_fingerprints(memory / "womb-sealed-fingerprints.jsonl")
            if not fingerprints or not all(fingerprints):
                raise ValueError("sealed_fingerprint_set_empty")
            intake = LotIntake(memory / "womb-lots", member, recalls(memory))
            for key in manifests:
                _, rows = recount_lot(intake.root, key)
                if not rows:
                    findings.append(f"lot_empty:{key}")
                decisions = placenta.intake_rows(rows=[{**row, "lot_hash": key} for row in rows],
                                                sealed_fingerprints=fingerprints, lot_intake=intake,
                                                allowed_source_prefixes=contract.get("corpus_sources"),
                                                human_allowlist=human_allowlist,
                                                allowlist_config_path=allowlist_config_path,
                                                mem_dir=memory)
                dry_run.extend(decisions)
                for row, decision in zip(rows, decisions):
                    if placenta.is_transient(decision):
                        # Screen absent: admission defers, the row is
                        # not judged and nothing is quarantined.
                        findings.append(
                            f"{row['row_id']}:admission_screen_deferred:"
                            f"{decision['reason']}")
                    elif decision["decision"] != "admit":
                        findings.append(f"{row['row_id']}:{decision['reason']}")
                    fields = row.get("payload") or {}
                    if (fields.get("source_id") in DENIED_SOURCES
                            or row.get("source") in DENIED_SOURCES):
                        findings.append(f"{row['row_id']}:source_quarantined")
                    if contract.get("corpus_profile") == "resolved_wa_appellate":
                        findings.extend(f"{row['row_id']}:{item}" for item in _screen_resolution(row))
        except (OSError, TypeError, ValueError, KeyError) as exc:
            findings.append(f"admission_screen_unavailable:{exc}")
    return {"gestation_id": member, "contract_hash": contract_hash, "manifest_hash": manifest_hash,
            "human_allowlist": allowlist,
            "bar_registry": womb_bars.identity(registry), "signed_by": reviewer,
            "signed_at": at or _now(), "dry_run_hash": _digest(dry_run),
            "verdict": "refuse" if findings else "admit", "findings": findings}


def verify_admission(memory, member, contract, manifests, report, signature,
                     human_allowlist=None, allowlist_config_path=None):
    if report.get("verdict") != "admit" or report.get("findings") or not report.get("signed_at"):
        raise ValueError("counselor_refused_admission")
    checked = counsel(memory, member, contract, manifests, report.get("signed_by"),
                      at=report["signed_at"], human_allowlist=human_allowlist,
                      allowlist_config_path=allowlist_config_path)
    if checked != report:
        raise ValueError("counselor_evidence_changed_or_refused")
    event = {"action": "gestation_admitted", "gestation_id": member,
             "contract_hash": report["contract_hash"], "manifest_hash": report["manifest_hash"],
             "counselor_hash": _digest(report), "dry_run_hash": report["dry_run_hash"],
             "human_allowlist": report["human_allowlist"],
             "bar_registry": report["bar_registry"]}
    for key, value in event.items():
        if key != "action" and signature.get(key) != value:
            raise ValueError(f"admission_signature_mismatch:{key}")
    if (not womb_identity.is_gate_signer(signature.get("signed_by"))
            or not signature.get("at") or report["signed_by"] == signature["signed_by"]):
        raise ValueError("admission_signature_not_independent")
    return {**event, "ts": signature["at"], "signature": signature, "lots": manifests}


def _publish_state(path, state):
    fd, staged = tempfile.mkstemp(prefix=".admission-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            json.dump(state, output, indent=1)
            output.flush()
            womb_ledger.preserve_access(path, output.fileno())
            os.fsync(output.fileno())
        os.replace(staged, path)
    finally:
        Path(staged).unlink(missing_ok=True)


def admit(memory, member, contract, manifests, report, signature,
          human_allowlist=None, allowlist_config_path=None):
    if not isinstance(member, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", member):
        raise ValueError("admission_member_id_invalid")
    memory = Path(memory)
    if contract.get("founding_pair") or contract.get("contact_attempt"):
        raise ValueError("admission_requires_founding_pair_settlement")
    event = verify_admission(memory, member, contract, manifests, report, signature,
                             human_allowlist=human_allowlist,
                             allowlist_config_path=allowlist_config_path)
    state_path = memory / "womb-state.json"
    ledger_path = memory / "womb-ledger.jsonl"
    with womb_ledger.exclusive(memory / "womb-state.lock"):
        state = json.loads(state_path.read_bytes())
        records, _ = womb_ledger.read(ledger_path)
        admissions = [row for row in records if row.get("action") == "gestation_admitted"
                      and row.get("gestation_id") == member]
        exists = next((g for g in state["gestations"] if g["id"] == member), None)
        if len(admissions) > 1 or any(row.get("signature") != signature for row in admissions):
            raise ValueError("admission_id_already_bound")
        if exists:
            if admissions and exists.get("admission") == event:
                return exists
            raise ValueError("admission_id_already_exists")
        created = gestation.new_gestation(contract, member, signature["at"])
        if not admissions:
            womb_ledger.append(ledger_path, [event])
        created["admission"] = event
        state["gestations"].append(created)
        totals = state["totals"]
        totals["gestationsAdmitted"] = totals["gestationsAdmitted"] + 1
        _publish_state(state_path, state)
        return created


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory", required=True, type=Path)
    parser.add_argument("--member", required=True)
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--manifests", required=True, type=Path)
    parser.add_argument("--human-attestor", action="append", default=None,
                        help="allowlisted human attestor (repeatable); default "
                             "resolves <memory>/womb-human-allowlist.json")
    sub = parser.add_subparsers(dest="mode", required=True)
    screen = sub.add_parser("counsel")
    screen.add_argument("--reviewer", required=True)
    register = sub.add_parser("admit")
    register.add_argument("--counselor-report", required=True, type=Path)
    register.add_argument("--signature", required=True, type=Path)
    args = parser.parse_args()
    try:
        contract = json.loads(args.contract.read_bytes())
        manifests = json.loads(args.manifests.read_bytes())
        if args.mode == "counsel":
            result = counsel(args.memory, args.member, contract, manifests, args.reviewer,
                             human_allowlist=args.human_attestor)
        else:
            result = admit(args.memory, args.member, contract, manifests,
                           json.loads(args.counselor_report.read_bytes()),
                           json.loads(args.signature.read_bytes()),
                           human_allowlist=args.human_attestor)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f"womb-admission: {exc}\n")
    print(json.dumps(result, indent=2))
    return 3 if result.get("verdict") == "refuse" else 0


if __name__ == "__main__":
    raise SystemExit(main())

