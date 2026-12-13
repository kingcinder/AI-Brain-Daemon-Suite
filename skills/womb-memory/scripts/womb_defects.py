"""Project confirmed defects and recalls onto their recorded consumers."""
from collections import defaultdict

import womb_ledger

TEST_RESULTS = ("tested-absent", "tested-present-mitigated", "tested-present-open")


def project(members, events):
    indexed = {member["id"]: member for member in members}
    children = defaultdict(set)
    lots = defaultdict(set)
    for member_id, member in indexed.items():
        parent = ((member.get("contract") or {}).get("growth") or {}).get("parent_gestation")
        if parent in indexed:
            children[parent].add(member_id)
        versions = set((member.get("corpus") or {}).get("lots") or [])
        versions.update((member.get("admission") or {}).get("lots") or [])
        for lot_hash in versions:
            lots[lot_hash].add(member_id)

    for event in events:
        if womb_ledger.event_name(event) != "placental_delivery_accepted" or event.get("recipient") not in indexed:
            continue
        for row in event.get("rows") or []:
            for name in ("lot_hash", "source_lot_hash"):
                if row.get(name):
                    lots[row[name]].add(event["recipient"])

    def descendants(roots):
        affected = set(roots)
        pending = list(roots)
        while pending:
            for child in children.get(pending.pop(), ()):
                if child not in affected:
                    pending.append(child)
                    affected.add(child)
        return affected

    findings = {member_id: {} for member_id in indexed}
    recalled = {member_id: set() for member_id in indexed}
    for event in events:
        action = womb_ledger.event_name(event)
        if action in ("member_defect_confirmed", "lot_defect_confirmed", "lot_recalled"):
            defect = event.get("defect_id") or (f"lot-recall:{event['lot_hash']}" if action == "lot_recalled" else None)
            if not defect or not event.get("evidence_hash"):
                raise ValueError("defect_confirmation_evidence_missing")
            domain = event.get("domain")
            if action == "member_defect_confirmed":
                roots = {event["member_id"]} & indexed.keys()
            else:
                roots = lots.get(event["lot_hash"], set())
            for member_id in descendants(roots):
                findings[member_id].setdefault(defect, {
                    "status": "inherited-untested", "domain": domain,
                    "source": event.get("lot_hash") or event.get("member_id"),
                    "confirmation": event["evidence_hash"],
                })
                if action == "lot_recalled":
                    recalled[member_id].add(event["lot_hash"])
        elif action == "defect_test_recorded":
            member = event.get("member_id")
            defect = event.get("defect_id")
            result = event.get("result")
            finding = findings.get(member, {}).get(defect)
            evidence = event.get("test_evidence_hash")
            if finding is None or result not in TEST_RESULTS or not evidence:
                raise ValueError("defect_clearing_requires_recorded_test")
            finding.update(status=result, test_evidence_hash=evidence)
    return findings, recalled


def duty_allowed(member):
    domain = (member.get("contract") or {}).get("owning_organ_domain")
    return not any(value.get("status") == "tested-present-open"
                   and (value.get("domain") == domain or value.get("domain") is None)
                   for value in (member.get("inherited_defects") or {}).values())

