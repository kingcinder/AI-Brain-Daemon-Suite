# Carve P1 — pre-llm registry backup, page range [0/7, 1/7)

**Agent:** page-range carve P1 of 30 (registry surgery). **File:**
`C:\Users\cody\Documents\WA LAW ALL FILES\genie\backups\genie-registry.pre-llm-20261014-183744.db`
(13,458,956,288 B; SHA-256 begins `0ccc7c49…` per registry-hunt.md).
**Method:** read-only Python byte scan of the ORIGINAL on codypc
(`open(path, 'rb')` only; identity-guarded connections —
DESKTOP-B6NEHFT / cody / Ryzen 7 3700X). Map, don't decode: no record
payloads were parsed, only located.

## Range scanned

| | |
|---|---|
| Page size (header offset 16) | 4,096 B |
| Total pages | 3,285,878 |
| Range | pages 0 – 469,410 (469,411 pages) |
| Byte range | 0 – 1,922,707,455 |
| Scan wall time (on codypc) | 13.93 s |

## Page-type census (first byte of each page; page 1 special-cased to offset 100)

| Type | Byte | Pages |
|---|---|---|
| leaf_table | 0x0D | 403,083 |
| leaf_index | 0x0A | 14,654 |
| interior_table | 0x05 | 1,251 |
| interior_index | 0x02 | 174 |
| other (overflow/freelist/unused) | — | 50,249 |

## Pattern hits — 147,569 total, on 75,220 distinct pages

All hits sit on leaf_table pages (137,367) or "other" pages (10,202 —
overflow continuations). **Zero** hits on leaf_index or interior pages.

| Pattern | Hits (all pages) | Hits on leaf_table |
|---|---|---|
| HOLDING | 1,966 | 1,949 |
| ANALYSIS | 39,694 | 39,399 |
| ORDER | 56,923 | 48,137 |
| FACTS | 22,055 | 21,909 |
| BACKGROUND | 19,224 | 18,455 |
| PROCEDURAL_HISTORY | 965 | 965 |
| STANDARD_OF_REVIEW | 662 | 662 |
| OTHER | 6,080 | 5,891 |
| `ai_adjudicated_candidate_not_human_gold` | **0** | 0 |

Full per-hit map (page, offset_in_page, file_offset, page_type,
surrounding strings, excerpt ≤2 KB): `prellm-r1.hits.jsonl`
(147,569 lines, 238,427,112 B — line count verified equal to the
scan's own hit counter after SFTP transfer back to this VM).

## What the map shows (location evidence only, not decoded rows)

- **Two different hit populations.** Most role-word hits are plain
  opinion text inside a sources/opinions table (e.g. page 4526:
  `op:9363101 … opinion … wa-corpus-2026-09-30.db … opinions`). These
  are the words occurring in case text, not labels.
- **A structured label population exists in this range.** Around
  pages 128,352–128,365 the excerpts show dense, regular entries of
  the shape `…passages… | ANALYSIS … 2026-10-13 19:53:39 …`,
  `…passages… | STANDARD_OF_REVIEW …`, `…passages… | BACKGROUND …` —
  role labels bound to `passages` keys with timestamps, i.e. the
  label-index region of the registry is physically present and
  readable at byte level in this range, whatever the schema-level
  corruption is.
- **The tier string is absent from this range:** 0 occurrences of
  `ai_adjudicated_candidate_not_human_gold` in the first seventh of
  the file. Either the tier text lives in a later range, is stored
  under a different literal, or the pre-llm vintage (2026-10-14)
  predates that tier label. This agent reports the zero; it does not
  explain it away.

## Method limits

- Byte search is case-sensitive, exact-literal; patterns straddling a
  page boundary are missed (records live inside pages; overflow-page
  hits are recorded under page_type "other").
- Excerpts are printable-ASCII runs (≥4 chars) within ±500 B of each
  hit, joined and truncated to ≤2 KB — location context, not record
  reconstruction.
