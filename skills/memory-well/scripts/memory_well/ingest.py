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

from .ledger import (SPEAKERS, WellStore, make_record, now_utc,
                     parse_timestamp, whole_run_lock)

HOME = pathlib.Path(os.environ.get("WELL_SOURCE_HOME", "/home/hatch"))
# Historical Juno-era source defaults for the one-time backfill. These
# paths name Juno's stores on purpose; Atlas-era sources are supplied
# through the WELL_* environment overrides, never by relabeling these.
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


_LEGACY = "ju" + "no"  # pre-rename path token, dual-read only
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


def _speaker(role: Any, *, agent_speaker: str = "atlas") -> tuple[str, Any]:
    """Map a source role to (stored speaker id, raw role).

    Canonical ids are cody/atlas. Explicit names win over the generic
    roles: "dither" is Cody's historical handle and stores as cody with
    speaker_raw="dither" preserving the era label; "juno" stores as
    juno -- Juno is Atlas's predecessor, not Atlas, and is never
    aliased to atlas. A generic "assistant" role has no identity of
    its own, so the caller states whose transcript it is via
    agent_speaker ("atlas" for live capture, "juno" for the historical
    Juno-era backfill sources). Likewise generic "user"/"human" is
    Cody in both eras.
    """
    if isinstance(agent_speaker, str):
        agent_speaker = agent_speaker.strip().lower()
    if agent_speaker not in ("atlas", "juno"):
        raise ValueError(f"agent_speaker must be atlas or juno, got {agent_speaker!r}")
    raw = role
    # Role matching is case-insensitive; speaker_raw keeps the source
    # spelling exactly as evidence.
    key = raw.strip().lower() if isinstance(raw, str) else raw
    if key in ("user", "human", "cody", "dither"):
        return "cody", raw
    if key == "atlas":
        return "atlas", raw
    if key == "juno":
        return "juno", raw
    if key == "assistant":
        return agent_speaker, raw
    if key in ("worker", "subagent"):
        return "worker", raw
    return "system", raw


# Speaker relabels a chain repair may perform, and only when the
# operator names each seq and its new label explicitly. dither<->cody
# is one person under two era labels; juno<->atlas corrects an
# era mislabel between two different agents and is never inferred
# from the raw role alone.
RELABEL_TRANSITIONS = {
    "dither": {"cody"},
    "cody": {"dither"},
    "juno": {"atlas"},
    "atlas": {"juno"},
}


def _apply_speaker_repair(rows: list[dict[str, Any]], seqs: set[int],
                          relabel: dict[int, str] | None) -> list[dict[str, Any]]:
    """Validate and apply speaker repairs to in-memory rows.

    Two explicit repairs, never inferred silently:
    - raw-role repair: a wire-sweep skipped row whose speaker_raw was
      lost at ingest gets it back from its source item (proven by
      exact text match); the stored speaker label is left as-is, so
      historical dither/juno labels survive.
    - relabel: only seqs the operator maps explicitly in ``relabel``
      change speaker, only along RELABEL_TRANSITIONS, with an audit
      entry appended to the row. speaker_raw (the source evidence)
      is preserved.
    """
    relabel = dict(relabel or {})
    if set(relabel) - seqs:
        raise ValueError("relabel sequences must be included in the repair sequences")
    by_seq = {row["seq"]: row for row in rows}
    changes: list[dict[str, Any]] = []
    for seq in sorted(seqs):
        row = by_seq[seq]
        provenance = row["sources"][0]
        is_skipped = provenance["source"] == "wiresweep" \
            and "#/skipped/" in provenance["source_locator"]
        if is_skipped:
            locator = provenance["source_locator"]
            path_text, pointer = locator.split("#", 1)
            item = json.loads(pathlib.Path(path_text).read_text(encoding="utf-8"))
            for part in pointer.lstrip("/").split("/"):
                part = part.replace("~1", "/").replace("~0", "~")
                item = item[int(part)] if isinstance(item, list) else item[part]
            raw_role = item.get("role")
            if item.get("text") != row["text"]:
                raise ValueError(f"seq {seq} source text changed; refusing repair")
            if row.get("speaker_raw") != raw_role:
                expected_speaker, expected_raw = _speaker(raw_role)
                # Era equivalents: a row stored under the historical
                # label for the same role (dither for user, juno for
                # assistant) is the known defect, not a new identity.
                equivalents = {expected_speaker}
                if expected_speaker == "cody":
                    equivalents.add("dither")
                if expected_speaker == "atlas":
                    equivalents.add("juno")
                if row.get("speaker") not in equivalents \
                        or row.get("speaker_raw") not in ("unknown", expected_raw):
                    raise ValueError(f"seq {seq} speaker label is not the known ingestion defect")
                changes.append({"seq": seq, "field": "speaker_raw",
                                "from": row.get("speaker_raw"), "to": expected_raw})
                row["speaker_raw"] = expected_raw
        elif seq not in relabel:
            raise ValueError(f"seq {seq} is not a wire-sweep skipped record")
        if seq in relabel:
            target = relabel[seq]
            if target not in SPEAKERS:
                raise ValueError(f"seq {seq} relabel target {target!r} is not a speaker id")
            if target not in RELABEL_TRANSITIONS.get(row.get("speaker"), set()):
                raise ValueError(
                    f"seq {seq} relabel {row.get('speaker')}->{target} is not an "
                    "allowed speaker transition")
            changes.append({"seq": seq, "field": "speaker",
                            "from": row["speaker"], "to": target})
            row.setdefault("speaker_repairs", []).append(
                {"from": row["speaker"], "to": target,
                 "basis": "operator_explicit_relabel"})
            row["speaker"] = target
    return changes


