# Carve M10 — MAIN genie-registry.db, page range [9/10, 10/10)

**Verdict: range scanned in full — ZERO pattern hits.** No resolved-row
material (role vocabulary or tier string) exists in the final tenth of the
main registry. The tail is dominated by zero pages and binary-content leaf
pages (see spot-check).

## Target & range

- File (codypc, read-only `'rb'` throughout):
  `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db`
- File size: 28,999,168,000 B
- Page size (header offset 16): 4,096 B → total pages 7,079,875
- Range fraction [9/10, 10/10): bytes [26,099,251,200, 28,999,168,000)
- Pages scanned: 707,988 (0-indexed 6,371,887–7,079,874;
  1-indexed 6,371,888–7,079,875)
- Scan elapsed: 15.3 s on codypc

## Method

Same protocol as sibling carve agents: page-at-a-time read of the ORIGINAL
file, first-byte page-type census, byte-search per page (with cross-page
carry of max-pattern length) for the 8 role words (HOLDING, ANALYSIS,
ORDER, FACTS, BACKGROUND, PROCEDURAL_HISTORY, STANDARD_OF_REVIEW, OTHER)
plus the tier string `ai_adjudicated_candidate_not_human_gold`. Hits would
be recorded with page, file offset, page offset, page-type byte, and a
≤2 KB printable-strings excerpt. Map, don't decode.

Identity guard on every codypc connection: DESKTOP-B6NEHFT / cody /
AMD Ryzen 7 3700X — verified live before the scan. Original never opened
writable; scan script and outputs live in `C:\Users\cody\womb\scratch\`
(`carve_m10.py`, SHA-256 `5a14117097c0f949…` as uploaded and verified on
the box; `carve-m10.hits.jsonl` 0 B; `carve-m10.hits.jsonl.summary.json`).

## Results

Page first-byte census over the 707,988 scanned pages:

| First byte | Meaning | Pages |
|---|---|---|
| 0x00 | zero / empty page | 683,220 |
| 0x0D | table leaf | 16,512 |
| 0x0A | index leaf | 8,088 |
| 0x05 | table interior | 43 |
| 0x02 | index interior | 125 |

Pattern hits, by pattern:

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

Pages with hits: 0. Hits file: `main-r10.hits.jsonl` (empty — 0 records).

## Zero-verification (spot-check)

A zero from a scanner that read nothing would be worthless, so three
table-leaf (0x0D) pages in-range were sampled directly (pages 6,372,078 /
6,404,879 / 6,437,680, 1-indexed). Each holds only short high-entropy
printable runs (e.g. `<W\\==DL`, `Z=f2b=`, `P]!=t0`) — binary payload
content, no prose. That is consistent with the census (24,600 leaf pages
of non-text data) and with the zero: this tenth of the file is not where
label text lives. Sibling ranges r4/r5/r7 also returned zero hits; the
label-bearing ranges are elsewhere in the file (r1/r2/r9).

## Incident note

The first detached launch (Start-Process from the exec session, PID 2076)
died silently right after printing its header line — session job-object
kill is the likely cause; no traceback, hits file empty at that point, no
summary written, so nothing from that run was used. The scan was
relaunched via `Win32_Process.Create` (WMI, detached from the caller
session) with progress logging every 50,000 pages; that run completed
and produced every number above.
