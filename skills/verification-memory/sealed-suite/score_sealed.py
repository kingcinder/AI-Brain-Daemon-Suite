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
# Higher is better. Fail closed (exit 2, eval failure upstream) on ANY
# defect: missing/malformed items or outputs, duplicate ids, split not
# in {dev,test}, incomplete/extra coverage, bool/NaN/Inf/positive
# logprob_sum, non-positive or non-int token_count, or items that do
# not match suite-manifest.json (count, split counts, sha256).
import hashlib, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SUITE = os.path.join(HERE, "items.jsonl")
MANIFEST = os.path.join(HERE, "suite-manifest.json")


def fail(msg):
    print(f"score_sealed: EVAL FAILURE {msg}", file=sys.stderr)
    sys.exit(2)


def load_jsonl(path, what):
    rows = []
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        fail(f"cannot read {what} {path}: {e}")
    try:
        text = raw.decode("utf-8", "strict")
    except UnicodeDecodeError:
        fail(f"{what}: not valid UTF-8")
    for lineno, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            fail(f"{what} line {lineno}: malformed JSON")
        if not isinstance(row, dict):
            fail(f"{what} line {lineno}: record is not an object")
        rows.append(row)
    return rows, raw



def main():
    artifact = os.environ.get("WOMB_ARTIFACT") or ""
    outputs_path = os.path.join(artifact, "sealed_outputs.jsonl")
    if not artifact or not os.path.isfile(outputs_path):
        fail(f"no sealed_outputs.jsonl under WOMB_ARTIFACT={artifact!r}")
    if not os.path.isfile(SUITE):
        fail(f"sealed items missing: {SUITE} (custody defect, not a score)")

    item_rows, items_raw = load_jsonl(SUITE, "items.jsonl")
    items = {}
    split_counts = {"dev": 0, "test": 0}
    for row in item_rows:
        pid, split = row.get("passage_id"), row.get("split")
        if not isinstance(pid, str) or not pid:
            fail(f"item with bad passage_id {pid!r}")
        if split not in split_counts:
            fail(f"item {pid}: split {split!r} not in dev/test")
        if pid in items:
            fail(f"duplicate item passage_id {pid}")
        items[pid] = split
        split_counts[split] += 1
    if not items:
        fail("items.jsonl is empty")

    # Bind items to the manifest: count, split counts, sha256 (P5-16).
    try:
        with open(MANIFEST, encoding="utf-8") as f:
            manifest = json.load(f)
    except (OSError, ValueError) as e:
        fail(f"cannot read suite-manifest.json: {e}")
    if manifest.get("item_count") != len(items):
        fail(f"item count {len(items)} != manifest {manifest.get('item_count')}")
    if manifest.get("splits") != split_counts:
        fail(f"split counts {split_counts} != manifest {manifest.get('splits')}")
    digest = hashlib.sha256(items_raw).hexdigest()
    if manifest.get("items_sha256") != digest:
        fail("items.jsonl sha256 does not match suite-manifest.json")

    output_rows, _ = load_jsonl(outputs_path, "sealed_outputs.jsonl")
    seen = {}
    for rec in output_rows:
        pid = rec.get("passage_id")
        if not isinstance(pid, str) or not pid:
            fail(f"output with bad passage_id {pid!r}")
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
        if isinstance(lp, bool) or not isinstance(lp, (int, float)) \
                or not math.isfinite(lp) or lp > 0:
            fail(f"bad logprob_sum for passage {pid}: {lp!r}")
        if isinstance(tc, bool) or not isinstance(tc, int) or tc <= 0:
            fail(f"bad token_count for passage {pid}: {tc!r}")
        for key in ("all", items[pid]):
            totals[key][0] += float(lp)
            totals[key][1] += tc

    def mean(pair):
        return pair[0] / pair[1] if pair[1] else None

    result = {"score": mean(totals["all"]),
              "protected_subscores": {"dev": mean(totals["dev"]),
                                      "test": mean(totals["test"])},
              "per_organ_scores": {}}
    if result["score"] is None or not math.isfinite(result["score"]):
        fail("no tokens scored")
    print(json.dumps(result, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
