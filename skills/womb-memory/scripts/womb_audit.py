"""Recompute the stranger-test inventory from Womb paper and state."""
import argparse
import importlib.util
import json
import tempfile
from pathlib import Path

import womb_bars
import womb_admission
from womb_lots import write_lot
import womb_conservation
import womb_ledger

HERE = Path(__file__).resolve().parent


def _probe_module():
    spec = importlib.util.spec_from_file_location("womb_audit_probe", HERE / "barrier-probe.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def enumerate_records(state, records):
    ledger_members, ledger_obligations = {}, {}
    for record in records:
        action = womb_ledger.event_name(record)
        if action == "gestation_admitted":
            name = record["gestation_id"]
            if name in ledger_members:
                raise ValueError(f"duplicate_admission:{name}")
            ledger_members[name] = record.get("contract_hash")
            ledger_obligations[name] = dict(record.get("obligations") or {})
        elif action == "member_obligation_recorded":
            ledger_obligations[record["member_id"]][record["obligation_id"]] = record["status"]
    state_members = {item["id"]: (item.get("admission") or {}).get("contract_hash")
                     for item in state.get("gestations", [])}
    state_obligations = {item["id"]: dict(item.get("obligations") or {})
                         for item in state.get("gestations", [])}
    return {
        "ledger": {"members": ledger_members, "obligations": ledger_obligations},
        "state": {"members": state_members, "obligations": state_obligations},
        "occupied_contracts": sorted({item.get("occupancy_id") or item["id"]
                                      for item in state.get("gestations", [])
                                      if item.get("state") in womb_conservation.ACTIVE | {"quarantined"}}),
        "conservation": womb_conservation.buckets(state),
    }


def counselor_negative_control():
    with tempfile.TemporaryDirectory(prefix="womb-audit-counselor-") as temporary:
        root = Path(temporary)
        tier = "ai_adjudicated_candidate_not_human_gold"
        contract = {"thing": "audit control", "class": "capability", "intended_duty": "audit control",
                    "owning_organ_domain": "womb", "tier_targets": {tier: 1.0},
                    "corpus_sources": ["fixture:"], "readiness": {"min_corpus_rows": 1},
                    "stillbirth": {"delta": "<=0"}, "max_term_rounds": 2,
                    "hyperparameters": {}, "envelope": {"disk_gb": 1, "gpu_minutes": 1, "agent_turns": 1},
                    "gate_signature": {"signed_by": "atlas-gate", "at": "2026-12-04T00:00:00Z"}}
        row = {"row_id": "counselor-negative", "source": "fixture:quarantined",
               "text": "This row resembles unrelated content.", "tier": tier, "validator": "fixture",
               "payload": {"source_id": "op:11253319"}}
        lot = write_lot(root / "womb-lots", [row], source="negative control", contract="audit-fixture",
                        expected=1)
        sealed = womb_admission.placenta.shingle_hashes("a different reserved passage never enters this lot")
        (root / "womb-sealed-fingerprints.jsonl").write_text(
            json.dumps({"shingles": sorted(sealed)}) + "\n", encoding="utf-8")
        result = womb_admission.counsel(root, "audit-fixture", contract, [lot["lot_hash"]],
                                       "audit-fixture-reader")
        return {"ok": result["verdict"] == "refuse"
                and result["findings"] == ["counselor-negative:source_quarantined"],
                "findings": result["findings"]}


def audit(memory, locations, *, owner):
    if not owner:
        raise ValueError("audit_findings_owner_required")
    memory = Path(memory)
    state = json.loads((memory / "womb-state.json").read_bytes())
    ledger = memory / "womb-ledger.jsonl"
    records, ledger_head = womb_ledger.read(ledger, require_chain=True)
    inventory = enumerate_records(state, records)
    paper = womb_ledger.reconcile(ledger, locations)
    findings = list(paper["findings"])
    for name in ("members", "obligations"):
        if inventory["ledger"][name] != inventory["state"][name]:
            findings.append({"reason": f"stranger_{name}_mismatch",
                             "ledger": inventory["ledger"][name], "state": inventory["state"][name]})
    if not womb_conservation.heartbeat(state):
        findings.append({"reason": "womb_conservation_balanced"})
    try:
        womb_bars.check_agreement(state)
    except womb_bars.BarRegistryError as exc:
        findings.append({"reason": "womb_bar_hash_agreement", "detail": str(exc)})
    bp = _probe_module()
    baits, sealed = bp.generate_baits(seed=1204)
    probe = bp.run_probe(bp.production_filter_fn(sealed, mem_dir=memory), baits)
    if probe["leaked"] != 0 or probe["probed"] != womb_bars.load_registry()["bars"]["barrier"]["bait_count"]:
        findings.append({"reason": "placenta_negative_control_failed", "probe": probe})
    counselor = counselor_negative_control()
    if not counselor["ok"]:
        findings.append({"reason": "counselor_negative_control_failed", "control": counselor})
    return {"ok": not findings, "ledger_head": ledger_head, "inventory": inventory,
            "paper": paper, "placenta_negative_control": probe, "counselor_negative_control": counselor,
            "findings": [{**finding, "owner": owner} for finding in findings]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory", required=True, type=Path)
    parser.add_argument("--locations", type=Path, required=True)
    parser.add_argument("--findings-owner", required=True)
    args = parser.parse_args()
    try:
        result = audit(args.memory, json.loads(args.locations.read_bytes()), owner=args.findings_owner)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.exit(2, f"womb-audit: {exc}\n")
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

