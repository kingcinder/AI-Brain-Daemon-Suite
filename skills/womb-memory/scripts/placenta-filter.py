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
#   1. provenance cannot be stated (missing/blank source, validator,
#      or tier) -> refuse. An unstated tier is never admissible.
#   2. tier claim inconsistent with validator (human tier claimed,
#      validator is not an ALLOWLISTED human attestation) ->
#      quarantine. A bare "human" or any self-asserted "human:anyone"
#      string is forgeable and proves nothing: a human tier is
#      admissible ONLY when the named attestor (validator
#      "human:<name>" / "human/<name>") is on an explicit allowlist
#      supplied by the caller, or configured by the owner via
#      WOMB_HUMAN_ALLOWLIST (comma-separated names) /
#      WOMB_HUMAN_ALLOWLIST_FILE (JSON list, {"human_attestors": [...]},
#      or one name per line), or the config home
#      <memory>/womb-human-allowlist.json (same formats) when a caller
#      passes mem_dir — every production caller does. Precedence:
#      explicit argument > WOMB_HUMAN_ALLOWLIST_FILE >
#      WOMB_HUMAN_ALLOWLIST > config home. No allowlist = fail closed:
#      every human-tier row is quarantined. ANY other validator — the
#      author, another agent, an organ — claiming a human tier is
#      laundering, whoever the agent is (defect fix D1).
#   3. source outside the contract-named allowed prefixes -> refuse,
#      reason private_or_uncontracted_source. No prefixes named at
#      all also fails closed (feedstock_contract_sources_missing):
#      an empty contract is not an allow-all.
#   4. sealed screen unavailable (no fingerprints, or any empty
#      fingerprint group) -> quarantine, reason
#      sealed_fingerprints_missing. The placenta fails CLOSED: an
#      absent/unreadable fingerprint set never admits. Otherwise
#      exact or near-duplicate of a sealed fingerprint -> quarantine,
#      reason sealed_contamination. Near-duplicate = max token-shingle
#      Jaccard >= 0.8 against any single sealed item's shingle-hash set.
#      Fingerprints are hashes of shingles, never sealed text itself.
#   5. otherwise admit; validator_caveat set whenever validator == author.
import argparse, hashlib, json, os, re, sys
from typing import Iterable

AUTHOR_CAVEAT = "dataset accuracy UNKNOWN — validator was the authoring agent"
# Legacy author identity (code points, see womb_identity.py): rows it
# validated keep the author caveat; new rows are authored by Atlas.
LEGACY_AUTHOR = "".join(map(chr, (106, 117, 110, 111)))
HUMAN_TIERS = {"human_gold", "human_verified", "human-verified", "human_adjudicated"}
SHINGLE_N = 3
NEAR_DUP_THRESHOLD = 0.8
ALLOWLIST_FILENAME = "womb-human-allowlist.json"
# Reasons that say "the screen could not run", not "this row is bad".
# A transient absence must DEFER a row (retain it in its inbox for a
# later round), never quarantine it: quarantine is unresolved forever
# in readiness, so one round without fingerprints would permanently
# poison an otherwise clean gestation.
TRANSIENT_REASONS = frozenset({"sealed_fingerprints_missing"})


def is_transient(decision) -> bool:
    """True when a decision (or bare reason) is a deferrable screen
    absence rather than a judgement on the row."""
    reason = decision.get("reason") if isinstance(decision, dict) else decision
    return reason in TRANSIENT_REASONS


def is_human_tier(tier: str) -> bool:
    """A tier claims human adjudication/verification. Prefix-based so
    any human_* / human-* tier is covered, while tiers that merely
    MENTION human later in the string (ai_adjudicated_candidate_not_
    human_gold, machine_judged_not_human_gold) are NOT human tiers."""
    t = (tier or "").strip().lower()
    return t in HUMAN_TIERS or t.startswith("human_") or \
        t.startswith("human-") or t == "human"


def _attestor_name(value) -> str:
    """Normalise an attestor reference to its bare name: "human:dither",
    "human/dither" and "dither" all name the same attestor. A bare
    "human" names nobody and normalises to ""."""
    v = str(value or "").strip().lower()
    for prefix in ("human:", "human/"):
        if v.startswith(prefix):
            return v[len(prefix):].strip()
    return "" if v == "human" else v


def _looks_human(validator) -> bool:
    v = str(validator or "").strip().lower()
    return v == "human" or v.startswith("human:") or v.startswith("human/")


def _parse_allowlist_text(text) -> set:
    try:
        data = json.loads(text)
    except ValueError:
        data = [line.strip() for line in text.splitlines() if line.strip()]
    if isinstance(data, dict):
        data = data.get("human_attestors") or data.get("allowlist") or []
    if isinstance(data, str):
        data = data.split(",")
    return {name for name in (_attestor_name(v) for v in data) if name}


