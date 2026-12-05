# Carve M4 — main genie-registry.db, page range [3/10, 4/10)

**Verdict: ZERO hits — and the zero is verified, not a scanner failure. This
tenth of the main registry is zeroed bytes end to end.**

## Target and range

- File (codypc, read-only `'rb'` throughout, identity-guarded
  DESKTOP-B6NEHFT / cody / Ryzen 7 3700X on every connection):
  `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db`
- File size: 28,999,168,000 B. Page size from header offset 16: **4096**.
  Total pages: **7,079,875**.
- Range scanned: pages 2,123,963–2,831,950 (1-based), bytes
  8,699,748,352–11,599,667,200 — **707,988 pages / 2,899,918,848 bytes**.

## Method

Python byte scan run on codypc against the original file opened `'rb'`
(`carve_r4.py`, staged in `C:\Users\cody\womb\scratch\`). Page-type census
from each page's first byte; byte-search for the 8 role words (HOLDING,
ANALYSIS, ORDER, FACTS, BACKGROUND, PROCEDURAL_HISTORY,
STANDARD_OF_REVIEW, OTHER) and the tier string
`ai_adjudicated_candidate_not_human_gold`. Hits were to be recorded per
occurrence with page, offset, page type, and a ≤2 KB printable excerpt in
`main-r4.hits.jsonl`.

## Results

- Page-type census over all 707,988 pages in range: **0x00 × 707,988** —
  no table-leaf (0x0D), no index-leaf (0x0A), no interior pages, nothing.
- Pattern counts: **0 for every pattern**, role words and tier string alike.
- `main-r4.hits.jsonl`: 0 records (file present, 0 bytes).

## Verification that the zero is real

A second read-only probe (`verify_r4.py`) sampled the range independently:

- Five 1 MiB windows inside the range (at fractions 0.300 / 0.325 / 0.350 /
  0.375 / 0.399 of the file): **0 nonzero bytes in each**.
- 64 evenly spaced 64 KiB windows across the whole range:
  **0 nonzero bytes of 4,194,304 sampled**.
- Contrast probes outside the range prove the reader works: the window at
  fraction 0.05 holds live opinion text (857,906 nonzero bytes / 1 MiB) and
  the window at 0.95 holds dense binary (1,043,491 nonzero / 1 MiB).

So the scanner reads real data where data exists; in [3/10, 4/10) there is
none to read. (For orientation only — outside this agent's range: the
spot probes at fractions 0.15, 0.25, 0.45, 0.60, and 0.80 also read as
zeros, suggesting the zeroed region extends well beyond this tenth; the
boundaries are other carve agents' to map.)

## Bottom line for the surgery

No resolved-row material — no leaf pages, no role vocabulary, no tier
strings, no bytes at all — exists in the [3/10, 4/10) slice of the main
registry. Nothing to extract from this range. Any salvage from the main
file must come from the slices that still hold nonzero data.
