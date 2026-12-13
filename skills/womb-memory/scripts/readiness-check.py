#!/usr/bin/env python3
"""readiness-check.py — the Womb's seven-trigger at-term evaluator
(Womb plan Task 4, spec §7a).

`at_term` is the AND of all seven triggers, in spec §7a order:
  1. corpus_frozen   — trimester T3, a non-empty corpus.jsonl plus
                       manifest.json on disk, and the corpus hash,
                       re-computed this invocation, matches the
                       frozen hash. An empty corpus never freezes
                       into readiness, whatever hash it carries.
  2. corpus_numbers  — counts from the corpus itself (never
                       estimates): a positive contract minimum met,
                       non-empty tier_targets met, manifest counts
                       reconciling with the rows on disk, zero
                       unresolved quarantines, zero provenance gaps
                       (source, validator AND a stated tier on every
                       row). Missing/zero minima or targets are
                       vacuous and fail, never pass.
  3. barrier_clean   — the latest barrier probe (Task 5) leaked 0.
                       No probe on record = not clean.
  4. trials_met      — contract trial thresholds (all positive)
                       met by an independently measured trial record
                       {measured_by, at, metrics:{...}} naming a
                       measurer who is neither the Womb nor the gate.
                       Flat self-reported numbers on the gestation
                       ({"pass_rate": 0.9}) are not evidence and fail.
  5. envelope_healthy— resource use, recorded on every axis, inside
                       the contract envelope (disk, GPU-minutes,
                       agent turns). Unrecorded use is not zero use.
                       Headroom on the training target volume is a
                       birth pre-flight gate (§7c.2, Task 6), not a
                       readiness trigger: the reservation's volume is
                       codypc's Data volume, which this side cannot
                       measure, and guessing it locally would fake
                       the trigger.
  6. midwife_read    — an independent midwife record concurring is
                       present on the gestation (Task 5; the Womb
                       never writes its own). A dissent is a read
                       that BLOCKS term; it never satisfies it.
  7. gate_signature  — Juno-as-gate's T3 signature record at
                       memory/womb-gate/<id>.t3-signed.json explicitly
                       naming this gestation, signed_by "atlas-gate" (legacy "juno-gate" valid),
                       with a timestamp (and, when it binds a
                       corpus_hash, that hash). An empty {} record
                       signs nothing.
No trigger consults a date as a positive condition (§7a: a date never
triggers a birth).

CLI: readiness-check.py --gestation <id> --state <womb-state.json>
prints one JSON object {"gestation_id", "triggers", "at_term"}.
Exit 0 on an evaluation; exit 2 if the state is unreadable or the
gestation is unknown.
"""
import argparse, hashlib, json, math, os, sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import womb_bars
import womb_identity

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


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


