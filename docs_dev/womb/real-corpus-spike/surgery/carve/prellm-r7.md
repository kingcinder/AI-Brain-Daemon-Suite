# Carve P7 — pre-llm backup registry, range [6/7, 7/7)

**Verdict: ZERO hits — valid zero, independently verified.** The final seventh
of the pre-llm backup is overwhelmingly zeroed pages, plus a small cluster of
opinion-tree structure pages near the end of file that carry no role labels
and no tier string.

## Target

- File (codypc, NTFS): `C:\Users\cody\Documents\WA LAW ALL FILES\genie\backups\genie-registry.pre-llm-20261014-183744.db`
- Size 13,458,956,288 B; SHA-256 begins `0ccc7c49…` (hunt record; F: ext4 and NTFS copies byte-identical)
- Identity guarded on every connection: DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X — matched
- Method: read-only Python byte scan of the ORIGINAL file (`'rb'` only, no copy, no SQLite open)

## Scan parameters

- Page size 4,096 (header offset 16); total pages 3,285,878
- Range [6/7, 7/7): page_index0 [2,816,466, 3,285,878) = 1-based pages 2,816,467–3,285,878
- Pages scanned: **469,412**
- Terms searched per page: HOLDING, ANALYSIS, ORDER, FACTS, BACKGROUND,
  PROCEDURAL_HISTORY, STANDARD_OF_REVIEW, OTHER,
  `ai_adjudicated_candidate_not_human_gold`

## Results

| Page type (first byte) | Pages |
|---|---|
| 0x00 (zero / overflow / free — no b-tree header) | 458,286 |
| 0x0D table leaf | 8,615 |
| 0x0A index leaf | 2,460 |
| 0x02 / 0x05 interior | 51 |
| **Total** | **469,412** |

| Term | Pages with term | Occurrences |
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

**Hit records: 0** → `prellm-r7.hits.jsonl` is an empty file (0 records), not a missing file.

## Why the zero is believed (verification probe, same read-only channel)

- **Stride sample** (every 997th page across the range): 460 of 471 sampled pages are
  **entirely zero bytes**; 11 nonzero.
- **First 2,000 pages of the range: 0 nonzero pages** — the range opens with a solid zero run.
- **Content sample** — the first five table-leaf pages found (1-based pages 3,274,753–3,274,757,
  near end of file) hold opinion-tree structure rows, not labels. Exemplar strings:
  `op:6215957`, `section-2`, `root`, `2026-10-15T01:41:25+00:00`, `opinion-tree-v1`,
  `op:616919`, `reasoning`. No role vocabulary, no tier text anywhere in the sampled leaves.
- Interpretation (map, not decode): the live content in this seventh is an
  opinion-tree index/structure table (`opinion-tree-v1`, dated 2026-10-15); the bulk of the
  range is zeroed — consistent with freed/never-written tail pages in a pre-llm backup whose
  label tables, if present, live in earlier ranges (siblings' ranges).

## Run notes

- First launch via `Start-Process` died silently with the SSH session (empty logs, no output);
  relaunched detached via `Win32_Process.Create` (PID 13460) — completed, stderr empty,
  meta written on codypc at `C:\Users\cody\womb\scratch\carve\prellm-r7.meta.json`,
  scanner at `C:\Users\cody\womb\scratch\carve\scan-r7.py`. Original file never modified.
