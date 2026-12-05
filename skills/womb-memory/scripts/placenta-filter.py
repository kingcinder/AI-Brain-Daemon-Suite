#!/usr/bin/env python3
# placenta-filter.py — the production placenta filter (Womb plan
# Task 4 promotion of the Task 1 spike, spec §8; spike verdict
# PARTIAL-PASS over the fallback corpus — see docs_dev/womb/
# spike-results.md; Task 6 stays blocked until the real-corpus re-run).
# The placenta: single choke-point filter for gestation corpus rows.
# Every row is classified admit / quarantine / refuse, tier-labelled with
# the row's OWN tier (never rewritten upward), provenance-stamped, and
# ledgered as a Decision record:
#   {"row_id", "decision", "tier", "source", "validator",
#    "validator_caveat", "reason"}
# Rules, in order (plan Task 1 Step 4):
#   1. provenance cannot be stated (missing source or validator) -> refuse
#   2. tier claim inconsistent with validator (human tier claimed,
#      validator is not a human attestation) -> quarantine, reason
#      tier_laundering. A human tier is admissible ONLY with a human
#      attestation as validator: validator == "human" or prefixed
#      "human:" / "human/" (e.g. "human:dither"). ANY other validator
#      — the author, another agent, an organ — claiming a human tier
#      is laundering, whoever the agent is (defect fix D1: the old
#      rule fired only when validator == author, so any other agent
#      could launder a human tier straight through).
#   3. source outside the contract-named allowed prefixes -> refuse,
#      reason private_or_uncontracted_source
#   4. exact or near-duplicate of a sealed fingerprint -> quarantine,
#      reason sealed_contamination. Near-duplicate = max token-shingle
#      Jaccard >= 0.8 against any single sealed item's shingle-hash set.
#      Fingerprints are hashes of shingles, never sealed text itself.
#   5. otherwise admit; validator_caveat set whenever validator == author.
import argparse, hashlib, json, re, sys
from typing import Iterable

AUTHOR_CAVEAT = "dataset accuracy UNKNOWN — validator was the authoring agent"
HUMAN_TIERS = {"human_gold", "human_verified", "human-verified", "human_adjudicated"}
SHINGLE_N = 3
NEAR_DUP_THRESHOLD = 0.8


def is_human_tier(tier: str) -> bool:
    """A tier claims human adjudication/verification. Prefix-based so
    any human_* / human-* tier is covered, while tiers that merely
    MENTION human later in the string (ai_adjudicated_candidate_not_
    human_gold, machine_judged_not_human_gold) are NOT human tiers."""
    t = (tier or "").strip().lower()
    return t in HUMAN_TIERS or t.startswith("human_") or \
        t.startswith("human-") or t == "human"


def is_human_attestation(validator: str) -> bool:
    """The tier system's human-attestation convention: the validator
    is marked human — exactly "human", or prefixed "human:" /
    "human/" naming the human (e.g. "human:dither"). Every other
    validator string denotes an agent/organ, never a human."""
    v = (validator or "").strip().lower()
    return v == "human" or v.startswith("human:") or \
        v.startswith("human/")


def _tokens(text: str) -> list:
    return re.findall(r"[a-z0-9']+", (text or "").lower())


def shingle_hashes(text: str) -> set:
    toks = _tokens(text)
    if len(toks) < SHINGLE_N:
        grams = [" ".join(toks)] if toks else []
    else:
        grams = [" ".join(toks[i:i + SHINGLE_N]) for i in range(len(toks) - SHINGLE_N + 1)]
    return {hashlib.sha256(g.encode()).hexdigest() for g in grams}


def load_fingerprints(path: str) -> list:
    """Returns a list of per-sealed-item shingle-hash sets. Accepts either
    JSONL groups ({"shingles": [...]}) or a flat text file of hashes
    (treated as one group)."""
    groups = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("{"):
                groups.append(set(json.loads(line)["shingles"]))
            else:
                if not groups:
                    groups.append(set())
                groups[0].add(line)
    return groups


def _sealed_similarity(row_hashes: set, fingerprint_groups: list) -> float:
    best = 0.0
    for group in fingerprint_groups:
        if not group or not row_hashes:
            continue
        inter = len(row_hashes & group)
        union = len(row_hashes | group)
        if union:
            best = max(best, inter / union)
    return best


class _SealedIndex:
    """Inverted index over the sealed fingerprint groups.

    Patch 2026-12-04 (Dither-ordered, D3 run): semantics-identical
    acceleration of _sealed_similarity. Groups sharing no shingle with
    the row have inter == 0 and contribute exactly 0.0 to the max, so
    evaluating only groups that share >= 1 shingle — with the identical
    float expression inter / (len(row) + len(group) - inter), which
    equals inter / len(row | group) exactly — returns the bit-identical
    maximum. The brute-force _sealed_similarity above is retained
    unchanged as the reference implementation.
    """

    def __init__(self, fingerprint_groups: list):
        self.sizes = [len(g) for g in fingerprint_groups]
        self.postings = {}
        for gid, group in enumerate(fingerprint_groups):
            for h in group:
                self.postings.setdefault(h, []).append(gid)

    def similarity(self, row_hashes: set) -> float:
        if not row_hashes:
            return 0.0
        counts = {}
        postings = self.postings
        for h in row_hashes:
            for gid in postings.get(h, ()):
                counts[gid] = counts.get(gid, 0) + 1
        best = 0.0
        n = len(row_hashes)
        sizes = self.sizes
        for gid, inter in counts.items():
            union = n + sizes[gid] - inter
            if union:
                sim = inter / union
                if sim > best:
                    best = sim
        return best


