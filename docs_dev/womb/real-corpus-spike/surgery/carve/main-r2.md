# Carve M2 — MAIN genie-registry.db, page range [1/10, 2/10)

**Agent:** M2 of 30 parallel carve agents · **Date:** 2026-12-02
**Method:** read-only byte scan of the ORIGINAL main registry on codypc
(Python, file opened `'rb'`, source never written). Identity guarded on
every connection: DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X.
**Source:** `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db`
(28,999,168,000 B; SHA-256 `17477025e7bb0b2f…` per registry-hunt.md —
this scan did not re-hash; size matches the hunt record exactly).

## Range scanned

| | |
|---|---|
| Page size (header offset 16) | 4,096 B |
| Total pages | 7,079,875 |
| Range (0-based page idx) | [707,987, 1,415,975) |
| Range (1-based page numbers) | 707,988 – 1,415,975 |
| Pages scanned | **707,988** (2,899,918,848 B) |
| Scan time | 12.8 s on codypc |

## Page census (first byte of every page in range)

| First byte | Meaning | Pages | Share |
|---|---|---|---|
| 0x00 | zeroed / free / never-written | 552,921 | 78.1% |
| 0x0D | table-leaf | 151,457 | 21.4% |
| 0x0A | index-leaf | 3,148 | 0.44% |
| 0x05 | table-interior | 431 | 0.06% |
| 0x02 | index-interior | 31 | 0.004% |

Over three-quarters of this tenth of the file is zeros. Live b-tree
structure is concentrated in the first ~40% of the range (see density).

## Hits — role vocabulary + tier string

Pattern occurrences across the whole range (byte search, case-sensitive):

| Pattern | Occurrences |
|---|---|
| HOLDING | 331 |
| ANALYSIS | 13,717 |
| ORDER | 21,742 |
| FACTS | 8,159 |
| BACKGROUND | 7,169 |
| PROCEDURAL_HISTORY | 3 |
| STANDARD_OF_REVIEW | 16 |
| OTHER | 563 |
| **`ai_adjudicated_candidate_not_human_gold`** | **0** |

- **Pages with ≥1 hit: 28,384** (4.0% of the range) — 26,174 table-leaf,
  2,210 "other" first-byte (overflow pages of leaf records).
- **Pages with the tier string: 0. Pages with role + tier together: 0.**
- Hit pages span 707,989 – 1,175,552, in three clusters (per 100k-page
  bucket, range-relative): bucket 0 (pages 707,988–807,987): 15,165;
  bucket 1: 8,487; bucket 4 (pages 1,107,988–1,207,987): 4,732;
  buckets 2, 3, 5, 6: **zero hit pages**.
- 25,674 hit pages carry exactly 1 distinct pattern; 2,626 carry 2;
  only 84 carry ≥3.

## What the hits actually are

Excerpts (in `main-r2.hits.jsonl`, one line per hit page: page number,
in-page offsets per pattern, page type, ~600 B record-area excerpt) show
this range holds **`passages`-table rows**: a cell cluster of the form
`op:<id>` + one heading label (`ANALYSIS`, `CONCLUSION`,
`CONCLUSIONS_OF_LAW`, …) + `courtroom-rules-v2` / `heading:exact-v2` /
`majority` + timestamps (2026-10-14) + the opinion passage text itself.
Most role-word occurrences are (a) the row's single heading label, or
(b) ordinary words inside opinion text (e.g. "HOLDING" inside a party
name, "ORDER"/"FACTS" in prose). These are passage-classification rows,
**not** adjudicated resolved-label rows: no tier text, no validator
field, no resolved-set signature anywhere in the range.

The densest label-like cluster in the range is **pages 717,620 /
717,621 / 717,623** — the only pages carrying `PROCEDURAL_HISTORY`
(2 pp.) or `STANDARD_OF_REVIEW` (3 pp.), packed with small repeated
cells of the form `…passages…<LABEL>courtroom-rules-v2…2026-10-14…`.
Even there, labels are heading values (CONCLUSION / ANALYSIS /
CONCLUSIONS_OF_LAW dominate); no tier string.

## Verdict for M2's range

**No resolved wa-appellate rows in [1/10, 2/10) of main** — proven by
exhaustive byte search: the tier marker `ai_adjudicated_candidate_not_human_gold`
occurs **0 times** in 2.9 GB, and no role+tier co-occurrence exists.
The range is 78% zeros; its live content is passages rows with
heading labels and opinion text. If resolved rows live in the main DB,
they live in another tenth — the label-cell cluster at pages
717,620–717,623 is the closest structural relative in this range and
marks where the passages/label region sits.

## Deliverables

- `main-r2.hits.jsonl` (this dir, 34.5 MB) — 28,384 lines, one per hit
  page: `page_number`, `page_type`, `matched` (pattern → in-page
  offsets), record-area excerpt.
- Full scan stats were produced on codypc as
  `C:\Users\cody\womb\scratch\carve-m2\main-r2.stats.json`
  (scanner: `carve_m2.py`, same scratch dir); numbers above are from it.
- Original DB untouched: opened read-only, no writes, no copies made.
