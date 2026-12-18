"""Append-only ledger and gap-chain writer."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import time
from collections import Counter
from typing import Any, Iterator
from zoneinfo import ZoneInfo

from .locking import whole_run_lock
from .canonical import GENESIS, line_bytes, record_hash

UTC = dt.timezone.utc
try:
    LA = ZoneInfo("America/Los_Angeles")
except Exception:  # Windows dev hosts may lack IANA data; deployment uses system zoneinfo.
    LA = dt.timezone(dt.timedelta(hours=-8), "PST")
FIDELITY = {"verbatim", "transcript", "paraphrase"}
# Speaker identity. Canonical ids for new records are cody/atlas.
# "dither" is Cody's historical handle: the same person, so a cody (or
# dither) filter matches rows stored under either label, while the
# stored label itself is never silently rewritten. "juno" is the
# predecessor agent: a different person from Atlas, kept as an explicit
# historical id and never aliased to or from "atlas".
CANONICAL_SPEAKERS = {"cody", "atlas", "worker", "system"}
HISTORICAL_SPEAKERS = {"dither", "juno"}
SPEAKERS = CANONICAL_SPEAKERS | HISTORICAL_SPEAKERS
SPEAKER_FILTER_EXPANSION = {
    "cody": ("cody", "dither"),
    "dither": ("cody", "dither"),
    "atlas": ("atlas",),
    "juno": ("juno",),
    "worker": ("worker",),
    "system": ("system",),
}


def expand_speaker_filter(values: list[str]) -> list[str]:
    """Expand query speaker names to stored labels, order-preserving.

    Only the cody/dither same-person alias expands. atlas and juno are
    distinct identities and expand to themselves only.
    """
    expanded: list[str] = []
    for value in values:
        for label in SPEAKER_FILTER_EXPANSION.get(value, (value,)):
            if label not in expanded:
                expanded.append(label)
    return expanded
CHAT_KINDS = {"main", "side", "voice", "external"}
SOURCES = {"runtime_db", "wiresweep", "corpus", "sidechat", "voice_ingress",
           "legacy_store", "daily_file", "memory_md", "journal", "manifest"}
SOURCE_PRIORITY = {name: index for index, name in enumerate(
    ("runtime_db", "sidechat", "voice_ingress", "legacy_store", "wiresweep",
     "corpus", "daily_file", "memory_md", "journal", "manifest"))}


def now_utc() -> str:
    return dt.datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_timestamp(raw: str | None) -> tuple[str, str, list[str]]:
    if not raw:
        return "1970-01-01T00:00:00.000Z", "unknown", []
    value = raw.strip()
    precision = "millisecond" if re.search(r"\.\d+", value) else "second"
    if re.fullmatch(r"\d{4}-\d\d-\d\d", value):
        parsed = dt.datetime.fromisoformat(value).replace(tzinfo=UTC)
        precision = "date"
    else:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        parsed = dt.datetime.fromisoformat(value)
        flags = []
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
            flags.append("tz_assumed_utc")
        else:
            flags = []
        utc = parsed.astimezone(UTC)
        return (_format(utc, "Z"), precision, flags)
    return (_format(parsed.astimezone(UTC), "Z"), precision, [])


def _format(value: dt.datetime, suffix: str) -> str:
    return value.strftime("%Y-%m-%dT%H:%M:%S.%f")[:23] + suffix


def local_timestamp(ts_utc: str) -> str:
    value = dt.datetime.fromisoformat(ts_utc.replace("Z", "+00:00")).astimezone(LA)
    return value.strftime("%Y-%m-%dT%H:%M:%S.%f")[:23] + value.strftime("%z")[:3] + ":" + value.strftime("%z")[3:]




def validate_record(row: Any, *, staged: bool = False) -> None:
    """Raise ValueError unless row is a well-formed ledger record.

    append_batch runs this on every record BEFORE staging/appending
    anything (MW-02): an invalid record must never reach the ledger,
    where it would crash manifest accounting after commit and wedge
    every retry of the pending batch identically.
    """
    if not isinstance(row, dict):
        raise ValueError("record is not an object")
    if row.get("fidelity") not in FIDELITY:
        raise ValueError(f"invalid fidelity: {row.get('fidelity')!r}")
    if row.get("speaker") not in SPEAKERS:
        raise ValueError(f"invalid speaker: {row.get('speaker')!r}")
    if row.get("chat_kind") not in CHAT_KINDS:
        raise ValueError(f"invalid chat_kind: {row.get('chat_kind')!r}")
    if not isinstance(row.get("chat_id"), str) or not row["chat_id"]:
        raise ValueError("invalid chat_id")
    if not isinstance(row.get("text"), str):
        raise ValueError("text must be a string")
    if hashlib.sha256(row["text"].encode("utf-8")).hexdigest() != row.get("text_sha256"):
        raise ValueError("text_sha256 mismatch")
    sources = row.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("sources must be a non-empty list")
    for provenance in sources:
        if not isinstance(provenance, dict) or provenance.get("source") not in SOURCES:
            raise ValueError(f"invalid provenance source: "
                             f"{provenance.get('source') if isinstance(provenance, dict) else provenance!r}")
        if not isinstance(provenance.get("source_locator"), str) \
                or not provenance["source_locator"]:
            raise ValueError("provenance source_locator must be a non-empty string")
    ts_utc = row.get("ts_utc")
    if not isinstance(ts_utc, str):
        raise ValueError("ts_utc must be a string")
    try:
        stamp = dt.datetime.fromisoformat(ts_utc.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"invalid ts_utc: {ts_utc!r}") from None
    if stamp.tzinfo is None:
        raise ValueError("ts_utc has no timezone")
    if staged:
        if row.get("v") != 1 or not isinstance(row.get("seq"), int) \
                or isinstance(row.get("seq"), bool) or row["seq"] < 1:
            raise ValueError("staged record has invalid v/seq")
        if row.get("hash") != record_hash(row):
            raise ValueError("staged record hash mismatch")


def _validate_counts(*, records_len: int, merged_into_existing: Any,
                     text_conflicts: Any,
                     input_counts: dict[str, int] | None) -> None:
    for name, value in (("merged_into_existing", merged_into_existing),
                        ("text_conflicts", text_conflicts)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
    if text_conflicts > records_len:
        raise ValueError("text_conflicts exceeds record count")
    if input_counts is not None:
        if not isinstance(input_counts, dict):
            raise ValueError("input_counts must be an object")
        for name, value in input_counts.items():
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(f"input_counts[{name!r}] must be a non-negative integer")


class WellStore:
    def __init__(self, root: pathlib.Path):
        self.root = root
        self.ledger = root / "ledger.jsonl"
        self.gaps = root / "gaps.jsonl"
        self.manifests = root / "manifests"
        self.manifest_index = self.manifests / "INDEX.jsonl"
        self.root.mkdir(parents=True, exist_ok=True)
        self.manifests.mkdir(parents=True, exist_ok=True)

    def records(self) -> Iterator[dict[str, Any]]:
        if not self.ledger.exists():
            return
        with self.ledger.open("rb") as source:
            for line_no, line in enumerate(source, 1):
                if not line.endswith(b"\n"):
                    raise ValueError(f"ledger line {line_no} lacks framing newline")
                yield json.loads(line)

    def head(self) -> tuple[int, str]:
        seq, digest = 0, GENESIS
        if self.ledger.exists():
            with self.ledger.open("rb") as source:
                for line in source:
                    row = json.loads(line)
                    seq, digest = row["seq"], row["hash"]
        return seq, digest

    def append_gap(self, gap: dict[str, Any]) -> str:
        prior = GENESIS
        count = 0
        if self.gaps.exists():
            with self.gaps.open("rb") as source:
                for line in source:
                    prior = json.loads(line)["gap_hash"]
                    count += 1
        row = {"v": 1, **gap, "prev_gap_hash": prior}
        row.setdefault("gap_id", f"gap-{count + 1}")
        bounds = row.get("bounds") or {}
        if not any(bounds.get(key) is not None for key in ("ts_from", "ts_to", "eseq_from", "eseq_to")) \
                and not bounds.get("msg_ids"):
            raise ValueError("gap record must carry at least one non-empty bound")
        row["gap_hash"] = record_hash(row, hash_field="gap_hash", prev_field="prev_gap_hash")
        with self.gaps.open("ab") as target:
            target.write(line_bytes(row))
            target.flush()
            os.fsync(target.fileno())
        return row["gap_id"]

    @staticmethod
    def _record_fingerprint(row: dict[str, Any]) -> str:
        # Full identity of a record for batch-collision checks: every
        # field except the volatile chain assignment (seq/prev_hash/hash)
        # and per-source retrieved_at, so a rebuilt retry of the same
        # batch fingerprints identically to what was staged/committed,
        # while any semantic difference (chat, speaker_raw, fidelity,
        # disposition, urgency, record_type, provenance, ...) collides.
        filtered = {key: value for key, value in row.items()
                    if key not in ("seq", "prev_hash", "hash")}
        filtered["v"] = 1
        sources = []
        for provenance in row.get("sources") or []:
            if isinstance(provenance, dict):
                sources.append({key: value for key, value in provenance.items()
                                if key != "retrieved_at"})
            else:
                sources.append(provenance)
        filtered["sources"] = sources
        return json.dumps(filtered, sort_keys=True, ensure_ascii=False,
                          default=str)

    @staticmethod
    def _gap_fingerprint(gap: dict[str, Any]) -> str:
        # Gap identity ignoring discovery time and chain assignment, so a
        # recomputed resume gap matches the staged one.
        filtered = {key: value for key, value in gap.items()
                    if key not in ("discovered_at", "gap_id", "gap_hash",
                                   "prev_gap_hash")}
        return json.dumps(filtered, sort_keys=True, ensure_ascii=False,
                          default=str)

    @staticmethod
    def _is_placeholder(records: list[dict[str, Any]]) -> bool:
        # Explicit staged-replay sentinel used by backfill resume, which
        # no longer holds the original records: [{}] * staged_count.
        return bool(records) and all(row == {} for row in records)

    def _check_committed_batch_collision(self, *, batch_id: str, source: str,
                                         records: list[dict[str, Any]],
                                         merged_into_existing: int,
                                         input_counts: dict[str, int] | None,
                                         source_locators: list[str] | None,
                                         manifest: dict[str, Any]) -> None:
        """A committed batch_id may only be replayed, never reused.

        Returning the existing manifest for different incoming records
        silently drops them. Identical retries (including a deduped
        subset, where the rest merged into existing rows) stay
        idempotent; anything else is a collision and must error so the
        caller can suffix/retry under a fresh batch_id.
        """
        # No pending-batch exemption: a crash after the manifest write
        # still only replays records that are a subset of (or the
        # placeholder for) the committed batch, never foreign records.
        def collision(detail: str) -> ValueError:
            return ValueError(
                f"batch_id collision: {batch_id} already committed with "
                f"different {detail}; refusing to silently drop records")
        if manifest.get("source") != source:
            raise collision("source")
        committed_locators = manifest.get("source_locators") or []
        if source_locators and committed_locators \
                and set(source_locators) != set(committed_locators):
            raise collision("source_locators")
        committed_turns = (manifest.get("input_counts") or {}).get("turns_extracted")
        incoming_turns = (input_counts or {}).get(
            "turns_extracted", len(records) + merged_into_existing)
        if isinstance(committed_turns, int) and incoming_turns != committed_turns:
            raise collision("turn counts")
        if self._is_placeholder(records):
            return
        seq_range = manifest.get("seq_range")
        if not seq_range:
            if records:
                raise collision("records (committed batch appended none)")
            return
        committed: Counter = Counter()
        for row in self.records():
            if seq_range["first"] <= row.get("seq", 0) <= seq_range["last"]:
                committed[self._record_fingerprint(row)] += 1
        for fingerprint, count in Counter(
                self._record_fingerprint(row) for row in records).items():
            if committed[fingerprint] < count:
                raise collision("records")

    def append_batch(self, *, batch_id: str, source: str,
                     records: list[dict[str, Any]], gaps: list[dict[str, Any]] | None = None,
                     input_counts: dict[str, int] | None = None,
                     dedup_counts: dict[str, int] | None = None,
                     merged_into_existing: int = 0,
                     text_conflicts: int = 0,
                     notes: list[str] | None = None,
                     source_locators: list[str] | None = None,
                     merged_seqs: list[int] | None = None) -> dict[str, Any]:
        # Validate everything before creating/touching any chain or
        # staging file, so a rejected batch leaves no partial state.
        if not isinstance(batch_id, str) \
                or not re.fullmatch(r"b\d{8}T\d{6}Z-[a-z_]+-\d{3}", batch_id):
            raise ValueError("invalid batch_id")
        if source not in SOURCES:
            raise ValueError(f"unknown source: {source}")
        if not isinstance(records, list) \
                or not all(isinstance(row, dict) for row in records):
            raise ValueError("records must be a list of objects")
        gaps = gaps or []
        if not isinstance(gaps, list) \
                or not all(isinstance(gap, dict) for gap in gaps):
            raise ValueError("gaps must be a list of objects")
        for name, value in (("merged_into_existing", merged_into_existing),
                            ("text_conflicts", text_conflicts)):
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if text_conflicts > len(records) and not self._is_placeholder(records):
            raise ValueError("text_conflicts cannot exceed appended records")
        if merged_seqs is not None and (not isinstance(merged_seqs, list)
                or not all(type(seq) is int and seq > 0 for seq in merged_seqs)):
            raise ValueError("merged_seqs must be positive ledger sequences")
        for gap in gaps:
            bounds = gap.get("bounds") or {}
            if not isinstance(bounds, dict) \
                    or not any(bounds.get(key) is not None for key in ("ts_from", "ts_to", "eseq_from", "eseq_to")) \
                    and not bounds.get("msg_ids"):
                raise ValueError("gap record must carry at least one non-empty bound")
        manifest_path = self.manifests / f"batch-{batch_id}.json"
        staging = self.manifests / "staging"
        pending = staging / f"{batch_id}.pending.json"
        replaying = manifest_path.exists() or pending.exists()
        placeholder = self._is_placeholder(records)
        if placeholder and not replaying:
            raise ValueError("placeholder records only replay a staged/committed batch")
        if not placeholder:
            for row in records:
                if not isinstance(row.get("text"), str) \
                        or row.get("text_sha256") != hashlib.sha256(
                            row["text"].encode("utf-8")).hexdigest() \
                        or row.get("speaker") not in SPEAKERS \
                        or row.get("fidelity") not in FIDELITY \
                        or row.get("chat_kind") not in CHAT_KINDS \
                        or not isinstance(row.get("chat_id"), str) \
                        or not row["chat_id"] \
                        or not isinstance(row.get("ts_utc"), str) \
                        or not isinstance(row.get("sources"), list) \
                        or not row["sources"] \
                        or not all(isinstance(p, dict)
                                   and p.get("source") in SOURCES
                                   and isinstance(p.get("source_locator"), str)
                                   for p in row["sources"]):
                    raise ValueError("record fails ledger schema validation; "
                                     "batch not committed")
            # MW-02: full record validation before staging/appending.
            for record in records:
                validate_record(record)
        input_counts = input_counts or {"items_seen": len(records), "turns_extracted": len(records),
                                        "skipped_per_item": 0, "skipped_aggregate": 0}
        if not isinstance(input_counts, dict) or not all(
                type(value) is int and value >= 0
                for value in input_counts.values()):
            raise ValueError("input_counts must be non-negative integers")
        # A fresh batch must reconcile exactly. A replay/resume may carry
        # a deduped subset (its own staged rows now merge), so its counts
        # are checked against the staged/committed metadata instead and
        # the manifest is built from that metadata, never from the
        # recomputed resume counts.
        if not replaying and input_counts.get("turns_extracted", 0) \
                != len(records) + merged_into_existing:
            raise ValueError("batch counts do not reconcile; batch not committed")
        # A committed batch (even an empty/all-merged one) leaves both
        # chain files present, so an empty valid well can verify PASS.
        self.ledger.touch(exist_ok=True)
        self.gaps.touch(exist_ok=True)
        if manifest_path.exists():
            manifest_bytes = manifest_path.read_bytes()
            manifest = json.loads(manifest_bytes)
            self._check_committed_batch_collision(
                batch_id=batch_id, source=source, records=records,
                merged_into_existing=merged_into_existing,
                input_counts=input_counts, source_locators=source_locators,
                manifest=manifest)
            indexed = False
            if self.manifest_index.exists():
                with self.manifest_index.open(encoding="utf-8") as source_file:
                    indexed = any(json.loads(line).get("batch_id") == batch_id for line in source_file)
            if not indexed:
                index_row = {"batch_id": batch_id,
                             "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                             "head_hash_after": manifest["hash_range"]["head_hash_after"],
                             "appended": manifest["output_counts"]["appended"] + manifest["output_counts"].get("text_conflicts", 0),
                             "indexed_at": now_utc()}
                with self.manifest_index.open("ab") as target:
                    target.write(line_bytes(index_row)); target.flush(); os.fsync(target.fileno())
            (staging / f"{batch_id}.jsonl").unlink(missing_ok=True)
            (staging / f"{batch_id}.pending.json").unlink(missing_ok=True)
            return manifest
        staged_records = staging / f"{batch_id}.jsonl"
        other_pending = [p for p in staging.glob("*.pending.json") if p != pending] \
            if staging.exists() else []
        if other_pending:
            raise RuntimeError(f"unfinished batch must resume first: {other_pending[0].stem}")
        staging.mkdir(exist_ok=True)
        if not pending.exists():
            before_seq, before_hash = self.head()
            staged_rows: list[dict[str, Any]] = []
            previous = before_hash
            for offset, source_record in enumerate(records, 1):
                row = dict(source_record)
                row["v"] = 1
                row["seq"] = before_seq + offset
                row["prev_hash"] = previous
                row["hash"] = record_hash(row)
                staged_rows.append(row)
                previous = row["hash"]
            temp_records = staged_records.with_suffix(".jsonl.tmp")
            with temp_records.open("wb") as target:
                for row in staged_rows:
                    target.write(line_bytes(row))
                target.flush()
                os.fsync(target.fileno())
            os.replace(temp_records, staged_records)
            metadata = {"batch_id": batch_id, "source": source,
                        "before_seq": before_seq, "before_hash": before_hash,
                        "after_seq": before_seq + len(staged_rows), "after_hash": previous,
                        "input_counts": input_counts, "dedup_counts": dedup_counts or {},
                        "merged_into_existing": merged_into_existing,
                        "merged_seqs": list(merged_seqs or []),
                        "text_conflicts": text_conflicts, "notes": notes or [],
                        "source_locators": source_locators or [], "gaps": gaps}
            temp_pending = pending.with_suffix(".tmp")
            with temp_pending.open("wb") as target:
                target.write(line_bytes(metadata))
                target.flush()
                os.fsync(target.fileno())
            os.replace(temp_pending, pending)
        metadata = json.loads(pending.read_text(encoding="utf-8"))
        if metadata["batch_id"] != batch_id or metadata["source"] != source:
            raise RuntimeError("staged batch identity mismatch")
        # Resuming a staged batch replays the staged rows and ignores the
        # records passed now, so a different batch reusing this batch_id
        # would be silently dropped. Only the same batch may resume it.
        staged_locators = metadata.get("source_locators") or []
        if source_locators and staged_locators \
                and set(source_locators) != set(staged_locators):
            raise ValueError(
                f"batch_id collision: {batch_id} is staged from different "
                "source_locators; refusing to silently drop records")
        staged_turns = (metadata.get("input_counts") or {}).get("turns_extracted")
        if isinstance(staged_turns, int) \
                and input_counts.get("turns_extracted") != staged_turns:
            raise ValueError(
                f"batch_id collision: {batch_id} is staged with different "
                "turn counts; refusing to silently drop records")
        # Verify incoming content against the staged rows before any
        # gap/ledger mutation. Incoming may be the exact staged set, a
        # deduped subset of it (own rows already appended merge on a
        # crash-resume), or the placeholder sentinel; anything else is a
        # different batch reusing this id and must not be dropped.
        with staged_records.open("rb") as staged_file:
            staged_rows = [json.loads(line) for line in staged_file]
        # MW-02 (resume path): staged rows are what will actually
        # append, so validate them before registering gaps or
        # touching the ledger; a poisoned staged batch fails here.
        for staged_row in staged_rows:
            validate_record(staged_row, staged=True)
        if not placeholder:
            staged_fingerprints: Counter = Counter(
                self._record_fingerprint(row) for row in staged_rows)
            for fingerprint, count in Counter(
                    self._record_fingerprint(row) for row in records).items():
                if staged_fingerprints[fingerprint] < count:
                    raise ValueError(
                        f"batch_id collision: {batch_id} is staged with "
                        "different records; refusing to silently drop records")
            staged_gaps: Counter = Counter(
                self._gap_fingerprint(gap) for gap in metadata.get("gaps") or [])
            for fingerprint, count in Counter(
                    self._gap_fingerprint(gap) for gap in gaps).items():
                if staged_gaps[fingerprint] < count:
                    raise ValueError(
                        f"batch_id collision: {batch_id} is staged with "
                        "different gaps; refusing to silently drop records")
        # The staged metadata is authoritative for output accounting: on
        # a crash-resume the caller may recompute merged/conflicts
        # against a ledger already containing this batch's own rows,
        # inflating merged by the already-appended count. Refuse to
        # commit a manifest whose equation cannot verify.
        staged_merged = metadata.get("merged_into_existing", 0)
        staged_conflicts = metadata.get("text_conflicts", 0)
        if type(staged_merged) is not int or type(staged_conflicts) is not int \
                or staged_conflicts > len(staged_rows) \
                or (isinstance(staged_turns, int)
                    and staged_turns != len(staged_rows) + staged_merged):
            raise RuntimeError(
                "staged batch counts do not reconcile; manifest not committed")
        # Register gaps before records and make a retry idempotent by batch + locator.
        gap_ids = []
        existing_gaps: dict[tuple[str, str], str] = {}
        gap_count = 0
        gap_previous = GENESIS
        if self.gaps.exists():
            with self.gaps.open("rb") as source_file:
                for line in source_file:
                    row = json.loads(line)
                    existing_gaps[(row.get("discovered_by", ""), row.get("evidence_locator", ""))] = row["gap_id"]
                    gap_count += 1
                    gap_previous = row["gap_hash"]
        pending_gap_lines: list[bytes] = []
        for gap in metadata["gaps"]:
            key = (batch_id, gap.get("evidence_locator", ""))
            existing_id = existing_gaps.get(key)
            if existing_id:
                gap_ids.append(existing_id)
                continue
            row = {"v": 1, **gap, "prev_gap_hash": gap_previous}
            row.setdefault("gap_id", f"gap-{gap_count + 1}")
            bounds = row.get("bounds") or {}
            if not any(bounds.get(field) is not None for field in ("ts_from", "ts_to", "eseq_from", "eseq_to")) \
                    and not bounds.get("msg_ids"):
                raise ValueError("gap record must carry at least one non-empty bound")
            row["gap_hash"] = record_hash(row, hash_field="gap_hash", prev_field="prev_gap_hash")
            gap_ids.append(row["gap_id"])
            existing_gaps[key] = row["gap_id"]
            gap_count += 1
            gap_previous = row["gap_hash"]
            pending_gap_lines.append(line_bytes(row))
            if len(pending_gap_lines) >= 1000:
                with self.gaps.open("ab") as target:
                    target.write(b"".join(pending_gap_lines))
                    target.flush()
                    os.fsync(target.fileno())
                pending_gap_lines.clear()
        if pending_gap_lines:
            with self.gaps.open("ab") as target:
                target.write(b"".join(pending_gap_lines))
                target.flush()
                os.fsync(target.fileno())
        with staged_records.open("rb") as staged_file:
            staged_rows = [json.loads(line) for line in staged_file]
        before_seq, before_hash = metadata["before_seq"], metadata["before_hash"]
        head_seq, head_hash = self.head()
        if head_seq < before_seq or (head_seq == before_seq and head_hash != before_hash):
            raise RuntimeError("ledger head no longer matches staged batch base")
        already = max(0, head_seq - before_seq)
        if already > len(staged_rows):
            raise RuntimeError("ledger advanced past unfinished staged batch")
        if already:
            with self.ledger.open("rb") as current, staged_records.open("rb") as staged:
                for _ in range(before_seq):
                    current.readline()
                for offset in range(already):
                    if current.readline() != staged.readline():
                        raise RuntimeError(f"staged batch continuity mismatch at seq {before_seq + offset + 1}")
        if already < len(staged_rows):
            with self.ledger.open("ab") as target, staged_records.open("rb") as staged:
                for _ in range(already):
                    staged.readline()
                import shutil
                shutil.copyfileobj(staged, target, length=1024 * 1024)
                target.flush()
                os.fsync(target.fileno())
        appended = staged_rows
        previous = metadata["after_hash"]
        if appended:
            verified_seq, verified_hash = self.head()
            if verified_seq != metadata["after_seq"] or verified_hash != previous:
                raise RuntimeError("staged batch did not reach its expected chain head")
        fidelity_counts = {key: 0 for key in sorted(FIDELITY)}
        for row in appended:
            fidelity_counts[row["fidelity"]] += 1
        output_counts = {"appended": len(appended) - staged_conflicts,
                         "merged_into_existing": staged_merged,
                         "text_conflicts": staged_conflicts, "ts_conflicts": 0,
                         "gaps_registered": len(gap_ids)}
        manifest = {
            "v": 1, "batch_id": batch_id, "created_at": now_utc(),
            "tool": {"name": "memory-well", "version": "0.1.0"},
            "source": source, "source_locators": metadata["source_locators"],
            "input_counts": metadata["input_counts"], "output_counts": output_counts,
            "fidelity_counts": fidelity_counts,
            "dedup_counts": metadata["dedup_counts"] or {"by_message_id": 0, "by_eseq": 0,
                                             "by_composite": 0, "no_match": len(appended)},
            "seq_range": ({"first": appended[0]["seq"], "last": appended[-1]["seq"]}
                          if appended else None),
            "hash_range": {"prev_hash_before": before_hash, "head_hash_after": previous},
            "gap_ids": gap_ids, "notes": metadata["notes"],
            "merged_into_seqs": list(metadata.get("merged_seqs") or []),
        }
        manifest_bytes = line_bytes(manifest).rstrip(b"\n")
        temp = manifest_path.with_suffix(".json.tmp")
        with temp.open("wb") as target:
            target.write(manifest_bytes)
            target.flush()
            os.fsync(target.fileno())
        os.replace(temp, manifest_path)
        index_row = {"batch_id": batch_id,
                     "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                     "head_hash_after": previous, "appended": len(appended),
                     "indexed_at": now_utc()}
        indexed = False
        if self.manifest_index.exists():
            with self.manifest_index.open(encoding="utf-8") as source_file:
                indexed = any(json.loads(line).get("batch_id") == batch_id for line in source_file)
        if not indexed:
            with self.manifest_index.open("ab") as target:
                target.write(line_bytes(index_row))
                target.flush()
                os.fsync(target.fileno())
        staged_records.unlink(missing_ok=True)
        pending.unlink(missing_ok=True)
        return manifest


def make_record(*, ts_raw: str | None, chat_id: str, chat_kind: str,
                speaker: str, speaker_raw: Any, text: str, fidelity: str,
                source: str, source_id: str | None, source_seq: int | None,
                source_locator: str, batch_id: str, retrieved_at: str | None = None,
                urgency: str | None = None, disposition: str | None = None,
                stream_lane: str | None = None,
                transcript_surface: str | None = None) -> dict[str, Any]:
    if chat_kind not in CHAT_KINDS or speaker not in SPEAKERS or fidelity not in FIDELITY:
        raise ValueError("invalid chat_kind, speaker, or fidelity")
    if source not in SOURCES:
        raise ValueError(f"unknown provenance source {source}")
    if not isinstance(text, str):
        raise ValueError("text must be a string; withheld/null bodies belong in gaps")
    timestamp, precision, flags = parse_timestamp(ts_raw)
    text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    provenance = {"source": source, "source_id": source_id,
                  "source_seq": source_seq, "source_locator": source_locator,
                  "source_ts_raw": ts_raw, "source_text_sha256": text_hash,
                  "disposition": disposition,
                  "retrieved_at": retrieved_at or now_utc(), "batch_id": batch_id}
    sensitive = bool(re.search(
        r"(?i)(?:password|passwd|api[_ -]?key|access[_ -]?token|secret|private[_ -]?key)\s*[:=]\s*\S+|\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,})\b",
        text))
    return {"ts_utc": timestamp, "ts_local": local_timestamp(timestamp),
            "ts_precision": precision, "ts_flags": flags,
            "chat_id": chat_id, "chat_kind": chat_kind,
            "stream_lane": stream_lane, "transcript_surface": transcript_surface,
            "speaker": speaker, "speaker_raw": speaker_raw, "text": text,
            "text_sha256": text_hash, "fidelity": fidelity, "urgency": urgency,
            "sources": [provenance], "sensitive": sensitive}
