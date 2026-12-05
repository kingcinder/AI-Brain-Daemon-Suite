"""Recompute Womb member conservation for the round and heartbeat."""
import argparse
import json
from pathlib import Path

BUCKETS = ("born", "reabsorbed", "regestating", "archived", "quarantined", "still_in_gestation")
ACTIVE = {"gestating", "at_term", "birthing", "stillborn", "frozen"}


def buckets(state):
    members = state.get("gestations", [])
    successors = {(member.get("contract") or {}).get("successor_of") for member in members}
    result = dict.fromkeys(BUCKETS, 0)
    for member in members:
        lifecycle = member.get("state")
        if lifecycle in ("shadow", "live"):
            key = "born"
        elif lifecycle in ("reabsorbed", "archived", "quarantined"):
            key = lifecycle
        elif lifecycle == "stillborn" and member.get("id") in successors:
            key = "regestating"
        elif lifecycle in ACTIVE:
            key = "still_in_gestation"
        else:
            continue
        result[key] += 1
    return result


def occupied_contracts(state):
    return {member.get("occupancy_id") or member["id"] for member in state.get("gestations", [])
            if member.get("state") in ACTIVE | {"quarantined"}}


def balanced(state):
    members = state.get("gestations", [])
    ids = {member.get("id") for member in members}
    admitted = (state.get("totals") or {}).get("gestationsAdmitted")
    return (type(admitted) is int and admitted >= 0 and None not in ids
            and sum(buckets(state).values()) == len(ids) == len(members) == admitted)


def heartbeat(state):
    recomputed = buckets(state)
    previous = state.get("lastRound") or {}
    return (balanced(state) and previous.get("conservation") == "OK"
            and previous.get("admitted") == state["totals"]["gestationsAdmitted"]
            and all(type(previous.get(key)) is int and previous[key] == value
                    for key, value in recomputed.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, type=Path)
    args = parser.parse_args()
    try:
        state = json.loads(args.state.read_bytes())
        answer = {"ok": heartbeat(state), "buckets": buckets(state)}
    except (OSError, ValueError, TypeError, KeyError) as exc:
        answer = {"ok": False, "reason": str(exc)}
    print(json.dumps({"check": "womb_conservation_balanced", **answer}))
    return 0 if answer["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

