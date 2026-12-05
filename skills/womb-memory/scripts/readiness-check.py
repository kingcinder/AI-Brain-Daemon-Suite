#!/usr/bin/env python3
"""readiness-check.py — the Womb's seven-trigger at-term evaluator
(Womb plan Task 4, spec §7a).

`at_term` is the AND of all seven triggers, in spec §7a order:
  1. corpus_frozen   — trimester T3 and the corpus hash, re-computed
                       this invocation, matches the frozen hash.
  2. corpus_numbers  — manifest counts from the corpus itself (never
                       estimates): rows >= contract minimum, tier mix
                       >= contract tier_targets, zero unresolved
                       quarantines, zero provenance gaps.
  3. barrier_clean   — the latest barrier probe (Task 5) leaked 0.
                       No probe on record = not clean.
  4. trials_met      — contract trial thresholds all met by the
                       gestation's measured trials.
  5. envelope_healthy— resource use inside the contract envelope on
                       every axis (disk, GPU-minutes, agent turns).
                       Headroom on the training target volume is a
                       birth pre-flight gate (§7c.2, Task 6), not a
                       readiness trigger: the reservation's volume is
                       codypc's Data volume, which this side cannot
                       measure, and guessing it locally would fake
                       the trigger.
  6. midwife_read    — an independent midwife record is present on
                       the gestation (Task 5; the Womb never writes
                       its own).
  7. gate_signature  — Juno-as-gate's T3 signature record exists at
                       memory/womb-gate/<id>.t3-signed.json.
No trigger consults a date as a positive condition (§7a: a date never
triggers a birth).

CLI: readiness-check.py --gestation <id> --state <womb-state.json>
prints one JSON object {"gestation_id", "triggers", "at_term"}.
Exit 0 on an evaluation; exit 2 if the state is unreadable or the
gestation is unknown.
"""
import argparse, hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import womb_bars

HASH_FILES = ("corpus.jsonl", "manifest.json")


def corpus_hash(corpus_dir: str) -> str:
    """Hash of the corpus as frozen: sha256 over each present hash
    file's name + bytes, in fixed order. Shared by freeze_corpus
    (Task 3 interface), the sweep's freeze-integrity pass, and
    trigger 1 — one scheme, so a hash set anywhere verifies here."""
    h = hashlib.sha256()
    for name in HASH_FILES:
        p = os.path.join(corpus_dir, name)
        if os.path.exists(p):
            h.update(name.encode())
            h.update(b"\0")
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()


def _read_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except Exception:
                        rows.append({})
    return rows


def _corpus_numbers(g, corpus_dir):
    contract = g.get("contract") or {}
    readiness = contract.get("readiness") or {}
    rows = _read_jsonl(os.path.join(corpus_dir, "corpus.jsonl"))
    min_rows = readiness.get("min_corpus_rows", readiness.get("min_rows", 0))
    if len(rows) < (min_rows or 0):
        return False
    tier_mix = {}
    for r in rows:
        tier_mix[r.get("tier") or ""] = tier_mix.get(r.get("tier") or "", 0) + 1
    for tier, target in (contract.get("tier_targets") or {}).items():
        have = tier_mix.get(tier, 0)
        if isinstance(target, float) and 0 < target <= 1:
            if not rows or have / len(rows) < target:
                return False
        elif have < target:
            return False
    unresolved_q = len(_read_jsonl(os.path.join(corpus_dir, "quarantine.jsonl")))
    if unresolved_q:
        return False
    gaps = sum(1 for r in rows if not r.get("source") or not r.get("validator"))
    return gaps == 0


def _trials_met(g):
    contract = g.get("contract") or {}
    thresholds = dict(contract.get("trials") or {})
    for k, v in (contract.get("readiness") or {}).items():
        if k.startswith("trial_"):
            thresholds[k[len("trial_"):]] = v
    if not thresholds:
        return False
    measured = g.get("trials") or {}
    for k, v in thresholds.items():
        m = measured.get(k)
        if not isinstance(m, (int, float)) or not isinstance(v, (int, float)) or m < v:
            return False
    return True


def _envelope_healthy(g, mem_dir):
    env = g.get("envelope") or {}
    used = env.get("used") or {}
    for k in ("disk_gb", "gpu_minutes", "agent_turns"):
        limit = env.get(k)
        if not isinstance(limit, (int, float)):
            return False
        if (used.get(k) or 0) > limit:
            return False
    return True


def evaluate_gestation(g: dict, state: dict, mem_dir: str) -> dict:
    registry = womb_bars.load_registry()
    gid = g.get("id")
    corpus_dir = os.path.join(mem_dir, "womb-corpus", str(gid))
    corpus = g.get("corpus") or {}
    frozen = bool(g.get("trimester") == "T3" and corpus.get("hash")
                  and os.path.isdir(corpus_dir)
                  and corpus_hash(corpus_dir) == corpus.get("hash"))
    probe = state.get("lastBarrierProbe") or {}
    midwife = g.get("midwife") or {}
    gate_ok = False
    gate_path = os.path.join(mem_dir, "womb-gate", f"{gid}.t3-signed.json")
    if os.path.exists(gate_path):
        try:
            rec = json.load(open(gate_path))
            gate_ok = rec.get("gestation_id", gid) == gid
        except Exception:
            gate_ok = False
    triggers = {
        "corpus_frozen": frozen,
        "corpus_numbers": _corpus_numbers(g, corpus_dir),
        "barrier_clean": womb_bars.barrier_clean(registry, probe),
        "trials_met": _trials_met(g),
        "envelope_healthy": _envelope_healthy(g, mem_dir),
        "midwife_read": bool(midwife.get("reader"))
                        and midwife.get("verdict") in ("concur", "dissent"),
        "gate_signature": gate_ok,
    }
    required = registry["bars"]["at_term"]
    if set(required) != triggers.keys():
        raise womb_bars.BarRegistryError("bar_registry_trigger_mismatch: gate cannot evaluate all seven bars")
    return {"gestation_id": gid, "triggers": triggers, "at_term": all(triggers[name] for name in required),
            "bar_registry": womb_bars.identity(registry)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="readiness-check.py")
    ap.add_argument("--gestation", required=True)
    ap.add_argument("--state", required=True)
    args = ap.parse_args(argv)
    try:
        state = json.load(open(args.state))
    except Exception as e:
        print(f"readiness-check: state unreadable: {e}", file=sys.stderr)
        return 2
    mem_dir = os.path.dirname(os.path.abspath(args.state))
    for g in state.get("gestations", []):
        if g.get("id") == args.gestation:
            print(json.dumps(evaluate_gestation(g, state, mem_dir)))
            return 0
    print(f"readiness-check: gestation {args.gestation} not found", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
