# Carve M5 — main genie-registry.db, page range [4/10, 5/10)

**Verdict: ZERO — the entire range is zero-filled pages. No rows, no signatures, no strings.**

## Target
- File: `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db` (the 28,999,168,000 B main; the root-level same-name file is the 0-byte stub)
- Read-only byte scan (`'rb'`) on codypc; identity guarded every connection (DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X). Original never opened writable.

## Geometry
- Page size (header offset 16): **4096**
- Total pages: **7,079,875**
- Range: bytes [11,599,667,200, 14,499,584,000) → pages (0-indexed) 2,831,950–3,539,937 = **707,988 pages scanned**

## Counts
| Measure | Count |
|---|---|
| Pages scanned | 707,988 |
| Table-leaf pages (0x0D) | 0 |
| Table-interior pages (0x0A) | 0 |
| Index-leaf pages (0x02) | 0 |
| Index-interior pages (0x05) | 0 |
| Pattern hits (8 role words + tier string) | **0** |
| Pages with hits | 0 |
| **All-zero pages** | **707,988 (100%)** |
| Nonzero pages | 0 |

Patterns searched byte-wise across page boundaries (64-byte carry): HOLDING, ANALYSIS, ORDER, FACTS, BACKGROUND, PROCEDURAL_HISTORY, STANDARD_OF_REVIEW, OTHER, `ai_adjudicated_candidate_not_human_gold`. Hits file (`main-r5.hits.jsonl`) is empty — 0 bytes on codypc, 0 here.

## Instrument validation (why zero is believed)
Same script family, same file, head of file — pages 2–201 first-byte histogram: 0x0D ×147, 0x0A ×42, 0x02 ×6, 0x05 ×5. The scanner reads real SQLite structure where structure exists. In this range every sampled page (every 997th) starts 0x00, the first range page is 64/64 zero bytes, and a full pass confirms **every** page in the range is entirely 0x00. A 200 MB slice also contains zero occurrences of `CREATE`, `SQLite`, `table`, or `index`.

## Meaning
This tenth of the file holds no data at all — not corrupted rows, not orphaned pages: zeros. Whatever occupies the registry's middle band was never written or was zeroed before the earliest copy this hunt can audit. Resolved-row salvage, if any exists, must come from other ranges.

Scan elapsed: 8.2 s (main pass). Artifacts on codypc: `C:\Users\cody\womb\scratch\carve_m5.py`, `carve-m5.hits.jsonl` (0 B), `carve-m5.hits.jsonl.summary.json`.
