"""Apply explicit gate acts for GPU and CPU-degraded modes."""
import argparse
import json
from pathlib import Path

import womb_bars
import womb_identity
import womb_ledger
import womb_stability


def current(events):
    latest = next((entry for entry in reversed(events)
                   if womb_ledger.event_name(entry) == "training_mode_changed"), None)
    if latest is None:
        return {"mode": "rocm", "cause": None}
    return {"mode": latest["mode"], "cause": latest["cause"],
            "required_gate": latest.get("required_gate"),
            "act_id": latest["act_id"], "at": latest["ts"]}


def decide(events, act, evidence=(), fingerprint=None):
    before = current(events)
    if (not womb_identity.is_gate_signer(act.get("signed_by")) or not act.get("at")
            or not act.get("act_id") or not act.get("cause")):
        raise ValueError("training_mode_requires_signed_gate_act")
    womb_bars.require_identity(womb_bars.load_registry(), act.get("bar_registry"), "training mode act")
    for entry in events:
        if entry.get("act_id") == act["act_id"]:
            if entry.get("signature") != act:
                raise ValueError("training_mode_act_id_conflict")
            return None
    mode = act.get("mode")
    if mode == before["mode"] or mode not in ("rocm", "directml", "cpu_degraded"):
        raise ValueError("training_mode_transition_invalid")
    if mode == "cpu_degraded":
        required = act.get("invalidated_gate")
        if required not in womb_stability.GATES or not act.get("failure_evidence"):
            raise ValueError("training_mode_invalidation_evidence_missing")
    else:
        required = before.get("required_gate")
        current_evidence = [entry for entry in evidence if entry.get("at", "") > before["at"]]
        full_standing = womb_stability.standing(evidence, fingerprint)
        new_pass = any(entry.get("status") == "passed" and entry.get("gate") == required
                       and entry.get("fingerprint") == fingerprint for entry in current_evidence)
        if (not new_pass or full_standing not in womb_stability.GATES
                or womb_stability.GATES.index(full_standing) < womb_stability.GATES.index(required)):
            raise ValueError(f"training_mode_ladder_repass_required:{required}")
    return {"action": "training_mode_changed", "mode": mode, "cause": act["cause"],
            "act_id": act["act_id"], "required_gate": required, "ts": act["at"], "signature": act}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory", required=True, type=Path)
    parser.add_argument("--act", type=Path)
    args = parser.parse_args()
    ledger = args.memory / "womb-ledger.jsonl"
    try:
        with womb_ledger.exclusive(args.memory / "womb-state.lock"):
            entries, _ = womb_ledger.read(ledger)
            if args.act:
                act = json.loads(args.act.read_bytes())
                fingerprint, evidence = None, []
                if act.get("mode") in ("rocm", "directml"):
                    stack = womb_stability.rocm_stack if act["mode"] == "rocm" else womb_stability.directml_stack
                    _, fingerprint, _ = stack()
                    evidence = womb_stability.read_attempts(args.memory / "womb-stability")
                record = decide(entries, act, evidence, fingerprint)
                if record:
                    womb_ledger.append(ledger, [record])
                    entries.append(record)
        print(json.dumps(current(entries)))
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        parser.exit(2, f"womb-mode: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

