#!/usr/bin/env python3
# score_sealed.py — the sealed suite's scoring invocation (suite v1).
# Custody: verification organ (skills/verification-memory/sealed-suite/).
# Run ONLY by the birth procedure, via the invocation recorded in a
# gestation's baseline_eval and replayed mechanically by
# skills/womb-memory/scripts/sealed-eval-run.sh ("same way" rule).
#
# Contract (what sealed-eval-run.sh supplies):
#   env WOMB_ARTIFACT  — directory holding sealed_outputs.jsonl, the
#     evaluated artifact's inference pass over this suite, one record
#     per item: {"passage_id", "logprob_sum", "token_count"}.
#     Producing that file is the birth procedure's side of the wall:
#     it is the only sanctioned reader of items.jsonl at scoring time.
#   env WOMB_GESTATION_ID, WOMB_BIRTH_RECORD — context, unused here.
#   cwd — the memory directory (unused; paths below are absolute).
# Output: exactly one JSON line on stdout:
#   {"score": <mean per-token log-likelihood over all items>,
#    "protected_subscores": {"dev": ..., "test": ...},
#    "per_organ_scores": {}}
# Higher is better. Fail closed: incomplete/extra coverage, missing
# file, or non-positive token counts exit 2 (eval failure upstream).
import json, os, sys

SUITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "items.jsonl")


def fail(msg):
    print(f"score_sealed: EVAL FAILURE {msg}", file=sys.stderr)
    sys.exit(2)


def main():
    artifact = os.environ.get("WOMB_ARTIFACT") or ""
    outputs_path = os.path.join(artifact, "sealed_outputs.jsonl")
    if not artifact or not os.path.isfile(outputs_path):
        fail(f"no sealed_outputs.jsonl under WOMB_ARTIFACT={artifact!r}")

    items = {}
    with open(SUITE) as f:
        for line in f:
            line = line.strip()
            if line:
                row = json.loads(line)
                items[row["passage_id"]] = row["split"]

    seen = {}
    with open(outputs_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            pid = rec.get("passage_id")
            if pid in seen:
                fail(f"duplicate output for passage {pid}")
            seen[pid] = rec

    missing = set(items) - set(seen)
    extra = set(seen) - set(items)
    if missing:
        fail(f"outputs missing {len(missing)} suite items")
    if extra:
        fail(f"outputs cover {len(extra)} non-suite passages")

    totals = {"all": [0.0, 0], "dev": [0.0, 0], "test": [0.0, 0]}
    for pid, rec in seen.items():
        lp, tc = rec.get("logprob_sum"), rec.get("token_count")
        if not isinstance(lp, (int, float)) or not isinstance(tc, int) or tc <= 0:
            fail(f"bad logprob/token_count for passage {pid}")
        for key in ("all", items[pid]):
            totals[key][0] += float(lp)
            totals[key][1] += tc

    def mean(pair):
        return pair[0] / pair[1] if pair[1] else None

    result = {"score": mean(totals["all"]),
              "protected_subscores": {"dev": mean(totals["dev"]),
                                      "test": mean(totals["test"])},
              "per_organ_scores": {}}
    if result["score"] is None:
        fail("no tokens scored")
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
