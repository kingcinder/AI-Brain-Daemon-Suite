"""Recount local passage, proposal, and review vintages and stage train-only lots."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from womb_lots import write_lot

PASSAGES = "data/passages.jsonl"
PROPOSALS = "runs/proposals/normalized/gpt6-interactive-unreviewed-candidates-v50.jsonl"
PENDING = "data/train_pending_review.jsonl"


def file_rows(root, name):
    with (root / name).open(encoding="utf-8-sig") as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


def count_report(path, splits, expected):
    with path.open("rb") as source:
        sha256 = hashlib.file_digest(source, "sha256").hexdigest()
    actual = sum(splits.values())
    comparison = "MATCH" if actual == expected else "SHORTFALL" if actual < expected else "OVERCOUNT"
    return {"file": str(path), "sha256": sha256, "split_counts": dict(splits),
            "expected_rows": expected, "extracted_rows": actual, "recount": comparison}


def stage(root, store):
    root = Path(root)
    passage_rows = {}
    splits = Counter()
    for passage in file_rows(root, PASSAGES):
        splits[passage["split"]] += 1
        if passage["split"] == "train":
            passage_id = passage["passage_id"]
            if passage_id in passage_rows:
                raise ValueError(f"duplicate_train_passage:{passage_id}")
            passage_rows[passage_id] = passage
    inputs = {"passages": count_report(root / PASSAGES, splits, 50000)}
    lots = {}

    def make_row(item, passage, name, tag):
        tier = item.get("trust_tier") or passage["trust_tier"]
        if tier != "unreviewed_candidate":
            raise ValueError(f"unexpected_source_tier:{tier}")
        return {"row_id": item.get("record_id") or passage["passage_id"],
                "source": f"local:wa-appellate-rhetorical-role-v1/{name}",
                "validator": "unreviewed:source-record", "tier": tier, "text": passage["text"],
                "payload": {"passage_id": passage["passage_id"], "source_id": passage["source_id"],
                            "source_family_id": passage["source_family_id"], "split": "train",
                            "review_status": item.get("review_status") or tag,
                            "proposal": item.get("proposal")}}

    lots["passages"] = write_lot(store, (make_row(p, p, PASSAGES, "unlabelled") for p in passage_rows.values()),
                                 source=PASSAGES, revision=inputs["passages"]["sha256"],
                                 contract="staged-local-passages", expected=len(passage_rows))
    for key, name, expected, tag in (
        ("proposals", PROPOSALS, 2202, "unreviewed_proposal"),
        ("pending_review", PENDING, 39786, "awaiting_independent_human_annotation"),
    ):
        splits = Counter()
        rows = []
        unmatched = 0
        for item in file_rows(root, name):
            split = item["split"]
            splits[split] += 1
            if split != "train":
                continue
            passage = passage_rows.get(item["passage_id"])
            if (passage is None or item["source_family_id"] != passage["source_family_id"]
                    or ("text_sha256" in item and item["text_sha256"] != passage["text_sha256"])):
                unmatched += 1
                continue
            rows.append(make_row(item, passage, name, tag))
        inputs[key] = count_report(root / name, splits, expected)
        inputs[key]["unmatched_train_rows"] = unmatched
        lots[key] = write_lot(store, rows, source=name,
                              revision=inputs[key]["sha256"], contract=f"staged-local-{key}", expected=expected)
    return {"inputs": inputs, "lots": lots,
            "held_out_passages_not_copied": inputs["passages"]["extracted_rows"] - len(passage_rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--store", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = stage(args.dataset, args.store)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"womb-stage-local-feedstock: {exc}\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

