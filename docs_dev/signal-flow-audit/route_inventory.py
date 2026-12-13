"""Regenerate the static dispatch inventory from the explicit route table."""
import ast
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TABLE = ROOT / "core/signaling/route-signals.sh"
HELPER = ROOT / "skills/thalamus-memory/scripts/delivery-receipts.py"


def inventory():
    source = TABLE.read_text(encoding="utf-8")
    table = source.split("cat <<'TABLE'\n", 1)[1].split("\nTABLE\n", 1)[0]
    assignments = ast.parse(HELPER.read_text(encoding="utf-8")).body
    targets, = [ast.literal_eval(node.value) for node in assignments
                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "ACK_TARGETS"]
    rows = []
    keys = set()
    for line in table.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        producer, signal, target, script, args = line.split("|", 4)
        key = (producer, signal, target, script)
        if key in keys:
            raise ValueError("duplicate route " + str(key))
        keys.add(key)
        handler = ROOT / "skills" / target / script
        state = targets.get((target, script))
        # A successful test run persists a result. A cooldown records an
        # intentional skip. Health observations inform capture integrity.
        if state == "verification-state.json":
            tier, outcome = "B", "verification result or confirmed cooldown"
        elif state == "memory-well-thalamus.json":
            tier, outcome = "A", "capture health observation"
        elif state:
            tier, outcome = "A", "persistent memory or arbitration state"
        else:
            tier, outcome = "unclassified", "review required"
        rows.append(dict(tier=tier, acknowledgement=outcome, source=producer, signal=signal, handler=f"{target}/{script}",
                         handler_present=handler.is_file(), receipt_state=state,
                         argument_template_sha256=hashlib.sha256(args.encode()).hexdigest()))
    ack = sum(row["receipt_state"] is not None for row in rows)
    return dict(scope="Static handler registration only. No downstream or live acceptance.",
                routes=len(rows), handlers=len({r["handler"] for r in rows}),
                receiver_ack_configured=ack, exit_only=len(rows)-ack,
                registry_flows=len(json.loads((ROOT / "core/gate/flows.json").read_text(encoding="utf-8"))["flows"]),
                missing_handlers=sum(not row["handler_present"] for row in rows), entries=rows)


if __name__ == "__main__":
    result = inventory()
    data = json.dumps(result, indent=2) + "\n"
    path = HERE / "route-inventory.json"
    if sys.argv[1:] == ["--check"]:
        if path.read_text(encoding="utf-8") != data:
            raise SystemExit("stale route inventory")
    elif not sys.argv[1:]:
        path.write_bytes(data.encode())
    else:
        raise SystemExit("usage: route_inventory.py [--check]")
    print(json.dumps({k: v for k, v in result.items() if k != "entries"}))
