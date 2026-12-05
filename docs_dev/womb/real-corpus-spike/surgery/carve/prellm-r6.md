# Carve P6 — pre-llm backup registry, range [5/7, 6/7)

**Agent:** P6 of 30 parallel carve agents · **Date:** 2026-12-02
**File:** `C:\Users\cody\Documents\WA LAW ALL FILES\genie\backups\genie-registry.pre-llm-20261014-183744.db`
**Method:** read-only Python byte scan of the ORIGINAL file (`'rb'` only) on codypc, identity-guarded (DESKTOP-B6NEHFT / cody / Ryzen 7 3700X). Original never opened writable, never copied for this scan. Map, not decode: leaf pages located by first-byte signature (0x0D table leaf, 0x0A index leaf); role words + tier string byte-searched within leaf pages only.

## Geometry

| | |
|---|---|
| File size | 13,458,956,288 B (matches hunt record) |
| Page size (header offset 16) | 4,096 B |
| Total pages | 3,285,878 |
| Range [5/7, 6/7) | pages 2,347,056 – 2,816,466 (1-based) |
| Pages scanned | 469,411 |
| Table-leaf pages (0x0D) | 30,343 |
| Index-leaf pages (0x0A) | 858 |

## Counts

| Pattern | Leaf pages containing | Occurrences in leaf pages |
|---|---|---|
| `ai_adjudicated_candidate_not_human_gold` (tier string) | **0** | **0** |
| HOLDING | 42 | 55 |
| ANALYSIS | 73 | 108 |
| ORDER | 881 | 1,789 |
| FACTS | 615 | 977 |
| BACKGROUND | 79 | 121 |
| PROCEDURAL_HISTORY | **0** | **0** |
| STANDARD_OF_REVIEW | **0** | **0** |
| OTHER | 294 | 339 |

**Hit records written: 1,874** (one per leaf page containing ≥1 pattern; all 1,874 are table-leaf pages; 107 pages carry >1 pattern). Full per-hit detail — page, file offset, type, per-pattern offset/count, extracted strings, ≤2 KB excerpt — in `prellm-r6.hits.jsonl` beside this report (1,874 lines).

## Character of the hits (mapping observation, not decoding)

The hits read as **document prose, not label rows**: the dominant combos are single common words (ORDER alone on 794 pages, FACTS alone on 581), and sampled excerpts are appellate brief text (e.g. page 2,353,285: "I. THE TRIAL COURT ERRED IN HOLDING THAT DEFENDANTS DID NOT ASSUME RESPONSIBILITY…", source string `brief:A03:375129_Appellant`). The two patterns that only occur as stored label values / field text — the underscore forms `PROCEDURAL_HISTORY` and `STANDARD_OF_REVIEW` — are **entirely absent** from this range, as is the tier string. Nothing in this seventh of the file presents as a resolved-label record; the range appears to be passage/document storage. That is a mapping statement about this range only — the label tables may live in another range (sibling agents' sevenths) or in a form this byte map cannot see.

## Verdict for this range

Range scanned completely. Tier-string hits: **0**. Underscore-role hits: **0**. Role-word hits: 1,874 pages, prose-shaped. Zero is a valid count and is reported as measured.
