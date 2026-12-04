# Surgery — sqlite .recover on the PRE-LLM registry backup (2026-12-02)

Agent slice: **pre-llm copy only** (one of six parallel surgery agents).
Target: the 1,185 resolved wa-appellate rows.
**Verdict: recovery ran clean and salvaged 6,856,125 rows — but ZERO original
tables were reconstructed, and NO resolved wa-appellate label rows are
identifiable in what came back. The resolved set is not in this recovery.**

Identity guarded on every connection: DESKTOP-B6NEHFT / cody /
AMD Ryzen 7 3700X (probed fresh). The original backup was never modified;
all work was done on a hash-verified scratch copy.

---

## 1. Source and scratch copy

- Original (evidence, untouched):
  `C:\Users\cody\Documents\WA LAW ALL FILES\genie\backups\genie-registry.pre-llm-20261014-183744.db`
  — 13,458,956,288 B.
- Expected SHA-256 (from `C:\data-pour\hash-wa-law.jsonl`, the post-copy
  NTFS hash walk): `0ccc7c4925fbba2d18de2e933b4d680270e478866c50008ae71ce36725f1c186`
- Scratch copy: `C:\Users\cody\womb\scratch\prellm-genie-registry.db`
  (Copy-Item, 59 s). Hash of the copy, read back from the on-PC status
  file (`prellm-copy-status.txt`): **exact match** to the expected hash.
- C: free space before work: 175,063,564,288 B (~163 GiB) — ample; the
  scratch-copy path was used (not read-only-source mode).

## 2. Tooling

No sqlite3.exe existed on the box at start. A sibling agent had staged
`C:\Users\cody\womb\scratch\sqlite-tools.zip`; extracted to
`C:\Users\cody\womb\sqlite-tools\sqlite3.exe` —
**SQLite 3.50.4 (2025-07-30, 64-bit)**, official sqlite-tools build.

## 3. The .recover run

Two invocation failures, logged for the record:

1. `sqlite3 db .recover --lost-and-found` (options as separate argv):
   exit 1, stderr: `Error: unknown option: -lost-and-found` — the CLI's
   own option parser claims dot-command options passed as separate args.
2. `sqlite3 db ".recover --lost-and-found"` (single argument): exit 1,
   stderr `unexpected option: --lost-and-found`, and the command printed
   its own help to stdout — in 3.50.4 `--lost-and-found` **requires a
   table-name argument**.
3. Correct form: `sqlite3 db ".recover --lost-and-found lost_and_found"`.

Successful run (2026-12-02 06:16:59 → 06:21:10 PST, ~4 min 11 s):

- **Exit code 0. stderr: 0 bytes** — no loss messages were emitted to
  stderr. (With `--lost-and-found`, unmapped rows are diverted into the
  lost_and_found table instead of being reported as lost.)
- Recovered SQL: `C:\Users\cody\womb\scratch\prellm-recovered.sql` —
  **4,222,884,506 B**.
- Status file: `prellm-recover-status.txt` (same dir).

## 4. Building recovered-prellm.db

A straight CLI load of the recovered SQL **failed**: parse error near
line 5,547,702 (a giant passage-text INSERT), and because .recover wraps
its output in a single transaction, the rollback left a 0-byte DB.

Rebuilt statement-by-statement with Python 3.12's sqlite3 module
(`prellm-build.py` on codypc): statements segmented with
`sqlite3.complete_statement`, transaction control handled by the loader,
commit every 20,000 statements, per-statement failures logged to
`prellm-build-skips.log`.

- **Executed: 6,856,134 statements. Skipped: 0.** Control lines skipped: 3
  (`.dbconfig`, `BEGIN`, `COMMIT`). Input: 34,827,182 lines, 216 s.
- Arithmetic check: 1 CREATE TABLE + 8 PRAGMAs + 6,856,125 INSERTs =
  6,856,134 ✓. **Every INSERT in the recovered SQL is into
  `lost_and_found`** — .recover reconstructed no original schema at all.
- Caveat: statements whose text failed strict UTF-8 were retried with
  replacement encoding and counted as executed; the retry count was not
  separately instrumented, so a subset of passage rows carries
  replacement characters where the source bytes were not valid UTF-8.
- Recovered DB: `C:\Users\cody\womb\scratch\recovered-prellm.db` —
  3,393,216,512 B. **`PRAGMA integrity_check` → `ok`.**

## 5. What the recovered DB contains

Exactly **one table, zero indexes**:

| Table | Rows |
|---|---|
| `lost_and_found` | 6,856,125 |

lost_and_found shape: 129,875 distinct `rootpgno` values (fragments of
~130k original btrees, indexes included). Rows by field count (nfield):
2 → 3,811,196 · 3 → 1,096,106 · 4 → 172,040 · 5 → 219,239 · 6 → 44 ·
7 → 803,312 · 8 → 225,685 · 9 → 77,379 · 11 → 100 · 13 → 451,024.

Identifiable content (from sampling): the registry's *content* layer —
document-registry rows (doc key, type, title, date, source path),
passage segments (doc key, segment no., heading, char offsets, text),
citation/temporal-anchor rows, the authority-tier table, sentencing-grid
rows. This is the corpus the labels pointed *into* — not the labels.

## 6. The target: resolved wa-appellate label rows

**Count found: 0 identifiable.** Forensic pattern counts over all 13
value columns of lost_and_found (full-table scans, ~10 s each):

| Pattern | Rows | Character |
|---|---|---|
| `%not_human_gold%` (tier-string fragment) | **0** | the tier `ai_adjudicated_candidate_not_human_gold` appears nowhere |
| `%rhetorical_role%` | **0** | — |
| `%wa-appellate%` (dataset name) | **0** | — |
| `%not_human%` | 8 | all passage text (statutes/opinions), not tier records |
| `%adjudicat%` | 15,021 | 14,721 of them in the passage-text column; the rest are document titles/text ("…investigative and adjudicatory functions…") |
| `%resolved%` | 10,647 | passage text |
| `%wa_appellate%` | 11 | passage-segment rows |
| `"label"` (JSON-ish) | 153 | statutory text about labeling |

No row set with the resolved-label profile (dataset marker + role +
tier/status fields) exists in this recovery. Per-column localization
confirms the adjudication vocabulary lives in text columns, not in
status/tier columns.

**Honesty bound:** this backup is dated 2026-10-14 — six days *before*
the rhetorical-role export manifest was built (2026-10-20). The surgery
cannot distinguish "the label tables were in pages too damaged to map"
from "the resolved set was never in this backup's lineage." Either way,
this copy does not yield the 1,185 rows. No extraction was performed
(task order, and there is nothing label-shaped to extract).

## 7. Artifacts (all on codypc, `C:\Users\cody\womb\scratch\`)

`prellm-genie-registry.db` (verified scratch copy) ·
`prellm-recovered.sql` (4.22 GB) · `recovered-prellm.db` (3.39 GB,
integrity ok) · `prellm-recover-stderr.txt` (empty) ·
`prellm-recover-status.txt` · `prellm-copy-status.txt` ·
`prellm-build.py` / `prellm-build-status.txt` /
`prellm-build-skips.log` (empty) · `prellm-analyze1–4.py`.
Nothing outside scratch was written; the original backup is untouched.
