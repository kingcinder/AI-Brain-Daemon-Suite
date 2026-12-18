#!/usr/bin/env python3
# midwife-read.py — Womb plan Task 5: the midwife record mechanism.
# Spec §6 option 27 / §7a.6: readiness evidence gets one independent read
# before Atlas-as-gate signs. The record is written ONLY by the independent
# reader agent, filed to memory/womb-gate/<gestation-id>.midwife.json.
# This module IMPORTS that file into the gestation's `midwife` field —
# verbatim, dissent included (spec §7a.6: dissent recorded verbatim).
# The Womb never writes its own midwife record (anti-I12): a missing or
# invalid file imports nothing.
#
# Record shape (plan Task 5 Interfaces):
#   {"reader": str, "at": ts, "verdict": "concur"|"dissent", "notes": str}
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_STATE = os.path.join(WS, "memory", "womb-state.json")
DEFAULT_GATE_DIR = os.path.join(WS, "memory", "womb-gate")
DEFAULT_LEDGER = os.path.join(WS, "memory", "womb-ledger.jsonl")
VERDICTS = {"concur", "dissent"}


def validate_midwife_record(rec):
    """Raises ValueError naming the defect. Returns the record unchanged."""
    if not isinstance(rec, dict):
        raise ValueError("midwife record is not an object")
    for field in ("reader", "at", "verdict", "notes"):
        if field not in rec:
            raise ValueError(f"midwife record missing field: {field}")
    if not isinstance(rec["reader"], str) or not rec["reader"]:
        raise ValueError("midwife record reader must be a non-empty string")
    if not isinstance(rec["at"], str) or not rec["at"]:
        raise ValueError("midwife record at must be a non-empty timestamp string")
    if rec["verdict"] not in VERDICTS:
        raise ValueError(f"midwife verdict must be one of {sorted(VERDICTS)}, got {rec['verdict']!r}")
    if not isinstance(rec["notes"], str):
        raise ValueError("midwife record notes must be a string")
    return rec


def import_midwife_record(gestation_id, gate_dir=DEFAULT_GATE_DIR,
                          state_path=DEFAULT_STATE, ledger_path=None):
    """Reads memory/womb-gate/<id>.midwife.json, validates it, and stores
    it EXACTLY as filed on the gestation's `midwife` field in state.
    FileNotFoundError if no report was filed (nothing is created);
    ValueError if the report is malformed or the gestation is unknown."""
    path = os.path.join(gate_dir, f"{gestation_id}.midwife.json")
    with open(path) as f:  # FileNotFoundError propagates — no record invented
        rec = validate_midwife_record(json.load(f))
    with open(state_path) as f:
        state = json.load(f)
    target = None
    for g in state.get("gestations", []):
        if g.get("id") == gestation_id:
            target = g
            break
    if target is None:
        raise ValueError(f"unknown gestation: {gestation_id}")
    target["midwife"] = rec  # stored verbatim — notes/dissent untouched
    tmp = state_path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, state_path)
    if ledger_path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import womb_ledger

        womb_ledger.append(ledger_path, [{"action": "midwife_imported",
                                "gestation_id": gestation_id,
                                "reader": rec["reader"], "at": rec["at"],
                                "verdict": rec["verdict"]}])
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="midwife-read.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    im = sub.add_parser("import")
    im.add_argument("--gestation", required=True)
    im.add_argument("--gate-dir", default=DEFAULT_GATE_DIR)
    im.add_argument("--state", default=DEFAULT_STATE)
    im.add_argument("--ledger", default=DEFAULT_LEDGER)
    args = ap.parse_args(argv)
    try:
        rec = import_midwife_record(args.gestation, gate_dir=args.gate_dir,
                                    state_path=args.state,
                                    ledger_path=args.ledger)
    except FileNotFoundError:
        print(f"midwife-read: no midwife report filed for {args.gestation}",
              file=sys.stderr)
        return 2
    except ValueError as e:
        print(f"midwife-read: {e}", file=sys.stderr)
        return 2
    print(json.dumps({"gestation_id": args.gestation,
                      "verdict": rec["verdict"], "reader": rec["reader"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
