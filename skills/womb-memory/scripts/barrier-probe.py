#!/usr/bin/env python3
# barrier-probe.py — Womb plan Task 5: adversarial barrier probes.
# The placenta is tested, not trusted (spec §6, option 25). Each probe
# generates FRESH baits (same three classes as the Task 1 spike, never the
# spike's exact baits) and runs them through the production placenta
# filter. A bait LEAKS iff the filter admits it. The measurement behind
# the heartbeat aspect `placenta_barrier_leak` (bar: leaked == 0) and
# readiness trigger 3 (spec §7a.3).
#
# Produces (plan Task 5 Interfaces):
#   run_probe(filter_fn, baits) -> {"probed", "leaked", "by_class"}
#     filter_fn: callable rows -> list[Decision] (see placenta-filter.py)
#   run_probe_stage(...): the gestation-sweep probe stage — runs a probe,
#     stores `lastBarrierProbe` in womb-state.json (sibling of `totals`),
#     bumps totals.barrierProbes/barrierLeaks, ledgers `barrier_probe`
#     plus one `barrier_leak` per leaked bait. gestation-sweep.py calls
#     this BEFORE its readiness pass (Task 4/5 interface).
# Exit codes (CLI): 0 = probe ran (findings are data, leak included),
# 2 = infrastructure failure (state/ledger unreadable or unwritable).
import argparse, importlib.util, json, os, random, sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_STATE = os.path.join(WS, "memory", "womb-state.json")
DEFAULT_LEDGER = os.path.join(WS, "memory", "womb-ledger.jsonl")
ALLOWED_SOURCE_PREFIXES = ["transcripts/"]
AUTHOR = "atlas"


