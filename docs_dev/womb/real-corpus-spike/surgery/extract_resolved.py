#!/usr/bin/env python3
"""
extract_resolved.py — extract the resolved wa-appellate-rhetorical-role-v1
rows from a recovered genie-registry.db, per extraction-spec.md (same dir).

A row is RESOLVED iff it has a final rhetorical-role label (8-role
vocabulary), a final adjudication state, a linked passage, a
non-quarantined source, and statable provenance. Pending-review rows and
unreviewed candidates are counted as rejections, never emitted.

Refuses to run (exit 2) against a DB that fails PRAGMA integrity_check
or yields no bindable schema. Ambiguous discovery exits 3 — re-run with
explicit --table / column overrides; overrides are recorded.

Stdlib only (sqlite3). Read-only: the DB is opened with mode=ro and
PRAGMA query_only, and is never written to.

Exit codes: 0 extracted · 2 integrity/schema gate failed · 3 ambiguous
discovery · 4 usage error.
"""
import argparse, hashlib, json, os, sqlite3, sys, tempfile
from urllib.parse import quote
from collections import Counter

EXPECTED_COUNT = 1185
TIER = "ai_adjudicated_candidate_not_human_gold"
VALIDATOR_CAVEAT = "dataset accuracy UNKNOWN \u2014 validator was the authoring agent"
LABEL_VOCAB = {"HOLDING", "ANALYSIS", "ORDER", "FACTS", "BACKGROUND",
               "PROCEDURAL_HISTORY", "STANDARD_OF_REVIEW", "OTHER"}
RESOLVED_STATUSES = {"adjudicated", "resolved", "final", "accepted",
                     "verified", "complete", "completed", "approved"}
UNRESOLVED_STATUSES = {"pending", "pending_review", "unreviewed",
                       "candidate", "proposed", "draft", "rejected",
                       "quarantined"}
DEFAULT_QUARANTINED_SOURCES = {"op:11253319", "op:2715357", "op:3150680"}

# Column synonym bindings, first match wins (spec §3).
SYNONYMS = {
    "passage":  ["passage_id", "passage_rowid", "passage", "row_id", "id"],
    "source":   ["source_id", "source"],
    "label":    ["final_label", "adjudicated_label", "gold_label", "label",
                 "role", "rhetorical_role"],
    "status":   ["status", "state", "review_status", "adjudication_status"],
    "validator": ["validator", "adjudicator", "annotator", "reviewer",
                  "validated_by"],
    "tier":     ["tier", "tier_label"],
    "text":     ["text", "passage_text", "content"],
}
LABEL_TABLE_HINTS = ("label", "adjudicat", "annotation", "sft")
ADJUDICATED_NAME_PREFIXES = ("labels_audit", "adjudicated", "sft")


def die(code, msg):
    print(f"extract_resolved: {msg}", file=sys.stderr)
    sys.exit(code)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def bind_columns(cols, overrides):
    """Bind semantic fields to actual columns. Returns dict field->col|None."""
    lower = {c.lower(): c for c in cols}
    binding = {}
    for field, syns in SYNONYMS.items():
        if overrides.get(field):
            want = overrides[field].lower()
            if want not in lower:
                return None, f"override column {overrides[field]!r} not in table"
            binding[field] = lower[want]
            continue
        binding[field] = next((lower[s] for s in syns if s in lower), None)
    return binding, None


