# .recover Surgery — PRE-V2 Backup (`genie-registry.db.pre-v2-stage2-20261127.bak`)

Date: 2026-12-02 · Agent: surgery stream "bak-v2" (one of six parallel) · Machine: codypc
(DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X — identity verified on every connection)

**Verdict up front: recovery SUCCEEDED as an operation — the pre-v2 registry is
readable again — but it contains NO resolved wa-appellate label rows (count: 0).**
The 1,185 resolved rows are not in this backup in any identifiable form: its
schema has no label/adjudication table, its build log records no labeling
phase, and a targeted scan of all 33.7M orphaned rows found only FTS
term-index fragments. No extraction was performed (per tasking: count only).

---

## 1. Scratch copy + hash verification

- Source (evidence, never modified):
  `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db.pre-v2-stage2-20261127.bak`
  (28,785,713,152 B)
- Scratch copy: `C:\Users\cody\womb\scratch\bak-v2-genie-registry.db`
  (I made a real copy — free space allowed it; C: had 163 GB free at start.
  `.recover` was run against the scratch copy, not the original.)
- SHA-256 of the scratch copy, read back from the on-PC status file
  (`bak-v2-copy-status.txt`, file-based readback, not session stdout):

  `c48c218473b62fc7def4edc42367410ec5e9ab5c26f46ff92cfb38330d1cc54a`

  — exact match to the hunt's pinned hash for this file. The copy is
  byte-identical to the original.

## 2. Tooling

- `sqlite3.exe` **3.50.4** (2025-07-30 build), found already placed by a
  sibling agent at `C:\Users\cody\womb\scratch\sqlite-tools\sqlite3.exe`
  (from the official sqlite-tools win64 zip; I verified the current
  official bundle name against sqlite.org's download page before relying
  on it). No sqlite3 was in PATH.
- **Syntax lesson (3.50):** `.recover --lost-and-found` as a bare flag is
  rejected. In 3.50 the option takes an argument — the lost-and-found
  table name: `.recover --lost-and-found lost_and_found`. Two failed
  attempts are on record (`bak-v2-recover.stderr.txt`,
  `bak-v2-recover2.stderr.txt`) before the correct form ran.
- The dot-command was fed via stdin (cmds file), not argv — argv passing
  through Start-Process mangles dot-command options and SQL text
  (an integrity-check attempt died the same way: "incomplete input").

## 3. The .recover run

Command (against the scratch copy, stdin = `.recover --lost-and-found lost_and_found`):

- Exit code **0**; wall time 06:23:10 → 06:51:36 PST (~28.5 min)
- SQL emitted: **22,222,618,037 bytes** → `C:\Users\cody\womb\scratch\bak-v2-recover.sql`
- stderr: **0 bytes** — sqlite reported no loss/corruption messages during
  the recovery scan (`bak-v2-recover3.stderr.txt`)

## 4. Building the recovered database

Replaying the SQL with the sqlite3 CLI **failed**: parse error at line
3,233,954 — a recovered cell containing raw binary bytes breaks the CLI's
statement tokenizer, desyncs the stream, and the single wrapping
transaction rolls back to an empty DB (`bak-v2-build.stderr.txt`).

The build was instead done with a statement-level Python loader
(`sqlite3.complete_statement` splitting, per-statement error isolation,
batch commits). Two loader generations died at the same spot (~line 4.8M)
before the cause was pinned by a captured traceback:
`complete_statement()` itself raises `UnicodeEncodeError` on
surrogateescape bytes (non-UTF-8, Windows-1252-era text bytes in passage
data). Final loader (v3): completeness checked on a surrogate-sanitized
copy; execution falls back to a cp1252 decode for such statements.

Final build numbers (`bak-v2-load3-progress.txt`, errors log empty):

| Metric | Value |
|---|---|
| SQL lines processed | 75,003,299 |
| Statements executed | **50,585,545** |
| Statements failed | **0** |
| Statements needing cp1252 byte substitution | 1 |
| Dot-commands skipped (`.dbconfig defensive off`) | 1 |
| Elapsed | 801 s |

Recovered database: **`C:\Users\cody\womb\scratch\recovered-bakv2.db`**
(16,112,017,408 B).

### integrity_check on recovered-bakv2.db

Exactly one finding:

```
malformed inverted index for FTS5 table main.passages_fts
```

