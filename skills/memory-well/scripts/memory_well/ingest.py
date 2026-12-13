"""Read-only census and first backfill adapters for local source files."""
from __future__ import annotations

import datetime as dt
import glob
import hashlib
import json
import os
import pathlib
import re
from collections import Counter, defaultdict
from typing import Any
from zoneinfo import ZoneInfo

from .ledger import (LEGACY_ASSISTANT_SPEAKER, WellStore, canonical_speaker,
                     make_record, now_utc,
                     parse_timestamp, whole_run_lock)

HOME = pathlib.Path(os.environ.get("WELL_SOURCE_HOME", "/home/hatch"))
SESSION_ID = os.environ.get("WELL_SESSION_ID", "7948eb86-dabb-4588-b1a0-28f99aab5b02")
def _dual_path(env_name: str, new: pathlib.Path, legacy: pathlib.Path) -> pathlib.Path:
    # Explicit env wins; else prefer the current (atlas) path, falling back
    # to the pre-rename path only while that is where the data still lives.
    override = os.environ.get(env_name)
    if override:
        return pathlib.Path(override)
    if new.exists() or not legacy.exists():
        return new
    return legacy


_LEGACY = LEGACY_ASSISTANT_SPEAKER
SWEEP_DIR = _dual_path(
    "WELL_SWEEP_DIR",
    HOME / "workspace/goals/atlas-at-the-helm-integration-2/hidden_files",
    HOME / f"workspace/goals/{_LEGACY}-at-the-helm-integration-2/hidden_files")
CORPUS = _dual_path(
    "WELL_CORPUS",
    HOME / ".atlas-brain/workspace/transcripts/corpus/atlas-conversation.jsonl",
    HOME / f".{_LEGACY}-brain/workspace/transcripts/corpus/{_LEGACY}-conversation.jsonl")
SESSION = _dual_path(
    "WELL_SESSION",
    HOME / ".openclaw/agents/main/sessions/atlas-conversation.jsonl",
    HOME / f".openclaw/agents/main/sessions/{_LEGACY}-conversation.jsonl")


def _turn_text(message: dict[str, Any]) -> tuple[str, str | None]:
    body = message.get("content")
    if isinstance(body, str):
        return body, None
    if not isinstance(body, list):
        if isinstance(message.get("text"), str):
            return message["text"], None
        return "", "nontext"
    chunks = []
    nontext = []
    for item in body:
        if isinstance(item, dict) and item.get("type") == "text" and isinstance(item.get("text"), str):
            chunks.append(item["text"])
        elif isinstance(item, dict):
            nontext.append(str(item.get("type", "nontext")))
    if chunks:
        return "".join(chunks), ("multimodal:" + ",".join(nontext) if nontext else None)
    return "", "nontext:" + ",".join(nontext or ["unknown"])


def _speaker(role: Any) -> tuple[str, Any]:
    """Attribute a source role for NEW ingest: cody / atlas.

    Legacy labels in source data (dither and the predecessor assistant
    label) map to cody/atlas for new records, with the original preserved
    in speaker_raw. Records already in the ledger keep their legacy
    speaker and remain valid and searchable (ledger.SPEAKERS / cli speaker
    expansion map them on read; the stored hash covers the old label).
    """
    raw = role
    if raw in ("user", "human", "cody", "dither"):
        return "cody", raw
    if raw in ("assistant", "atlas", LEGACY_ASSISTANT_SPEAKER):
        return "atlas", raw
    if raw in ("worker", "subagent"):
        return "worker", raw
    return "system", raw


def repair_speaker_labels(root: pathlib.Path, seqs: set[int]) -> dict[str, Any]:
    """Repair proven raw-role labels and rebuild the ledger and manifest hashes."""
    import hashlib
    from .canonical import GENESIS, line_bytes, record_hash
    from .ledger import whole_run_lock

    store = WellStore(root)
    with whole_run_lock(root):
        anchors = root / "state" / "anchors.jsonl"
        if anchors.exists() and anchors.stat().st_size:
            raise RuntimeError("speaker repair refused: external anchors need an approved repair procedure")
        rows = list(store.records())
        by_seq = {row["seq"]: row for row in rows}
        if not seqs or seqs - by_seq.keys():
            raise ValueError("repair sequences must be non-empty and present in the ledger")
        previous = GENESIS
        for expected_seq, row in enumerate(rows, 1):
            if row.get("seq") != expected_seq or row.get("prev_hash") != previous \
                    or row.get("hash") != record_hash(row):
                raise ValueError(f"ledger chain invalid before speaker repair at seq {expected_seq}")
            previous = row["hash"]
        changed = 0
        for seq in sorted(seqs):
            row = by_seq[seq]
            provenance = row["sources"][0]
            if provenance["source"] != "wiresweep" or "#/skipped/" not in provenance["source_locator"]:
                raise ValueError(f"seq {seq} is not a wire-sweep skipped record")
            locator = provenance["source_locator"]
            path_text, pointer = locator.split("#", 1)
            item = json.loads(pathlib.Path(path_text).read_text(encoding="utf-8"))
            for part in pointer.lstrip("/").split("/"):
                part = part.replace("~1", "/").replace("~0", "~")
                item = item[int(part)] if isinstance(item, list) else item[part]
            raw_role = item.get("role")
            if item.get("text") != row["text"]:
                raise ValueError(f"seq {seq} source text changed; refusing repair")
            if row.get("speaker_raw") == raw_role:
                continue
            expected_speaker, expected_raw = _speaker(raw_role)
            # Old records may carry a legacy label for the
            # same person; either attribution is the known defect shape.
            if canonical_speaker(row.get("speaker")) != expected_speaker or row.get("speaker_raw") not in ("unknown", expected_raw):
                raise ValueError(f"seq {seq} speaker label is not the known ingestion defect")
            row["speaker_raw"] = expected_raw
            changed += 1
        previous = GENESIS
        for seq, row in enumerate(rows, 1):
            row["seq"] = seq
            row["prev_hash"] = previous
            row["hash"] = record_hash(row)
            previous = row["hash"]
        hash_by_seq = {row["seq"]: row["hash"] for row in rows}
        staged = store.ledger.with_name(store.ledger.name + ".speaker-repair.tmp")
        with staged.open("wb") as target:
            for row in rows:
                target.write(line_bytes(row))
            target.flush(); os.fsync(target.fileno())
        os.replace(staged, store.ledger)
        manifest_digests: dict[str, tuple[str, str]] = {}
        for manifest_path in sorted(store.manifests.glob("batch-*.json")):
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            last = (manifest.get("seq_range") or {}).get("last")
            if last is not None:
                first = manifest["seq_range"]["first"]
                manifest["hash_range"]["head_hash_after"] = hash_by_seq[last]
                manifest["hash_range"]["prev_hash_before"] = (
                    GENESIS if first == 1 else hash_by_seq[first - 1])
            data = line_bytes(manifest).rstrip(b"\n")
            temp = manifest_path.with_suffix(".json.tmp")
            with temp.open("wb") as target:
                target.write(data); target.flush(); os.fsync(target.fileno())
            os.replace(temp, manifest_path)
            manifest_digests[manifest["batch_id"]] = (
                hashlib.sha256(data).hexdigest(), manifest["hash_range"]["head_hash_after"])
        if store.manifest_index.exists():
            index_rows = [json.loads(line) for line in store.manifest_index.read_text(encoding="utf-8").splitlines()]
            temp = store.manifest_index.with_suffix(".jsonl.tmp")
            with temp.open("wb") as target:
                for entry in index_rows:
                    digest, head = manifest_digests[entry["batch_id"]]
                    entry["manifest_sha256"] = digest
                    entry["head_hash_after"] = head
                    target.write(line_bytes(entry))
                target.flush(); os.fsync(target.fileno())
            os.replace(temp, store.manifest_index)
        return {"repaired": changed, "requested": len(seqs), "head_seq": len(rows),
                "head_hash": previous, "manifests_rehashed": len(manifest_digests)}