def discover_tables(con):
    names = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%'")]
    cands = []
    for n in names:
        ln = n.lower()
        if any(s in ln for s in ("_fts", "_data", "_idx", "_docsize", "_config")):
            continue
        if any(h in ln for h in LABEL_TABLE_HINTS):
            cands.append(n)
    return names, cands


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--db", required=True)
    ap.add_argument("--out")
    ap.add_argument("--manifest")
    ap.add_argument("--table", help="explicit label table (recorded)")
    for f in ("passage", "source", "label", "status", "validator", "tier", "text"):
        ap.add_argument(f"--{f}-col")
    ap.add_argument("--hash-db", action="store_true",
                    help="sha256 the source DB into the manifest (slow on 29 GB)")
    ap.add_argument("--allow-quarantined-source", action="append", default=[],
                    help="lift the §2 denylist for one source id (recorded)")
    ap.add_argument("--dry-run", action="store_true",
                    help="gate + discovery + counts only; write nothing")
    args = ap.parse_args()

    if not os.path.isfile(args.db):
        die(4, f"no such file: {args.db}")
    if not args.dry_run and not (args.out and args.manifest):
        die(4, "--out and --manifest are required unless --dry-run")

    # Output-path collision guard: --out/--manifest must never alias the
    # source DB or each other (opening them "w" would truncate the DB
    # despite the read-only connection, or silently overwrite the JSONL).
    def _same_path(a, b):
        if os.path.realpath(a) == os.path.realpath(b):
            return True
        return (os.path.exists(a) and os.path.exists(b)
                and os.path.samefile(a, b))
    for flag, path in (("--out", args.out), ("--manifest", args.manifest)):
        if path and _same_path(path, args.db):
            die(4, f"{flag} {path!r} resolves to the source DB — refused")
        if path and not os.path.isdir(os.path.dirname(os.path.abspath(path))):
            die(4, f"{flag} parent directory does not exist: {path!r}")
    if args.out and args.manifest and _same_path(args.out, args.manifest):
        die(4, "--out and --manifest resolve to the same file — refused")

    overrides = {f: getattr(args, f"{f}_col") for f in
                 ("passage", "source", "label", "status", "validator", "tier", "text")}
    quarantined = DEFAULT_QUARANTINED_SOURCES - set(args.allow_quarantined_source)

    con = sqlite3.connect(f"file:{quote(os.path.abspath(args.db))}?mode=ro", uri=True)
    con.execute("PRAGMA query_only=ON")

    # ---- Gate 1: integrity. A damaged original is refused; only a real
    # recovery (fresh DB from .recover) passes.
    try:
        ic = [r[0] for r in con.execute("PRAGMA integrity_check")]
    except sqlite3.DatabaseError as e:
        die(2, f"integrity_check raised {e!r} — DB refused")
    if ic != ["ok"]:
        die(2, f"integrity_check failed: {ic[:3]} — DB refused "
               f"(not a recovered DB; run .recover first)")

    # ---- Gate 2: schema discovery / binding.
    all_tables, candidates = discover_tables(con)
    if args.table:
        if args.table not in all_tables:
            die(2, f"--table {args.table!r} not present in schema")
        candidates = [args.table]
    usable = []
    problems = {}
    for t in candidates:
        cols = [r[1] for r in con.execute(
            'PRAGMA table_info("%s")' % t.replace('"', '""'))]
        binding, err = bind_columns(cols, overrides)
        if err:
            problems[t] = err
            continue
        if binding["label"] is None or binding["passage"] is None:
            problems[t] = "no label or no passage column binds"
            continue
        has_status = binding["status"] is not None
        name_ok = t.lower().startswith(ADJUDICATED_NAME_PREFIXES)
        if not has_status and not (name_ok and binding["validator"]):
            problems[t] = ("no status column and table name does not denote "
                           "adjudicated output with a validator column")
            continue
        usable.append((t, binding))
    if not usable:
        die(3, f"no bindable label table. candidates={candidates} "
               f"problems={problems} — re-run with --table/column overrides")
    if len(usable) > 1 and not args.table:
        die(3, f"ambiguous discovery: multiple bindable label tables "
               f"{[t for t, _ in usable]} — re-run with --table (recorded)")
    table, binding = usable[0]
    basis = "status_column" if binding["status"] else "table_name_plus_validator"

    # Passage text lookup (linkage check, spec §3 rule 3).
    passage_text = {}
    if "passages" in all_tables:
        pcols = [r[1] for r in con.execute('PRAGMA table_info("passages")')]
        if "text" in pcols:
            key = "rowid" if "rowid" in pcols else pcols[0]
            for rid, txt in con.execute(f'SELECT "{key}", "text" FROM "passages"'):
                passage_text[rid] = txt

    # ---- Extraction.
    qcol = lambda c: '"' + c.replace('"', '""') + '"'
    sel = {f: binding[f] for f in ("passage", "source", "label", "status",
                                   "validator", "tier", "text") if binding[f]}
    cols_sql = ", ".join(qcol(c) for c in sel.values())
    rows = con.execute(
        f'SELECT rowid, {cols_sql} FROM {qcol(table)}').fetchall()
    colidx = {f: i + 1 for f, i in zip(sel.keys(), range(len(sel)))}

    out_rows, rejected = [], Counter()
    status_seen = Counter()
    seen_keys = Counter()
    for row in rows:
        rowid = row[0]
        get = lambda f: row[colidx[f]] if f in colidx else None
        label, status = get("label"), get("status")
        source_id, passage_key = get("source"), get("passage")
        if status is not None:
            status_seen[str(status).lower()] += 1
        # Rule: provenance must be statable.
        if passage_key is None:
            rejected["provenance_incomplete"] += 1
            continue
        # Rule: final label present and in vocabulary.
        if label is None or (isinstance(label, str) and not label.strip()):
            rejected["label_missing"] += 1
            continue
        if str(label).strip() not in LABEL_VOCAB:
            rejected["label_out_of_vocabulary"] += 1
            continue
        # Rule: adjudication state final.
        if binding["status"] is not None:
            s = str(status).strip().lower() if status is not None else ""
            if s in UNRESOLVED_STATUSES:
                rejected[f"status_not_resolved:{s}"] += 1
                continue
            if s not in RESOLVED_STATUSES:
                rejected[f"status_unknown:{s or '<null>'}"] += 1
                continue
        else:
            if not get("validator"):
                rejected["provenance_incomplete"] += 1
                continue
        # Rule: stored tier, if any, must not contradict the dataset tier.
        stored_tier = get("tier")
        if stored_tier is not None and str(stored_tier).strip() != TIER:
            rejected["tier_mismatch"] += 1
            continue
        # Rule: provenance statable — source_id and validator must be
        # present (non-null, non-empty) on EVERY path, including the
        # status-column path; null provenance is never emitted (spec
        # §3 rule 5, §4 output shape).
        validator = get("validator")
        if (source_id is None or not str(source_id).strip()
                or validator is None or not str(validator).strip()):
            rejected["provenance_incomplete"] += 1
            continue
        # Rule: source not quarantined.
        if str(source_id) in quarantined:
            rejected["source_quarantined"] += 1
            continue
        # Rule: passage linkage — real text or a resolvable passage row.
        text = get("text")
        if not text:
            text = passage_text.get(passage_key)
        if not text:
            rejected["passage_unlinked"] += 1
            continue
        # Rule: duplicate (passage_id, label) rows are rejected, never
        # emitted — duplicates must not pad a shortfall into a MATCH
        # (spec §5: shortfalls reported, never padded). First wins.
        dup_key = (str(passage_key), str(label).strip())
        if seen_keys[dup_key]:
            rejected["duplicate_row"] += 1
            continue
        seen_keys[dup_key] += 1
        out_rows.append({
            "passage_id": passage_key,
            "source_id": source_id,
            "text": text,
            "label": str(label).strip(),
            "tier": TIER,
            "validator": validator,
            "validator_caveat": VALIDATOR_CAVEAT,
            "provenance": {
                "source_db": args.db,
                "source_table": table,
                "row_id": rowid,
                "resolution_basis": basis,
            },
        })

    duplicates = int(rejected.get("duplicate_row", 0))
    by_label = Counter(r["label"] for r in out_rows)
    n = len(out_rows)
    verdict = "MATCH" if n == EXPECTED_COUNT else \
              ("SHORTFALL" if n < EXPECTED_COUNT else "OVERCOUNT")
    manifest = {
        "dataset": "wa-appellate-rhetorical-role-v1",
        "source_db": args.db,
        "source_db_bytes": os.path.getsize(args.db),
        "source_db_sha256": sha256_file(args.db) if args.hash_db else None,
        "schema_binding": {
            "table": table,
            "columns": binding,
            "resolution_basis": basis,
            "explicit_table_override": bool(args.table),
            "column_overrides": {k: v for k, v in overrides.items() if v},
        },
        "tier": TIER,
        "validator_caveat": VALIDATOR_CAVEAT,
        "extracted": n,
        "rejected_total": int(sum(rejected.values())),
        "rejected_by_reason": dict(rejected),
        "status_values_seen": dict(status_seen),
        "duplicate_rows": duplicates,
        "quarantined_sources_applied": sorted(quarantined),
        "quarantine_lifts_recorded": sorted(args.allow_quarantined_source),
        "reconciliation": {
            "expected": EXPECTED_COUNT,
            "extracted": n,
            "shortfall": EXPECTED_COUNT - n,
            "by_label": dict(by_label),
            "by_table": {table: n},
            "verdict": verdict,
        },
    }

    if args.dry_run:
        print(json.dumps(manifest, indent=2))
        return
    # Atomic write: stage both outputs beside their targets, then rename,
    # so a crash cannot leave a partial JSONL beside a stale manifest.
    staged = []
    try:
        for target in (args.out, args.manifest):
            fd, tmp = tempfile.mkstemp(
                dir=os.path.dirname(os.path.abspath(target)),
                prefix=".extract_resolved.", suffix=".tmp")
            staged.append((tmp, target))
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                if target == args.out:
                    for r in out_rows:
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                else:
                    json.dump(manifest, f, indent=2, ensure_ascii=False)
        for tmp, target in staged:
            os.replace(tmp, target)
    except BaseException:
        for tmp, _ in staged:
            if os.path.exists(tmp):
                os.unlink(tmp)
        raise
    print(f"extracted={n} rejected={manifest['rejected_total']} "
          f"verdict={verdict} (expected {EXPECTED_COUNT})")


if __name__ == "__main__":
    main()