No data-table integrity errors. The FTS5 inverted index is the known
unfaithful part of any .recover (its shadow tables are rebuilt, not
recovered); it can be regenerated with the FTS5 `rebuild` command.
Until then, treat `passages_fts` MATCH queries as untrustworthy; the
underlying `passages` table is intact.

## 5. What the recovered registry contains (47 tables)

Selected row counts (full table in `bak-v2-analysis.txt` on codypc):

| Table | Rows |
|---|---|
| lost_and_found | 33,770,678 |
| passage_anchors | 2,713,044 |
| passages_fts | 2,088,105 |
| passages | 2,051,096 |
| argument_nodes | 1,873,986 |
| passage_segments | 1,857,934 |
| opinion_tree_passages | 1,369,385 |
| argument_edges | 942,498 |
| statute_case_links | 727,489 |
| opinion_tree | 511,459 |
| sources | 478,595 |
| passages_fts_data | 450,538 |
| citation_nodes | 409,383 |
| citation_edges | 316,073 |
| courtroom_genie_opinion_tree | 270,659 |
| doc_segments | 149,419 |
| passage_embeddings | 133,234 |
| courtroom_genie_statute_versions | 95,484 |
| opinion_statute_links | 87,574 |
| courtroom_genie_opinion_statute_links | 69,172 |
| statute_cite_counts | 52,406 |
| statute_versions | 46,652 |
| standard_of_review | 19,980 |
| caseload_stats | 17,937 |
| rule_cards / top_clusters | 6,517 / 6,517 |
| build_state | 73 |

Zero-row tables in the recovered DB (their content, if any, sits
unattributed in lost_and_found): entities, entity_mentions,
sentencing_grid, sentencing_meta, opinion_decision_meta, caseload_sources,
citation_aliases, citation_unresolved, passage_embedding_lsh,
courtroom_genie_citation_edges/nodes, courtroom_genie_opinion_tree_passages.

lost_and_found profile: 33,770,678 orphaned rows (nfield 3: 14.2M; 2: 8.3M;
5: 6.8M; 6: 1.5M; 9: 1.4M; 7: 1.0M; others smaller) — rows whose owning
table's root page could not be identified, dominated by FTS-index-shaped
records. Named-table counts above are therefore floors for some tables,
not totals.

build_state (73 rows) records this registry's build phases: sources
registration, 64 passage shards (~2M chunks), tier2 cluster ranking/cards,
overrule/treatment signals, decision-meta, statute case-links, local
rules — all dated 2026-10-09/10. **No labeling, annotation, adjudication,
or SFT phase appears.**

## 6. Step 4 — resolved/adjudicated wa-appellate label rows: **0**

Three independent lines of evidence:

1. **No label table exists** in the recovered schema — no table for
   annotations, adjudications, rhetorical roles, or SFT rows among the
   47 tables.
2. **build_state records no labeling phase** (see §5).
3. **Targeted lost_and_found scan** (all 33.7M rows, c0–c4):
   rows containing `rhetorical` or `adjudicat` = **267**, and every
   sampled hit is an FTS5 term-dictionary fragment (`0adjudicated`,
   `0adjudicatio`, `0adjudicativea` — truncated index terms from the
   malformed FTS b-tree), not a label record. A broader keyword scan
   (rhetorical / adjudicat / gold / silver / wa-appellate / role over
   c0–c5) produced 3,272 hits whose samples are likewise FTS terms
   (`0goldenb`, `0silverman1`, `0parole1` — the last matching "role"
   inside "parole").

**Conclusion:** the pre-v2 backup is a healthy-again copy of the corpus
registry (passages, sources, citations, argument graphs, embeddings) —
but the resolved wa-appellate label set was never in it. The surgery
succeeded; the target rows are elsewhere or nowhere. Per tasking, no
extraction was attempted.

## Artifacts (all on codypc under `C:\Users\cody\womb\scratch\`)

- `bak-v2-genie-registry.db` — hash-verified scratch copy of the backup
- `bak-v2-recover.sql` — full .recover output (22.2 GB)
- `recovered-bakv2.db` — the rebuilt, readable registry (16.1 GB)
- `bak-v2-copy-status.txt`, `bak-v2-recover3-status.txt`,
  `bak-v2-load3-progress.txt`, `bak-v2-build3-errors.log` (empty),
  `bak-v2-analysis.txt`, `bak-v2-integrity.txt`, `bak-v2-labelscan.txt`
- Loader/analysis scripts: `bak-v2_load3.py`, `bak-v2_analyze.py`

The original backup was never opened writable, moved, or modified.