def _record(*, source: str, source_id: str | None, source_seq: int | None,
            locator: str, raw_ts: str | None, role: Any, text: str,
            fidelity: str, batch_id: str, disposition: str | None = None,
            chat_kind: str = "main", urgency: str | None = None,
            record_type: str | None = None) -> dict[str, Any]:
    speaker, raw = _speaker(role)
    row = make_record(ts_raw=raw_ts, chat_id="main", chat_kind=chat_kind,
                      speaker=speaker, speaker_raw=raw, text=text, fidelity=fidelity,
                      source=source, source_id=source_id, source_seq=source_seq,
                      source_locator=locator, batch_id=batch_id,
                      disposition=disposition, urgency=urgency)
    if record_type:
        row["record_type"] = record_type
    return row


def _provenance_order(source: str, locator: str) -> tuple[int, str]:
    order = {"runtime_db": 0, "sidechat": 1, "voice_ingress": 2,
             "legacy_store": 3, "wiresweep": 4, "corpus": 5,
             "daily_file": 6, "memory_md": 7, "journal": 8, "manifest": 9}
    return order.get(source, 99), locator


def _same_identity(existing: dict, incoming: dict) -> str | None:
    for old in existing["sources"]:
        for new in incoming["sources"]:
            if old["source_id"] and old["source_id"] == new["source_id"]:
                return "message_id"
    for old in existing["sources"]:
        for new in incoming["sources"]:
            if old["source_seq"] is not None and old["source_seq"] == new["source_seq"] \
                    and old["source"] in {"runtime_db", "wiresweep"} \
                    and new["source"] in {"runtime_db", "wiresweep"}:
                return "eseq"
    return None


def _merge_all(candidates: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], Counter, list[dict[str, Any]]]:
    records: list[dict[str, Any]] = []
    by_id: dict[str, int] = {}
    by_eseq: dict[tuple[str, int], int] = {}
    dedup = Counter()
    conflicts = []
    for incoming in candidates:
        provenance = incoming["sources"][0]
        key = provenance["source_id"]
        match_index = by_id.get(key) if key else None
        key_type = "message_id" if match_index is not None else None
        if match_index is None and provenance["source"] in {"runtime_db", "wiresweep"} \
                and provenance["source_seq"] is not None:
            eseq_key = (incoming["chat_id"], provenance["source_seq"])
            match_index = by_eseq.get(eseq_key)
            if match_index is not None:
                key_type = "eseq"
        if match_index is None:
            dedup["no_match"] += 1
            records.append(incoming)
            if key:
                by_id[key] = len(records) - 1
            if provenance["source"] in {"runtime_db", "wiresweep"} and provenance["source_seq"] is not None:
                by_eseq[(incoming["chat_id"], provenance["source_seq"])] = len(records) - 1
            continue
        existing = records[match_index]
        if incoming["text_sha256"] == existing["text_sha256"]:
            existing["sources"].extend(incoming["sources"])
            existing["sources"].sort(key=lambda p: _provenance_order(p["source"], p["source_locator"]))
            rank = {"verbatim": 0, "transcript": 1, "paraphrase": 2}
            existing["fidelity"] = min((existing["fidelity"], incoming["fidelity"]), key=rank.get)
            dedup[key_type] += 1
        else:
            records.append(incoming)
            conflicts.append({"source_id": key,
                              "left_hash": existing["text_sha256"],
                              "right_hash": incoming["text_sha256"],
                              "locator": incoming["sources"][0]["source_locator"]})
            dedup["text_conflict"] += 1
    precision_order = {"millisecond": 0, "second": 1, "minute": 2, "date": 3, "unknown": 4}
    records.sort(key=lambda row: (row["ts_utc"], precision_order[row["ts_precision"]],
                                  _provenance_order(row["sources"][0]["source"], row["sources"][0]["source_locator"]),
                                  row["sources"][0]["source_seq"] if row["sources"][0]["source_seq"] is not None else 2**63,
                                  row["text_sha256"]))
    indexes_by_source_hash: dict[tuple[str | None, str], list[int]] = defaultdict(list)
    for index, row in enumerate(records):
        for provenance in row["sources"]:
            source_id = provenance.get("source_id")
            indexes_by_source_hash[(source_id, row["text_sha256"])].append(index)
    for conflict in conflicts:
        linked = indexes_by_source_hash.get((conflict["source_id"], conflict["left_hash"]), [])
        linked += indexes_by_source_hash.get((conflict["source_id"], conflict["right_hash"]), [])
        conflict["linked_indexes"] = sorted(set(linked))
    return records, dedup, conflicts


