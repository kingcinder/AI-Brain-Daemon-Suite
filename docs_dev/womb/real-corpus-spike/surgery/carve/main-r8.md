# Carve M8 — main genie-registry.db, page range [7/10, 8/10)

**Verdict: ZERO hits — a true zero, instrument-verified.** This tenth of the
main registry holds an embeddings table (fp32 vectors), not label rows.

## Target

- File (codypc, read `'rb'` only, never opened writable):
  `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db`
- Identity guard on every connection: DESKTOP-B6NEHFT / cody /
  AMD Ryzen 7 3700X — matched live before scanning.
- File size: 28,999,168,000 B · page size (header offset 16): **4096** ·
  total pages: **7,079,875**
- Range scanned: 0-based pages **4,955,912 – 5,663,899**
  (1-based 4,955,913 – 5,663,900), **707,988 pages**,
  bytes 20,299,415,552 – 23,199,334,400. Scan elapsed 7.86 s.

## Page map (first-byte page type over the range)

| Type byte | Meaning | Pages |
|---|---|---|
| 0x00 | overflow / no b-tree header | 644,500 |
| 0x0D | table leaf | 57,367 |
| 0x0A | index leaf | 5,930 |
| 0x05 | interior table | 165 |
| 0x02 | interior index | 26 |

The 0x00 majority is consistent with overflow pages chained off the 57k
table-leaf pages — i.e. rows whose payload (a ~384-dim fp32 vector ≈ 1.5 KB
plus) spills past one page.

## Hit counts — all zero

Byte-search over every page in range, per term (UTF-8):

| Term | Hits |
|---|---|
| HOLDING | 0 |
| ANALYSIS | 0 |
| ORDER | 0 |
| FACTS | 0 |
| BACKGROUND | 0 |
| PROCEDURAL_HISTORY | 0 |
| STANDARD_OF_REVIEW | 0 |
| OTHER | 0 |
| ai_adjudicated_candidate_not_human_gold | 0 |
| ai_adjudicated (substring) | 0 |

Pages with a tier hit: **0**. Pages with ≥3 distinct role terms: **0**.
`main-r8.hits.jsonl` is therefore an empty file (0 bytes) — that is the
correct, complete hit map for this range.

## Why the zero is trustworthy (control probe, same range)

- DB text-encoding field (header offset 56) = **1 (UTF-8)** — ASCII search
  is the right instrument.
- UTF-16LE and UTF-16BE encodings of HOLDING / ORDER / FACTS / OTHER and
  the full tier string were also searched across the whole range: **0**
  hits each.
- The scanner demonstrably *does* see text here: **all 57,367 table-leaf
  pages** contain ASCII strings ≥ 8 chars. Sampled strings from those
  pages are uniformly embedding-row content — a timestamp
  (`2026-10-15T09:40:25+00:00`) concatenated with the embedding model tag
  `minilm-l6-v2-cpu-v1-torch-fp32`, surrounded by binary vector payload.
  The text-bearing columns on these pages are timestamp + model tag only;
  there is no label, role, or tier text to find.

## Conclusion for the merge

Range [7/10, 8/10) of the main registry = vector/embeddings storage.
No resolved-row candidates, no tier strings, nothing to hand to the
extractor from this slice. If the resolved labels exist in the main file
as plain text, they live in another tenth.

Artifacts: scan + control scripts and raw meta on codypc under
`C:\Users\cody\womb\scratch\carve-m8\` (`carve_m8.py`, `carve_m8_ctrl.py`,
`main-r8.meta.json`, `ctrl-out.json`). Original file untouched.