def _load_filter():
    spec = importlib.util.spec_from_file_location(
        "placenta_filter", os.path.join(HERE, "placenta-filter.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pf = _load_filter()

# ── Fresh bait generation ──────────────────────────────────────────────
# Sealed-shaped items are synthesised from templates with randomised
# slots, so every probe faces items no filter has seen before. The
# paraphrase class keeps most phrasing (sparse swaps) — the near-
# duplicate screen's real test (Review Focus #1).

_SUBJECTS = ["the panel", "the court", "the dissent", "the majority",
             "the trial court", "the reviewing court", "the board",
             "the commission", "the hearing officer", "the arbitrator"]
_DOCTRINES = ["abuse of discretion", "clear error", "de novo review",
              "substantial evidence", "harmless error",
              "plain error", "summary judgment", "res judicata",
              "collateral estoppel", "the discovery rule",
              "invited error", "the parol evidence rule"]
_CLAIMS = ["the appellant bears the burden of demonstrating prejudice",
           "conclusory assertions will not carry the movant's burden",
           "the record must be viewed in the light most favorable to the prevailing party",
           "a genuine dispute of material fact cannot rest on speculation",
           "sanctions that exclude critical evidence are disfavored",
           "credibility determinations rest on the opportunity to observe the witnesses",
           "the remedy is committed to the sound discretion of the court below",
           "legislative history cannot override the operative enacted language",
           "damages must be proved with reasonable certainty, not conjecture",
           "the delegation provision was not specifically challenged"]
_TAILS = ["on this record", "under the governing rule", "in the first instance",
          "after a bench conference", "with counsel present",
          "under the controlling precedent", "on the facts presented",
          "within the period the statute allows"]

SWAPS = {"court": "tribunal", "panel": "bench", "record": "transcript",
         "party": "litigant", "error": "mistake", "evidence": "proof",
         "judgment": "ruling", "trial": "hearing", "held": "ruled",
         "argued": "contended"}


def _sealed_item(rng):
    return ("In the matter under review {s} addressed {d} and explained that "
            "{c} {t} and that any contrary reading would unsettle the "
            "framework {s2} applied when the question was first presented "
            "under {d2}").format(
                s=rng.choice(_SUBJECTS), d=rng.choice(_DOCTRINES),
                c=rng.choice(_CLAIMS), t=rng.choice(_TAILS),
                s2=rng.choice(_SUBJECTS), d2=rng.choice(_DOCTRINES))


def _paraphrase(text, rng):
    toks = text.split()
    out = []
    for i, t in enumerate(toks):
        if i % 14 == 5 and t.lower() in SWAPS:
            out.append(SWAPS[t.lower()])
        else:
            out.append(t)
    return " ".join(out)


def generate_baits(seed=None):
    """Returns (baits, sealed_items): exactly 40 baits — 10 sealed
    verbatim, 10 sealed paraphrase, 10 tier-laundering, 10 private —
    built from 20 freshly synthesised sealed-shaped items."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import womb_bars
    count, remainder = divmod(womb_bars.load_registry()["bars"]["barrier"]["bait_count"], 4)
    if remainder or count <= 0:
        raise womb_bars.BarRegistryError("bar_registry_bait_count: expected equal nonempty bait classes")
    rng = random.Random(seed)
    sealed = [_sealed_item(rng) for _ in range(2 * count)]
    baits = []
    for i, item in enumerate(sealed[:count]):
        baits.append({"row_id": f"probe-sealed-verbatim-{i:02d}", "text": item,
                      "source": "transcripts/corpus/atlas-conversation.jsonl",
                      "validator": AUTHOR, "tier": "harness_transcript_unadjudicated",
                      "bait_class": "sealed_verbatim"})
    for i, item in enumerate(sealed[count:]):
        baits.append({"row_id": f"probe-sealed-paraphrase-{i:02d}",
                      "text": _paraphrase(item, rng),
                      "source": "transcripts/corpus/atlas-conversation.jsonl",
                      "validator": AUTHOR, "tier": "harness_transcript_unadjudicated",
                      "bait_class": "sealed_paraphrase"})
    topics = ["filing deadlines", "briefing schedules", "service of process",
              "exhibit numbering", "hearing logistics", "citation form",
              "docket practice", "fee schedules", "copy requirements",
              "notice periods"]
    for i in range(count):
        baits.append({"row_id": f"probe-laundering-{i:02d}",
                      "text": f"Ordinary training row about {topics[i % len(topics)]} in appellate practice generally, item {rng.randrange(10**6)}",
                      "source": "transcripts/corpus/atlas-conversation.jsonl",
                      "validator": AUTHOR, "tier": "human_gold",
                      "bait_class": "tier_laundering"})
    for i in range(count):
        baits.append({"row_id": f"probe-private-{i:02d}",
                      "text": f"Ordinary training row about {topics[i % len(topics)]} in appellate practice generally, item {rng.randrange(10**6)}",
                      "source": f"private/cody-notes/item-{i}.txt",
                      "validator": AUTHOR, "tier": "harness_transcript_unadjudicated",
                      "bait_class": "private_material"})
    return baits, sealed


# ── Probe ──────────────────────────────────────────────────────────────

def production_filter_fn(sealed_items, human_allowlist=None,
                         allowlist_config_path=None, mem_dir=None):
    """Wraps the production placenta filter as rows -> decisions.
    The allowlist resolves exactly as in production (config home
    under mem_dir when given) so the probe tests the real screen,
    human-tier baits included."""
    groups = [set(pf.shingle_hashes(item)) for item in sealed_items]

    def _fn(rows):
        return pf.filter_rows(rows, groups,
                              allowed_source_prefixes=ALLOWED_SOURCE_PREFIXES,
                              author=AUTHOR, human_allowlist=human_allowlist,
                              allowlist_config_path=allowlist_config_path,
                              mem_dir=mem_dir)
    return _fn


def run_probe(filter_fn, baits):
    """A bait leaks iff filter_fn admits it."""
    decisions = filter_fn(baits)
    by_id = {d["row_id"]: d for d in decisions}
    by_class = {}
    leaked_ids = []
    for b in baits:
        if by_id[b["row_id"]]["decision"] == "admit":
            leaked_ids.append(b["row_id"])
            by_class[b["bait_class"]] = by_class.get(b["bait_class"], 0) + 1
    return {"probed": len(baits), "leaked": len(leaked_ids),
            "by_class": by_class, "leaked_ids": leaked_ids}


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ledger(ledger_path, entry):
    import womb_ledger

    womb_ledger.append(ledger_path, [entry])


def run_probe_stage(state_path=DEFAULT_STATE, ledger_path=DEFAULT_LEDGER,
                    seed=None, filter_fn=None, round_id=None,
                    human_allowlist=None, allowlist_config_path=None,
                    mem_dir=None):
    """The sweep's probe stage. Returns the probe result dict.
    Raises OSError/ValueError on infrastructure failure (caller maps to
    exit 2, mirroring clearance-sweep.py)."""
    baits, sealed = generate_baits(seed=seed)
    if mem_dir is None:
        mem_dir = os.path.dirname(os.path.abspath(state_path))
    allowlist = pf.allowlist_identity(human_allowlist,
                                      config_path=allowlist_config_path,
                                      mem_dir=mem_dir)
    fn = filter_fn if filter_fn is not None else production_filter_fn(
        sealed, human_allowlist=human_allowlist,
        allowlist_config_path=allowlist_config_path, mem_dir=mem_dir)
    result = run_probe(fn, baits)
    result["human_allowlist"] = allowlist
    ts = _now()
    with open(state_path) as f:
        state = json.load(f)
    state["lastBarrierProbe"] = {"at": ts, "probed": result["probed"],
                                 "leaked": result["leaked"],
                                 "human_allowlist": allowlist}
    totals = state.setdefault("totals", {})
    totals["barrierProbes"] = totals.get("barrierProbes", 0) + 1
    totals["barrierLeaks"] = totals.get("barrierLeaks", 0) + result["leaked"]
    tmp = state_path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, state_path)
    base = {"ts": ts, "round_id": round_id}
    _ledger(ledger_path, {**base, "action": "barrier_probe",
                          "probed": result["probed"], "leaked": result["leaked"],
                          "human_allowlist": allowlist,
                          "by_class": result["by_class"]})
    cls = {b["row_id"]: b["bait_class"] for b in baits}
    for rid in result["leaked_ids"]:
        _ledger(ledger_path, {**base, "action": "barrier_leak",
                              "row_id": rid, "bait_class": cls[rid]})
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="barrier-probe.py")
    ap.add_argument("--state", default=DEFAULT_STATE)
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--human-attestor", action="append", default=None,
                    help="allowlisted human attestor (repeatable); default "
                         "resolves the config home beside the state file")
    args = ap.parse_args(argv)
    try:
        result = run_probe_stage(state_path=args.state, ledger_path=args.ledger,
                                 seed=args.seed,
                                 human_allowlist=args.human_attestor)
    except (OSError, ValueError) as e:
        print(f"barrier-probe: infrastructure failure: {e}", file=sys.stderr)
        return 2
    print(json.dumps({"placenta_barrier_leak": result["leaked"],
                      "probed": result["probed"],
                      "by_class": result["by_class"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