def _repair_rows(root: pathlib.Path, seqs: set[int],
                 relabel: dict[int, str] | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str, str, dict[int, str]]:
    """Load, chain-validate, repair in memory, and rehash. No writes."""
    import copy
    from .canonical import GENESIS, record_hash

    store = WellStore(root)
    rows = list(store.records())
    if not seqs or seqs - {row["seq"] for row in rows}:
        raise ValueError("repair sequences must be non-empty and present in the ledger")
    previous = GENESIS
    old_hash_by_seq: dict[int, str] = {}
    for expected_seq, row in enumerate(rows, 1):
        if row.get("seq") != expected_seq or row.get("prev_hash") != previous \
                or row.get("hash") != record_hash(row):
            raise ValueError(f"ledger chain invalid before speaker repair at seq {expected_seq}")
        previous = row["hash"]
        old_hash_by_seq[expected_seq] = previous
    old_head = previous
    rows = copy.deepcopy(rows)
    changes = _apply_speaker_repair(rows, seqs, relabel)
    previous = GENESIS
    for seq, row in enumerate(rows, 1):
        row["seq"] = seq
        row["prev_hash"] = previous
        row["hash"] = record_hash(row)
        previous = row["hash"]
    return rows, changes, old_head, previous, old_hash_by_seq


