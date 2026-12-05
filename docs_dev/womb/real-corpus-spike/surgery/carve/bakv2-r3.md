# Carve B3 — pre-v2 backup registry, page range [2/7, 3/7)

Agent B3 of the 30-agent page-range carve (registry surgery). Target file:
`genie-registry.db.pre-v2-stage2-20261127.bak` (SHA-256 begins `c48c2184…`
per registry-hunt.md; hash not recomputed this run — identity rests on the
hunt record plus exact size match and a valid SQLite header read live).

## File + range geometry (measured live on codypc)

- Path: `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db.pre-v2-stage2-20261127.bak`
- Size: 28,785,713,152 bytes (matches hunt record exactly)
- Header: `SQLite format 3`, page size **4096** (header offset 16)
- Total pages: 7,027,762 (size remainder 0)
- Range [2/7, 3/7): 1-based pages **2,007,933 – 3,011,898**, i.e.
  **1,003,966 pages scanned** (~4.11 GB), read-only (`'rb'`), 32.1 s on codypc
- Identity guard held on every connection: DESKTOP-B6NEHFT / cody /
  Ryzen 7 3700X. Original never opened writable; scan script and outputs
  lived in `C:\Users\cody\womb\scratch\carve-b3\`.

## Page first-byte census (this range)

| First byte | Type | Pages |
|---|---|---|
| 0x0D | table leaf | 744,784 |
| 0x0A | index leaf | 31,146 |
| 0x05 | table interior | 2,524 |
| 0x02 | index interior | 375 |
| 0x00 | zero / never-used | 225,137 |
| other | — | 0 |

Census sums to 1,003,966 = pages scanned. ~74% of the range is live table
leaf pages; ~22% is zero pages.

## Pattern hits (byte search, case-sensitive, as stored)

| Pattern | Hits | Distinct pages | On table leaf | Elsewhere |
|---|---|---|---|---|
| HOLDING | 1,646 | 1,199 | 1,566 | 80 other |
| ANALYSIS | 6,123 | 3,782 | 5,373 | 489 index interior, 261 other |
| ORDER | 38,959 | 21,015 | 36,520 | 2,439 other |
| FACTS | 25,030 | 16,236 | 24,734 | 296 other |
| BACKGROUND | 3,399 | 2,375 | 3,182 | 217 other |
| PROCEDURAL_HISTORY | 3 | 2 | 3 | — |
| STANDARD_OF_REVIEW | 0 | 0 | — | — |
| OTHER | 10,410 | 8,668 | 9,817 | 593 other |
| `ai_adjudicated_candidate_not_human_gold` | **0** | 0 | — | — |

Total hits emitted: 85,570 (no truncation; emit cap 100,000 not reached).
Full records (page, file offset, offset-in-page, page type, ≤2 KB strings
excerpt per hit): `bakv2-r3.hits.jsonl` (124,420,665 bytes, beside this file;
size verified identical after SFTP pull).

## Characterization (mapping only — nothing decoded or extracted)

- **The tier string does not occur in this range at all.** Zero hits for
  `ai_adjudicated_candidate_not_human_gold`. The word "adjudicated" appears
  in 105 hit excerpts, every sampled instance being ordinary opinion prose
  ("later adjudicated the father…", "while the modification was
  adjudicated") — not tier metadata.
- **Most role-word hits are document prose.** Sampled excerpts are brief /
  opinion text (tables of contents, support-order worksheets, filed
  appendices). No sampled hit sits in a `role: X` / `label = X` key-value
  context (0 labelish contexts by that test).
- **One structured cluster exists:** all 3 PROCEDURAL_HISTORY hits (and
  60 role-word hits total) fall on just **2 pages** whose excerpts show
  passage-style records — role values run directly against a
  `courtroom-rules-v2` rules tag and a `2026-10-14 11:39:41` timestamp
  (e.g. page 2,151,848: `BACKGROUNDcourtroom-rules-v2…`, `ORDER…`,
  `ANALYSIS…`, `CONCLUSION…`). That reads as passage-segmentation records,
  not adjudicated label rows; flagged for the decode stage, not decoded here.
- **ANALYSIS is the only role word appearing on index pages** (489 hits on
  index-interior pages) — consistent with an index whose keys include a
  role-like column; again, mapped, not decoded.
- STANDARD_OF_REVIEW is entirely absent from this range, prose included.

## Verdict for this range

Scanned completely; counts above are the range's full byte-level truth.
This seventh of the pre-v2 file holds dense table data and role vocabulary
in prose, one small structured passage cluster on 2 pages, and **no
occurrence of the adjudicated tier string** — if resolved-row tier metadata
exists in this file, it is not in [2/7, 3/7).
