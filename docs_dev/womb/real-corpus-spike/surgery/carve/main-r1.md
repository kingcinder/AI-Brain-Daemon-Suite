# Carve M1 — MAIN genie-registry.db, page range [0/10, 1/10)

**Agent:** carve M1 of 30 (Dither-ordered page-range surgery)
**Date:** 2026-12-02
**Source:** `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db`
(28,999,168,000 B; SHA-256 `17477025e7bb0b2f…` per registry-hunt.md)
**Method:** read-only byte scan on codypc (Python, file opened `rb`, mmap
ACCESS_READ; source never written). Identity guarded on every connection
(DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X, probed fresh).

## Range scanned — complete

- Page size (header offset 16): **4096 B**; total pages **7,079,875**
- This range: pages **[0, 707,987)** = bytes [0, 2,899,914,752)
- Scan elapsed on codypc: 20.35 s

## Page-type census (first header byte; page 0 read at +100)

| Type | Byte | Pages |
|---|---|---|
| table-leaf | 0x0D | 606,689 |
| index-leaf | 0x0A | 19,432 |
| table-interior | 0x05 | 1,827 |
| index-interior | 0x02 | 244 |
| other (0x00 — free / overflow) | 0x00 | 79,795 |

85.7% of this tenth is table-leaf pages: dense live record storage, not a
dead region.

## Hits — 230,047 total (verified: hits file line count == scanner count)

| Pattern | Hits |
|---|---|
| ORDER | 92,283 |
| ANALYSIS | 60,091 |
| FACTS | 33,108 |
| BACKGROUND | 32,398 |
| OTHER | 6,820 |
| HOLDING | 2,670 |
| STANDARD_OF_REVIEW | 1,359 |
| PROCEDURAL_HISTORY | 1,318 |
| **`ai_adjudicated_candidate_not_human_gold` (tier)** | **0** |

- Distinct pages with ≥1 hit: **116,311** (16.4% of the range)
- Hits by containing page type: table-leaf 212,997; other/overflow 17,050;
  index pages 0
- Pages with ≥2 distinct role words: 11,627
- Density: ≈325 hits per 1,000 pages scanned; ≈79 hits per MB (230,047 hits over 2,899,914,752 B)

## The headline: tier string absent, label-shaped clusters present

**The tier marker `ai_adjudicated_candidate_not_human_gold` occurs ZERO
times in this tenth** — no hit in this range can be confirmed as a resolved
row by tier co-location (`page_has_tier` is false for all 230,047 hits).
Most role-word hits ride inside opinion/passage text (ANALYSIS and ORDER
are ordinary appellate vocabulary).

But the role vocabulary is **not** uniformly spread. Tight clusters of
pages carry all 8 role words on a single page and dozens of the rare,
label-like roles (HOLDING / PROCEDURAL_HISTORY / STANDARD_OF_REVIEW):

- **Cluster A ≈ pages 154,423–154,469** (page 154,468: 45 rare-role hits;
  pages 154,423 and 154,469 each contain all 8 role words)
- **Cluster B ≈ pages 174,033–174,092** (page 174,033: 50 rare-role hits —
  the range maximum; 174,059: 48; 174,092: 47; 174,037: 46; page 174,042
  contains all 8 role words)
- Also all-8-role pages at 128,376 and 151,689

These clusters are where structured label/proposal records most plausibly
sit in this tenth — they are the stitch targets. Whether they are the
*resolved* set cannot be decided from this range alone: the tier string
that would prove it does not occur here (it may live in a later tenth, or
the resolved labels may be stored without the tier text in-row).

## Artifacts

- Hits (one JSON line per occurrence: page, file/page offsets, page type,
  matched string, tier co-location flag, ≤2 KB text excerpt + hex head):
  `main-r1.hits.jsonl` — 230,047 lines, 619,072,151 B,
  SHA-256 `1efebdc0f0621c087327d6cd31422cd697c13d7ce35f64597071caf5e1973401`
  (byte-size identical to the codypc original; line count re-verified
  locally against the scanner's own count)
- Scanner: `C:\Users\cody\womb\scratch\carve\carve_m1.py` on codypc;
  codypc-side hits + summary remain in `C:\Users\cody\womb\scratch\carve\`

## Process note

The first launch (detached Start-Process) died silently with empty logs —
the child did not survive its SSH session. The scan was re-run in the
foreground over route 1 and completed cleanly; all numbers above are from
the foreground run and were re-verified on the VM from the downloaded hits
file, not taken from the scanner's say-so.
