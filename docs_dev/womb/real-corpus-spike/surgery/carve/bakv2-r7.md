# Carve B7 — pre-v2 backup registry, page range [6/7, 7/7)

**Verdict: range scanned in full — ZERO pattern hits. No role-vocabulary tokens and no tier string anywhere in this slice.**

## Target
- File (original, read-only `'rb'` throughout): `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db.pre-v2-stage2-20261127.bak`
- Size: 28,785,713,152 B (matches registry-hunt.md); SHA-256 begins `c48c2184…` per the hunt (not re-hashed this run — the scan never wrote to the file)
- Page size (header offset 16): 4096 B → total pages 7,027,762
- Range [6/7, 7/7): pages 6,023,797 – 7,027,762 (1-based), 1,003,966 pages, ~4.11 GB
- Method: identity-guarded codypc-exec (DESKTOP-B6NEHFT / cody / Ryzen 7 3700X verified fresh), Python byte scan on codypc, page-aligned; per-page first-byte signature + `bytes.find` for each pattern; scan elapsed 9.3 s

## Signature map of the slice
| Page type (first byte) | Count |
|---|---|
| table leaf (0x0D) | 7,724 |
| index leaf (0x0A) | 1,505 |
| table interior (0x05) | 20 |
| index interior (0x02) | 18 |
| other (incl. zero/freelist/overflow) | 994,699 |

## Pattern counts — all zero
| Pattern | Hits |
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
| **Total** | **0** |

Hits file: `bakv2-r7.hits.jsonl` (0 bytes — the scan's own output file, fetched back from codypc unchanged).

## Cross-validation (why zero is believed, not suspected)
A second, independent distribution probe re-scanned the same range in 50,000-page buckets counting signatures, nonzero pages, and generic text:
- Bucket signature sums reproduce the main scan **exactly**: table leaf 7,724, index leaf 1,505.
- Most of the slice is zero pages (freelist / never-written tail): 18 of 21 buckets have 0 nonzero pages.
- Nonzero content concentrates in two places:
  - Bucket starting page 6,573,797: 22,528 nonzero pages but only 1 table leaf and **no plain text** (`" the "` = 0) — overflow/blob-type data.
  - Final ~54k pages (6,973,797 → 7,027,762): 7,723 of the table leaves and 1,505 index leaves, with real English text (`" the "` × 2,154) — yet still **zero** occurrences of ORDER or any other searched token.
- Caveat, stated plainly: patterns were searched byte-exact and case-sensitive, as specified (the label vocabulary is stored uppercase). Titlecase/mixed-case prose forms (e.g. "Order") were not searched and would not have matched; in the text-bearing tail, no uppercase role token or tier string exists in any case-exact form the spec required.

## Process notes
- First detached launch (Start-Process) died silently with the session — a known codypc session-job failure shape; relaunched via Win32_Process.Create, which completed and wrote its own summary JSON on the PC (`C:\Users\cody\womb\scratch\carve_b7.done.json`).
- Scanner script: `C:\Users\cody\womb\scratch\carve_b7.py` (SHA-256 verified after SFTP upload). Nothing on codypc was modified; the original registry file was opened read-only only.
