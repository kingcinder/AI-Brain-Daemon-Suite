"""Inventory the pinned auxiliary registry and the child-local delivery interfaces."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from womb_stability import _trainer
import womb_bars
import womb_identity

REVISION = "61519ca6bdd09eb7e436407af68f9bd87b1d2080"
REWARD_PATH = {
    "reward-state": "inherited_reward.expected_reward and drive",
    "brain-signals": "inherited_reward prediction-error disposition",
    "thalamus-state": "inherited_reward.suppressed_events",
    "conflict-state": "inherited_reward.attention_flags",
}


def inventory(root):
    root = Path(root)
    source = root / "core" / "gate" / "flows.json"
    raw = source.read_bytes()
    flows = json.loads(raw)["flows"]
    route_file = root / "skills" / "womb-memory" / "foundation" / "child-flow-map.json"
    mapping = json.loads(route_file.read_bytes())
    routes = mapping["routes"]
    names = _trainer().fm.ORGAN_REGISTRY
    if (mapping["source_revision"] != REVISION or len(flows) != 77 or len(routes) != 77
            or len({entry["id"] for entry in flows}) != 77 or len(set(names)) != 20):
        raise ValueError("wiring_baseline_cardinality_changed")
    used = {route["state_owner"] for route in routes}
    if not used <= set(names):
        raise ValueError("wiring_unregistered_state_owner")
    organs = []
    for name in names:
        package = root / "skills" / name
        if not (package / "SKILL.md").is_file():
            raise ValueError(f"wiring_organ_package_missing:{name}")
        organs.append({"package": f"skills/{name}", "configured_compute_slot": f"blocks.*.modules_by_organ.{name}",
                       "owned_flow_paths": [route["id"] for route in routes if route["state_owner"] == name],
                       "certified_lineage_measurement": None})
    mapped = []
    for index, (entry, route) in enumerate(zip(flows, routes)):
        if any(route[field] != entry[other] for field, other in (
            ("id", "id"), ("source", "producer"), ("auxiliary_reader", "reader"),
            ("store", "store"), ("semantics", "semantics"), ("sla_seconds", "sla_seconds"),
        )):
            raise ValueError(f"wiring_baseline_entry_changed:{entry['id']}")
        flow_id = entry["id"]
        mapped.append({
            "id": flow_id, "source": entry["producer"], "auxiliary_reader": entry["reader"],
            "child_recipients": route["recipients"], "auxiliary_store": entry["store"],
            "delivery_semantics": entry["semantics"], "state_owner": route["state_owner"],
            "delivery": "one_time" if route["queue"] else "state_update",
            "delay": "release at typed deliver_after, record SLA latency",
            "external_primitive": route["external_primitive"],
            "child_tensor_path": f"flow_router.routes_tensor[{index}] and receivers_tensor[{index}]",
            "verification_case": f"test_mapped_flow_delivery[{flow_id}]",
            "domain_control": REWARD_PATH.get(flow_id),
            "coverage": "child_transport_mapped",
        })
    payload = json.dumps(mapping, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return {"baseline_revision": REVISION, "flow_registry_sha256": hashlib.sha256(raw).hexdigest(),
            "child_flow_map_hash": hashlib.sha256(payload).hexdigest(),
            "organs": organs, "flows": mapped,
            "alphabet_freeze_ready": bool(womb_bars.load_registry().get("founding_alphabet_freeze"))}


def require_frozen_alphabet(root, memory, expected_hash=None):
    from womb_alphabet import validate_certificate

    registry = womb_bars.load_registry()
    freeze = registry.get("founding_alphabet_freeze") or {}
    if not freeze:
        raise ValueError("founding_full_alphabet_verification_required")
    if not womb_identity.is_gate_signer(freeze.get("signed_by")) or not freeze.get("signed_at"):
        raise ValueError("founding_alphabet_freeze_signature_required")
    report = inventory(root)
    alphabet = freeze.get("alphabet_hash")
    tokenizer = freeze.get("tokenizer_sha256")
    route_hash = report["child_flow_map_hash"]
    if (not all(isinstance(pin, str) and re.fullmatch(r"[a-f0-9]{64}", pin) for pin in (alphabet, tokenizer))
            or freeze.get("child_flow_map_hash") != route_hash
            or expected_hash is not None and alphabet != expected_hash):
        raise ValueError("founding_alphabet_freeze_pin_mismatch")
    certificate_path = Path(memory) / "womb-gate" / "founding-alphabet-certificate.json"
    data = certificate_path.read_bytes()
    if hashlib.sha256(data).hexdigest() != freeze.get("certification_evidence_sha256"):
        raise ValueError("founding_alphabet_certificate_hash_mismatch")
    certificate = json.loads(data)
    names = _trainer().fm.ORGAN_REGISTRY
    validate_certificate(alphabet, tokenizer, route_hash, names, certificate,
                         evaluated_bars=freeze.get("prior_bar_registry"))
    return {"alphabet_hash": alphabet, "child_flow_map_hash": route_hash,
            "bar_registry": womb_bars.identity(registry)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--require-frozen", action="store_true")
    parser.add_argument("--memory", type=Path)
    args = parser.parse_args()
    if args.require_frozen:
        if args.memory is None:
            parser.error("--memory is required to check the founding freeze")
        try:
            receipt = require_frozen_alphabet(args.suite, args.memory)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(json.dumps({"phase": "A6", "founding_start": "refused", "reason": str(exc),
                              "bar_registry": womb_bars.identity(womb_bars.load_registry())}, indent=2))
            return 3
        print(json.dumps({"phase": "A6", "founding_start": "eligible_for_next_gate", **receipt}, indent=2))
    else:
        print(json.dumps(inventory(args.suite), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

