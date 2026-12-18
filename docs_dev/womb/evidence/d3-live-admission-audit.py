#!/usr/bin/env python3
"""Read-only audit of the admitted D3 candidate-tier gestation.

This check reads the live Womb state, ledger, and immutable lot store. It
never writes, copies, syncs, trains, or promotes row tiers. The workspace can
be selected with WOMB_WORKSPACE_ROOT; default is ~/.atlas-brain/workspace.
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


WORKSPACE = Path(os.environ.get(
    "WOMB_WORKSPACE_ROOT", str(Path.home() / ".atlas-brain" / "workspace")
))
MEMORY = WORKSPACE / "memory"
SCRIPTS = WORKSPACE / "skills" / "womb-memory" / "scripts"
LOT_STORE = MEMORY / "womb-lots"
STATE_PATH = MEMORY / "womb-state.json"
LEDGER_PATH = MEMORY / "womb-ledger.jsonl"

MEMBER = "d3-regenerated-wa-appellate-feedstock"
EXPECTED_ROWS = 41_584
EXPECTED_UNIQUE_PASSAGES = 39_391
EXPECTED_TIER = "unreviewed_candidate"
STAGED_LOTS = {
    "9ce2cba95c055b7a1eb93c5c2098273c45c4b424377e21ca62083eba5ef378f5": 39_391,
    "4f2e36a99270ec8370d0be21a29c3c77e9e2de44ff0abd7288da42d3a03a563a": 2_193,
}
EXCLUDED_LOTS = {
    "c519147e05c7d9c167f07c59ad8dd243c4486bb9eab278e314639a2bc85dd854",
    "9497192f3432e01cfd04cff9f5e1315e71ad5d88586bdd15facd66b32f19e931",
}

sys.path.insert(0, str(SCRIPTS))


def main() -> int:
    import womb_conservation
    import womb_ledger
    import womb_lots

    state = json.loads(STATE_PATH.read_bytes())
    balanced = womb_conservation.balanced(state)
    if not balanced:
        raise ValueError("Womb conservation is not balanced")

    gestations = state.get("gestations", [])
    members = [g for g in gestations if g.get("id") == MEMBER]
    if len(members) != 1 or len(gestations) != 1:
        raise ValueError(f"expected exactly one gestation and one {MEMBER}")
    gestation = members[0]
    contract = gestation.get("contract") or {}
    admission = gestation.get("admission") or {}
    lots = admission.get("lots") or []
    if contract.get("member_id") != MEMBER:
        raise ValueError("D3 contract member_id mismatch")
    if (contract.get("readiness") or {}).get("min_corpus_rows") != EXPECTED_ROWS:
        raise ValueError("D3 contract row count mismatch")
    if (contract.get("readiness") or {}).get("unique_passages") != EXPECTED_UNIQUE_PASSAGES:
        raise ValueError("D3 contract unique passage count mismatch")
    if set(lots) != set(STAGED_LOTS):
        raise ValueError("D3 admission lots do not match the final admitted lots")

    records, ledger_head = womb_ledger.read(LEDGER_PATH, require_chain=True)
    admissions = [
        row for row in records
        if row.get("action") == "gestation_admitted" and row.get("gestation_id") == MEMBER
    ]
    if len(admissions) != 1 or set(admissions[0].get("lots") or []) != set(STAGED_LOTS):
        raise ValueError("D3 ledger admission does not match state")

    total_rows = 0
    passage_ids: set[str] = set()
    per_lot: dict[str, dict[str, object]] = {}
    for lot_hash, expected_count in sorted(STAGED_LOTS.items()):
        manifest, rows = womb_lots.recount_lot(LOT_STORE, lot_hash)
        tiers: Counter[str] = Counter()
        local_passages: set[str] = set()
        for row in rows:
            tiers[row.get("tier", "<missing>")] += 1
            passage_id = (row.get("payload") or {}).get("passage_id")
            if passage_id:
                local_passages.add(passage_id)
        count = len(rows)
        if count != expected_count or tiers != {EXPECTED_TIER: expected_count}:
            raise ValueError(f"lot {lot_hash} row count or tier mismatch")
        total_rows += count
        passage_ids.update(local_passages)
        per_lot[lot_hash] = {
            "rows": count,
            "unique_passage_ids": len(local_passages),
            "tiers": dict(tiers),
            "manifest_recount": manifest.get("recount"),
        }

    present = {path.name for path in LOT_STORE.iterdir() if path.is_dir()}
    excluded_present = sorted(present & EXCLUDED_LOTS)
    if total_rows != EXPECTED_ROWS:
        raise ValueError(f"admitted row total mismatch: {total_rows}")
    if len(passage_ids) != EXPECTED_UNIQUE_PASSAGES:
        raise ValueError(f"unique passage count mismatch: {len(passage_ids)}")
    if excluded_present:
        raise ValueError(f"excluded lots present: {excluded_present}")

    print(json.dumps({
        "ok": True,
        "scope": "read-only D3 admission and tier audit",
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "workspace": str(WORKSPACE),
        "member_id": MEMBER,
        "state": gestation.get("state"),
        "conservation_balanced": balanced,
        "gestations_total": len(gestations),
        "admission_events": len(admissions),
        "ledger_head": ledger_head,
        "total_rows": total_rows,
        "unique_passage_ids": len(passage_ids),
        "tier": EXPECTED_TIER,
        "lots": per_lot,
        "excluded_lots_present": excluded_present,
        "writes_performed": False,
        "scope_limit": "does not establish resolved-tier adjudication, corpus quality, A5/A6, E1 replica agreement, or birth eligibility",
    }, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({
            "ok": False,
            "error": f"{type(exc).__name__}: {exc}",
            "writes_performed": False,
        }, sort_keys=True), file=sys.stderr)
        raise SystemExit(1)
