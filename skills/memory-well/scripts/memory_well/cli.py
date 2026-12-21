"""Retrieval CLI and rebuildable SQLite FTS5 index."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import sqlite3
import sys
from zoneinfo import ZoneInfo

from .canonical import GENESIS, record_hash
from .ledger import SPEAKERS, WellStore, expand_speaker_filter, whole_run_lock

try:
    LA = ZoneInfo("America/Los_Angeles")
except Exception:  # Windows dev hosts may lack IANA data; deployment uses system zoneinfo.
    LA = dt.timezone(dt.timedelta(hours=-8), "PST")
UTC = dt.timezone.utc


def home() -> pathlib.Path:
    return pathlib.Path(os.environ.get("WELL_HOME", "/home/hatch/workspace/memory-well"))


def tail_head(path: pathlib.Path) -> tuple[int, str]:
    if not path.exists() or path.stat().st_size == 0:
        return 0, GENESIS
    with path.open("rb") as stream:
        stream.seek(0, os.SEEK_END)
        end = stream.tell()
        pos = end - 1
        if pos >= 0:
            stream.seek(pos)
            if stream.read(1) == b"\n":
                pos -= 1
        while pos >= 0:
            stream.seek(pos)
            if stream.read(1) == b"\n" and pos != 0:
                break
            pos -= 1
        stream.seek(pos + 1 if pos >= 0 else 0)
        row = json.loads(stream.readline())
    return row["seq"], row["hash"]


def _db_path(root: pathlib.Path) -> pathlib.Path:
    return root / "index.sqlite"


def reindex(root: pathlib.Path, *, only_if_stale: bool = False) -> tuple[int, str]:
    with whole_run_lock(root):
        store = WellStore(root)
        path = _db_path(root)
        if only_if_stale and path.exists():
            try:
                db = _open_index(root)
                try:
                    stale, _ = _freshness(root, db)
                finally:
                    db.close()
                if not stale:
                    return tail_head(root / "ledger.jsonl")
            except (sqlite3.Error, OSError, ValueError, TypeError, KeyError):
                # Index is derived; rebuild it rather than change the ledger.
                pass
        tmp = path.with_suffix(".sqlite.tmp")
        if tmp.exists():
            tmp.unlink()
        db = sqlite3.connect(tmp)
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""
        CREATE TABLE turns (
            seq INTEGER PRIMARY KEY, ts_utc TEXT NOT NULL, ts_local TEXT NOT NULL,
            chat_id TEXT NOT NULL, chat_kind TEXT NOT NULL, speaker TEXT NOT NULL,
            fidelity TEXT NOT NULL, source TEXT NOT NULL, source_id TEXT,
            source_json TEXT NOT NULL, hash TEXT NOT NULL, prev_hash TEXT NOT NULL,
            text TEXT NOT NULL, sensitive INTEGER NOT NULL DEFAULT 0,
            record_type TEXT, errata_of INTEGER
        );
        CREATE INDEX idx_turns_ts ON turns(ts_utc);
        CREATE INDEX idx_turns_speaker ON turns(speaker, ts_utc);
        CREATE INDEX idx_turns_chat ON turns(chat_id, ts_utc);
        CREATE INDEX idx_turns_fidelity ON turns(fidelity, ts_utc);
        CREATE VIRTUAL TABLE turns_fts USING fts5(text, content='turns', content_rowid='seq',
            tokenize='unicode61 remove_diacritics 2');
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        count, head = 0, GENESIS
        for row in store.records():
            src = row["sources"][0]
            db.execute("INSERT INTO turns VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                row["seq"], row["ts_utc"], row["ts_local"], row["chat_id"], row["chat_kind"],
                row["speaker"], row["fidelity"], src["source_locator"], src["source_id"],
                json.dumps(row["sources"], ensure_ascii=False, separators=(",", ":")),
                row["hash"], row["prev_hash"], row["text"], int(bool(row.get("sensitive"))),
                row.get("record_type"), row.get("errata_of")))
            db.execute("INSERT INTO turns_fts(rowid,text) VALUES (?,?)", (row["seq"], row["text"]))
            count, head = row["seq"], row["hash"]
        for key, value in {"schema_version": "1", "ledger_head_seq": str(count),
                           "ledger_head_hash": head, "record_count": str(count),
                           "built_at_utc": dt.datetime.now(UTC).isoformat()}.items():
            db.execute("INSERT INTO meta VALUES (?,?)", (key, value))
        db.commit()
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        db.execute("PRAGMA journal_mode=DELETE")
        db.close()
        os.replace(tmp, path)
        # Published indexes are immutable snapshots; WAL sidecars must not
        # survive an atomic replacement and shadow the new database.
        return count, head


def _open_index(root: pathlib.Path) -> sqlite3.Connection:
    path = _db_path(root)
    if not path.exists():
        raise FileNotFoundError("index missing; run well reindex")
    db = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def _freshness(root: pathlib.Path, db: sqlite3.Connection) -> tuple[bool, int]:
    head_seq, head_hash = tail_head(root / "ledger.jsonl")
    meta = dict(db.execute("SELECT key, value FROM meta WHERE key IN ('ledger_head_seq', 'ledger_head_hash')"))
    indexed = int(meta.get("ledger_head_seq", "-1"))
    return head_seq != indexed or head_hash != meta.get("ledger_head_hash"), indexed


def _fts_query(terms: list[str]) -> str:
    pieces = []
    for raw in terms:
        if raw.startswith('"') and raw.endswith('"') and len(raw) > 1:
            phrase = raw[1:-1].replace('"', '""')
            pieces.append('"' + phrase + '"')
        else:
            prefix = raw.endswith("*")
            token = raw[:-1] if prefix else raw
            tokens = re.findall(r"[\w\u0080-\uffff]+", token, flags=re.UNICODE)
            if not tokens:
                continue
            pieces.extend('"' + t.replace('"', '""') + '"' + ("*" if prefix else "") for t in tokens)
    return " AND ".join(pieces)


def _date_utc(value: str | None, *, next_day: bool = False) -> str | None:
    if value is None:
        return None
    day = dt.date.fromisoformat(value) + (dt.timedelta(days=1) if next_day else dt.timedelta())
    return dt.datetime.combine(day, dt.time.min, LA).astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _date_arg(value: str) -> str:
    try:
        dt.date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("date must use YYYY-MM-DD") from exc
    return value


def _gaps(root: pathlib.Path) -> list[dict]:
    path = root / "gaps.jsonl"
    if not path.exists():
        return []
    latest: dict[str, dict] = {}
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            latest[row["gap_id"]] = row
    return list(latest.values())


def _hit(row: sqlite3.Row, full: bool, score: float | None = None) -> dict:
    value = dict(row)
    value["speaker"] = value.get("speaker")
    value["sources"] = json.loads(value.pop("source_json"))
    value["cite"] = f"W{value['seq']}·{value['hash'][:10]}"
    value["sensitive"] = bool(value["sensitive"])
    value.pop("errata_of", None)
    if value["sensitive"]:
        value["text"] = "[REDACTED: sensitive record]"
        value["text_redacted"] = True
        if not full:
            value["snippet"] = value.pop("text")
    elif not full:
        text = value.pop("text")
        value["snippet"] = text[:280] + ("…" if len(text) > 280 else "")
    if score is not None:
        value["score"] = score
    return value


def _verification_gate(root: pathlib.Path, seq: int) -> bool:
    state = pathlib.Path(os.environ.get("WELL_STATE", root / "state"))
    status_path = state / "status.json"
    if not status_path.exists():
        return False
    try:
        status = json.loads(status_path.read_text(encoding="utf-8"))
        head_seq, head_hash = tail_head(root / "ledger.jsonl")
        return (status.get("last_status") == "PASS"
                and int(status.get("verified_head_seq", -1)) >= seq
                and int(status.get("verified_head_seq", -1)) == head_seq
                and status.get("verified_head_hash") == head_hash)
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return False


def _annotate_verification(root: pathlib.Path, hits: list[dict]) -> None:
    for hit in hits:
        hit["verified"] = _verification_gate(root, hit["seq"])
        if not hit["verified"]:
            hit["verification_note"] = "UNVERIFIED — no current PASS covers this ledger head."


def _search(root: pathlib.Path, terms: list[str], args: argparse.Namespace,
            fidelity: list[str] | None = None) -> dict:
    match = _fts_query(terms)
    db = _open_index(root)
    stale, index_seq = _freshness(root, db)
    # cody/dither are one person under canonical/historical labels and
    # expand to both stored labels; atlas and juno are distinct people
    # and never expand into each other.
    speakers = expand_speaker_filter(
        [value for value in (args.speaker or "").split(",") if value])
    filters = {"speaker": speakers or None, "chat_id": args.chat, "kind": args.kind,
               "fidelity": fidelity or args.fidelity, "from": _date_utc(args.start),
               "to": _date_utc(args.end, next_day=args.on is not None)}
    if args.on:
        filters["from"] = _date_utc(args.on)
        filters["to"] = _date_utc(args.on, next_day=True)
    wheres, values = ["turns_fts MATCH ?"], [match]
    for column, key in (("speaker", "speaker"), ("chat_id", "chat_id"), ("chat_kind", "kind")):
        if filters[key] and key == "speaker":
            wheres.append("turns.speaker IN (" + ",".join("?" for _ in filters[key]) + ")")
            values.extend(filters[key])
        elif filters[key]:
            wheres.append(f"turns.{column} = ?")
            values.append(filters[key])
    if filters["fidelity"]:
        vals = filters["fidelity"]
        wheres.append("turns.fidelity IN (" + ",".join("?" for _ in vals) + ")")
        values.extend(vals)
    if filters["from"]:
        wheres.append("turns.ts_utc >= ?")
        values.append(filters["from"])
    if filters["to"]:
        wheres.append("turns.ts_utc < ?")
        values.append(filters["to"])
    where = " AND ".join(wheres)
    total = db.execute("SELECT count(*) FROM turns_fts JOIN turns ON turns.seq=turns_fts.rowid WHERE " + where, values).fetchone()[0]
    order = "turns.ts_utc ASC, turns.seq ASC" if args.rank == "chrono" else "bm25(turns_fts) ASC"
    rows = db.execute("SELECT turns.*, bm25(turns_fts) score FROM turns_fts JOIN turns ON turns.seq=turns_fts.rowid WHERE " + where + f" ORDER BY {order} LIMIT ?", [*values, args.limit]).fetchall()
    hits = [_hit(row, full=args.full, score=row["score"] if args.rank == "relevance" else None) for row in rows]
    _annotate_verification(root, hits)
    db.close()
    return {"count_total": total, "count_returned": len(hits), "hits": hits,
            "index_stale": stale, "index_head_seq": index_seq, "filters": filters}


def _errata_for(root: pathlib.Path, seq: int) -> list[dict]:
    result = []
    db = _open_index(root)
    for row in db.execute("SELECT * FROM turns WHERE errata_of=? ORDER BY seq", (seq,)):
        result.append(_hit(row, full=True))
    db.close()
    return result


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="well")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("quote", "about"):
        p = sub.add_parser(name)
        p.add_argument("terms", nargs="+")
        p.add_argument("--speaker", help="comma-separated speaker ids: cody, atlas, "
                       "worker, system (historical: dither = Cody's old handle, "
                       "juno = predecessor agent, not Atlas)")
        p.add_argument("--chat")
        p.add_argument("--kind", choices=("main", "side", "voice", "external"))
        p.add_argument("--fidelity", default=None)
        p.add_argument("--from", dest="start", type=_date_arg)
        p.add_argument("--to", dest="end", type=_date_arg)
        p.add_argument("--on", type=_date_arg)
        p.add_argument("--limit", type=int, default=20)
        p.add_argument("--rank", choices=("relevance", "chrono"), default=None)
        p.add_argument("--full", action="store_true")
        p.add_argument("--both", action="store_true")
        p.add_argument("--json", action="store_true")
    p = sub.add_parser("get")
    p.add_argument("seq", type=int); p.add_argument("--json", action="store_true")
    p = sub.add_parser("context")
    p.add_argument("seq", type=int); p.add_argument("--before", type=int, default=2)
    p.add_argument("--after", type=int, default=2); p.add_argument("--json", action="store_true")
    p = sub.add_parser("verify-cite")
    p.add_argument("seq", type=int); p.add_argument("hashprefix"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("reference")
    p.add_argument("seq", type=int); p.add_argument("hash")
    sub.add_parser("status")
    p = sub.add_parser("reindex"); p.add_argument("--full", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    root = home()
    if args.command == "reference":
        if args.seq <= 0 or not re.fullmatch(r"[0-9a-f]{64}", args.hash):
            parser.error("reference requires a positive sequence and full lowercase SHA-256")
        try:
            result = evidence_reference(root, args.seq, args.hash)
        except RuntimeError:
            result = {"status": "deferred", "verified": False}
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            result = {"status": "evidence_unavailable", "verified": False}
        print(json.dumps(result, sort_keys=True))
        return 0 if result["verified"] else 4
    if args.command == "reindex":
        count, head = reindex(root)
        print(json.dumps({"record_count": count, "head_hash": head, "index": "rebuilt"}))
        return 0
    if args.command == "status":
        store = WellStore(root)
        counts = {"verbatim": 0, "transcript": 0, "paraphrase": 0}
        for row in store.records():
            counts[row["fidelity"]] += 1
        seq, head = store.head()
        index = _db_path(root)
        stale = True
        if index.exists():
            db = _open_index(root); stale, _ = _freshness(root, db); db.close()
        print(json.dumps({"counts_by_fidelity": counts, "head_seq": seq,
                          "head_hash": head, "index_stale": stale,
                          "gaps": len(_gaps(root))}, sort_keys=True))
        return 0
    if args.command in ("quote", "about"):
        if args.limit < 1 or args.limit > 200:
            parser.error("--limit must be 1..200")
        if args.command == "quote":
            args.rank = args.rank or "relevance"
            args.fidelity = [x for x in (args.fidelity or "verbatim,transcript,paraphrase").split(",") if x]
            if not args.fidelity or set(args.fidelity) - {"verbatim", "transcript", "paraphrase"}:
                parser.error("--fidelity values must be verbatim, transcript, or paraphrase")
            if set((args.speaker or "").split(",")) - {""} - SPEAKERS:
                parser.error("--speaker values must be cody, atlas, dither, juno, "
                             "worker, or system")
            if not _fts_query(args.terms):
                parser.error("query must contain a searchable word or phrase")
            result = _search(root, args.terms, args)
            envelope = {"command": "quote", "query": " ".join(args.terms), **result}
        else:
            if set((args.speaker or "").split(",")) - SPEAKERS - {""}:
                parser.error("--speaker values must be atlas, cody, worker, or system "
                             "(legacy speaker labels also accepted)")
            if not _fts_query(args.terms):
                parser.error("query must contain a searchable word or phrase")
            if set((args.speaker or "").split(",")) - {""} - SPEAKERS:
                parser.error("--speaker values must be cody, atlas, dither, juno, "
                             "worker, or system")
            args.rank = args.rank or "chrono"
            args.fidelity = ["verbatim", "transcript"]
            args.speaker = args.speaker or "cody"
            first = _search(root, args.terms, args, ["verbatim", "transcript"])
            answered = "verbatim"
            if not first["hits"]:
                first = _search(root, args.terms, args, ["paraphrase"])
                answered = "paraphrase" if first["hits"] else "none"
            envelope = {"command": "about", "query": " ".join(args.terms),
                        "answered_from": answered, **first}
            if answered == "none":
                envelope["coverage_note"] = "No record found for this query; this does not mean the exchange did not occur."
                envelope["gaps"] = _gaps(root)
            if args.both:
                # The other side of the current conversation is Atlas.
                # Juno's historical turns are searched only when named
                # explicitly with --speaker juno.
                args.speaker = "atlas"
                envelope["atlas_hits"] = _search(root, args.terms, args, ["verbatim", "transcript", "paraphrase"])["hits"]
        _output(envelope, args.json)
        return 0
    if args.command in ("get", "context", "verify-cite"):
        store = WellStore(root)
        target = None
        for row in store.records():
            if args.command == "get" and row["seq"] == args.seq:
                target = row; break
            if args.command == "verify-cite" and row["seq"] == args.seq:
                target = row; break
        if args.command == "verify-cite":
            if not re.fullmatch(r"[0-9a-fA-F]{1,64}", args.hashprefix):
                parser.error("hash prefix must be 1..64 hexadecimal characters")
            valid = bool(target and target["hash"].startswith(args.hashprefix)
                         and target["hash"] == record_hash(target)
                         and target["prev_hash"] == (GENESIS if args.seq == 1 else _previous_hash(root, args.seq - 1)))
            _output({"seq": args.seq, "hash_match": bool(target and target["hash"].startswith(args.hashprefix)),
                     "verified": valid}, args.json)
            return 0 if valid else 4
        if args.command == "get":
            if not target:
                _output({"error": "record not found", "seq": args.seq}, args.json)
                return 5
            # Exact sequence retrieval uses the authoritative record, not a
            # possibly stale or altered derived-index row.
            hit = dict(target)
            hit["speaker"] = hit.get("speaker")
            hit["cite"] = f"W{hit['seq']}·{hit['hash'][:10]}"
            hit["sensitive"] = bool(hit.get("sensitive"))
            if hit["sensitive"]:
                hit["text"] = "[REDACTED: sensitive record]"
                hit["text_redacted"] = True
            _annotate_verification(root, [hit])
            if target["hash"] != record_hash(target):
                hit["verified"] = False
                hit["verification_note"] = "UNVERIFIED — authoritative record hash mismatch."
            result = {"command": "get", "hit": hit, "errata": _errata_for(root, args.seq)}
        else:
            if not 0 <= args.before <= 25 or not 0 <= args.after <= 25:
                parser.error("context bounds must be 0..25")
            db = _open_index(root)
            row = db.execute("SELECT chat_id FROM turns WHERE seq=?", (args.seq,)).fetchone()
            if row is None:
                db.close(); _output({"error": "record not found", "seq": args.seq}, args.json); return 5
            rows = db.execute("SELECT * FROM turns WHERE chat_id=? AND seq BETWEEN ? AND ? ORDER BY seq",
                              (row[0], max(1, args.seq-args.before), args.seq+args.after)).fetchall()
            hits = [_hit(item, True) for item in rows]
            _annotate_verification(root, hits)
            db.close()
            for item in hits:
                item["anchor"] = item["seq"] == args.seq
            gaps = [gap for gap in _gaps(root) if gap.get("linked_seqs") and any(
                max(1, args.seq-args.before) <= seq <= args.seq+args.after for seq in gap["linked_seqs"])]
            result = {"command": "context", "anchor_seq": args.seq, "hits": hits, "gaps_in_range": gaps}
        _output(result, args.json)
        return 0
    return 2


def _integrity_valid(root: pathlib.Path) -> bool:
    """Check local chain and manifests. Caller holds the Well writer lock."""
    from .verify import verify
    try:
        return verify(root, sample_size=0)["status"] == "PASS"
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return False


def evidence_reference(root: pathlib.Path, seq: int, digest: str) -> dict:
    """Return only an authoritative, metadata-only reference, never claim semantics."""
    if not (root / "ledger.jsonl").is_file():
        return {"status": "evidence_unavailable", "verified": False}
    with whole_run_lock(root):
        # A matching tail receipt alone cannot detect an earlier altered row.
        # Recheck the local chain and manifests while holding the writer lock.
        if not _integrity_valid(root):
            return {"status": "citation_mismatch", "verified": False}
        previous = GENESIS
        target = None
        with (root / "ledger.jsonl").open("rb") as stream:
            for line in stream:
                row = json.loads(line)
                if row["seq"] == seq:
                    target = row
                    break
                previous = row["hash"]
        if (target is None or target["hash"] != digest or
                target["hash"] != record_hash(target) or target["prev_hash"] != previous):
            return {"status": "citation_mismatch", "verified": False}
        if target.get("sensitive"):
            return {"status": "sensitive_record", "verified": False}
        fidelity = target["fidelity"]
        if fidelity not in ("verbatim", "transcript", "paraphrase"):
            return {"status": "unknown_fidelity", "verified": False}
        if not _verification_gate(root, seq):
            return {"status": "verification_not_current", "verified": False}
        return {"status": "reference_verified", "verified": True,
                "reference": {"seq": seq, "hash": digest, "fidelity": fidelity},
                "semantic_support": "not_evaluated"}


def _previous_hash(root: pathlib.Path, seq: int) -> str | None:
    value = None
    for row in WellStore(root).records():
        if row["seq"] == seq:
            value = row["hash"]
    return value


def _output(value: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(value, ensure_ascii=False, sort_keys=True))
        return
    if value.get("answered_from") == "paraphrase":
        print("PARAPHRASE ONLY — no verbatim record for this topic.")
    for hit in value.get("hits", [value.get("hit", {})]):
        if not hit:
            continue
        text = hit.get("text", hit.get("snippet", ""))
        suffix = " · SENSITIVE" if hit.get("sensitive") else ""
        state = "verified" if hit.get("verified") else "UNVERIFIED"
        print(f"{hit.get('cite', '')}  {hit.get('speaker', '')} · {hit.get('chat_kind', '')} · {hit.get('ts_local', '')} · {hit.get('fidelity', '')} · {state}{suffix}")
        print("  " + json.dumps(text, ensure_ascii=False))
        source = hit.get("sources", [{}])[0].get("source_locator", "")
        print("  src " + source)
    if "count_total" in value:
        print(f"{value['count_returned']} returned · {value['count_total']} total · index {'stale' if value['index_stale'] else 'current'}")


if __name__ == "__main__":
    raise SystemExit(main())