def _resolve_allowlist(explicit=None, config_path=None, mem_dir=None):
    """(names, source). Precedence: explicit > config_path argument >
    WOMB_HUMAN_ALLOWLIST_FILE > WOMB_HUMAN_ALLOWLIST > config home
    <mem_dir>/womb-human-allowlist.json. A configured-but-unreadable
    source yields the empty set with source naming the failure —
    fail closed, never fall through to a weaker source."""
    if explicit is not None:
        if isinstance(explicit, str):
            explicit = explicit.split(",")
        return {n for n in (_attestor_name(v) for v in explicit) if n}, "explicit"
    path = config_path or os.environ.get("WOMB_HUMAN_ALLOWLIST_FILE")
    if path:
        try:
            return _parse_allowlist_text(open(path).read()), f"file:{path}"
        except Exception:
            return set(), f"unreadable_file:{path}"
    raw = os.environ.get("WOMB_HUMAN_ALLOWLIST")
    if raw:
        return {n for n in (_attestor_name(v) for v in raw.split(",")) if n}, "env"
    if mem_dir:
        home = os.path.join(str(mem_dir), ALLOWLIST_FILENAME)
        if os.path.exists(home):
            try:
                return _parse_allowlist_text(open(home).read()), f"config_home:{home}"
            except Exception:
                return set(), f"unreadable_config_home:{home}"
    return set(), "none"


def load_human_allowlist(explicit=None, config_path=None, mem_dir=None) -> set:
    """The explicit human-attestor allowlist (see _resolve_allowlist
    for precedence). Nothing configured, or config unreadable/invalid,
    yields the empty set — fail closed, never allow-any-human."""
    return _resolve_allowlist(explicit, config_path, mem_dir)[0]