def census() -> str:
    sweep_paths = sorted(SWEEP_DIR.glob("conversation-wire-sweep-*-turns.json"))
    sidechat_paths = sorted((HOME / "workspace/agents").glob("*/tool-output/chat.read_messages-call_*.json"))
    sidechat_stats: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "files": 0, "wrappers": 0, "items": 0, "has_more_pages": 0,
        "roles": Counter(), "seq_min": None, "seq_max": None,
    })
    sidechat_shapes: Counter = Counter()
    for path in sidechat_paths:
        with path.open(encoding="utf-8") as stream:
            document = json.load(stream)
        chat_id = str(document.get("chat_id", "unknown"))
        stat = sidechat_stats[chat_id]
        stat["files"] += 1
        page = document.get("page") or {}
        stat["has_more_pages"] += int(bool(page.get("has_more")))
        for turn in document.get("turns", []):
            stat["wrappers"] += 1
            for item in turn.get("items", []):
                stat["items"] += 1
                stat["roles"][str(item.get("role", "unknown"))] += 1
                sidechat_shapes[",".join(sorted(item.keys()))] += 1
                seq = item.get("seq")
                if isinstance(seq, int):
                    stat["seq_min"] = seq if stat["seq_min"] is None else min(stat["seq_min"], seq)
                    stat["seq_max"] = seq if stat["seq_max"] is None else max(stat["seq_max"], seq)
    sweep_turns = sweep_skips = sweep_skip_text = 0
    sweep_roles: Counter = Counter()
    sweep_min = sweep_max = None
    sweep_shapes: Counter = Counter()
    skipped_shapes: Counter = Counter()
    sweep_key_shapes: Counter = Counter()
    skipped_key_stats: dict[str, dict[str, Any]] = defaultdict(lambda: {"files": 0, "items": 0, "item_shapes": Counter()})
    partial_skipped_files = 0
    partial_skipped_paths: list[str] = []
    for path in sweep_paths:
        with path.open(encoding="utf-8") as stream:
            data = json.load(stream)
        if isinstance(data, list):
            turns, skipped = data, []
            sweep_shapes["bare_list"] += 1
            partial_skipped_files += 1
            partial_skipped_paths.append(f"{path.name} (bare-list format; no skipped array)")
        else:
            turns = data.get("turns", [])
            raw_skipped = data.get("skipped", [])
            skipped_shapes[type(raw_skipped).__name__] += 1
            skipped = raw_skipped if isinstance(raw_skipped, list) else []
            sweep_key_shapes[",".join(sorted(data.keys()))] += 1
            skip_arrays = 0
            for key, value in data.items():
                if key.startswith("skipped") and isinstance(value, list):
                    stat = skipped_key_stats[key]
                    stat["files"] += 1
                    stat["items"] += len(value)
                    skip_arrays += 1
                    for item in value:
                        shape = ",".join(sorted(item.keys())) if isinstance(item, dict) else type(item).__name__
                        stat["item_shapes"][shape] += 1
            if not isinstance(raw_skipped, list):
                partial_skipped_files += 1
                partial_skipped_paths.append(f"{path.name} (skipped={raw_skipped if isinstance(raw_skipped, int) else type(raw_skipped).__name__}; skipped* arrays={skip_arrays})")
            sweep_shapes["envelope"] += 1
        sweep_turns += len(turns)
        for item in turns:
            sweep_roles[str(item.get("role", "unknown"))] += 1
            stamp = item.get("ts")
            if stamp:
                sweep_min = min(sweep_min, stamp) if sweep_min else stamp
                sweep_max = max(sweep_max, stamp) if sweep_max else stamp
        sweep_skips += len(skipped)
        sweep_skip_text += sum(isinstance(item, dict) and isinstance(item.get("text"), str) for item in skipped)

    corpus_count = 0
    corpus_first = corpus_last = None
    corpus_roles: Counter = Counter()
    if CORPUS.exists():
        with CORPUS.open(encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                corpus_count += 1
                stamp = row.get("timestamp")
                corpus_first = corpus_first or stamp
                corpus_last = stamp
                corpus_roles[str(row.get("message", {}).get("role", "unknown"))] += 1

    legacy_total = legacy_main = 0
    legacy_roles: Counter = Counter()
    legacy_first = legacy_last = None
    with SESSION.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            legacy_total += 1
            if not str(row.get("id", "")).startswith(SESSION_ID + "-"):
                continue
            legacy_main += 1
            role = row.get("message", {}).get("role")
            legacy_roles[str(role)] += 1
            stamp = row.get("timestamp")
            legacy_first = min(legacy_first, stamp) if legacy_first else stamp
            legacy_last = max(legacy_last, stamp) if legacy_last else stamp

    daily = sorted((HOME / "memory").glob("*.md"))
    return "\n".join([
        "# Memory Well source inventory",
        f"Generated at: {now_utc()}",
        "",
        "## Measured file sources",
        f"- OpenClaw session store: path `{SESSION}`; total rows {legacy_total}; main-lineage id-prefix rows {legacy_main}; roles {dict(legacy_roles)}; span `{legacy_first}` to `{legacy_last}`. Raw rows outside the named lineage excluded from main-conversation count.",
        f"- ACC corpus: path `{CORPUS}`; rows {corpus_count}; roles {dict(corpus_roles)}; span `{corpus_first}` to `{corpus_last}`.",
        f"- Wire turns: directory `{SWEEP_DIR}`; files {len(sweep_paths)}; shapes {dict(sweep_shapes)}; turns {sweep_turns}; `skipped` array entries {sweep_skips}; `skipped` entries with text {sweep_skip_text}; `skipped` field types {dict(skipped_shapes)}; files with non-array `skipped` fields {partial_skipped_files}; roles {dict(sweep_roles)}; span `{sweep_min}` to `{sweep_max}`.",
        f"- Cached side-chat read pages: files {len(sidechat_paths)}; chat IDs {len(sidechat_stats)}; wrapper turns {sum(s['wrappers'] for s in sidechat_stats.values())}; items {sum(s['items'] for s in sidechat_stats.values())}; item shapes {dict(sidechat_shapes)}; per-chat metadata {dict(sidechat_stats)}. These are partial tool-output caches, not a full chat roster or complete exports.",
        "- Turn-file key-shape variants: " + str(len(sweep_key_shapes)) + "; most common counts: " + "; ".join(f"{n} files: `{keys[:180]}`" for keys, n in sweep_key_shapes.most_common(5)),
        "- Skipped-family arrays (key: files containing / entries / item shapes): " + "; ".join(f"`{key}`: {v['files']} / {v['items']} / {dict(v['item_shapes'])}" for key, v in sorted(skipped_key_stats.items())),
        "- Non-array skipped-field files: " + ("; ".join(partial_skipped_paths) if partial_skipped_paths else "none"),
        f"- Paraphrase daily files: `/home/hatch/memory/*.md`; files {len(daily)}; total bytes {sum(p.stat().st_size for p in daily)}; date-named files {sum(bool(re.match(r'\d{4}-\d{2}-\d{2}\.md$', p.name)) for p in daily)}.",
        "",
        "## Required surfaces not measured in this run",
        "- Runtime DB: source schema contract reviewed; live runtime DB inventory/query not measured. No DB file path found in the bounded `/home/hatch` filename search; the runtime service uses its configured database interface, which requires its approved query tool.",
        "- Side chats: partial caches found as above. All 35 cached pages report `has_more=true`; no authoritative full chat roster or complete page sequence is available in this session.",
        "- Voice calls: sweep files include interleaved voice records, but per-call ingress/runtime mapping and transcriptless call census are unmeasured.",
        "- External mail/connectors: not enumerated. No mailbox/thread source was queried; excluded from counts pending a connector-owned listing.",
        "- Other legacy stores: the named main session store and ACC corpus are measured. Variant-name search across all home and harness roots remains unmeasured.",
        "- codypc: tunnel route exists, but no independent codypc data census was run.",
        "",
        "## Search log",
        f"- Hit: `{SESSION}`, `{CORPUS}`, `{SWEEP_DIR}`, `/home/hatch/memory`.",
        "- Miss/unmeasured: runtime DB query interface; authoritative side-chat roster and complete page sequence; mail connector listing; codypc transcript store; other variant-name stores.",
        "- Derivation: session store and ACC corpus are distinct primary/derived stores; sweep and ACC corpus are transcript derivatives of the runtime transcript path and are not independent corroborators. The stage-6 session backup is a subset and is not additive.",
        "- Counts in the build prompt are treated as stale; figures above are fresh source counts.",
        "",
    ])


def _source_batch_candidates(batch_id: str) -> tuple[list[dict[str, Any]], dict[str, int], list[dict], list[str], Counter]:
    candidates: list[dict[str, Any]] = []
    locators = [str(SESSION), str(CORPUS)]
    input_counts = Counter()
    gaps = []
    notes = []

    # Main lineage; parsed in place. Text is held only in local memory on this VM.
    with SESSION.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            row = json.loads(line)
            if not str(row.get("id", "")).startswith(SESSION_ID + "-"):
                continue
            message = row.get("message") or {}
            role = message.get("role")
            if role not in ("user", "assistant"):
                continue
            text, record_type = _turn_text(message)
            candidates.append(_record(source="legacy_store", source_id=row.get("id"),
                source_seq=None, locator=f"{SESSION}#/line/{line_no}", raw_ts=row.get("timestamp"),
                role=role, text=text, fidelity="verbatim", batch_id=batch_id,
                record_type=record_type))
            input_counts["items_seen"] += 1
            input_counts["turns_extracted"] += 1

    # Transcript corpus and every sweep file, including text-bearing skipped entries.
    with CORPUS.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            row = json.loads(line)
            message = row.get("message") or {}
            candidates.append(_record(source="corpus", source_id=None, source_seq=line_no,
                locator=f"{CORPUS}:{line_no}", raw_ts=row.get("timestamp"),
                role=message.get("role"), text=message.get("content", ""),
                fidelity="transcript", batch_id=batch_id))
            input_counts["items_seen"] += 1
            input_counts["turns_extracted"] += 1
    for path in sorted(SWEEP_DIR.glob("conversation-wire-sweep-*-turns.json")):
        locators.append(str(path))
        with path.open(encoding="utf-8") as stream:
            doc = json.load(stream)
        if isinstance(doc, list):
            turns, skipped = doc, []
            notes.append(f"partial read: {path} is bare-list format; no skipped array was present")
        else:
            turns = doc.get("turns", [])
            raw_skipped = doc.get("skipped", [])
            skipped = raw_skipped if isinstance(raw_skipped, list) else []
            if not isinstance(raw_skipped, list):
                notes.append(f"partial read: {path} skipped field has type {type(raw_skipped).__name__}; array not ingested")
        for index, item in enumerate(turns):
            pointer_key = "" if isinstance(doc, list) else "turns/"
            pointer = f"{path}#/{pointer_key}{index}"
            candidates.append(_record(source="wiresweep", source_id=item.get("msg_id", item.get("message_id")),
                source_seq=item.get("eseq"), locator=pointer, raw_ts=item.get("ts"),
                role=item.get("role"), text=item.get("text", ""), fidelity="transcript",
                batch_id=batch_id, urgency=item.get("urgency")))
            input_counts["items_seen"] += 1
            input_counts["turns_extracted"] += 1
        for index, item in enumerate(skipped):
            input_counts["items_seen"] += 1
            if isinstance(item.get("text"), str):
                candidates.append(_record(source="wiresweep", source_id=item.get("message_id", item.get("msg_id")),
                    source_seq=item.get("eseq"), locator=f"{path}#/skipped/{index}", raw_ts=item.get("ts"),
                    role=item.get("role"), text=item["text"], fidelity="transcript", batch_id=batch_id,
                    disposition="sweep_skipped:" + str(item.get("reason", "unknown"))))
                input_counts["turns_extracted"] += 1
                input_counts["skipped_per_item"] += 1
            else:
                input_counts["skipped_aggregate"] += 1
                eseq_from, eseq_to = item.get("eseq_from"), item.get("eseq_to")
                range_text = item.get("eseq_range")
                if isinstance(range_text, str):
                    numbers = re.findall(r"\d+", range_text)
                    if numbers:
                        eseq_from, eseq_to = int(numbers[0]), int(numbers[-1])
                if item.get("eseq") is not None:
                    bounds = {"ts_from": item.get("ts"), "ts_to": item.get("ts"),
                              "eseq_from": item.get("eseq"), "eseq_to": item.get("eseq"),
                              "msg_ids": [item.get("message_id")] if item.get("message_id") else []}
                else:
                    bounds = {"ts_from": item.get("ts_from", item.get("ts")),
                              "ts_to": item.get("ts_to", item.get("ts")),
                              "eseq_from": eseq_from, "eseq_to": eseq_to,
                              "msg_ids": []}
                    if not any(bounds[key] is not None for key in ("ts_from", "ts_to", "eseq_from", "eseq_to")) and not bounds["msg_ids"]:
                        sweep_ts = doc.get("sweep_time_utc") or doc.get("sweep_time")
                        if not sweep_ts:
                            match = re.search(r"conversation-wire-sweep-(\d{4}-\d\d-\d\d)-(\d\d)(\d\d)-turns\.json$", path.name)
                            if match:
                                local = dt.datetime.strptime("".join(match.groups()), "%Y-%m-%d%H%M").replace(
                                    tzinfo=ZoneInfo("America/Los_Angeles"))
                                sweep_ts = local.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
                        if sweep_ts:
                            bounds["ts_from"] = sweep_ts
                            bounds["ts_to"] = sweep_ts
                        else:
                            notes.append(f"unbounded aggregate skipped entry at {path}#/skipped/{index}; no timestamp bound could be derived")
                            continue
                gaps.append({"kind": "aggregate_skip", "chat_id": "main", "chat_kind": "main",
                    "bounds": bounds, "expected_count": item.get("count"),
                    "reason": str(item.get("reason", "aggregate skip without text")),
                    "evidence_locator": f"{path}#/skipped/{index}", "linked_seqs": [],
                    "discovered_by": batch_id, "discovered_at": now_utc(),
                    "status": "open", "filled_by": []})

    merged, dedup_counts, conflict_pairs = _merge_all(candidates)
    # The true known paraphrase-only gap is explicit and unfilled.
    gaps.append({"kind": "paraphrase_only_period", "chat_id": "main", "chat_kind": "main",
        "bounds": {"ts_from": "2026-11-22T18:58:00Z", "ts_to": "2026-11-25T10:21:00Z",
                   "eseq_from": None, "eseq_to": None, "msg_ids": []},
        "expected_count": None, "reason": "Only paraphrase material is currently known for this interval.",
        "evidence_locator": "/home/hatch/workspace/memory-well-build/streams/stream-11-pre-sweep-hunt.md#coverage-picture",
        "linked_seqs": [], "discovered_by": batch_id, "discovered_at": now_utc(),
        "status": "open", "filled_by": []})
    for row in merged:
        row["sensitive"] = row.get("sensitive", False)
    for conflict in conflict_pairs:
        indexes = conflict["linked_indexes"]
        if len(indexes) == 2:
            gaps.append({"kind": "text_conflict", "chat_id": "main", "chat_kind": "main",
                "bounds": {"ts_from": None, "ts_to": None, "eseq_from": None, "eseq_to": None,
                           "msg_ids": [conflict["source_id"]] if conflict["source_id"] else []},
                "expected_count": 1,
                "reason": f"Sources disagree for one identity; text hashes {conflict['left_hash']} and {conflict['right_hash']}.",
                "evidence_locator": conflict["locator"],
                "linked_seqs": [index + 1 for index in indexes],
                "discovered_by": batch_id, "discovered_at": now_utc(),
                "status": "open", "filled_by": []})
        else:
            notes.append(f"text-conflict pair could not be mapped to two stable records: {conflict['locator']}")
    return merged, dict(input_counts), gaps, locators, dedup_counts


def backfill(root: pathlib.Path) -> dict[str, Any]:
    with whole_run_lock(root):
        store = WellStore(root)
        pending_dir = store.manifests / "staging"
        pending_files = sorted(pending_dir.glob("*.pending.json"))
        if pending_files:
            if len(pending_files) != 1:
                raise RuntimeError(f"multiple unfinished batches require manual review: {len(pending_files)}")
            metadata = json.loads(pending_files[0].read_text(encoding="utf-8"))
            staged_count = metadata["after_seq"] - metadata["before_seq"]
            manifest = store.append_batch(
                batch_id=metadata["batch_id"], source=metadata["source"],
                records=[{}] * staged_count, gaps=metadata["gaps"],
                input_counts=metadata["input_counts"], dedup_counts=metadata["dedup_counts"],
                merged_into_existing=metadata["merged_into_existing"],
                text_conflicts=metadata["text_conflicts"], notes=metadata["notes"],
                source_locators=metadata["source_locators"])
            return {"batch_id": metadata["batch_id"], "record_count": staged_count,
                    "gap_count": len(metadata["gaps"]),
                    "head_hash": manifest["hash_range"]["head_hash_after"],
                    "resumed_pending": True}
        inventory_path = root / "inventory.md"
        inventory_path.write_text(census(), encoding="utf-8")
        # Suffix past a same-second committed batch instead of colliding.
        stamp = dt.datetime.now(dt.timezone.utc).strftime("b%Y%m%dT%H%M%SZ-legacy_store-")
        batch_id = next(f"{stamp}{number:03d}" for number in range(1, 1000)
                        if not (store.manifests / f"batch-{stamp}{number:03d}.json").exists())
        records, counts, gaps, locators, dedup = _source_batch_candidates(batch_id)
        for row in records:
            for provenance in row["sources"]:
                provenance["batch_id"] = batch_id
        # MW-01: dedup against the ledger, not only within the candidate
        # set, so a backfill re-run is idempotent instead of duplicating
        # every record (and the hardcoded gap) under a fresh batch_id.
        accepted, ledger_merged, conflicts, gaps, _seqs = \
            _dedup_backfill_records(store, records, gaps)
        within_merged = dedup.get("message_id", 0) + dedup.get("eseq", 0)
        if not accepted and not gaps and store.head()[0]:
            head_seq, head_hash = store.head()
            return {"batch_id": batch_id, "record_count": 0, "gap_count": 0,
                    "head_hash": head_hash, "head_seq": head_seq,
                    "merged_into_existing": within_merged + ledger_merged,
                    "already_backfilled": True}
        counts["turns_extracted"] = len(accepted) + within_merged + ledger_merged
        manifest = store.append_batch(batch_id=batch_id, source="legacy_store",
            records=accepted, gaps=gaps, input_counts=counts,
            dedup_counts={"by_message_id": dedup.get("message_id", 0),
                          "by_eseq": dedup.get("eseq", 0),
                          "by_composite": ledger_merged,
                          "no_match": len(accepted) - conflicts},
            merged_into_existing=within_merged + ledger_merged,
            text_conflicts=conflicts, source_locators=locators,
            notes=["Backfill covers measured local-file sources only.",
                   "Runtime DB, sidechat, voice ingress, connector mail, codypc, and paraphrase sources remain unmeasured."])
        return {"batch_id": batch_id, "record_count": len(accepted), "gap_count": len(gaps),
                "merged_into_existing": within_merged + ledger_merged,
                "head_hash": manifest["hash_range"]["head_hash_after"]}


def _publish_capture_status(root: pathlib.Path, watermark: dict[str, Any]) -> None:
    """Derive the receipt from committed evidence; retries must not refresh its age."""
    capture_status = root / "state" / "capture-status.json"
    status_tmp = capture_status.with_suffix(".tmp")
    with status_tmp.open("w", encoding="utf-8", newline="\n") as target:
        json.dump({"status": "captured", "source": "wiresweep",
                   "run": watermark["last_run"], "updated_at": watermark["updated_at"],
                   "last_seq": watermark["last_seq"]},
                  target, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        target.write("\n"); target.flush(); os.fsync(target.fileno())
    os.replace(status_tmp, capture_status)


def _choose_sweep_batch_id(root: pathlib.Path, stamp: dt.datetime,
                           turns_path: pathlib.Path) -> str:
    """Pick a batch_id for this sweep without ever dropping its records.

    The id is derived from the sweep timestamp alone, so two distinct
    sweeps in the same second collide. A committed id is suffixed
    (-002, -003, ...); a staged-but-unfinished id may only be resumed by
    the sweep that staged it, and a foreign staged id errors instead of
    letting append_batch replay the staged rows over this sweep's.
    """
    manifests = root / "manifests"
    for number in range(1, 1000):
        batch_id = stamp.strftime("b%Y%m%dT%H%M%SZ-wiresweep-") + f"{number:03d}"
        pending = manifests / "staging" / f"{batch_id}.pending.json"
        if pending.exists():
            try:
                metadata = json.loads(pending.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise RuntimeError(
                    f"staged batch {batch_id} is unreadable; refusing to "
                    "ingest over it") from exc
            if str(turns_path) in (metadata.get("source_locators") or []):
                return batch_id  # resume/cleanup of this sweep's own batch
            raise RuntimeError(
                f"unfinished batch {batch_id} from another sweep must "
                "resume first; refusing to drop this sweep's records")
        if (manifests / f"batch-{batch_id}.json").exists():
            continue  # committed: suffix, never silently reuse
        return batch_id
    raise RuntimeError("exhausted sweep batch_id suffixes for one timestamp")


def _identity_keys(provenance: dict[str, Any]) -> tuple[str | None, int | None]:
    source_id = provenance.get("source_id")
    if not isinstance(source_id, str) or not source_id:
        source_id = None
    source_seq = provenance.get("source_seq")
    if not isinstance(source_seq, int) or isinstance(source_seq, bool) \
            or provenance.get("source") not in {"runtime_db", "wiresweep"}:
        source_seq = None
    return source_id, source_seq


def _dedup_sweep_records(root: pathlib.Path, records: list[dict[str, Any]],
                         gaps: list[dict[str, Any]], batch_id: str
                         ) -> tuple[list[dict[str, Any]], Counter, int, list[dict[str, Any]]]:
    """Dedup sweep records against the ledger and within the batch.

    Identity is the established one (see _same_identity): message id, or
    eseq among runtime_db/wiresweep provenance. Same identity + same text
    merges into the existing row (counted, not re-appended); same
    identity + different text is appended as a text conflict with a gap,
    and later copies of either version merge instead of multiplying.
    Records with no identity cannot be proven duplicates and are kept.
    Aggregate/conflict gaps already registered for the same bounds are
    not re-registered. Returns (accepted, dedup_counts, conflicts, gaps).
    """
    store = WellStore(root)
    head_seq = store.head()[0]
    # identity -> [(text_sha256, seq)] for every known version
    by_id: dict[str, list[tuple[str, int]]] = defaultdict(list)
    by_eseq: dict[int, list[tuple[str, int]]] = defaultdict(list)

    def index(row: dict[str, Any], seq: int) -> None:
        for provenance in row.get("sources") or []:
            source_id, source_seq = _identity_keys(provenance)
            if source_id:
                by_id[source_id].append((row["text_sha256"], seq))
            if source_seq is not None:
                by_eseq[source_seq].append((row["text_sha256"], seq))

    for row in store.records():
        index(row, row["seq"])

    accepted: list[dict[str, Any]] = []
    dedup: Counter = Counter()
    conflicts = 0
    conflict_gaps: list[dict[str, Any]] = []
    for record in records:
        source_id, source_seq = _identity_keys(record["sources"][0])
        id_versions = by_id.get(source_id, []) if source_id else []
        eseq_versions = by_eseq.get(source_seq, []) if source_seq is not None else []
        merged_by = None
        if any(text_sha == record["text_sha256"] for text_sha, _ in id_versions):
            merged_by = "by_message_id"
        elif any(text_sha == record["text_sha256"] for text_sha, _ in eseq_versions):
            merged_by = "by_eseq"
        if merged_by:
            dedup[merged_by] += 1
            continue
        seq = head_seq + len(accepted) + 1
        versions = id_versions or eseq_versions
        if versions:
            conflicts += 1
            conflict_gaps.append({
                "kind": "text_conflict", "chat_id": "main", "chat_kind": "main",
                "bounds": {"ts_from": None, "ts_to": None,
                           "eseq_from": source_seq, "eseq_to": source_seq,
                           "msg_ids": [source_id] if source_id else []},
                "expected_count": 1,
                "reason": "Sweep identity already in the well with different "
                          f"text; hashes {versions[0][0]} and {record['text_sha256']}.",
                "evidence_locator": record["sources"][0]["source_locator"],
                "linked_seqs": sorted({versions[0][1], seq}),
                "discovered_by": batch_id, "discovered_at": now_utc(),
                "status": "open", "filled_by": []})
        else:
            dedup["no_match"] += 1
        accepted.append(record)
        index(record, seq)

    def gap_key(gap: dict[str, Any]) -> str:
        return json.dumps({"kind": gap.get("kind"), "bounds": gap.get("bounds"),
                           "expected_count": gap.get("expected_count")},
                          sort_keys=True, default=str)

    seen_gaps: set[str] = set()
    if store.gaps.exists():
        with store.gaps.open(encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    seen_gaps.add(gap_key(json.loads(line)))
    kept_gaps = []
    for gap in [*gaps, *conflict_gaps]:
        key = gap_key(gap)
        if key in seen_gaps:
            continue
        seen_gaps.add(key)
        kept_gaps.append(gap)
    return accepted, dedup, conflicts, kept_gaps


def _dedup_backfill_records(store: WellStore, records: list[dict[str, Any]],
                            gaps: list[dict[str, Any]]
                            ) -> tuple[list[dict[str, Any]], int, int, list[dict[str, Any]], list[int]]:
    """Dedup backfill candidates against the existing ledger (MW-01).

    Identity keys, strongest first: provenance (source, source_id),
    (chat, eseq) for runtime_db/wiresweep, exact (source, source_locator),
    and composite (chat, canonical speaker, ts_utc, text_sha256) so a
    re-run over the same sources merges even where no message id exists
    (corpus lines) and even across the legacy->cody/atlas relabel. Same identity + same text merges; same identity + different
    text is kept once as a text conflict (later copies of either version
    merge). Gaps already registered for the same kind+bounds+expected
    (incl. the hardcoded paraphrase-only gap) are not re-registered, and
    text-conflict gap linked_seqs are remapped to real ledger seqs.
    Returns (accepted, merged_count, new_conflict_count, gaps, seq_by_index)
    where seq_by_index maps each candidate index to its ledger seq.
    """
    head_seq = store.head()[0]
    # key -> [(text_sha256, seq)]
    index: dict[tuple, list[tuple[str, int]]] = defaultdict(list)

    def keys(row: dict[str, Any]) -> list[tuple]:
        result: list[tuple] = []
        for provenance in row.get("sources") or []:
            if not isinstance(provenance, dict):
                continue
            source_id, source_seq = _identity_keys(provenance)
            if source_id:
                result.append(("id", provenance.get("source"), source_id))
            if source_seq is not None:
                result.append(("eseq", row.get("chat_id"), source_seq))
            locator = provenance.get("source_locator")
            if isinstance(locator, str) and locator:
                result.append(("locator", provenance.get("source"), locator))
        result.append(("composite", row.get("chat_id"),
                       canonical_speaker(row.get("speaker")),
                       row.get("ts_utc"), row.get("text_sha256")))
        return result

    def add(row: dict[str, Any], seq: int) -> None:
        for key in keys(row):
            entry = (row["text_sha256"], seq)
            if entry not in index[key]:
                index[key].append(entry)

    for row in store.records():
        add(row, row["seq"])

    accepted: list[dict[str, Any]] = []
    merged = 0
    conflicts = 0
    seq_by_index: list[int] = []
    for record in records:
        versions: list[tuple[str, int]] = []
        for key in keys(record):
            versions.extend(index.get(key, []))
        same = [seq for text_sha, seq in versions
                if text_sha == record["text_sha256"]]
        if same:
            merged += 1
            seq_by_index.append(same[0])
            continue
        seq = head_seq + len(accepted) + 1
        if versions:
            conflicts += 1
        accepted.append(record)
        seq_by_index.append(seq)
        add(record, seq)

    def gap_key(gap: dict[str, Any]) -> str:
        return json.dumps({"kind": gap.get("kind"), "bounds": gap.get("bounds"),
                           "expected_count": gap.get("expected_count")},
                          sort_keys=True, default=str)

    seen_gaps: set[str] = set()
    if store.gaps.exists():
        with store.gaps.open(encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    seen_gaps.add(gap_key(json.loads(line)))
    kept_gaps: list[dict[str, Any]] = []
    for gap in gaps:
        key = gap_key(gap)
        if key in seen_gaps:
            continue
        seen_gaps.add(key)
        gap = dict(gap)
        if gap.get("kind") == "text_conflict":
            # Candidates were numbered from 1 assuming an empty ledger.
            gap["linked_seqs"] = sorted({
                seq_by_index[seq - 1] for seq in gap.get("linked_seqs") or []
                if isinstance(seq, int) and 1 <= seq <= len(seq_by_index)})
        kept_gaps.append(gap)
    return accepted, merged, conflicts, kept_gaps, seq_by_index



def capture_sweep(root: pathlib.Path, turns_path: pathlib.Path,
                  results_path: pathlib.Path) -> dict[str, Any]:
    """Ingest one completed sweep pair; keep its watermark separate from sweep's."""
    with whole_run_lock(root):
        turns_doc = json.loads(turns_path.read_text(encoding="utf-8"))
        results_doc = json.loads(results_path.read_text(encoding="utf-8"))
        turns = turns_doc if isinstance(turns_doc, list) else turns_doc.get("turns", [])
        skipped = [] if isinstance(turns_doc, list) else turns_doc.get("skipped", [])
        if not isinstance(turns, list) or not isinstance(skipped, list):
            raise ValueError("sweep turns/skipped must be arrays")
        if not isinstance(results_doc, dict) or not isinstance(results_doc.get("results"), list):
            raise ValueError("sweep results file has no results array")
        run_key = turns_path.name.removesuffix("-turns.json")
        results_key = results_path.name.removesuffix("-results.json")
        if run_key != results_key:
            raise ValueError("turns/results filenames do not identify the same sweep run")

        state = root / "state" / "capture-watermarks" / "conversation-wire-sweep.json"
        completed: list[str] = []
        if state.exists():
            previous = json.loads(state.read_text(encoding="utf-8"))
            completed = list(previous.get("completed_runs", []))
        if run_key in completed:
            # Only the latest committed run can repair its receipt. An older
            # retry must never rewind the watermark or reset the capture clock.
            if run_key == previous.get("last_run"):
                _publish_capture_status(root, previous)
            return {"run": run_key, "status": "already_captured"}

        stamp = None
        for candidate in (turns_doc.get("sweep_time_utc") if isinstance(turns_doc, dict) else None,
                          turns_doc.get("sweep_time") if isinstance(turns_doc, dict) else None,
                          turns_doc.get("sweep") if isinstance(turns_doc, dict) else None):
            if isinstance(candidate, str):
                try:
                    stamp = dt.datetime.fromisoformat(candidate.replace("Z", "+00:00"))
                    if stamp.tzinfo is None:
                        stamp = stamp.replace(tzinfo=dt.timezone.utc)
                    break
                except ValueError:
                    continue
        if stamp is None:
            match = re.search(r"(\d{4})-(\d\d)-(\d\d)-(\d\d)(\d\d)$", run_key)
            if not match:
                raise ValueError("cannot derive sweep timestamp for batch id")
            stamp = dt.datetime(*map(int, match.groups()), tzinfo=dt.timezone.utc)
        stamp = stamp.astimezone(dt.timezone.utc)
        batch_id = _choose_sweep_batch_id(root, stamp, turns_path)
        records: list[dict[str, Any]] = []
        gaps: list[dict[str, Any]] = []
        counts = Counter(items_seen=len(turns) + len(skipped),
                         turns_extracted=0, skipped_per_item=0, skipped_aggregate=0)
        for index, item in enumerate(turns):
            if not isinstance(item, dict):
                raise ValueError(f"invalid turn at index {index}")
            if "content" in item:
                text, record_type = _turn_text(item)
            elif isinstance(item.get("text"), str):
                text, record_type = item["text"], None
            else:
                raise ValueError(f"invalid turn at index {index}")
            records.append(_record(source="wiresweep",
                source_id=item.get("msg_id", item.get("message_id")),
                source_seq=item.get("eseq"), locator=f"{turns_path}#/turns/{index}",
                raw_ts=item.get("ts"), role=item.get("role"), text=text,
                fidelity="transcript", batch_id=batch_id, urgency=item.get("urgency"),
                record_type=record_type))
            counts["turns_extracted"] += 1
        for index, item in enumerate(skipped):
            if not isinstance(item, dict):
                raise ValueError(f"invalid skipped entry at index {index}")
            if isinstance(item.get("text"), str) or "content" in item:
                text, record_type = _turn_text(item)
                records.append(_record(source="wiresweep",
                    source_id=item.get("message_id", item.get("msg_id")),
                    source_seq=item.get("eseq"), locator=f"{turns_path}#/skipped/{index}",
                    raw_ts=item.get("ts"), role=item.get("role"), text=text,
                    fidelity="transcript", batch_id=batch_id,
                    disposition="sweep_skipped:" + str(item.get("reason", "unknown")),
                    record_type=record_type))
                counts["turns_extracted"] += 1
                counts["skipped_per_item"] += 1
                continue
            counts["skipped_aggregate"] += 1
            lower, upper = item.get("eseq_from"), item.get("eseq_to")
            span = item.get("eseq_range")
            if isinstance(span, str):
                values = re.findall(r"\d+", span)
                if values:
                    lower, upper = int(values[0]), int(values[-1])
            if lower is None and upper is None:
                eseq = item.get("eseq")
                if isinstance(eseq, int) and not isinstance(eseq, bool):
                    lower = upper = eseq
            bounds = {"ts_from": item.get("ts_from", item.get("ts")),
                      "ts_to": item.get("ts_to", item.get("ts")),
                      "eseq_from": lower, "eseq_to": upper,
                      "msg_ids": [item["message_id"]] if item.get("message_id") else []}
            gaps.append({"kind": "aggregate_skip", "chat_id": "main", "chat_kind": "main",
                "bounds": bounds, "expected_count": item.get("count"),
                "reason": str(item.get("reason", "sweep skipped entry without text")),
                "evidence_locator": f"{turns_path}#/skipped/{index}",
                "linked_seqs": [], "discovered_by": batch_id,
                "discovered_at": now_utc(), "status": "open", "filled_by": []})
        if counts["turns_extracted"] != len(records):
            raise ValueError("sweep extraction counts do not reconcile")
        accepted, dedup, text_conflicts, gaps = _dedup_sweep_records(
            root, records, gaps, batch_id)
        merged = dedup.get("by_message_id", 0) + dedup.get("by_eseq", 0)
        manifest = WellStore(root).append_batch(batch_id=batch_id, source="wiresweep",
            records=accepted, gaps=gaps, input_counts=dict(counts),
            dedup_counts={"by_message_id": dedup.get("by_message_id", 0),
                          "by_eseq": dedup.get("by_eseq", 0), "by_composite": 0,
                          "no_match": dedup.get("no_match", 0)},
            merged_into_existing=merged, text_conflicts=text_conflicts,
            source_locators=[str(turns_path), str(results_path)],
            notes=["Fidelity fixed at transcript for wire-sweep copies."])
        completed.append(run_key)
        completed = completed[-5000:]
        state.parent.mkdir(parents=True, exist_ok=True)
        temp = state.with_suffix(".tmp")
        watermark = {"updated_at": now_utc(), "completed_runs": completed,
                     "last_run": run_key, "last_seq": manifest["seq_range"]["last"]
                     if manifest["seq_range"] else WellStore(root).head()[0]}
        with temp.open("w", encoding="utf-8", newline="\n") as target:
            json.dump(watermark, target, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            target.write("\n"); target.flush(); os.fsync(target.fileno())
        os.replace(temp, state)
        _publish_capture_status(root, watermark)
        return {"run": run_key, "status": "captured", "batch_id": batch_id,
                "records": len(accepted), "extracted": len(records),
                "merged_into_existing": merged, "text_conflicts": text_conflicts,
                "gaps": len(gaps), "head_seq": WellStore(root).head()[0]}


def main() -> int:
    import argparse
    import os
    parser = argparse.ArgumentParser(prog="well-ingest")
    parser.add_argument("action", choices=("inventory", "backfill", "sweep", "repair-speakers"))
    parser.add_argument("--turns", type=pathlib.Path)
    parser.add_argument("--results", type=pathlib.Path)
    parser.add_argument("--seq", type=int, action="append", default=[])
    args = parser.parse_args()
    root = pathlib.Path(os.environ.get("WELL_HOME", "/home/hatch/workspace/memory-well"))
    if args.action == "inventory":
        root.mkdir(parents=True, exist_ok=True)
        path = root / "inventory.md"
        path.write_text(census(), encoding="utf-8")
        print(json.dumps({"inventory": str(path), "bytes": path.stat().st_size}))
    elif args.action == "backfill":
        print(json.dumps(backfill(root), sort_keys=True))
    elif args.action == "repair-speakers":
        print(json.dumps(repair_speaker_labels(root, set(args.seq)), sort_keys=True))
    else:
        if not args.turns or not args.results:
            parser.error("sweep requires --turns and --results")
        result = capture_sweep(root, args.turns, args.results)
        # The ledger commit and capture watermark are authoritative. A retry
        # of an already-captured run must also repair a stale derived index.
        from .cli import reindex
        try:
            seq, head = reindex(root, only_if_stale=True)
        except Exception:
            # Never leak source text or paths in scheduled diagnostics.
            result["index_status"] = "refresh_pending"
            print(json.dumps(result, sort_keys=True))
            return 4
        result.update(index_status="current", index_head_seq=seq,
                      index_head_hash=head)
        print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
