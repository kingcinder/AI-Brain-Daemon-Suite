"""Independent read-only verifier. Does not import ledger builder code."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import random
import re
import sys
import time
from typing import Any

from .locking import whole_run_lock

ZERO = "0" * 64


def _quote(text: str) -> str:
    chars = ['"']
    for c in text:
        n = ord(c)
        if c == '"':
            chars.append('\\"')
        elif c == "\\":
            chars.append("\\\\")
        elif n < 32:
            chars.append("\\u%04x" % n)
        elif 0xD800 <= n <= 0xDFFF:
            raise ValueError("invalid Unicode surrogate")
        else:
            chars.append(c)
    chars.append('"')
    return "".join(chars)


def _json(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        raise ValueError("float in canonical data")
    if isinstance(value, str):
        return _quote(value)
    if isinstance(value, list):
        return "[" + ",".join(_json(x) for x in value) + "]"
    if isinstance(value, dict):
        return "{" + ",".join(_quote(k) + ":" + _json(value[k])
                                for k in sorted(value)) + "}"
    raise ValueError("unsupported value in canonical data")


def _digest(row: dict[str, Any], hash_key: str, prev_key: str) -> str:
    prev = row.get(prev_key)
    if not isinstance(prev, str) or not re.fullmatch("[0-9a-f]{64}", prev):
        raise ValueError(f"invalid {prev_key}")
    payload = {k: v for k, v in row.items() if k != hash_key}
    return hashlib.sha256(bytes.fromhex(prev) + _json(payload).encode("utf-8")).hexdigest()


def _walk_chain(path: pathlib.Path, *, hash_key: str, prev_key: str,
                seq_key: str | None = None) -> tuple[int, str, list[str]]:
    if not path.exists():
        return 0, ZERO, [f"{path.name}: missing"]
    prev, expected_seq, count = ZERO, 1, 0
    failures: list[str] = []
    with path.open("rb") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.endswith(b"\n"):
                failures.append(f"{path.name}:{line_no}: missing framing newline")
                break
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError("line is not an object")
                canonical = _json(row).encode("utf-8") + b"\n"
                if canonical != line:
                    failures.append(f"{path.name}:{line_no}: noncanonical bytes")
                    break
                if seq_key:
                    if row.get(seq_key) != expected_seq:
                        failures.append(f"{path.name}:{line_no}: expected {seq_key} {expected_seq}, found {row.get(seq_key)}")
                        break
                    expected_seq += 1
                    field_error = _ledger_record_error(row)
                    if field_error:
                        failures.append(f"ledger:{line_no}: {field_error}")
                        break
                else:
                    field_error = _gap_record_error(row)
                    if field_error:
                        failures.append(f"gaps:{line_no}: {field_error}")
                        break
                if row.get(prev_key) != prev:
                    failures.append(f"{path.name}:{line_no}: previous hash mismatch")
                    break
                actual = _digest(row, hash_key, prev_key)
                if row.get(hash_key) != actual:
                    failures.append(f"{path.name}:{line_no}: {hash_key} mismatch")
                    break
                prev = actual
                count += 1
            except (ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                failures.append(f"{path.name}:{line_no}: {exc}")
                break
    return count, prev, failures


def _ledger_record_error(row: dict[str, Any]) -> str | None:
    required = {"v", "seq", "ts_utc", "ts_local", "ts_precision", "ts_flags", "chat_id",
                "chat_kind", "stream_lane", "transcript_surface", "speaker", "speaker_raw",
                "text", "text_sha256", "fidelity", "urgency", "sources", "prev_hash", "hash"}
    missing = sorted(required - row.keys())
    if missing:
        return "missing required fields: " + ",".join(missing)
    if type(row.get("v")) is not int or row["v"] != 1 or row.get("chat_kind") not in {"main", "side", "voice", "external"}:
        return "unsupported schema or chat_kind"
    # Canonical cody/atlas plus explicit historical dither (Cody's old
    # handle) and juno (predecessor agent, distinct from Atlas).
    # Duplicated here on purpose: the verifier imports no ledger code.
    if row.get("speaker") not in {"cody", "atlas", "dither", "juno", "worker", "system"}:
        return "invalid speaker"
    if row.get("fidelity") not in {"verbatim", "transcript", "paraphrase"}:
        return "invalid fidelity"
    if not isinstance(row.get("text"), str) or not isinstance(row.get("sources"), list) or not row["sources"]:
        return "invalid text or empty sources[]"
    if hashlib.sha256(row["text"].encode("utf-8")).hexdigest() != row.get("text_sha256"):
        return "text_sha256 mismatch"
    if row.get("sensitive") is not None and not isinstance(row.get("sensitive"), bool):
        return "sensitive marker must be boolean"
    for source in row["sources"]:
        if not isinstance(source, dict) or source.get("source") not in {
            "runtime_db", "wiresweep", "corpus", "sidechat", "voice_ingress",
            "legacy_store", "daily_file", "memory_md", "journal", "manifest"}:
            return "invalid provenance source"
        if hashlib.sha256(row["text"].encode("utf-8")).hexdigest() != source.get("source_text_sha256"):
            return "provenance text hash differs from record text"
    try:
        stamp = dt.datetime.fromisoformat(row["ts_utc"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            return "ts_utc has no timezone"
    except ValueError:
        return "invalid ts_utc"
    return None


def _gap_record_error(row: dict[str, Any]) -> str | None:
    required = {"v", "gap_id", "kind", "chat_id", "chat_kind", "bounds", "expected_count",
                "reason", "evidence_locator", "linked_seqs", "discovered_by", "discovered_at",
                "status", "filled_by", "prev_gap_hash", "gap_hash"}
    missing = sorted(required - row.keys())
    if missing:
        return "missing required fields: " + ",".join(missing)
    if type(row.get("v")) is not int or row["v"] != 1 or row.get("kind") not in {
        "missing_turn", "missing_span", "aggregate_skip", "withheld_body", "unretrievable_final",
        "text_conflict", "ts_conflict", "paraphrase_only_period", "source_absent", "rowless_candidate"}:
        return "unsupported gap schema or kind"
    if row.get("status") not in {"open", "partially_filled", "filled"}:
        return "invalid gap status"
    bounds = row.get("bounds")
    if not isinstance(bounds, dict) or not any(bounds.get(key) is not None for key in ("ts_from", "ts_to", "eseq_from", "eseq_to")) and not bounds.get("msg_ids"):
        return "gap has no non-empty bound"
    if not row.get("reason") or not row.get("evidence_locator"):
        return "gap lacks reason or evidence locator"
    return None


def _verify_manifests(root: pathlib.Path, expected_head: str,
                      ledger_count: int = 0,
                      hash_by_seq: dict[int, str] | None = None) -> list[str]:
    """Reconcile manifest index <-> manifest files <-> ledger (MW-03).

    An empty/missing index over a non-empty ledger is a failure, every
    batch-*.json on disk must be indexed, and each manifest's batch_id,
    seq_range, hash_range, and appended count must agree with its index
    row and with the ledger rows it claims. Seq ranges together must
    cover the ledger exactly once.
    """
    directory = root / "manifests"
    index = directory / "INDEX.jsonl"
    hash_by_seq = hash_by_seq or {}
    manifest_files = {path.name[len("batch-"):-len(".json")]
                      for path in directory.glob("batch-*.json")} \
        if directory.exists() else set()
    if not index.exists():
        if ledger_count or manifest_files:
            return ["manifest index missing"]
        return []
    errors: list[str] = []
    indexed: list[dict[str, Any]] = []
    seen: set[str] = set()
    covered: dict[int, str] = {}
    with index.open("rb") as source:
        for line_no, line in enumerate(source, 1):
            try:
                row = json.loads(line)
                if not isinstance(row, dict) \
                        or _json(row).encode("utf-8") + b"\n" != line:
                    raise ValueError("noncanonical index line")
                batch_id = row.get("batch_id")
                if not isinstance(batch_id, str) or not re.fullmatch(
                        r"b\d{8}T\d{6}Z-[a-z_]+-\d{3}", batch_id):
                    raise ValueError(f"invalid batch_id in index: {batch_id!r}")
                if batch_id in seen:
                    raise ValueError("duplicate batch id")
                seen.add(batch_id)
                manifest_path = directory / f"batch-{batch_id}.json"
                data = manifest_path.read_bytes()
                manifest = json.loads(data)
                if _json(manifest).encode("utf-8") != data:
                    raise ValueError("manifest bytes are not canonical")
                if hashlib.sha256(data).hexdigest() != row.get("manifest_sha256"):
                    raise ValueError("manifest sha256 mismatch")
                if manifest.get("batch_id") != batch_id:
                    raise ValueError("manifest batch_id differs from index row")
                counts = manifest["input_counts"]
                output = manifest["output_counts"]
                accounted = output["appended"] + output["merged_into_existing"] \
                    + output["text_conflicts"]
                if counts["turns_extracted"] != accounted:
                    raise ValueError("turn extraction arithmetic mismatch")
                if min(output["appended"], output["merged_into_existing"],
                       output["text_conflicts"]) < 0:
                    raise ValueError("negative output count")
                hash_range = manifest.get("hash_range") or {}
                if hash_range.get("head_hash_after") != row.get("head_hash_after"):
                    raise ValueError("index head_hash_after differs from manifest")
                rows_appended = output["appended"] + output["text_conflicts"]
                if row.get("appended") != rows_appended:
                    raise ValueError("index appended differs from manifest")
                seq_range = manifest.get("seq_range")
                if seq_range is None:
                    if rows_appended:
                        raise ValueError("manifest appended rows but has no seq_range")
                    if hash_range.get("prev_hash_before") != hash_range.get("head_hash_after"):
                        raise ValueError("empty batch hash_range prev != head")
                else:
                    first, last = seq_range.get("first"), seq_range.get("last")
                    if not isinstance(first, int) or isinstance(first, bool) \
                            or not isinstance(last, int) or isinstance(last, bool) \
                            or first < 1 or last < first or last > ledger_count:
                        raise ValueError(f"seq_range {seq_range!r} outside ledger "
                                         f"of {ledger_count}")
                    if last - first + 1 != rows_appended:
                        raise ValueError("seq_range length differs from appended count")
                    if hash_by_seq.get(last) != hash_range.get("head_hash_after"):
                        raise ValueError("manifest head_hash_after differs from ledger")
                    expected_prev = ZERO if first == 1 else hash_by_seq.get(first - 1)
                    if expected_prev != hash_range.get("prev_hash_before"):
                        raise ValueError("manifest prev_hash_before differs from ledger")
                    for seq in range(first, last + 1):
                        if seq in covered:
                            raise ValueError(f"seq {seq} claimed by two manifests")
                        covered[seq] = batch_id
                indexed.append(row)
            except Exception as exc:
                errors.append(f"manifests/INDEX.jsonl:{line_no}: {exc}")
    if ledger_count and not indexed:
        errors.append("manifest index empty over non-empty ledger")
    for batch_id in sorted(manifest_files - seen):
        errors.append(f"manifest not in index: batch-{batch_id}.json")
    if ledger_count and not errors:
        missing = [seq for seq in range(1, ledger_count + 1) if seq not in covered]
        if missing:
            errors.append(f"manifests do not cover ledger seqs: {missing[:10]}")
    if indexed and indexed[-1].get("head_hash_after") != expected_head:
        errors.append("latest manifest head differs from ledger head")
    return errors


def _source_text(row: dict[str, Any], source: str) -> tuple[str, str | None, str | None]:
    if source == "corpus":
        message = row.get("message") or {}
        body = message.get("content")
        return body if isinstance(body, str) else "", message.get("role"), row.get("timestamp")
    if source in {"wiresweep", "legacy_store"}:
        item = row.get("message", row) if source == "legacy_store" else row
        role = item.get("role")
        content = item.get("content", item.get("text"))
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):
            text = "".join(part.get("text", "") for part in content
                           if isinstance(part, dict) and part.get("type") == "text")
        else:
            text = ""
        return text, role, row.get("timestamp", item.get("timestamp", item.get("ts")))
    return "", None, None


def _fidelity_sample(ledger: pathlib.Path, sample_size: int) -> dict[str, Any]:
    total = 0
    with ledger.open(encoding="utf-8") as stream:
        for _ in stream:
            total += 1
    if sample_size <= 0:
        return {"status": "UNMEASURED", "sampled": 0, "required": sample_size,
                "requested": sample_size, "ledger_total": total, "defects": []}
    # Proportional threshold: a well smaller than the requested sample is
    # sampled exhaustively, so a valid chain can PASS below sample_size
    # records (including an empty, otherwise-valid well at 0/0) instead of
    # failing forever for not yet having grown to sample_size.
    required = min(sample_size, total)
    if not total:
        return {"status": "PASS", "sampled": 0, "required": 0,
                "requested": sample_size, "ledger_total": 0, "defects": [],
                "probes": []}
    chosen = set(random.Random(20261208).sample(range(1, total + 1), required))
    sample = []
    with ledger.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row.get("seq") in chosen:
                sample.append(row)
    wanted: dict[tuple[str, str], set[int]] = {}
    for record in sample:
        for provenance in record["sources"]:
            locator = provenance["source_locator"]
            try:
                if provenance["source"] in {"legacy_store", "corpus"}:
                    if "#/line/" in locator:
                        path, line_text = locator.split("#/line/", 1)
                        wanted.setdefault((path, provenance["source"]), set()).add(int(line_text))
                    elif ":" in locator:
                        path, line_text = locator.rsplit(":", 1)
                        wanted.setdefault((path, provenance["source"]), set()).add(int(line_text))
                elif provenance["source"] == "wiresweep" and "#/" in locator:
                    path, pointer = locator.split("#/", 1)
                    wanted.setdefault((path, provenance["source"]), set())
            except (ValueError, TypeError, AttributeError):
                continue
    fetched: dict[tuple[str, str, int], tuple[str, str | None, str | None]] = {}
    # An unavailable/unparseable source is a fidelity defect (FAIL below),
    # never a verifier crash: exhaustive sampling of a small well must not
    # turn a moved source file into an exception instead of a report.
    for (name, source), line_numbers in wanted.items():
        try:
            with pathlib.Path(name).open(encoding="utf-8") as stream:
                for number, line in enumerate(stream, 1):
                    if number in line_numbers:
                        fetched[(name, source, number)] = _source_text(json.loads(line), source)
        except (OSError, ValueError, TypeError, AttributeError):
            continue
    for record in sample:
        for provenance in record["sources"]:
            if provenance["source"] == "wiresweep":
                try:
                    path_text, pointer = provenance["source_locator"].split("#/", 1)
                    parts = pointer.split("/")
                    doc = json.loads(pathlib.Path(path_text).read_text(encoding="utf-8"))
                    if isinstance(doc, list):
                        item = doc[int(parts[0])]
                    else:
                        item = doc.get(parts[0], [])[int(parts[1])]
                    fetched[(path_text, "wiresweep", record["seq"])] = _source_text(item, "wiresweep")
                except (OSError, ValueError, TypeError, AttributeError, IndexError, KeyError):
                    continue
    defects = []
    checked = 0
    for record in sample:
        if not record["sources"]:
            continue
        provenance = record["sources"][0]
        source = provenance["source"]
        locator = provenance["source_locator"]
        expected_fidelity = "verbatim" if source == "legacy_store" else "transcript" if source in {"corpus", "wiresweep"} else record["fidelity"]
        if record.get("fidelity") != expected_fidelity:
            defects.append({"seq": record["seq"], "source_locator": locator, "issue": "fidelity/source class mismatch"})
        try:
            if source == "wiresweep":
                observed = fetched.get((locator.split("#/", 1)[0], source, record["seq"]))
            elif source in {"legacy_store", "corpus"}:
                if "#/line/" in locator:
                    path, number = locator.split("#/line/", 1); number = int(number)
                else:
                    path, number = locator.rsplit(":", 1); number = int(number)
                observed = fetched.get((path, source, number))
            elif source in {"memory_md", "daily_file", "journal"}:
                # Paraphrase preload: locator is <path>#chunk/<n>, text is
                # "[<relpath>]\n<chunk>". Verify every chunk paragraph is
                # present verbatim in the source file.
                path = locator.split("#chunk/", 1)[0]
                body = record["text"].split("\n", 1)[1] if "\n" in record["text"] else record["text"]
                file_text = pathlib.Path(path).read_text(encoding="utf-8")
                paras = [p.strip() for p in body.split("\n\n") if p.strip()]
                ok = bool(paras) and all(
                    p in file_text or p.split("\n", 1)[-1].strip() in file_text
                    for p in paras)
                observed = (record["text"] if ok else "", record.get("speaker_raw"), None)
            else:
                observed = None
        except (ValueError, TypeError, AttributeError, OSError):
            observed = None
        if source not in {"wiresweep", "legacy_store", "corpus", "memory_md", "daily_file", "journal"}:
            defects.append({"seq": record["seq"], "source": source, "issue": "sample parser unavailable"})
            continue
        checked += 1
        if observed is None or observed[0] != record["text"]:
            defects.append({"seq": record["seq"], "source_locator": locator, "issue": "byte-exact text mismatch or source unavailable"})
        elif observed[1] != record.get("speaker_raw"):
            defects.append({"seq": record["seq"], "source_locator": locator, "issue": "source speaker mismatch"})
        elif observed[2] is not None and provenance.get("source_ts_raw") != observed[2]:
            defects.append({"seq": record["seq"], "source_locator": locator, "issue": "source timestamp mismatch"})
    enough = len(sample) == required and checked == len(sample)
    return {"status": "PASS" if enough and not defects else "FAIL",
            "sampled": checked, "required": required, "requested": sample_size,
            "ledger_total": total, "seed": 20261208,
            "defects": defects, "probes": [
                {"seq": row["seq"], "source": row["sources"][0]["source"],
                 "source_locator": row["sources"][0]["source_locator"]} for row in sample]}


def verify(root: pathlib.Path, anchor_log: pathlib.Path | None = None,
           sample_size: int = 100) -> dict[str, Any]:
    started = time.monotonic()
    ledger = root / "ledger.jsonl"
    gaps = root / "gaps.jsonl"
    count, head, failures = _walk_chain(ledger, hash_key="hash", prev_key="prev_hash", seq_key="seq")
    gap_count, gap_head, gap_failures = _walk_chain(gaps, hash_key="gap_hash",
                                                   prev_key="prev_gap_hash")
    failures.extend(gap_failures)
    hash_by_seq: dict[int, str] = {}
    if ledger.exists():
        try:
            with ledger.open("rb") as stream:
                for line in stream:
                    row = json.loads(line)
                    if isinstance(row, dict) and isinstance(row.get("seq"), int):
                        hash_by_seq[row["seq"]] = row.get("hash")
        except (ValueError, UnicodeDecodeError):
            hash_by_seq = {}
    failures.extend(_verify_manifests(root, head, count, hash_by_seq))
    fidelity = _fidelity_sample(ledger, sample_size) if ledger.exists() and sample_size else {
        "status": "UNMEASURED", "sampled": 0, "required": sample_size, "defects": []}
    if sample_size > 0 and fidelity["status"] != "PASS":
        failures.append("fidelity sample failed or could not be reproduced")
    result: dict[str, Any] = {"run_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                              "ledger_count": count, "head_hash": head,
                              "gap_count": gap_count, "gap_head_hash": gap_head,
                              "fidelity_sample": fidelity,
                              "failures": failures, "status": "FAIL" if failures else "PASS"}
    if anchor_log and anchor_log.exists():
        try:
            with anchor_log.open("rb") as stream:
                anchors = [json.loads(line) for line in stream if line.strip()]
            anchor_prev, previous_seq = ZERO, 0
            for anchor in anchors:
                if anchor.get("prev_anchor_hash") != anchor_prev or anchor.get("anchor_hash") != _anchor_digest(anchor):
                    failures.append("external anchor log hash chain mismatch")
                    break
                seq = anchor["head_seq"]
                if seq < previous_seq:
                    failures.append("external anchor sequence regressed")
                    break
                if seq > count:
                    failures.append(f"external anchor head {seq} exceeds current head {count}")
                    break
                if seq == count and anchor["head_hash"] != head:
                    failures.append("external anchor head hash differs from current ledger head")
                    break
                if seq < count:
                    historical = _hash_at(ledger, seq)
                    if historical != anchor["head_hash"]:
                        failures.append(f"historical external anchor mismatch at seq {seq}")
                        break
                anchor_prev, previous_seq = anchor["anchor_hash"], seq
            result["status"] = "FAIL" if failures else "PASS"
            result["failures"] = failures
            result["anchor_count"] = len(anchors)
        except Exception as exc:
            failures.append(f"external anchor unreadable: {exc}")
            result["status"] = "FAIL"
            result["failures"] = failures
    result["duration_seconds"] = round(time.monotonic() - started, 3)
    return result


def _hash_at(path: pathlib.Path, seq: int) -> str | None:
    with path.open("rb") as stream:
        for line in stream:
            row = json.loads(line)
            if row.get("seq") == seq:
                return row.get("hash")
    return None


def _anchor_digest(row: dict[str, Any]) -> str:
    body = {key: value for key, value in row.items() if key != "anchor_hash"}
    previous = row.get("prev_anchor_hash")
    if not isinstance(previous, str) or not re.fullmatch("[0-9a-f]{64}", previous):
        raise ValueError("invalid previous anchor hash")
    return hashlib.sha256(bytes.fromhex(previous) + _json(body).encode("utf-8")).hexdigest()


def main() -> int:
    if "--help" in sys.argv[1:]:
        print("usage: well-verify [--help]")
        print("Run the independent memory-well chain and fidelity verification.")
        return 0
    root = pathlib.Path(os.environ.get("WELL_HOME", "/home/hatch/workspace/memory-well"))
    state = pathlib.Path(os.environ.get("WELL_STATE", root / "state"))
    # Keep the snapshot, anchor append, and status publication under the same
    # lock as ingestion/reindexing. Contention is a deferred check, not proof
    # of corruption and must not overwrite the previous verification status.
    try:
        with whole_run_lock(root):
            return _verify_and_publish(root, state)
    except RuntimeError as exc:
        if str(exc) != "another memory-well ingest/reindex/verify holds ledger.lock":
            raise
        print("Memory Well verification deferred: ledger lock busy", file=sys.stderr)
        return 3


def _verify_and_publish(root: pathlib.Path, state: pathlib.Path) -> int:
    result = verify(root, state / "anchors.jsonl")
    report_dir = state / "verification" / "runs"
    report_dir.mkdir(parents=True, exist_ok=True)
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    report_path = report_dir / f"{run_id}.json"
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    if result["status"] == "PASS":
        state.mkdir(parents=True, exist_ok=True)
        anchor_path = state / "anchors.jsonl"
        previous_anchor_hash = ZERO
        if anchor_path.exists():
            with anchor_path.open("rb") as source:
                for line in source:
                    if line.strip():
                        previous_anchor_hash = json.loads(line)["anchor_hash"]
        anchor = {"run_id": run_id, "head_seq": result["ledger_count"],
                  "head_hash": result["head_hash"], "gap_head_hash": result["gap_head_hash"],
                  "anchored_at": result["run_at"], "prev_anchor_hash": previous_anchor_hash}
        anchor["anchor_hash"] = _anchor_digest(anchor)
        with anchor_path.open("ab") as stream:
            stream.write(json.dumps(anchor, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        status = {"last_run_id": run_id, "last_mode": "full", "last_status": "PASS",
                  "last_full_status": "PASS", "last_full_at": result["run_at"],
                  "verified_head_seq": result["ledger_count"],
                  "verified_head_hash": result["head_hash"], "failure_signature": None,
                  "failure_since": None}
        tmp_status = state / "status.json.tmp"
        tmp_status.write_text(json.dumps(status, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp_status, state / "status.json")
        return 0
    status = {"last_run_id": run_id, "last_mode": "full", "last_status": "FAIL",
              "last_full_status": "FAIL", "last_full_at": result["run_at"],
              "verified_head_seq": result["ledger_count"],
              "verified_head_hash": result["head_hash"],
              "failure_signature": hashlib.sha256("\n".join(result["failures"]).encode()).hexdigest(),
              "failure_since": result["run_at"]}
    tmp_status = state / "status.json.tmp"
    tmp_status.write_text(json.dumps(status, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp_status, state / "status.json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
