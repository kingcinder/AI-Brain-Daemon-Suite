# Carve B1 — pre-v2 backup registry, range [0/7, 1/7)

**File:** `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db.pre-v2-stage2-20261127.bak`
**SHA-256 (per hunt, F: = NTFS):** `c48c218473b62fc7…` — file size on disk 28,785,713,152 B matches the hunt record exactly.
**Method:** read-only (`'rb'`) Python byte scan of the ORIGINAL file on codypc, identity-guarded every connection (DESKTOP-B6NEHFT / cody / Ryzen 7 3700X). Nothing on codypc was written except the scan script + outputs in `C:\data-pour\`. Map only — no decoding attempted.

## Geometry

- Page size (header offset 16): **4096**
- Total pages: **7,027,762**
- Range scanned: pages **1–1,003,966** (1-based), bytes **[0, 4,112,244,736)** — all 1,003,966 pages read, 26.1 s scan time.

## Page-type census (first byte of each page in range)

| Type | Meaning | Count |
|---|---|---|
| 0x0D | leaf table b-tree | 693,759 |
| 0x0A | leaf index b-tree | 21,507 |
| 0x05 | interior table b-tree | 2,061 |
| 0x02 | interior index b-tree | 259 |
| other | (incl. page 1 header page, overflow, freelist, zeroed) | 286,380 |

## Byte-search hit counts (raw substring occurrences in range)

| Pattern | Hits |
|---|---|
| HOLDING | 3,024 |
| ANALYSIS | 64,718 |
| ORDER | 101,262 |
| FACTS | 36,541 |
| BACKGROUND | 34,349 |
| PROCEDURAL_HISTORY | 1,179 |
| STANDARD_OF_REVIEW | 1,086 |
| OTHER | 7,453 |
| `ai_adjudicated_candidate_not_human_gold` | **0** |
| **Total** | **249,612** |

231,045 of the 249,612 hits sit on 0x0D leaf-table pages.

**Tier-string verdict for this range: ZERO.** The literal tier string does not occur anywhere in the first seventh of the pre-v2 backup. Role-word hits are plentiful but, per the samples below, the early range is dominated by source/passage content (opinion index rows, opinion/AG-opinion texts) where role words occur as ordinary legal prose — these are raw substring counts, not label-cell identifications.

## Samples (first hit per pattern; full records in the hits JSONL)

- **OTHER** — page 175, off 713,467, 0x0D: opinion-index rows (`op:217109 opinion`, case names, dates, paths into `case-law/wa-corpus-2026-09-30.db`).
- **HOLDING** — page 4,527, off 18,538,957, 0x0D: same opinion-index row territory (`op:9363101 opinion`, …).
- **ORDER** — page 4,186, off 17,144,129, 0x0D: opinion-index rows.
- **ANALYSIS** — page 25,515, off 104,505,925, 0x0D: AG-opinion passage text (`…fire-protection-districts….txt` + `ANALYSIS` heading inside the opinion body).
- **BACKGROUND** — page 25,548, off 104,642,601, 0x0D: AG-opinion passage text with `BACKGROUND` as an in-text heading.
- **FACTS** — page 25,807, off 105,702,888, 0x0D: scanned-document passage text (`STIPULATION OF FACTS` in body text).
- **PROCEDURAL_HISTORY** — page 128,353, off 525,731,336, 0x0D: first sample whose context looks label-adjacent rather than prose — strings show `ANALYSIS` / `passages` / timestamps `2026-10-13 19:53:37` in a compact repeated record shape. Mapping note only; not decoded.
- **STANDARD_OF_REVIEW** — page 128,366, off 525,783,319, 0x0D: context strings are repeated `passages` tokens — same label-adjacent territory as the PROCEDURAL_HISTORY sample (~page 128k).

## Artifacts

- Hits JSONL (this VM): `~/.atlas-brain/workspace/docs_dev/womb/real-corpus-spike/surgery/carve/bakv2-r1.hits.jsonl`
  - 249,612 lines, 792,079,290 B, SHA-256 `6f3de95d7ef3d511895a4ebda29a65392355a02f6549792eabb73464329f35b7` — identical to the codypc-side hash of `C:\data-pour\carve-bakv2-r1.hits.jsonl` (transfer verified byte-for-byte).
  - Record shape: `{page (1-based), page_index0, file_offset, page_offset, pattern, page_type, strings[≤24], excerpt (≤2 KB window)}`.
- Scan script + summary also on codypc: `C:\data-pour\carve_b1.py`, `C:\data-pour\carve-bakv2-r1.summary.json`.

## Notes / incidents

- A first detached launch (Start-Process) produced empty log/err and no output; the scan was re-run synchronously via codypc-exec and completed cleanly (numbers above are from that run).
- Fresh SFTP CONNECTs were repeatedly refused while 30 surgery agents shared route 1 (known transient proxy wedge); the hits file was finally pulled by riding the existing SSH control-master socket directly, with a home-relative SFTP path.
