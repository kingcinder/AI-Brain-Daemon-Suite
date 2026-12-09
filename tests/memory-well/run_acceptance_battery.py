#!/usr/bin/env python3
"""Metadata-only structural pass for the Memory Well acceptance battery.

This runner never emits or stores turn text. It checks read-only index/ledger
metadata for every defined probe. Answer correctness remains a separate
session-level acceptance check and is always reported BLOCKED here.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import sqlite3
import sys

STOP = {
    "about", "after", "are", "did", "does", "from", "have", "how", "is",
    "me", "was", "were", "what", "when", "where", "which", "who", "well",
    "the", "that", "this", "with", "would", "could", "should", "well",
}


def probes_from(path: pathlib.Path) -> list[dict]:
    probes: list[dict] = []
    current: dict | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^### P-(\d{2}) — (.+)$", line)
        if match:
            if current:
                probes.append(current)
            current = {"id": f"P-{match.group(1)}", "title": match.group(2), "question": ""}
        elif current and line.startswith("- **Q:**"):
            current["question"] = line.partition("- **Q:**")[2].strip().strip('"')
    if current:
        probes.append(current)
    if len(probes) != 44 or [p["id"] for p in probes] != [f"P-{n:02d}" for n in range(1, 45)]:
        raise ValueError(f"expected ordered P-01..P-44 definitions; found {len(probes)}")
    return probes


def terms_for(probe: dict) -> list[str]:
    # Use title/question words only; omit numeric tokens and never print text.
    words = re.findall(r"[A-Za-z][A-Za-z'-]{2,}", probe["title"] + " " + probe["question"])
    unique = []
    for word in words:
        token = word.casefold().strip("'-")
        if token and token not in STOP and token not in unique:
            unique.append(token)
    return unique[:10]


def run(root: pathlib.Path, battery: pathlib.Path) -> dict:
    ledger = root / "ledger.jsonl"
    index = root / "index.sqlite"
    rows: dict[int, str] = {}
    head_seq, head_hash = 0, "0" * 64
    with ledger.open("rb") as stream:
        for line in stream:
            row = json.loads(line)
            rows[int(row["seq"])] = row["hash"]
            head_seq, head_hash = int(row["seq"]), row["hash"]

    db = sqlite3.connect(f"file:{index.as_posix()}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
    index_count = int(db.execute("SELECT COUNT(*) FROM turns").fetchone()[0])
    meta = {row["key"]: row["value"] for row in db.execute("SELECT key,value FROM meta")}
    probes = probes_from(battery)
    results = []
    for probe in probes:
        terms = terms_for(probe)
        if not terms:
            hits = []
        else:
            match = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms)
            hits = db.execute(
                "SELECT t.seq,t.hash,t.fidelity,t.sensitive FROM turns_fts "
                "JOIN turns t ON t.seq=turns_fts.rowid WHERE turns_fts MATCH ? "
                "ORDER BY rank LIMIT 5", (match,)
            ).fetchall()
        valid = [int(hit["seq"]) in rows and rows[int(hit["seq"])] == hit["hash"] for hit in hits]
        evidence = [{
            "seq": int(hit["seq"]), "hash_prefix": hit["hash"][:12],
            "fidelity": hit["fidelity"], "sensitive": bool(hit["sensitive"]),
            "citation_chain_valid": ok,
        } for hit, ok in zip(hits, valid)]
        structural = "PASS" if hits and all(valid) else "FAIL"
        results.append({
            "probe_id": probe["id"], "structural_check": structural,
            "check": "title/question FTS retrieval metadata and ledger hash citation join",
            "observed_value": {"hit_count": len(hits), "hits": evidence},
            "answer_acceptance": "BLOCKED",
            "blocked_reason": "No authorized answer-returning session that avoids verbatim persistence; structural metadata cannot prove expected answer correctness.",
        })
    db.close()
    return {
        "runner": "metadata-only structural pass",
        "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "read_only": True,
        "ledger_records": len(rows), "ledger_head_seq": head_seq,
        "ledger_head_hash": head_hash,
        "index_records": index_count,
        "index_head_seq": int(meta.get("ledger_head_seq", "-1")),
        "index_head_hash": meta.get("ledger_head_hash"),
        "index_integrity_check": integrity,
        "index_counts_and_head_match": (
            integrity == "ok" and index_count == len(rows)
            and meta.get("record_count") == str(len(rows))
            and meta.get("ledger_head_seq") == str(head_seq)
            and meta.get("ledger_head_hash") == head_hash
        ),
        "probes_total": len(results),
        "structural_pass": sum(r["structural_check"] == "PASS" for r in results),
        "structural_fail": sum(r["structural_check"] == "FAIL" for r in results),
        "acceptance_pass": 0, "acceptance_fail": 0, "acceptance_blocked": len(results),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=pathlib.Path, required=True)
    parser.add_argument("--battery", type=pathlib.Path, required=True)
    parser.add_argument("--results", type=pathlib.Path, required=True)
    args = parser.parse_args()
    result = run(args.root, args.battery)
    args.results.parent.mkdir(parents=True, exist_ok=True)
    args.results.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "results"}, sort_keys=True))
    return 0 if result["index_counts_and_head_match"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