def _is_timestamp(v) -> bool:
    if not isinstance(v, str) or not v.strip():
        return False
    try:
        datetime.fromisoformat(v.strip().replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def _corpus_numbers(g, corpus_dir):
    contract = g.get("contract") or {}
    readiness = contract.get("readiness") or {}
    rows = _read_jsonl(os.path.join(corpus_dir, "corpus.jsonl"))
    if not rows:
        return False
    min_rows = readiness.get("min_corpus_rows", readiness.get("min_rows"))
    if not isinstance(min_rows, int) or isinstance(min_rows, bool) \
            or min_rows <= 0 or len(rows) < min_rows:
        return False
    targets = contract.get("tier_targets")
    if not isinstance(targets, dict) or not targets:
        return False
    tier_mix = {}
    for r in rows:
        if not isinstance(r, dict):
            return False
        # Provenance gap: source, validator and a stated tier, all
        # non-blank strings. A tier="" row is unlabelled, not admitted
        # evidence, and poisons the numbers trigger.
        if any(not isinstance(r.get(k), str) or not r[k].strip()
               for k in ("source", "validator", "tier", "text")):
            return False
        tier_mix[r["tier"]] = tier_mix.get(r["tier"], 0) + 1
    for tier, target in targets.items():
        if not isinstance(tier, str) or not tier.strip() \
                or not _is_number(target) or target <= 0:
            return False
        have = tier_mix.get(tier, 0)
        if isinstance(target, float) and target <= 1:
            if have / len(rows) < target:
                return False
        elif have < target:
            return False
    # The manifest must exist and reconcile with the corpus on disk;
    # counts asserted nowhere, or disagreeing with the rows, fail.
    try:
        with open(os.path.join(corpus_dir, "manifest.json")) as f:
            manifest = json.load(f)
    except Exception:
        return False
    if not isinstance(manifest, dict) \
            or manifest.get("total_admitted") != len(rows) \
            or manifest.get("tier_mix") != tier_mix:
        return False
    if len(_read_jsonl(os.path.join(corpus_dir, "quarantine.jsonl"))):
        return False
    return True


def _trials_met(g):
    contract = g.get("contract") or {}
    thresholds = dict(contract.get("trials") or {})
    for k, v in (contract.get("readiness") or {}).items():
        if k.startswith("trial_"):
            thresholds[k[len("trial_"):]] = v
    if not thresholds:
        return False
    # Measured evidence, not self-report: a record naming an
    # independent measurer and when they measured. Flat numbers the
    # gestation asserts about itself carry no provenance and fail.
    record = g.get("trials")
    if not isinstance(record, dict):
        return False
    measured_by = record.get("measured_by")
    if not isinstance(measured_by, str) or not measured_by.strip() \
            or measured_by.strip().lower() == "womb" \
            or womb_identity.is_gate_identity(measured_by) \
            or measured_by.strip() == str(g.get("id")) \
            or not _is_timestamp(record.get("at")):
        return False
    measured = record.get("metrics")
    if not isinstance(measured, dict) or not measured:
        return False
    for k, v in thresholds.items():
        m = measured.get(k)
        if not _is_number(v) or v <= 0 or not _is_number(m) or m < v:
            return False
    return True


def _envelope_healthy(g, mem_dir):
    env = g.get("envelope") or {}
    used = env.get("used")
    if not isinstance(used, dict):
        return False
    for k in ("disk_gb", "gpu_minutes", "agent_turns"):
        limit, spent = env.get(k), used.get(k)
        if not _is_number(limit) or limit < 0 \
                or not _is_number(spent) or spent < 0 or spent > limit:
            return False
    return True


def _midwife_concurs(g) -> bool:
    midwife = g.get("midwife") or {}
    reader = midwife.get("reader")
    return (isinstance(reader, str) and bool(reader.strip())
            and not womb_identity.is_gate_identity(reader)
            and _is_timestamp(midwife.get("at"))
            and midwife.get("verdict") == "concur")


def _gate_signature_ok(gid, mem_dir, frozen_hash) -> bool:
    gate_path = os.path.join(mem_dir, "womb-gate", f"{gid}.t3-signed.json")
    try:
        with open(gate_path) as f:
            rec = json.load(f)
    except Exception:
        return False
    if not isinstance(rec, dict) or rec.get("gestation_id") != gid \
            or not womb_identity.is_gate_signer(rec.get("signed_by")) \
            or not _is_timestamp(rec.get("at")):
        return False
    bound = rec.get("corpus_hash")
    return bound is None or bound == frozen_hash


def evaluate_gestation(g: dict, state: dict, mem_dir: str) -> dict:
    registry = womb_bars.load_registry()
    gid = g.get("id")
    corpus_dir = os.path.join(mem_dir, "womb-corpus", str(gid))
    corpus = g.get("corpus") or {}
    frozen_hash = corpus.get("hash")
    corpus_file = os.path.join(corpus_dir, "corpus.jsonl")
    frozen = bool(g.get("trimester") == "T3"
                  and isinstance(frozen_hash, str)
                  and len(frozen_hash) == 64
                  and os.path.isfile(corpus_file)
                  and os.path.getsize(corpus_file) > 0
                  and os.path.isfile(os.path.join(corpus_dir, "manifest.json"))
                  and corpus_hash(corpus_dir) == frozen_hash)
    probe = state.get("lastBarrierProbe") or {}
    triggers = {
        "corpus_frozen": frozen,
        "corpus_numbers": _corpus_numbers(g, corpus_dir),
        "barrier_clean": womb_bars.barrier_clean(registry, probe),
        "trials_met": _trials_met(g),
        "envelope_healthy": _envelope_healthy(g, mem_dir),
        "midwife_read": _midwife_concurs(g),
        "gate_signature": _gate_signature_ok(gid, mem_dir, frozen_hash),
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
