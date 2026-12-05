# Carve B4 — pre-v2 backup registry, page range [3/7, 4/7)

**File:** `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db.pre-v2-stage2-20261127.bak`
**SHA-256:** begins `c48c2184…` (per registry-hunt.md; F: ext4 and NTFS copies byte-identical)
**Size:** 28,785,713,152 B · **Page size:** 4,096 (header offset 16) · **Total pages:** 7,027,762
**Range scanned:** pages 3,011,899–4,015,864 (1-based), 1,003,966 pages ≈ 4.11 GB — fraction [3/7, 4/7) of the file
**Method:** read-only Python byte scan of the ORIGINAL file on codypc (`'rb'` only, identity-guarded DESKTOP-B6NEHFT / cody / Ryzen 7 3700X on every connection). Leaf signatures = first page byte 0x0D (table leaf) / 0x0A (index leaf). Role words matched case-sensitive with non-word boundaries; tier string matched on every page type; role words matched on leaf pages only. Map, not decode: per hit — page, offset, abs offset, page type, pattern, nearby strings, ≤~512 B cleaned excerpt.

## Totals for this range

| Metric | Count |
|---|---|
| Pages scanned | 1,003,966 |
| Table-leaf pages (0x0D) | 578,674 |
| Index-leaf pages (0x0A) | 120,211 |
| Other first-byte (interior/overflow/etc.) | 305,081 |
| **Tier-string hits** (`ai_adjudicated_candidate_not_human_gold`) | **0** |
| **Role-word hits (total)** | **206,487** |
| Distinct pages with ≥1 role hit | 36,386 |

Role hits by pattern: ANALYSIS 73,471 · BACKGROUND 50,098 · FACTS 36,954 · ORDER 31,760 · STANDARD_OF_REVIEW 10,063 · PROCEDURAL_HISTORY 3,582 · OTHER 377 · HOLDING 182.
By page type: 206,321 on 0x0D pages, 166 on 0x0A pages.

## Per-chunk detail (100k pages each, 0-based starts)

| Chunk (0-based) | Pages 1-based | 0x0D | 0x0A | Other | Tier | Role hits |
|---|---|---|---|---|---|---|
| 3011898 | 3011899–3111898 | 97,383 | 1,152 | 1,465 | 0 | 1,668 |
| 3111898 | 3111899–3211898 | 86,119 | 13,122 | 759 | 0 | **178,049** |
| 3211898 | 3211899–3311898 | 79,941 | 19,676 | 383 | 0 | 23,407 |
| 3311898 | 3311899–3411898 | 80,118 | 19,440 | 442 | 0 | 2,071 |
| 3411898 | 3411899–3511898 | 78,445 | 21,158 | 397 | 0 | 1,106 |
| 3511898 | 3511899–3611898 | 25,416 | 5,620 | 68,964 | 0 | 76 |
| 3611898 | 3611899–3711898 | 41,362 | 13,619 | 45,019 | 0 | 41 |
| 3711898 | 3711899–3811898 | 58,747 | 23,420 | 17,833 | 0 | 69 |
| 3811898 | 3811899–3911898 | 31,143 | 3,004 | 65,853 | 0 | 0 |
| 3911898 | 3911899–4011898 | 0 | 0 | 100,000 | 0 | 0 |
| 4011898 | 4011899–4015864 | 0 | 0 | 3,966 | 0 | 0 |

## What the map shows

- **Zero tier-string hits in this seventh.** The literal `ai_adjudicated_candidate_not_human_gold` does not occur in pages 3,011,899–4,015,864. (Valid zero — the full range was scanned.)
- **A dense label band sits at pages ~3,111,899–3,311,898** (chunks 2–3): 201,456 of the 206,487 role hits. Excerpts show structured label records, not prose: e.g. page 3,155,704 carries `op:4856040`, `opinion-structure-v1`, `verified`, `majority`, and JSON `{"line":6,"heading":"PROCEDURAL HISTORY","label":"PROCEDURAL_HISTORY","metadata_prefix_verified":false}` with timestamps `2026-10-14T12:41:27+00:00`. Index-leaf page 3,145,300 holds sorted keys `ANALYSIS5…ANALYSIS0`, `ANALYSIS/`, `ANALYSIS,` — consistent with an index over label values. Top hit page: 3,147,562 (120 hits).
- These are **opinion-structure labels** (heading→role assignments per line). Whether they are the resolved wa-appellate set is a decode question — out of scope for this carve; the band's page range above is the pointer.
- **Tail of the range is dead space for this hunt:** pages 3,911,899–4,015,864 have no leaf first-bytes at all (100% "other" — overflow/free/unallocated character) and zero hits of any kind.
- HOLDING is rare here (182) versus ANALYSIS/BACKGROUND — the band reads as per-line structure annotation rather than holding-level summaries.

## Process notes

- First detached launch of the scan died silently twice (no output, empty stderr); the scan was re-run synchronously in 11 chunks through codypc-exec, each chunk's counts printed and summed — totals above are the sum of chunk outputs, cross-checked against the hits file (206,487 lines, 218,987,250 B, byte-identical size after SFTP transfer + gunzip on the VM).
- Scratch on codypc: `C:\Users\cody\womb\scratch\carve\` (`carve_b4_chunk.py`, `bakv2-r4.hits.jsonl`). Original registry file never opened writable.

## Deliverables

- This report: `surgery/carve/bakv2-r4.md`
- Hits (one JSON object per hit: page, offset, abs_offset, page_type, hit, pattern, strings, excerpt): `surgery/carve/bakv2-r4.hits.jsonl` — 206,487 records
