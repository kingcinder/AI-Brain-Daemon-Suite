"""Stage the public Courtroom Genie candidate verdicts as a counted feedstock lot."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import subprocess

from womb_lots import write_lot

SOURCE = "kingcinder/LLM-Finetuning-DATA"
EXPECTED = 1770
TIER = "ai_adjudicated_candidate_not_human_gold"


def _tracked_bytes(checkout, revision, relative_path):
    return subprocess.check_output(["git", "-C", str(checkout), "show", f"{revision}:{relative_path}"])


def extract(checkout, revision):
    names = subprocess.check_output(["git", "-C", str(checkout), "ls-tree", "-r", "--name-only",
                                     revision, "--", "relays/courtroom-genie"], text=True).splitlines()
    if not names:
        raise ValueError("candidate_feedstock_empty")
    passages = {}
    verdicts = {}
    invalid = []
    inputs = {}
    for name in names:
        payload = _tracked_bytes(checkout, revision, name)
        inputs[name] = hashlib.sha256(payload).hexdigest()
        if name.endswith(("combined.md", ".txt")):
            for line in payload.decode("utf-8-sig").splitlines():
                if not line.startswith('{"passage_id":'):
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    invalid.append({"path": name, "reason": "invalid_or_split_passage_line"})
                    continue
                if row["passage_id"] in passages and passages[row["passage_id"]][0] != row:
                    raise ValueError(f"candidate_feedstock_conflicting_passage:{row['passage_id']}")
                passages[row["passage_id"]] = (row, name)
        elif name.endswith("response.json"):
            try:
                document = json.loads(payload)
                candidates = document["verdicts"]
            except (ValueError, KeyError, TypeError) as exc:
                invalid.append({"path": name, "reason": f"invalid_response: {exc}"})
                continue
            for verdict in candidates:
                passage_id = verdict["passage_id"]
                if passage_id in verdicts:
                    raise ValueError(f"candidate_feedstock_duplicate_verdict:{passage_id}")
                verdicts[passage_id] = (verdict, name)
    rows = []
    reasons = collections.Counter()
    for passage_id, (verdict, response) in sorted(verdicts.items()):
        if passage_id not in passages:
            reasons["passage_text_missing"] += 1
            continue
        passage, passage_file = passages[passage_id]
        if passage.get("split") != "train" or verdict.get("source_id") != passage.get("source_id"):
            reasons["source_or_split_mismatch"] += 1
            continue
        rows.append({
            "row_id": passage_id,
            "source": f"github:{SOURCE}@{revision}/{passage_file}",
            "validator": "ChatGPT",
            "tier": TIER,
            "text": passage["passage_text"],
            "payload": {"annotation": verdict, "annotation_source": response,
                        "source_id": passage["source_id"], "source_family_id": passage["source_family_id"],
                        "qualification": "Candidate annotation only; not human-adjudicated gold/silver"},
        })
    report = {"revision": revision, "verdict_rows_parsed": len(verdicts),
              "passage_rows_parsed": len(passages), "verdicts_unmatched": dict(reasons),
              "input_errors": invalid, "input_sha256": inputs}
    return rows, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", required=True, type=Path)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--store", required=True, type=Path)
    parser.add_argument("--contract", required=True)
    args = parser.parse_args()
    try:
        revision = subprocess.check_output(
            ["git", "-C", str(args.checkout), "rev-parse", "--verify", f"{args.revision}^{{commit}}"],
            text=True).strip()
        rows, report = extract(args.checkout, revision)
        manifest = write_lot(args.store, rows, source=SOURCE, contract=args.contract,
                             expected=EXPECTED, revision=revision)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"womb-import-feedstock: {exc}\n")
    print(json.dumps({**report, "manifest": manifest}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