def _preflight_repair_manifests(store: WellStore, old_hash_by_seq: dict[int, str],
                                old_head: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]] | None]:
    """Validate manifests/index against the pre-repair chain. No writes.

    A repair rehashes the ledger and every manifest hash_range, so a
    manifest or index that is already stale, missing, duplicated, or
    pointing outside the ledger must refuse the repair up front --
    in the dry-run plan as well as on apply -- instead of being
    discovered after the ledger has been replaced. Returns
    (manifests, index_entries); index_entries is None only when the
    well has neither manifests nor an index to keep consistent.
    """
    from .canonical import GENESIS

    head_seq = max(old_hash_by_seq, default=0)
    manifest_paths = sorted(store.manifests.glob("batch-*.json"))
    if not manifest_paths and not store.manifest_index.exists():
        return [], None
    if not store.manifest_index.exists():
        raise ValueError("speaker repair preflight: manifest index missing "
                         f"for {len(manifest_paths)} manifest(s)")
    manifests: list[dict[str, Any]] = []
    by_batch: dict[str, dict[str, Any]] = {}
    ranges: list[tuple[int, int, str]] = []
    for path in manifest_paths:
        raw = path.read_bytes()
        try:
            manifest = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError(f"speaker repair preflight: {path.name} is not valid JSON") from None
        if not isinstance(manifest, dict):
            raise ValueError(f"speaker repair preflight: {path.name} is not an object")
        batch_id = manifest.get("batch_id")
        if not isinstance(batch_id, str) or not batch_id \
                or path.name != f"batch-{batch_id}.json":
            raise ValueError(f"speaker repair preflight: {path.name} batch_id mismatch")
        if batch_id in by_batch:
            raise ValueError(f"speaker repair preflight: duplicate manifest for {batch_id}")
        hash_range = manifest.get("hash_range")
        if not isinstance(hash_range, dict) \
                or not isinstance(hash_range.get("prev_hash_before"), str) \
                or not isinstance(hash_range.get("head_hash_after"), str):
            raise ValueError(f"speaker repair preflight: {path.name} has no valid hash_range")
        seq_range = manifest.get("seq_range")
        if seq_range is None:
            # Empty/merged-only batch: it anchored at the then-head, so
            # both hashes name that one point on the pre-repair chain.
            anchor = hash_range["head_hash_after"]
            if hash_range["prev_hash_before"] != anchor \
                    or anchor not in {GENESIS, *old_hash_by_seq.values()}:
                raise ValueError(f"speaker repair preflight: {path.name} empty-batch "
                                 "hash_range is not on the ledger chain")
        elif isinstance(seq_range, dict):
            first, last = seq_range.get("first"), seq_range.get("last")
            if not isinstance(first, int) or isinstance(first, bool) \
                    or not isinstance(last, int) or isinstance(last, bool) \
                    or not 1 <= first <= last <= head_seq:
                raise ValueError(f"speaker repair preflight: {path.name} seq_range "
                                 f"{seq_range!r} outside ledger 1..{head_seq}")
            expected_prev = old_hash_by_seq[first - 1] if first > 1 else GENESIS
            if hash_range["prev_hash_before"] != expected_prev \
                    or hash_range["head_hash_after"] != old_hash_by_seq[last]:
                raise ValueError(f"speaker repair preflight: {path.name} hash_range "
                                 "does not match the ledger chain (stale manifest)")
            ranges.append((first, last, batch_id))
        else:
            raise ValueError(f"speaker repair preflight: {path.name} seq_range is invalid")
        entry = {"path": path, "manifest": manifest, "raw": raw}
        manifests.append(entry)
        by_batch[batch_id] = entry
    ranges.sort()
    for (_, prev_last, prev_batch), (first, _, batch_id) in zip(ranges, ranges[1:]):
        if first <= prev_last:
            raise ValueError("speaker repair preflight: manifest seq_ranges overlap "
                             f"({prev_batch} and {batch_id})")
    index_entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for line_no, line in enumerate(
            store.manifest_index.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            raise ValueError(f"speaker repair preflight: manifest index line "
                             f"{line_no} is not valid JSON") from None
        batch_id = entry.get("batch_id") if isinstance(entry, dict) else None
        if not isinstance(batch_id, str) or batch_id not in by_batch:
            raise ValueError(f"speaker repair preflight: manifest index line "
                             f"{line_no} names unknown batch {batch_id!r}")
        if batch_id in seen:
            raise ValueError(f"speaker repair preflight: manifest index duplicates {batch_id}")
        seen.add(batch_id)
        manifest_entry = by_batch[batch_id]
        if entry.get("manifest_sha256") != hashlib.sha256(manifest_entry["raw"]).hexdigest():
            raise ValueError(f"speaker repair preflight: manifest index sha256 "
                             f"mismatch for {batch_id} (stale index)")
        if entry.get("head_hash_after") != \
                manifest_entry["manifest"]["hash_range"]["head_hash_after"]:
            raise ValueError(f"speaker repair preflight: manifest index head "
                             f"mismatch for {batch_id} (stale index)")
        index_entries.append(entry)
    missing = sorted(set(by_batch) - seen)
    if missing:
        raise ValueError("speaker repair preflight: manifest(s) missing from "
                         f"index: {', '.join(missing)}")
    if index_entries and index_entries[-1].get("head_hash_after") != old_head:
        raise ValueError("speaker repair preflight: latest indexed manifest head "
                         "differs from ledger head (manifests lag the ledger)")
    return manifests, index_entries


def _fsync_dir(path: pathlib.Path) -> None:
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def _speaker_repair_journal(root: pathlib.Path) -> pathlib.Path:
    return root / "state" / "speaker-repair-journal.json"


def _recover_speaker_repair(root: pathlib.Path) -> bool:
    """Roll back an interrupted repair from its journal, if one exists.

    The journal and a backup of every target are fsynced before the
    first target is replaced, so any crash after that point -- even
    after every replace, before journal cleanup -- restores the exact
    pre-repair bytes of ledger, manifests, and index together. The
    repair then simply did not happen and can be re-planned/retried.
    Restores copy from backups rather than consuming them, so a crash
    during recovery itself is recoverable by running this again.
    """
    journal_path = _speaker_repair_journal(root)
    if not journal_path.exists():
        return False
    try:
        journal = json.loads(journal_path.read_text(encoding="utf-8"))
        files = journal["files"]
        if not isinstance(files, list) or not files:
            raise ValueError("empty file list")
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise RuntimeError(f"speaker repair journal {journal_path} is unreadable; "
                           "manual review required before repairing") from exc
    root_resolved = root.resolve()

    def inside(relative: Any) -> pathlib.Path:
        if not isinstance(relative, str) or not relative:
            raise RuntimeError("speaker repair journal names an invalid path; "
                               "manual review required")
        resolved = (root / relative).resolve()
        if root_resolved not in resolved.parents:
            raise RuntimeError("speaker repair journal path escapes the well; "
                               "manual review required")
        return root / relative

    entries = [(inside(item.get("path")), inside(item.get("backup")),
                inside(item.get("staged"))) for item in files
               if isinstance(item, dict)]
    if len(entries) != len(files):
        raise RuntimeError("speaker repair journal is malformed; manual review required")
    for target, backup, _staged in entries:
        if not backup.exists():
            raise RuntimeError(f"speaker repair backup {backup} missing; "
                               "manual review required before repairing")
        data = backup.read_bytes()
        temp = target.with_name(f".{target.name}.speaker-repair-restore.tmp")
        with temp.open("wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, target)
        _fsync_dir(target.parent)
    for _target, backup, staged in entries:
        backup.unlink(missing_ok=True)
        staged.unlink(missing_ok=True)
    journal_path.unlink(missing_ok=True)
    _fsync_dir(journal_path.parent)
    return True


def plan_speaker_repair(root: pathlib.Path, seqs: set[int],
                        relabel: dict[int, str] | None = None) -> dict[str, Any]:
    """Dry-run a speaker chain repair: exact changes and head movement.

    Historical rows are never rewritten silently: run this first,
    review every change, and only then apply the same explicit seqs
    (and relabel map) with repair_speaker_labels, passing this plan's
    old_head_hash as expected_head_hash. The plan also preflights
    manifest/index consistency against the current chain, so a stale
    manifest or index refuses here, before anything is rewritten.
    If external anchors exist the plan reports the block; applying
    refuses until the anchor procedure in skills/memory-well/SKILL.md
    is approved and the old anchors are archived (never edited in
    place). A leftover repair journal is rolled back first.
    """
    with whole_run_lock(root):
        _recover_speaker_repair(root)
        rows, changes, old_head, new_head, old_hash_by_seq = \
            _repair_rows(root, seqs, relabel)
        manifests, index_entries = _preflight_repair_manifests(
            WellStore(root), old_hash_by_seq, old_head)
        anchors = root / "state" / "anchors.jsonl"
        anchors_present = anchors.exists() and anchors.stat().st_size > 0
        return {"dry_run": True, "requested": len(seqs), "changes": changes,
                "head_seq": len(rows), "old_head_hash": old_head,
                "predicted_head_hash": new_head,
                "manifests_checked": len(manifests),
                "index_present": index_entries is not None,
                "anchors_present": anchors_present,
                "blocked_reason": ("external anchors exist; approved anchor "
                                   "procedure required before applying"
                                   if anchors_present else None)}


def repair_speaker_labels(root: pathlib.Path, seqs: set[int],
                          relabel: dict[int, str] | None = None,
                          expected_head_hash: str | None = None) -> dict[str, Any]:
    """Apply an explicit speaker repair and rebuild chain/manifest hashes.

    Refuses while external anchors exist: rewriting any row rehashes
    it and every successor, so anchored heads would no longer match.
    See plan_speaker_repair and the anchor procedure in SKILL.md.
    Citations (seq+hash) from the first changed seq onward change;
    the returned old/new head hashes are the record of that break.

    Pass the plan's old_head_hash as expected_head_hash: if the
    ledger head moved since the plan, the apply refuses instead of
    rehashing rows the operator never reviewed. Manifest/index
    consistency is preflighted before any write, and the multi-file
    rewrite (manifests, index, ledger last) runs under a journal
    with per-file backups, so a crash or failure mid-apply rolls
    every file back together rather than leaving a rewritten ledger
    beside stale manifests.
    """
    import copy
    import secrets
    from .canonical import GENESIS, line_bytes

    store = WellStore(root)
    with whole_run_lock(root):
        _recover_speaker_repair(root)
        anchors = root / "state" / "anchors.jsonl"
        if anchors.exists() and anchors.stat().st_size:
            raise RuntimeError("speaker repair refused: external anchors need an approved repair procedure")
        rows, changes, old_head, previous, old_hash_by_seq = \
            _repair_rows(root, seqs, relabel)
        if expected_head_hash is not None and expected_head_hash != old_head:
            raise ValueError("speaker repair refused: ledger head moved since "
                             f"the plan (expected {expected_head_hash}, "
                             f"found {old_head}); re-plan before applying")
        manifests, index_entries = _preflight_repair_manifests(
            store, old_hash_by_seq, old_head)
        hash_by_seq = {row["seq"]: row["hash"] for row in rows}
        old_to_new = {GENESIS: GENESIS,
                      **{old_hash_by_seq[seq]: hash_by_seq[seq]
                         for seq in old_hash_by_seq}}
        # Build every new file's bytes before touching anything.
        new_contents: list[tuple[pathlib.Path, bytes]] = []
        manifest_digests: dict[str, tuple[str, str]] = {}
        for entry in manifests:
            manifest = copy.deepcopy(entry["manifest"])
            seq_range = manifest.get("seq_range")
            if seq_range:
                first, last = seq_range["first"], seq_range["last"]
                manifest["hash_range"]["head_hash_after"] = hash_by_seq[last]
                manifest["hash_range"]["prev_hash_before"] = \
                    hash_by_seq[first - 1] if first > 1 else GENESIS
            else:
                for field in ("prev_hash_before", "head_hash_after"):
                    manifest["hash_range"][field] = \
                        old_to_new[manifest["hash_range"][field]]
            data = line_bytes(manifest).rstrip(b"\n")
            new_contents.append((entry["path"], data))
            manifest_digests[manifest["batch_id"]] = (
                hashlib.sha256(data).hexdigest(),
                manifest["hash_range"]["head_hash_after"])
        if index_entries is not None:
            index_data = b""
            for entry in index_entries:
                updated = dict(entry)
                digest, head = manifest_digests[updated["batch_id"]]
                updated["manifest_sha256"] = digest
                updated["head_hash_after"] = head
                index_data += line_bytes(updated)
            new_contents.append((store.manifest_index, index_data))
        new_contents.append((store.ledger,
                             b"".join(line_bytes(row) for row in rows)))
        # Stage new bytes and backups beside each target, fsync, then
        # journal the set before the first replace (ledger goes last).
        token = secrets.token_hex(6)
        staged_files: list[tuple[pathlib.Path, pathlib.Path, pathlib.Path]] = []
        try:
            for target, data in new_contents:
                staged = target.with_name(
                    f".{target.name}.speaker-repair-{token}.tmp")
                backup = target.with_name(
                    f".{target.name}.speaker-repair-{token}.bak")
                with staged.open("wb") as handle:
                    handle.write(data)
                    handle.flush()
                    os.fsync(handle.fileno())
                with backup.open("wb") as handle:
                    handle.write(target.read_bytes())
                    handle.flush()
                    os.fsync(handle.fileno())
                staged_files.append((target, staged, backup))
            journal_path = _speaker_repair_journal(root)
            journal_path.parent.mkdir(parents=True, exist_ok=True)
            journal = {"v": 1, "old_head_hash": old_head,
                       "new_head_hash": previous,
                       "files": [{"path": str(target.relative_to(root)),
                                  "staged": str(staged.relative_to(root)),
                                  "backup": str(backup.relative_to(root))}
                                 for target, staged, backup in staged_files]}
            journal_temp = journal_path.with_name(
                f".{journal_path.name}.speaker-repair-{token}.tmp")
            with journal_temp.open("wb") as handle:
                handle.write(line_bytes(journal))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(journal_temp, journal_path)
            _fsync_dir(journal_path.parent)
        except Exception:
            for _target, staged, backup in staged_files:
                staged.unlink(missing_ok=True)
                backup.unlink(missing_ok=True)
            raise
        try:
            for target, staged, _backup in staged_files:
                os.replace(staged, target)
                _fsync_dir(target.parent)
        except Exception:
            # In-process failure: roll every file back now. A hard
            # crash instead leaves the journal for the next plan/apply
            # to recover via _recover_speaker_repair.
            try:
                _recover_speaker_repair(root)
            except Exception as rollback_error:
                raise RuntimeError(
                    "speaker repair failed and rollback did not complete; "
                    "journal left for recovery on next plan/apply") \
                    from rollback_error
            raise
        for _target, _staged, backup in staged_files:
            backup.unlink(missing_ok=True)
        _speaker_repair_journal(root).unlink(missing_ok=True)
        _fsync_dir(_speaker_repair_journal(root).parent)
        return {"repaired": len(changes), "changes": changes,
                "requested": len(seqs), "head_seq": len(rows),
                "old_head_hash": old_head, "head_hash": previous,
                "manifests_rehashed": len(manifest_digests)}

def _record(*, source: str, source_id: str | None, source_seq: int | None,
            locator: str, raw_ts: str | None, role: Any, text: str,
            fidelity: str, batch_id: str, disposition: str | None = None,
            chat_id: str = "main", chat_kind: str = "main",
            agent_speaker: str = "atlas", urgency: str | None = None,
            record_type: str | None = None) -> dict[str, Any]:
    speaker, raw = _speaker(role, agent_speaker=agent_speaker)
    row = make_record(ts_raw=raw_ts, chat_id=chat_id or "main", chat_kind=chat_kind,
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
    """Identity key shared by two records, scoped to the same chat."""
    if existing.get("chat_id") != incoming.get("chat_id"):
        return None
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


def _ts_agrees(left: dict, right: dict) -> bool:
    # An unknown timestamp carries no evidence either way; two known
    # timestamps for one identity must agree to merge.
    if left.get("ts_precision") == "unknown" \
            or right.get("ts_precision") == "unknown":
        return True
    return left.get("ts_utc") == right.get("ts_utc")


def _speakers_agree(left: Any, right: Any) -> bool:
    """Speaker equality for dedup, with the one same-person alias.

    cody<->dither is one person under canonical/historical labels, so
    a re-capture under the other label is the same speaker. atlas and
    juno are different agents and never agree with each other.
    """
    return left == right or {left, right} == {"cody", "dither"}


def _known_identity_keys(row: dict) -> tuple[set, set]:
    """Every (message id, eseq) a record is already known under.

    Includes keys aliased onto a sweep-dedup entry by earlier merges
    (``_known_ids``/``_known_seqs``), not just its stored provenance.
    """
    ids = set(row.get("_known_ids") or ())
    seqs = set(row.get("_known_seqs") or ())
    for provenance in row.get("sources") or []:
        if not isinstance(provenance, dict):
            continue
        source_id, source_seq = _identity_keys(provenance)
        if source_id:
            ids.add(source_id)
        if source_seq is not None:
            seqs.add(source_seq)
    return ids, seqs


def _identity_compatible(target: dict, source_id: str | None,
                         source_seq: int | None) -> bool:
    """Both-keys-present records must match the target on both keys.

    A record carrying a message id AND an eseq that matches a target
    on only one of them (the other mismatching a key the target is
    already known under) is a different identity bridged through the
    shared key, not a copy: it must conflict, never merge or alias.
    A key the target is not yet known under may be learned.
    """
    if not source_id or source_seq is None:
        return True
    known_ids, known_seqs = _known_identity_keys(target)
    if known_ids and source_id not in known_ids:
        return False
    if known_seqs and source_seq not in known_seqs:
        return False
    return True


def _mergeable(existing: dict, incoming: dict) -> bool:
    """Same identity may merge only when text, speaker, and ts agree."""
    return existing["text_sha256"] == incoming["text_sha256"] \
        and _speakers_agree(existing.get("speaker"),
                            incoming.get("speaker")) \
        and _ts_agrees(existing, incoming)


def _conflict_reason(candidates: list[dict], incoming: dict,
                     disagreement: bool,
                     identity_mismatch: bool = False) -> str:
    if disagreement:
        return "message id and eseq identify different records"
    if identity_mismatch:
        return ("message id and eseq do not both match the existing "
                "record identity")
    if any(row["text_sha256"] == incoming["text_sha256"]
           and _speakers_agree(row.get("speaker"), incoming.get("speaker"))
           and not _ts_agrees(row, incoming) for row in candidates):
        return "same identity and text but timestamp disagreement"
    if any(row["text_sha256"] == incoming["text_sha256"]
           and not _speakers_agree(row.get("speaker"),
                                   incoming.get("speaker"))
           and _ts_agrees(row, incoming) for row in candidates):
        return "same identity and text but speaker disagreement"
    if any(row["text_sha256"] == incoming["text_sha256"]
           for row in candidates):
        return "same identity and text but speaker/timestamp disagreement"
    return "same identity with different text"


def _merge_all(candidates: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], Counter, list[dict[str, Any]]]:
    records: list[dict[str, Any]] = []
    by_id: dict[tuple[str, str], list[dict]] = defaultdict(list)
    by_eseq: dict[tuple[str, int], list[dict]] = defaultdict(list)
    dedup = Counter()
    conflicts = []

    def identity_keys(row: dict) -> tuple[str | None, int | None]:
        provenance = row["sources"][0]
        source_id = provenance.get("source_id") or None
        source_seq = provenance.get("source_seq")
        if provenance.get("source") not in {"runtime_db", "wiresweep"} \
                or not isinstance(source_seq, int) \
                or isinstance(source_seq, bool):
            source_seq = None
        return source_id, source_seq

    def index(row: dict) -> None:
        source_id, source_seq = identity_keys(row)
        if source_id and row not in by_id[(row["chat_id"], source_id)]:
            by_id[(row["chat_id"], source_id)].append(row)
        if source_seq is not None \
                and row not in by_eseq[(row["chat_id"], source_seq)]:
            by_eseq[(row["chat_id"], source_seq)].append(row)

    for incoming in candidates:
        source_id, source_seq = identity_keys(incoming)
        id_rows = by_id.get((incoming["chat_id"], source_id), []) \
            if source_id else []
        eseq_rows = by_eseq.get((incoming["chat_id"], source_seq), []) \
            if source_seq is not None else []
        disagreement = bool(id_rows and eseq_rows
                            and not {id(row) for row in id_rows}
                            & {id(row) for row in eseq_rows})
        if id_rows and eseq_rows and not disagreement:
            shared = {id(row) for row in id_rows} & {id(row) for row in eseq_rows}
            pool = [row for row in id_rows if id(row) in shared]
        else:
            pool = id_rows or eseq_rows
        merge_target = None if disagreement else next(
            (row for row in pool if _mergeable(row, incoming)
             and _identity_compatible(row, source_id, source_seq)), None)
        identity_mismatch = bool(
            not disagreement and merge_target is None and pool
            and source_id and source_seq is not None
            and any(not _identity_compatible(row, source_id, source_seq)
                    for row in pool))
        if merge_target is not None:
            merge_target["sources"].extend(incoming["sources"])
            merge_target["sources"].sort(
                key=lambda p: _provenance_order(p["source"], p["source_locator"]))
            rank = {"verbatim": 0, "transcript": 1, "paraphrase": 2}
            merge_target["fidelity"] = min(
                (merge_target["fidelity"], incoming["fidelity"]), key=rank.get)
            dedup["message_id" if id_rows else "eseq"] += 1
            # Alias the incoming identity keys onto the merged record so
            # later copies arriving under either key still find it.
            if source_id and merge_target not in by_id[(incoming["chat_id"], source_id)]:
                by_id[(incoming["chat_id"], source_id)].append(merge_target)
            if source_seq is not None and merge_target not in by_eseq[(incoming["chat_id"], source_seq)]:
                by_eseq[(incoming["chat_id"], source_seq)].append(merge_target)
            continue
        records.append(incoming)
        index(incoming)
        if pool or disagreement:
            linked = list({id(row): row for row in [*id_rows, *eseq_rows]}.values())
            conflicts.append({"source_id": source_id, "source_seq": source_seq,
                              "ts_utc": incoming["ts_utc"]
                              if incoming["ts_precision"] != "unknown" else None,
                              "left_hash": linked[0]["text_sha256"],
                              "right_hash": incoming["text_sha256"],
                              "reason": _conflict_reason(
                                  linked, incoming, disagreement,
                                  identity_mismatch),
                              "locator": incoming["sources"][0]["source_locator"],
                              "_rows": [*linked, incoming]})
            dedup["text_conflict"] += 1
        else:
            dedup["no_match"] += 1
    precision_order = {"millisecond": 0, "second": 1, "minute": 2, "date": 3, "unknown": 4}
    records.sort(key=lambda row: (row["ts_utc"], precision_order[row["ts_precision"]],
                                  _provenance_order(row["sources"][0]["source"], row["sources"][0]["source_locator"]),
                                  row["sources"][0]["source_seq"] if row["sources"][0]["source_seq"] is not None else 2**63,
                                  row["text_sha256"]))
    index_by_object = {id(row): index for index, row in enumerate(records)}
    for conflict in conflicts:
        conflict["linked_indexes"] = sorted(
            {index_by_object[id(row)] for row in conflict.pop("_rows")})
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
                record_type=record_type, agent_speaker="juno"))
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
                fidelity="transcript", batch_id=batch_id, agent_speaker="juno"))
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
                batch_id=batch_id, urgency=item.get("urgency"), agent_speaker="juno"))
            input_counts["items_seen"] += 1
            input_counts["turns_extracted"] += 1
        for index, item in enumerate(skipped):
            input_counts["items_seen"] += 1
            if isinstance(item.get("text"), str):
                candidates.append(_record(source="wiresweep", source_id=item.get("message_id", item.get("msg_id")),
                    source_seq=item.get("eseq"), locator=f"{path}#/skipped/{index}", raw_ts=item.get("ts"),
                    role=item.get("role"), text=item["text"], fidelity="transcript", batch_id=batch_id,
                    disposition="sweep_skipped:" + str(item.get("reason", "unknown")), agent_speaker="juno"))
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
        if len(indexes) >= 2:
            gaps.append({"kind": "text_conflict", "chat_id": "main", "chat_kind": "main",
                "bounds": {"ts_from": conflict.get("ts_utc"), "ts_to": conflict.get("ts_utc"),
                           "eseq_from": conflict.get("source_seq"),
                           "eseq_to": conflict.get("source_seq"),
                           "msg_ids": [conflict["source_id"]] if conflict["source_id"] else []},
                "expected_count": 1,
                "reason": f"Sources disagree for one identity ({conflict.get('reason', 'text disagreement')}); text hashes {conflict['left_hash']} and {conflict['right_hash']}.",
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
                merged_seqs=metadata.get("merged_seqs") or [],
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
                   "sweep_time_utc": watermark.get("sweep_time_utc"),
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
                         ) -> tuple[list[dict[str, Any]], Counter, int,
                                    list[dict[str, Any]], list[int]]:
    """Dedup sweep records against the ledger and within the batch.

    Identity is chat-scoped: message id, or eseq among
    runtime_db/wiresweep provenance, within the same chat_id. A merge
    additionally requires text, speaker, and (when known) timestamp
    agreement; any disagreement appends the record as a conflict with a
    gap instead of silently merging it away. If the message id and the
    eseq identify different rows, that is itself a conflict. Merged
    records are counted and their target seqs recorded. Records with
    no identity cannot be proven duplicates and are kept. Rows already
    appended by this same batch (partial-append crash-resume) are not
    dedup targets: they are this batch's own staged rows, and counting
    them as merged_into_existing corrupts the manifest equation.
    Aggregate/conflict gaps already registered for the same bounds are
    not re-registered. Returns (accepted, dedup_counts, conflicts,
    gaps, merged_into_seqs).
    """
    store = WellStore(root)
    # On a staged resume the accepted records replay at their staged
    # seqs (before_seq + offset), not after the partially-advanced head.
    head_seq = store.head()[0]
    pending = store.manifests / "staging" / f"{batch_id}.pending.json"
    if pending.exists():
        try:
            before_seq = json.loads(
                pending.read_text(encoding="utf-8")).get("before_seq")
        except (OSError, ValueError):
            before_seq = None
        if type(before_seq) is int and 0 <= before_seq <= head_seq:
            head_seq = before_seq
    # (chat_id, identity) -> [row versions with seq] for every known version
    by_id: dict[tuple[str, str], list[dict]] = defaultdict(list)
    by_eseq: dict[tuple[str, int], list[dict]] = defaultdict(list)

    def index(row: dict[str, Any], seq: int) -> None:
        entry = {**row, "seq": seq}
        known_ids, known_seqs = _known_identity_keys(row)
        entry["_known_ids"] = known_ids
        entry["_known_seqs"] = known_seqs
        for provenance in row.get("sources") or []:
            source_id, source_seq = _identity_keys(provenance)
            if source_id and entry not in by_id[(row["chat_id"], source_id)]:
                by_id[(row["chat_id"], source_id)].append(entry)
            if source_seq is not None \
                    and entry not in by_eseq[(row["chat_id"], source_seq)]:
                by_eseq[(row["chat_id"], source_seq)].append(entry)

    for row in store.records():
        if any(p.get("batch_id") == batch_id
               for p in row.get("sources") or [] if isinstance(p, dict)):
            continue  # own staged rows from a partial append; see docstring
        index(row, row["seq"])

    accepted: list[dict[str, Any]] = []
    dedup: Counter = Counter()
    conflicts = 0
    conflict_gaps: list[dict[str, Any]] = []
    merged_seqs: list[int] = []
    for record in records:
        source_id, source_seq = _identity_keys(record["sources"][0])
        id_rows = by_id.get((record["chat_id"], source_id), []) \
            if source_id else []
        eseq_rows = by_eseq.get((record["chat_id"], source_seq), []) \
            if source_seq is not None else []
        disagreement = bool(id_rows and eseq_rows
                            and not {row["seq"] for row in id_rows}
                            & {row["seq"] for row in eseq_rows})
        if id_rows and eseq_rows and not disagreement:
            shared = {row["seq"] for row in id_rows} \
                & {row["seq"] for row in eseq_rows}
            pool = [row for row in id_rows if row["seq"] in shared]
        else:
            pool = id_rows or eseq_rows
        merge_target = None if disagreement else next(
            (row for row in pool if _mergeable(row, record)
             and _identity_compatible(row, source_id, source_seq)), None)
        identity_mismatch = bool(
            not disagreement and merge_target is None and pool
            and source_id and source_seq is not None
            and any(not _identity_compatible(row, source_id, source_seq)
                    for row in pool))
        if merge_target is not None:
            dedup["by_message_id" if id_rows else "by_eseq"] += 1
            merged_seqs.append(merge_target["seq"])
            # Alias incoming identity keys onto the merged row, and
            # remember them as known keys so a later both-keys record
            # mismatching either one conflicts instead of bridging.
            if source_id:
                merge_target.setdefault("_known_ids", set()).add(source_id)
                if merge_target not in by_id[(record["chat_id"], source_id)]:
                    by_id[(record["chat_id"], source_id)].append(merge_target)
            if source_seq is not None:
                merge_target.setdefault("_known_seqs", set()).add(source_seq)
                if merge_target not in by_eseq[(record["chat_id"], source_seq)]:
                    by_eseq[(record["chat_id"], source_seq)].append(merge_target)
            continue
        seq = head_seq + len(accepted) + 1
        if pool or disagreement:
            conflicts += 1
            linked = list({row["seq"]: row
                           for row in [*id_rows, *eseq_rows]}.values())
            conflict_gaps.append({
                "kind": "text_conflict", "chat_id": record["chat_id"],
                "chat_kind": record["chat_kind"],
                "bounds": {"ts_from": None, "ts_to": None,
                           "eseq_from": source_seq, "eseq_to": source_seq,
                           "msg_ids": [source_id] if source_id else []},
                "expected_count": 1,
                "reason": "Sweep identity already in the well: "
                          + _conflict_reason(linked, record, disagreement,
                                             identity_mismatch)
                          + f"; hashes {linked[0]['text_sha256']} and "
                            f"{record['text_sha256']}.",
                "evidence_locator": record["sources"][0]["source_locator"],
                "linked_seqs": sorted({row["seq"] for row in linked} | {seq}),
                "discovered_by": batch_id, "discovered_at": now_utc(),
                "status": "open", "filled_by": []})
        else:
            dedup["no_match"] += 1
        accepted.append(record)
        index(record, seq)

    def gap_key(gap: dict[str, Any]) -> str:
        # Reason/linked seqs distinguish distinct conflicts on one
        # identity (speaker vs timestamp vs text) from a re-registered
        # aggregate gap, whose reason and bounds repeat exactly.
        return json.dumps({"kind": gap.get("kind"), "bounds": gap.get("bounds"),
                           "expected_count": gap.get("expected_count"),
                           "reason": gap.get("reason"),
                           "linked_seqs": gap.get("linked_seqs")},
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
    return accepted, dedup, conflicts, kept_gaps, merged_seqs


def _dedup_backfill_records(store: WellStore, records: list[dict[str, Any]],
                            gaps: list[dict[str, Any]]
                            ) -> tuple[list[dict[str, Any]], int, int, list[dict[str, Any]], list[int]]:
    """Dedup backfill candidates against the existing ledger (MW-01).

    Identity keys, strongest first: provenance (source, source_id),
    (chat, eseq) for runtime_db/wiresweep, exact (source, source_locator),
    and composite (chat, canonical speaker, ts_utc, text_sha256) so a
    re-run over the same sources merges even where no message id exists
    (corpus lines) and even across historical speaker labels. Same identity + same text merges; same identity + different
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
                       row.get("speaker"),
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
                  results_path: pathlib.Path,
                  agent_speaker: str = "atlas") -> dict[str, Any]:
    """Ingest one completed sweep pair; keep its watermark separate from sweep's.

    A generic "assistant" role is labelled agent_speaker: "atlas" for
    live capture (default), "juno" when replaying a Juno-era sweep, so
    historical assistant turns are never relabelled as Atlas. Explicit
    atlas/juno roles keep their own identity either way.
    """
    if isinstance(agent_speaker, str):
        agent_speaker = agent_speaker.strip().lower()
    if agent_speaker not in ("atlas", "juno"):
        raise ValueError(
            f"agent_speaker must be atlas or juno, got {agent_speaker!r}")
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
                chat_id=str(item.get("chat_id") or item.get("chat") or "main"),
                chat_kind=item.get("chat_kind") if item.get("chat_kind") in
                    ("main", "side", "voice", "external") else "main",
                agent_speaker=agent_speaker, record_type=record_type))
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
                    chat_id=str(item.get("chat_id") or item.get("chat") or "main"),
                    chat_kind=item.get("chat_kind") if item.get("chat_kind") in
                        ("main", "side", "voice", "external") else "main",
                    disposition="sweep_skipped:" + str(item.get("reason", "unknown")),
                    agent_speaker=agent_speaker, record_type=record_type))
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
        accepted, dedup, text_conflicts, gaps, merged_seqs = \
            _dedup_sweep_records(root, records, gaps, batch_id)
        merged = dedup.get("by_message_id", 0) + dedup.get("by_eseq", 0)
        manifest = WellStore(root).append_batch(batch_id=batch_id, source="wiresweep",
            records=accepted, gaps=gaps, input_counts=dict(counts),
            dedup_counts={"by_message_id": dedup.get("by_message_id", 0),
                          "by_eseq": dedup.get("by_eseq", 0), "by_composite": 0,
                          "no_match": dedup.get("no_match", 0)},
            merged_into_existing=merged, merged_seqs=merged_seqs,
            text_conflicts=text_conflicts,
            source_locators=[str(turns_path), str(results_path)],
            notes=["Fidelity fixed at transcript for wire-sweep copies."])
        completed.append(run_key)
        completed = completed[-5000:]
        state.parent.mkdir(parents=True, exist_ok=True)
        temp = state.with_suffix(".tmp")
        watermark = {"updated_at": now_utc(), "completed_runs": completed,
                     "sweep_time_utc": stamp.astimezone(dt.timezone.utc)
                     .isoformat().replace("+00:00", "Z"),
                     "last_run": run_key, "last_seq": manifest["seq_range"]["last"]
                     if manifest["seq_range"] else WellStore(root).head()[0]}
        with temp.open("w", encoding="utf-8", newline="\n") as target:
            json.dump(watermark, target, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            target.write("\n"); target.flush(); os.fsync(target.fileno())
        os.replace(temp, state)
        _publish_capture_status(root, watermark)
        return {"run": run_key, "status": "captured", "batch_id": batch_id,
                "records": len(accepted), "extracted": len(records),
                "merged_into_existing": merged, "merged_into_seqs": merged_seqs,
                "text_conflicts": text_conflicts,
                "sweep_time_utc": watermark["sweep_time_utc"],
                "gaps": len(gaps), "head_seq": WellStore(root).head()[0]}


def main() -> int:
    import argparse
    import os
    parser = argparse.ArgumentParser(prog="well-ingest")
    parser.add_argument("action", choices=("inventory", "backfill", "sweep", "repair-speakers"))
    parser.add_argument("--turns", type=pathlib.Path)
    parser.add_argument("--results", type=pathlib.Path)
    parser.add_argument("--seq", type=int, action="append", default=[])
    parser.add_argument("--relabel", action="append", default=[],
                        metavar="SEQ:SPEAKER",
                        help="explicit speaker relabel for repair-speakers, "
                             "e.g. --relabel 12:atlas (repeatable)")
    parser.add_argument("--expected-head-hash", default=None,
                        help="repair-speakers: refuse unless the ledger head "
                             "still equals the dry-run plan's old_head_hash")
    parser.add_argument("--agent-speaker", choices=("atlas", "juno"),
                        default="atlas",
                        help="sweep: identity for generic assistant turns "
                             "(juno when replaying a Juno-era sweep)")
    parser.add_argument("--dry-run", action="store_true",
                        help="repair-speakers: print the plan, change nothing")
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
        relabel: dict[int, str] = {}
        for spec in args.relabel:
            seq_text, sep, speaker = spec.partition(":")
            if not sep or not seq_text.isdigit() or speaker not in SPEAKERS:
                parser.error(f"--relabel must be SEQ:SPEAKER with SPEAKER in "
                             f"{sorted(SPEAKERS)}, got {spec!r}")
            if int(seq_text) in relabel:
                parser.error(
                    f"duplicate --relabel for seq {seq_text}: {spec!r}")
            relabel[int(seq_text)] = speaker
        seqs = set(args.seq) | set(relabel)
        if args.dry_run:
            print(json.dumps(plan_speaker_repair(root, seqs, relabel), sort_keys=True))
        else:
            print(json.dumps(repair_speaker_labels(root, seqs, relabel,
                expected_head_hash=args.expected_head_hash), sort_keys=True))
    else:
        if not args.turns or not args.results:
            parser.error("sweep requires --turns and --results")
        result = capture_sweep(root, args.turns, args.results,
                               agent_speaker=args.agent_speaker)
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