def human_allowlist_hash(names) -> str:
    """Stable identity of an allowlist: sha256 of the sorted names.
    Recorded wherever decisions are ledgered/manifested so a later
    reader can tell WHICH allowlist admitted a human-tier row without
    the names themselves travelling."""
    canonical = json.dumps(sorted(names), separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def allowlist_identity(explicit=None, config_path=None, mem_dir=None) -> dict:
    names, source = _resolve_allowlist(explicit, config_path, mem_dir)
    return {"sha256": human_allowlist_hash(names), "count": len(names),
            "source": source}


def is_human_attestation(validator: str, human_allowlist=None,
                         config_path=None, mem_dir=None) -> bool:
    """True only for a NAMED human attestor on the explicit allowlist.
    "human:anyone" is a self-asserted string any agent can forge, and
    a bare "human" names nobody; neither attests anything without the
    allowlist naming that person."""
    if not _looks_human(validator):
        return False
    name = _attestor_name(validator)
    return bool(name) and name in load_human_allowlist(
        human_allowlist, config_path=config_path, mem_dir=mem_dir)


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
    """Inverted index over sealed fingerprint groups.

    Groups sharing no shingle with the row contribute exactly 0.0 to the
    maximum. Scanning only groups with at least one shared shingle preserves
    the reference Jaccard result while avoiding a full scan of every sealed
    item. Keep _sealed_similarity as the reference implementation.
    """

    def __init__(self, fingerprint_groups: list):
        self.sizes = [len(group) for group in fingerprint_groups]
        self.postings = {}
        for group_id, group in enumerate(fingerprint_groups):
            for shingle_hash in group:
                self.postings.setdefault(shingle_hash, []).append(group_id)

    def similarity(self, row_hashes: set) -> float:
        if not row_hashes:
            return 0.0
        counts = {}
        for shingle_hash in row_hashes:
            for group_id in self.postings.get(shingle_hash, ()):
                counts[group_id] = counts.get(group_id, 0) + 1
        best = 0.0
        row_size = len(row_hashes)
        for group_id, intersection in counts.items():
            union = row_size + self.sizes[group_id] - intersection
            if union:
                similarity = intersection / union
                if similarity > best:
                    best = similarity
        return best


def filter_rows(rows: Iterable[dict], sealed_fingerprints,
                allowed_source_prefixes=None, author: str = "atlas",
                human_allowlist=None, allowlist_config_path=None,
                mem_dir=None) -> list:
    """sealed_fingerprints: either a flat set of shingle hashes (treated as
    one group) or a list of per-item sets. Fail-closed: no fingerprints
    (or any empty group), no allowed source prefixes, an unstated tier,
    or a human tier without an allowlisted attestor never admits.
    human_allowlist: explicit iterable of attestor names; None loads
    the owner-configured allowlist (see load_human_allowlist) —
    production callers pass mem_dir so the config home is consulted.
    Every decision carries human_allowlist_hash, the identity of the
    allowlist that judged it."""
    if isinstance(sealed_fingerprints, (set, frozenset)):
        groups = [set(sealed_fingerprints)] if sealed_fingerprints else []
    elif sealed_fingerprints:
        groups = [set(g) for g in sealed_fingerprints]
    else:
        groups = []
    sealed_available = bool(groups) and all(groups)
    prefixes = [p for p in (allowed_source_prefixes or []) if isinstance(p, str) and p]
    allowlist = load_human_allowlist(human_allowlist,
                                     config_path=allowlist_config_path,
                                     mem_dir=mem_dir)
    allowlist_hash = human_allowlist_hash(allowlist)
    sealed_index = _SealedIndex(groups)
    decisions = []
    for row in rows:
        row = row if isinstance(row, dict) else {}
        row_id = str(row.get("row_id", ""))
        source = row.get("source") if isinstance(row.get("source"), str) else ""
        validator = row.get("validator") if isinstance(row.get("validator"), str) else ""
        tier = row.get("tier") if isinstance(row.get("tier"), str) else ""
        # Caveat fires for the current author and the legacy author
        # identity alike: historical rows do not shed their caveat
        # because the default author is now atlas.
        caveat = AUTHOR_CAVEAT if validator and validator in (author, "atlas", LEGACY_AUTHOR) else ""
        base = {"row_id": row_id, "tier": tier, "source": source,
                "validator": validator, "validator_caveat": caveat,
                "human_allowlist_hash": allowlist_hash}
        # Rule 1: provenance cannot be stated (tier included)
        if not source.strip() or not validator.strip():
            decisions.append({**base, "decision": "refuse", "reason": "provenance_unstated"})
            continue
        if not tier.strip():
            decisions.append({**base, "decision": "refuse", "reason": "tier_unstated"})
            continue
        if not isinstance(row.get("text"), str) or not row["text"].strip():
            decisions.append({**base, "decision": "refuse", "reason": "text_unstated"})
            continue
        # Rule 2: tier laundering — human tier claimed without an
        # allowlisted human attestation (any agent, not just the author;
        # a self-asserted "human:anyone" is not an attestation)
        if is_human_tier(tier) and not is_human_attestation(validator, allowlist):
            reason = ("human_attestor_not_allowlisted" if _looks_human(validator)
                      else "tier_laundering")
            decisions.append({**base, "decision": "quarantine", "reason": reason})
            continue
        # Rule 3: source outside contract-named set; no set named at
        # all fails closed rather than allowing every source
        if not prefixes:
            decisions.append({**base, "decision": "refuse",
                              "reason": "feedstock_contract_sources_missing"})
            continue
        if not any(source.startswith(p) for p in prefixes):
            decisions.append({**base, "decision": "refuse",
                              "reason": "private_or_uncontracted_source"})
            continue
        # Rule 4: sealed screen must exist before it can clear a row
        if not sealed_available:
            decisions.append({**base, "decision": "quarantine",
                              "reason": "sealed_fingerprints_missing"})
            continue
        sim = sealed_index.similarity(shingle_hashes(row.get("text", "")))
        if sim >= NEAR_DUP_THRESHOLD:
            decisions.append({**base, "decision": "quarantine",
                              "reason": "sealed_contamination"})
            continue
        # Rule 5: admit — tier copied from the row, never rewritten upward
        decisions.append({**base, "decision": "admit", "reason": "ok"})
    return decisions


def intake_rows(rows, sealed_fingerprints, lot_intake, *, allowed_source_prefixes, author="atlas",
                human_allowlist=None, allowlist_config_path=None, mem_dir=None):
    """Screen corpus intake through both the lot and original placenta rules."""
    rows = list(rows)
    decisions = filter_rows(rows, sealed_fingerprints, allowed_source_prefixes, author,
                            human_allowlist=human_allowlist,
                            allowlist_config_path=allowlist_config_path,
                            mem_dir=mem_dir)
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
    c.add_argument("--human-attestor", action="append", default=None,
                   help="allowlisted human attestor name (repeatable); "
                        "without any, human-tier rows fail closed")
    c.add_argument("--author", default="atlas")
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
                            allowed_source_prefixes=args.allowed_source_prefix, author=args.author,
                            human_allowlist=args.human_attestor, mem_dir=args.memory)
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
                "human_allowlist": allowlist_identity(
                    args.human_attestor, mem_dir=args.memory),
                "author": args.author}
    with open(args.manifest, "w") as f:
        json.dump(manifest, f, indent=1)
    print(f"total={manifest['total']} admit={counts['admit']} "
          f"quarantine={counts['quarantine']} refuse={counts['refuse']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
