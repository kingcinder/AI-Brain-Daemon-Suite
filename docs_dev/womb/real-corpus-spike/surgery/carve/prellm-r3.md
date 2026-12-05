# Carve P3 — pre-llm registry, page range [2/7, 3/7)

**Verdict: range is a zero-filled hole. 0 hits, 0 leaf pages, 469,411 / 469,411 pages entirely zero.**

## Target
- File (codypc, read 'rb' only, never opened writable):
  `C:\Users\cody\Documents\WA LAW ALL FILES\genie\backups\genie-registry.pre-llm-20261014-183744.db`
- Size 13,458,956,288 B — matches hunt report; SHA-256 begins `0ccc7c4925fbba2d…`
  (the byte-identical F:/NTFS copy).
- Identity guarded on every connection: DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X.

## Range math
- Page size from header offset 16: **4096** B. Header page count (offset 28):
  3,285,878 = file size / page size — consistent.
- Total pages: 3,285,878.
- Range [2/7, 3/7): pages **938,822 – 1,408,232** (469,411 pages),
  byte offsets 3,845,414,912 – 5,768,122,367 (~1.92 GB).

## Scan results (full range, every byte)
- Table-leaf pages (first byte 0x0D): **0**
- Index-leaf pages (first byte 0x0A): **0**
- Byte-search hits, all terms: **0**
  - HOLDING 0 · ANALYSIS 0 · ORDER 0 · FACTS 0 · BACKGROUND 0 ·
    PROCEDURAL_HISTORY 0 · STANDARD_OF_REVIEW 0 · OTHER 0 ·
    `ai_adjudicated_candidate_not_human_gold` 0
- Hits file: `prellm-r3.hits.jsonl` — empty (0 records), written as specified.

## Zero-page census (follow-up pass over the same range)
- Zero pages: **469,411** · Nonzero pages: **0**.
  The entire [2/7, 3/7) span is 0x00 — a punched-out / never-written hole,
  not damaged-but-present data. There is nothing in this range to decode or map.

## Scanner validation (why zero is a real result, not a tool failure)
Control censuses with the same page alignment on the same file:
- Pages [0, 2000): 0x0D ×1545, 0x0A ×439, interior 0x05/0x02 present, 0 zero pages.
- Last 2000 pages: 0x0D ×1453, 0x0A ×538, 0 zero pages.
- Range's first 5,000 pages: 5,000 / 5,000 all-zero.

Leaf signatures and content exist elsewhere in this file at the same
alignment — this range specifically is empty. Implication for the surgery:
whatever the pre-llm backup still holds lives in the other sixths/sevenths;
the [2/7, 3/7) band contributes nothing, and any resolved rows the file
retains must be carved from the nonzero bands.

## Method / artifacts
- Scan script on codypc: `C:\Users\cody\womb\scratch\carve_prellm_r3.py`
  (streaming 1 MB chunks, 128 B overlap tail, per-hit page/offset/type/strings/
  ≤2 KB excerpt — no hits occurred). Diagnostics:
  `carve_prellm_r3_diag.py`, `carve_prellm_r3_zero.py`, same directory.
- Original file untouched; all reads 'rb'.
