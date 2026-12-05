# Carve M6 — MAIN genie-registry.db, page range [5/10, 6/10)

**Verdict: ZERO hits. The entire range is zero-filled pages — no data to map.**

## Target

- File (codypc, read-only `'rb'` throughout): `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db`
- File size: 28,999,168,000 B; page size (header offset 16): 4096 B; total pages: 7,079,875
- Range scanned: 0-based page idx [3,539,937, 4,247,925) = SQLite pages 3,539,938–4,247,925
- Pages scanned: 707,988 (≈2.90 GB)
- Machine identity guarded on every connection: DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X ✔

## Method

Python byte scan on codypc (script `C:\Users\cody\womb\carve-m6\scan.py`, SHA-256
`1788fdae…b9261`, hash-verified after chunked-base64 upload). Block-level scan
(2048 pages/block, overlap tail for boundary-straddling needles) over the
original file opened `'rb'` only. Per page: first-byte leaf signature
(0x0D table leaf / 0x0A index leaf) + byte-search for the 8 role words
(HOLDING, ANALYSIS, ORDER, FACTS, BACKGROUND, PROCEDURAL_HISTORY,
STANDARD_OF_REVIEW, OTHER) and the tier string
`ai_adjudicated_candidate_not_human_gold`. Hits were to be recorded per page
with counts, first offsets, and ≤2 KB excerpts for tier hits and table-leaf
role hits. Scan elapsed: 8.7 s.

## Counts (the result)

| Measure | Value |
|---|---|
| Pages scanned | 707,988 |
| Page first-byte types | zero (0x00): **707,988** — every page in range |
| Table-leaf (0x0D) pages | 0 |
| Index-leaf (0x0A) pages | 0 |
| Pages with any needle hit | **0** |
| Role-word occurrences (all 8) | **0** |
| Tier-string occurrences | **0** |
| Excerpt pages | 0 |
| Hit records written | 0 (`main-r6.hits.jsonl` is an empty file — a valid zero) |

## Verification that zero is real, not a scanner artifact

Independent spot probe (separate script, direct seeks):

- Range start (idx 3,539,937), mid (3,900,000), end (4,247,924): **0 non-zero bytes** per 4096 B page, first byte 0x00.
- Pages immediately outside the range (3,539,936 and 4,247,925) and the file's quarter point (1,769,968): also all-zero — the zero span extends beyond this agent's range on both sides.
- Reader sanity: page idx 10 → 1,760 non-zero bytes, first byte 0x0A (index leaf); page idx 7,078,875 (near EOF) → 3,676 non-zero bytes. The file has real content at its head and tail; the middle is a vast zero-filled span (consistent with a file grown by extension whose middle pages were never written).

Sibling carve results in this directory corroborate: main-r4 and main-r5
(adjacent ranges) also produced empty hit files.

## Notes

- First launch (detached `Start-Process`, PID 10692) died silently after the
  header log line — no traceback, empty stderr. The foreground re-run of the
  identical, hash-verified script completed cleanly (exit 0) and produced
  the counts above; the spot probe independently confirms them.
- Nothing on codypc was modified: the registry was opened read-only; the
  only writes were the agent's own script/output files under
  `C:\Users\cody\womb\carve-m6\` (scan.py, probe.py, scan.log, summary.json,
  main-r6.hits.jsonl — 0 B).
- Implication for the surgery: the resolved-row content, if present in the
  main file at all, lives in the head/tail ranges — not in [5/10, 6/10).
