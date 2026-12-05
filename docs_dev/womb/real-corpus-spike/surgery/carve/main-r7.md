# Carve M7 — MAIN genie-registry.db, page range [6/10, 7/10)

**Verdict: ZERO — the entire tenth is zero-filled pages. No hits, and the
zero is verified, not an artifact.**

## Target and range

- File: `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db`
  (the 28,999,168,000 B main copy; the 0-byte root-level namesake was ignored)
- Identity guarded on every connection: DESKTOP-B6NEHFT / cody /
  AMD Ryzen 7 3700X — matched.
- Page size from header offset 16: **4096**. Total pages: **7,079,875**.
- Range scanned: page indices (0-based) **[4,247,925, 4,955,912)** =
  1-based page numbers **4,247,926 – 4,955,912**, **707,987 pages** (~2.90 GB).
- Method: read-only Python scan, file opened `'rb'` only; original never
  modified. Scan elapsed 14.4 s (foreground run; two earlier detached
  launches were killed by the session before completing and were discarded —
  only the complete foreground pass is reported here).

## Results

- Page-type census over the range: **0x00 × 707,987 — every page.**
  Table-leaf pages (0x0D): **0**. Index-leaf pages (0x0A): **0**.
- Needle occurrences (full-page byte search, case-sensitive):

| Needle | Occurrences | Pages |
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

- Pages with hits: **0**. Leaf pages with hits: **0**.
- Hits file: `main-r7.hits.jsonl` — **0 bytes, 0 records** (remote original
  in `C:\Users\cody\womb\scratch\carve-m7\` also 0 bytes).

## Verification that the zero is real

A follow-up probe (`verify_m7.py`, same read-only channel) checked
non-zero byte density directly:

- Range start (page 4,247,926), range middle (page 4,601,919), and range
  end (page 4,955,912): **0 non-zero bytes per 4096-byte page**, head bytes
  all `00`.
- Control page in the first tenth (page 353,994): 2,091 non-zero bytes,
  head byte `0x0D` — a genuine table-leaf page, so the file *does* carry
  readable content elsewhere and the reader/offset math is sound.
- Control page in the last tenth (page 7,078,876): 3,676 non-zero bytes.
- Whole-file sample (every 50,000th page, first 512 B): only 42 of 142
  sampled pages contain any non-zero bytes — the file is largely
  zero-filled/sparse, and this agent's tenth sits entirely inside a
  zero region.

## Conclusion

Pages 4,247,926 – 4,955,912 of the main registry hold nothing: no leaf
pages, no role vocabulary, no tier strings — no bytes at all. Nothing in
this range can contribute resolved wa-appellate rows. If intact rows
survive in the main file, they are in other tenths (the first tenth at
least contains live 0x0D leaf pages).

Scratch artifacts on codypc: `C:\Users\cody\womb\scratch\carve-m7\`
(`carve_m7.py`, `verify_m7.py`, `main-r7.summary.json`, `status.txt`).
