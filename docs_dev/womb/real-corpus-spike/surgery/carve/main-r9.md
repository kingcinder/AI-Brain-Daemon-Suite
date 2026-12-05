# Carve M9 — MAIN genie-registry.db, page range [8/10, 9/10)

**Agent:** M9 of 30 parallel carve agents · **Date:** 2026-12-02 · **Verdict: range scanned; ZERO pattern hits.**

## Target & method

- File (codypc, read-only `'rb'` throughout): `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db`
- Identity guarded on every connection: DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X — verified live before the scan.
- File size 28,999,168,000 B; page size from header offset 16 = **4096 B**; total pages **7,079,875**.
- Range scanned: pages **[5,663,900, 6,371,887)** — 707,987 pages (~2.90 GB), single sequential pass, 9.9 s on codypc (Python 3.12.10, script `carve_m9.py` in `C:\Users\cody\womb\scratch\carve\`).
- Per page: first-byte B-tree signature census (0x0D table leaf, 0x0A index leaf, 0x05/0x02 interior) + raw byte search for the 8 role words and the tier string. Map, not decode — no record parsing attempted.

## Pattern hits — all zero

| Pattern | Occurrences | Pages |
|---|---|---|
| HOLDING | 0 | 0 |
| ANALYSIS | 0 | 0 |
| ORDER | 0 | 0 |
| FACTS | 0 | 0 |
| BACKGROUND | 0 | 0 |
| PROCEDURAL_HISTORY | 0 | 0 |
| STANDARD_OF_REVIEW | 0 | 0 |
| OTHER | 0 | 0 |
| ai_adjudicated_candidate_not_human_gold | 0 | 0 |

Not even substring-level hits (e.g. "OTHER" inside other words): this tenth of the file contains **no plain-text role vocabulary and no tier string at all**. Whatever occupies this range is not stored as readable label text — consistent with non-text payload (blobs/overflow content) or non-plain encoding; this agent does not speculate further.

## Page-signature map of the range

| First byte | Type | Pages |
|---|---|---|
| 0x0D | table leaf | 14,992 |
| 0x0A | index leaf | 1,603 |
| 0x05 | table interior | 46 |
| 0x02 | index interior | 8 |
| other | — | 691,338 |

- Recognized B-tree pages are **2.3%** of the range; 97.7% of pages do not begin with a B-tree signature (overflow/freelist/content-continuation territory).
- All recognized leaf pages sit in a sub-band: first leaf at page **5,859,328**, last at **6,339,276**. The first ~195k pages of the range carry no leaf signature at all.
- Table leaves: 14,992 pages in 1,435 runs; longest runs 69 pages (several, e.g. 5,859,489–5,859,557). Index leaves: 1,603 pages in 1,378 runs (mostly singletons, max run 4), all within 5,859,371–5,875,961.
- Leaf-page excerpts in the hits file are whitespace/binary — no readable strings at page heads, matching the zero pattern count.

## Deliverables

- `main-r9.hits.jsonl` (this dir, VM): 16,595 records — one per leaf-signature page (page, offset, type, page_type; pattern section empty by result). 4,195,000 B.
- `main-r9.summary.json` (this dir): machine-readable scan summary from codypc.
- On codypc: `C:\Users\cody\womb\scratch\carve\main-r9.hits.jsonl` + `main-r9.summary.json` (originals of the pulled copies).

## Notes

- First launch attempt (detached Start-Process, PID 19368) died silently with empty logs — no summary produced. The scan was re-run in the foreground over codypc-exec and completed cleanly (EXIT=0); results above are from the foreground run only.
- Original DB never opened writable, never checkpointed, never copied by this agent.
