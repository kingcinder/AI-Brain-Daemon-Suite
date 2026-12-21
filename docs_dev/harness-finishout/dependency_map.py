"""Inventory declared contracts and explicitly evidenced reader dependencies.

Unknown runtime dependencies remain unknown. Manifest declarations alone do not
prove that a reader consumes a field. No workspace data is opened.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
ENTRY = {
    "acc-error-memory": "scripts/log-error.sh", "amygdala-memory": "scripts/update-state.sh",
    "anterior-cingulate-memory": "scripts/flag-attention.sh", "basal-ganglia-memory": "scripts/action-select.sh",
    "cerebellum-memory": "scripts/calibration.sh", "claustrum-memory": "scripts/bind.py",
    "executive-function": "scripts/run-cycle.sh", "glymphatic-memory": "scripts/clearance-sweep.py",
    "heartbeat-memory": "scripts/helm-pulse.sh", "hippocampus-memory": "scripts/load-core.sh",
    "hypothalamus-memory": "scripts/regulate.py", "immune-system-memory": "scripts/immune-patrol.sh",
    "insula-memory": "scripts/update-state.sh", "memory-well": "scripts/memory_well/verify.py",
    "mnemonic-membrane": "scripts/reconsolidate.py", "prefrontal-cortex-memory": "scripts/decide.sh",
    "self-mod-runner": "scripts/proposal-cycle-tick.sh", "social-memory": "scripts/log-interaction.sh",
    "subconscious": "scripts/subconscious.py", "thalamus-memory": "scripts/gate.sh",
    "turn-boundary": "scripts/turn_packet.py", "verification-memory": "scripts/run-module-tests.sh",
    "vta-memory": "scripts/log-reward.sh", "womb-memory": "scripts/womb_custody.py",
}
# Field-level contracts checked against these source paths. Other flow fields
# require source/owner review before any exclusion or migration.
PROVEN = {
    "hippocampus-index": ("ROLE_STATE", "skills/hippocampus-memory/scripts/load-core.sh",
        ["memories[].content", "memories[].importance", "memories[].domain"], "read; consult follows"),
    "pending-memories": ("SHARED_CONTRACT", "skills/hippocampus-memory/scripts/index_store.py",
        ["pending", "claim token", "summaries", "well_refs"], "locked claim/commit"),
    "brain-signals": ("SHARED_CONTRACT", "skills/thalamus-memory/scripts/gate.sh",
        ["signal_id", "source", "signal", "intensity", "payload"], "append, checkpoint, receipt"),
    "gate-receipts": ("AUTHORITY_INTEGRITY", "core/gate/store_write.py",
        ["store", "semantics", "in_count", "carried", "added", "discarded", "out_count", "writer"], "conservation receipt append"),
    "womb-births": ("AUTHORITY_INTEGRITY", "skills/womb-memory/scripts/womb_custody.py",
        ["gestation_id", "type", "registered_state", "child_ckpt_hash"], "read-only integrity preflight"),
    "subconscious-snapshot": ("DERIVED_VIEW", "skills/subconscious/scripts/subconscious.py",
        ["snapshot metadata"], "derived view; downstream fields require review"),
}


def build():
    roles = []
    for role, entry in sorted(ENTRY.items()):
        base = ROOT / "skills" / role
        if not (base / entry).is_file():
            raise ValueError("missing entry " + role)
        manifest = base / "capability-manifest.json"
        obj = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
        roles.append({"role": role, "source": f"skills/{role}/{entry}",
            "manifest": manifest.relative_to(ROOT).as_posix() if manifest.exists() else None,
            "declared_inputs": obj.get("inputs", []), "declared_outputs": obj.get("outputs", []),
            "tests": [t["path"] for t in obj.get("tests", [])]})
    flows = []
    for flow in json.loads((ROOT / "core/gate/flows.json").read_text(encoding="utf-8"))["flows"]:
        key = flow["id"]
        kind, source, fields, lifecycle = PROVEN.get(key, ("UNKNOWN", None, [], "unverified"))
        if source and not (ROOT / source).is_file():
            raise ValueError("missing source " + source)
        flows.append({"id": key, "store": flow["store"], "class": kind,
            "declared_producer": flow.get("producer"), "declared_reader": flow.get("reader"),
            "source": source, "fields": fields, "lifecycle": lifecycle})
    return {"scope": "Source declarations only except explicitly referenced contracts. Unknown dependencies must be retained.",
            "roles": roles, "flows": flows,
            "excluded_context": ["docs_dev/harness-finishout/", "docs_dev/womb/backups/", "tests/", "docs/verification/"],
            "context_evidence": "tests/test_load_core_projection.sh; hippocampus load-core only"}


if __name__ == "__main__":
    path = Path(__file__).with_name("dependency-map.json")
    data = build()
    # One record per line keeps the inventory reviewable.
    text = '{\n' + ',\n'.join('  ' + json.dumps(k) + ': ' + (
        '[\n' + ',\n'.join('    ' + json.dumps(x, sort_keys=True) for x in v) + '\n  ]'
        if isinstance(v, list) else json.dumps(v)) for k, v in data.items()) + '\n}\n'
    if sys.argv[1:] == ["--check"]:
        if path.read_text(encoding="utf-8") != text:
            raise SystemExit("dependency map is stale")
    elif not sys.argv[1:]:
        path.write_text(text, encoding="utf-8", newline="\n")
    else:
        raise SystemExit("usage: dependency_map.py [--check]")
