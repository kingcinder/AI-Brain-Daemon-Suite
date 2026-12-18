# Carve P2 — pre-llm backup registry, page range [1/7, 2/7)

**Agent:** P2 of 30 parallel carve agents (registry surgery).
**File:** `C:\Users\cody\Documents\WA LAW ALL FILES\genie\backups\genie-registry.pre-llm-20261014-183744.db`
(the 0ccc7c49… copy; NTFS, byte-identical to the F: ext4 source per registry-hunt.md)
**Method:** read-only Python byte scan of the ORIGINAL file (`'rb'` only), run on
codypc (identity-guarded every connection: DESKTOP-B6NEHFT / cody / Ryzen 7 3700X).
Map, not decode: page signatures + raw byte search, no record parsing.
Script: `C:\Users\cody\womb\scratch\carve\carve_p2.py` (codypc scratch).

## Range scanned

| | |
|---|---|
| File size | 13,458,956,288 B |
| Page size (header offset 16) | 4,096 B |
| Total pages | 3,285,878 (size remainder 0) |
| Range (fraction) | [1/7, 2/7) |
| Range (0-based page indices) | [469,411, 938,822) |
| Range (1-based pages) | 469,412 – 938,822 |
| Range (byte span) | [1,922,707,456, 3,845,414,912) |
| Pages scanned | 469,411 |

## Page signature census (first byte of each page in range)

| Signature | Meaning | Pages |
|---|---|---|
| 0x0D | table b-tree leaf | 47,512 |
| 0x0A | interior / index leaf | 1,075 |
| other | (mostly 0x00 — overflow / unallocated / non-btree content) | 420,824 |

## Pattern hits

A "hit page" contains ≥1 pattern as raw bytes. Patterns are case-sensitive
ASCII. Per-hit detail (page, absolute offset, page type, matched strings with
per-page counts, first-match offset, excerpt ≤2 KB) is in
`prellm-r2.hits.jsonl` (sidecar absent from repo — originally linked via dead `sandbox://~/.atlas-brain/…` path; link removed 2026-12-13, verdict text unchanged. Note: all 25 carve `*.hits.jsonl` sidecars are absent from the tree.)
(8,854 lines, 18,415,060 B, SFTP-pulled from codypc and line-count-verified
against the scan summary; max excerpt 1,662 B).

| Pattern | Pages | Occurrences |
|---|---|---|
| HOLDING | 111 | 171 |
| ANALYSIS | 2,210 | 3,958 |
| ORDER | 4,494 | 6,787 |
| FACTS | 1,262 | 2,374 |
| BACKGROUND | 1,415 | 2,044 |
| PROCEDURAL_HISTORY | 0 | 0 |
| STANDARD_OF_REVIEW | 0 | 0 |
| OTHER | 187 | 270 |
| `ai_adjudicated_candidate_not_human_gold` (tier string) | **0** | **0** |
| **Any pattern (hit pages)** | **8,854** | — |

Hit pages by type: 7,904 table-leaf (0x0D), 950 on 0x00-signature pages, 0 on
0x0A pages. Only 20 hit pages carry ≥3 distinct patterns.

## Reading of the map (what these hits are — and are not)

- The role-word hits in this range read as **opinion/document prose**, not
  label records: sampled excerpts are case captions and document headings
  ("ORDER GRANTING PLAINTIFF'S…", "ORDER DENYING MOTION TO…", `op:10699955`
  record prefixes) — the words appear as ordinary English in stored document
  text on table-leaf pages.
- **The tier string is absent from this range: 0 pages, 0 occurrences.** No
  page in [1/7, 2/7) carries the `ai_adjudicated_candidate_not_human_gold`
  marker that resolved-row records are expected to sit near.
- The two compound role labels (PROCEDURAL_HISTORY, STANDARD_OF_REVIEW) are
  likewise absent as literal strings in this range.

Verdict for this range: role-word surface is dense but prose-shaped; no
tier-marked resolved-row territory located in [1/7, 2/7). Zero is a valid
result for the tier string — reported as measured, not rounded.