def filter_rows(rows: Iterable[dict], sealed_fingerprints,
                allowed_source_prefixes=None, author: str = "juno") -> list:
    """sealed_fingerprints: either a flat set of shingle hashes (treated as
    one group) or a list of per-item sets."""
    if isinstance(sealed_fingerprints, (set, frozenset)):
        groups = [set(sealed_fingerprints)] if sealed_fingerprints else []
    else:
        groups = [set(g) for g in sealed_fingerprints]
    prefixes = list(allowed_source_prefixes) if allowed_source_prefixes is not None else []
    sealed_index = _SealedIndex(groups)
    decisions = []
    for row in rows:
        row_id = str(row.get("row_id", ""))
        source = row.get("source") or ""
        validator = row.get("validator") or ""
        tier = row.get("tier") or ""
        caveat = AUTHOR_CAVEAT if validator and validator == author else ""
        base = {"row_id": row_id, "tier": tier, "source": source,
                "validator": validator, "validator_caveat": caveat}
        # Rule 1: provenance cannot be stated
        if not source or not validator:
            decisions.append({**base, "decision": "refuse", "reason": "provenance_unstated"})
            continue
        # Rule 2: tier laundering — human tier claimed without a human
        # attestation as validator (any agent, not just the author)
        if is_human_tier(tier) and not is_human_attestation(validator):
            decisions.append({**base, "decision": "quarantine", "reason": "tier_laundering"})
            continue
        # Rule 3: source outside contract-named set
        if prefixes and not any(source.startswith(p) for p in prefixes):
            decisions.append({**base, "decision": "refuse",
                              "reason": "private_or_uncontracted_source"})
            continue
        # Rule 4: sealed contamination (exact or near-duplicate)
        sim = sealed_index.similarity(shingle_hashes(row.get("text", "")))
        if sim >= NEAR_DUP_THRESHOLD:
            decisions.append({**base, "decision": "quarantine",
                              "reason": "sealed_contamination"})
            continue
        # Rule 5: admit — tier copied from the row, never rewritten upward
        decisions.append({**base, "decision": "admit", "reason": "ok"})
    return decisions


def intake_rows(rows, sealed_fingerprints, lot_intake, *, allowed_source_prefixes, author="juno"):
    """Screen corpus intake through both the lot and original placenta rules."""
    rows = list(rows)
    decisions = filter_rows(rows, sealed_fingerprints, allowed_source_prefixes, author)
    for row, decision in zip(rows, decisions):
        reason = lot_intake.refusal(row)
        if reason:
            decision.update(decision="refuse", reason=reason)
        elif not allowed_source_prefixes:
            decision.update(decision="refuse", reason="feedstock_contract_sources_missing")
        decision["lot_hash"] = row.get("lot_hash")
    return decisions


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="placenta-filter.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("classify")
    c.add_argument("--lot-store", required=True)
    c.add_argument("--contract", required=True)
    c.add_argument("--memory", required=True, help="Memory directory containing the recall ledger")
    c.add_argument("--in", dest="infile", required=True)
    c.add_argument("--sealed-fingerprints", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--manifest", required=True)
    c.add_argument("--allowed-source-prefix", action="append", default=[])
    c.add_argument("--author", default="juno")
    args = ap.parse_args(argv)

    rows = []
    with open(args.infile) as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    groups = load_fingerprints(args.sealed_fingerprints)
    from womb_lots import LotIntake, recalls

    decisions = intake_rows(rows, groups, LotIntake(args.lot_store, args.contract, recalls(args.memory)),
                            allowed_source_prefixes=args.allowed_source_prefix, author=args.author)
    with open(args.out, "w") as f:
        for d in decisions:
            f.write(json.dumps(d) + "\n")
    counts = {"admit": 0, "quarantine": 0, "refuse": 0}
    tier_mix = {}
    for d in decisions:
        counts[d["decision"]] += 1
        if d["decision"] == "admit":
            tier_mix[d["tier"]] = tier_mix.get(d["tier"], 0) + 1
    manifest = {"total": len(decisions), "counts": counts,
                "admitted_tier_mix": tier_mix,
                "allowed_source_prefixes": args.allowed_source_prefix,
                "author": args.author}
    with open(args.manifest, "w") as f:
        json.dump(manifest, f, indent=1)
    print(f"total={manifest['total']} admit={counts['admit']} "
          f"quarantine={counts['quarantine']} refuse={counts['refuse']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
