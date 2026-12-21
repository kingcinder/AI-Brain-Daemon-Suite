"""Mnemonic Membrane: interpreted recall and bounded dream audit planning."""
from __future__ import annotations
import argparse
import datetime as dt
import difflib
import hashlib
import json
import math
import os
import pathlib
import re
import tempfile

ORGANS = {"amygdala": .20, "vta": .12, "basal_ganglia": .10,
          "hippocampus": .18, "acc": .15, "pfc": .15, "insula": .16,
          "thalamus": .15, "social": .15, "cerebellum": .12,
          "claustrum": .15}
LOW, HIGH = .05, .35


def unit(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite numeric input")
    if not 0 <= value <= 1:
        raise ValueError("input outside [0,1]")
    return value


def gains(salience, relevance, arousal, repetitions):
    s, r, a = map(unit, (salience, relevance, arousal))
    if type(repetitions) is not int or repetitions < 0:
        raise ValueError("invalid repetitions")
    factor = (.7 + .3*s + .3*r + .2*a) / (1 + .1*math.log1p(repetitions))
    return {k: round(max(LOW, min(HIGH, v*factor)), 6) for k,v in ORGANS.items()}


def memories(workspace):
    path = workspace / "memory/index.json"
    rows = json.loads(path.read_text(encoding="utf-8"))["memories"]
    result = {}
    for row in rows:
        key, content = row["id"], row["content"]
        if not isinstance(key, str) or not key or not isinstance(content, str) or key in result:
            raise ValueError("invalid or duplicate interpreted memory")
        result[key] = row
    return result


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def sync_directory(path):
    if os.name == "posix":
        fd = os.open(path, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         delete=False) as f:
            temp = pathlib.Path(f.name)
            json.dump(value, f, ensure_ascii=False, sort_keys=True, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
        sync_directory(path.parent)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def plan(workspace):
    rows = memories(workspace)
    path = workspace / "run/mnemonic-membrane-dream.json"
    previous = load(path, {"baseline": {}})
    baseline = previous["baseline"]
    # Compare with the first observed interpreted version, not with raw evidence.
    # Stable baseline catches accumulated drift across successive small changes.
    new_baseline = {key: baseline.get(key, row["content"]) for key,row in rows.items()}
    ranked = []
    for key, row in rows.items():
        if key not in baseline:
            continue
        old, current = baseline[key], row["content"]
        score = 1 - difflib.SequenceMatcher(None, old, current, autojunk=False).ratio()
        if score > 0:
            ranked.append({"memory_id": key, "drift": round(score, 9),
                           "interpretation_hash": digest(current)})
    ranked.sort(key=lambda x: (-x["drift"], x["memory_id"]))
    compared = sum(key in baseline for key in rows)
    # Ceiling gives small populations a chance to receive review.
    budget = math.ceil(compared / 20)
    selected = ranked[:budget]
    result = {"schema": 1, "mode": "dreaming", "metric": "textual_proxy",
              "planned_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "population": len(rows), "compared": compared,
              "changed": len(ranked), "budget": budget, "selected": selected,
              "baseline": new_baseline}
    atomic(path, result)
    return {k:v for k,v in result.items() if k != "baseline"}


def active_recall(workspace, organ, now):
    """Decaying recall-only metadata, never original experience or evidence."""
    if organ not in ("thalamus","claustrum"):
        raise ValueError("unknown metadata consumer")
    if not (workspace / ".mnemonic-membrane-enabled").is_file():
        return []
    result = []
    try:
        state = load(workspace/"run"/("mnemonic-"+organ+"-recall.json"),{})
        for row in state.get("recallResponses",[]):
            if row.get("origin") != "recall" or row.get("new_experience") is not False:
                continue
            age = (now-dt.datetime.fromisoformat(row["at"])).total_seconds()
            if 0 <= age < 3600:
                result.append({"memory_id":row["memory_id"],"label":row["label"],
                               "weight":unit(row["intensity"])*(1-age/3600)})
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return []
    return result


def recall(workspace, key, salience, relevance, arousal, repetitions):
    row = memories(workspace)[key]
    attention = sum(x["weight"] for x in active_recall(
        workspace,"thalamus",dt.datetime.now(dt.timezone.utc)) if x["memory_id"] == key)
    return {"origin": "recall", "memory_id": key, "interpretation": row["content"],
            "recall_attention":round(min(.35,attention),6),
            "gains": gains(salience, relevance, arousal, repetitions),
            "new_experience": False, "persisted": False}


def surface(workspace, root, key):
    # No archive I/O until the memory is selected in a fresh dream plan.
    import sys
    here = pathlib.Path(__file__).resolve()
    scripts = here.parents[2] / "memory-well/scripts"
    sys.path.insert(0, str(scripts))
    from memory_well.cli import _integrity_valid, _verification_gate
    from memory_well.canonical import record_hash, GENESIS
    from memory_well.locking import whole_run_lock
    p = load(workspace / "run/mnemonic-membrane-dream.json", {})
    candidate = next((x for x in p.get("selected", []) if x["memory_id"] == key), None)
    if candidate is None:
        return {"status": "not_selected"}
    stamp = dt.datetime.fromisoformat(p["planned_at"])
    if not 0 <= (dt.datetime.now(dt.timezone.utc)-stamp).total_seconds() <= 86400:
        return {"status": "plan_expired"}
    row = memories(workspace)[key]
    if candidate["interpretation_hash"] != digest(row["content"]):
        return {"status": "interpretation_changed"}
    refs = row.get("well_refs", [])
    wanted = {x["seq"]:x["hash"] for x in refs
              if isinstance(x, dict) and type(x.get("seq")) is int
              and x["seq"] > 0 and isinstance(x.get("hash"), str)
              and re.fullmatch("[0-9a-f]{64}", x["hash"])}
    if not wanted:
        return {"status": "no_source_reference"}
    if not (root / "ledger.jsonl").is_file():
        return {"status": "archive_unavailable"}
    evidence = []
    previous = GENESIS
    with whole_run_lock(root):
        if not _integrity_valid(root):
            return {"status": "archive_integrity_failed"}
        if not _verification_gate(root, max(wanted)):
            return {"status": "archive_verification_not_current"}
        with (root / "ledger.jsonl").open("rb") as f:
            for line in f:
                record = json.loads(line)
                seq = record["seq"]
                if (seq in wanted and record["hash"] == wanted[seq]
                        and record["prev_hash"] == previous
                        and record_hash(record) == record["hash"]
                        and not record.get("sensitive")
                        and record["fidelity"] == "verbatim"):
                    evidence.append({"seq":seq, "hash":record["hash"],
                                     "fidelity":"verbatim", "text":record["text"]})
                previous = record["hash"]
                if seq >= max(wanted):
                    break
    return {"status": "review_required" if evidence else "no_verified_verbatim",
            "origin": "dream_review", "memory_id": key,
            "interpretation": row["content"], "evidence": evidence,
            "persisted": False, "new_experience": False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=pathlib.Path, required=True)
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("plan")
    p = sub.add_parser("recall")
    p.add_argument("memory_id")
    for name in ("salience", "relevance", "arousal"):
        p.add_argument("--"+name, type=float, required=True)
    p.add_argument("--propose", metavar="CYCLE_ID", help="only emit a read-only response proposal")
    p.add_argument("--repetitions", type=int, required=True)
    p = sub.add_parser("surface")
    p.add_argument("memory_id")
    p.add_argument("--archive", type=pathlib.Path, required=True)
    args = parser.parse_args()
    if not (args.workspace / ".mnemonic-membrane-enabled").is_file():
        print(json.dumps({"status":"not_enabled"}))
        return 2
    try:
        if args.mode == "plan":
            result = plan(args.workspace)
        elif args.mode == "recall":
            result = recall(args.workspace, args.memory_id, args.salience,
                            args.relevance, args.arousal, args.repetitions)
            if args.propose is not None:
                from recall_proposal import propose
                result = propose(args.workspace, result, args.propose, args.salience, args.relevance, args.arousal)
        else:
            result = surface(args.workspace, args.archive, args.memory_id)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        print(json.dumps({"status":"deferred_or_invalid_evidence"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
