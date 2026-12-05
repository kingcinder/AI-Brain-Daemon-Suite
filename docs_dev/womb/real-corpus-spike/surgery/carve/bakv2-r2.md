# Carve B2 — pre-v2 backup registry, page range [1/7, 2/7)

**File:** `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db.pre-v2-stage2-20261127.bak`
(SHA-256 begins `c48c2184…`, size 28,785,713,152 B — the pre-v2-stage2-20261127 backup)
**Method:** read-only Python byte scan of the ORIGINAL file (`'rb'` only) on codypc,
identity-guarded every connection (DESKTOP-B6NEHFT / cody / Ryzen 7 3700X).
Map, not decode: page-type census + byte-search hits, no record reconstruction attempted.

## Range geometry

- Page size (header offset 16): **4096**
- Total pages: **7,027,762**
- Range [1/7, 2/7): pages **1,003,966 – 2,007,931** (1,003,966 pages),
  bytes 4,112,244,736 – 8,224,489,471
- Scan elapsed: 29.8 s on codypc

## Page-type census (first byte of each page in range)

| Byte | Type | Pages |
|---|---|---|
| 0x0D | table leaf | 798,772 |
| 0x0A | index leaf | 78,458 |
| 0x05 | table interior | 2,202 |
| 0x02 | index interior | 742 |
| 0x00 | other (free / overflow / unused) | 123,792 |

## Term hits (byte-search, case-sensitive as stored)

| Term | Hits |
|---|---|
| HOLDING | 2,199 |
| ANALYSIS | 522,860 |
| ORDER | 104,176 |
| FACTS | 180,973 |
| BACKGROUND | 145,494 |
| PROCEDURAL_HISTORY | 68,245 |
| STANDARD_OF_REVIEW | 76,013 |
| OTHER | 3,614 |
| **`ai_adjudicated_candidate_not_human_gold`** | **0** |

- Total hits: **1,103,574** across **156,919** distinct pages
- Hits by page type: table_leaf 655,814 · index_leaf 428,337 · other_0x00 17,489 ·
  index_interior 1,934 · table_interior 0
- Pages carrying ≥3 distinct role terms ("hot"): **8,415** — excerpts in the hits file
- **Tier pages (pages containing the tier string): none. Zero is the valid result for
  the tier marker in this range** — the adjudicated-label tier text does not occur
  anywhere in pages [1/7, 2/7) of the pre-v2 backup.

## Reading of the map (not a decode)

The role-word hits are overwhelmingly ordinary opinion text, not label cells:
sampled excerpts from hot pages show case captions and opinion body text
(e.g. page 1,005,348, table_leaf — an unpublished opinion caption block).
ANALYSIS/FACTS/BACKGROUND/etc. occur at passage frequency, consistent with
section words inside stored opinion passages. Nothing in this range carries
the `ai_adjudicated_candidate_not_human_gold` tier string that marks the
resolved adjudicated rows, so this seventh of the pre-v2 file shows passage
storage, not the resolved label set.

## Artifacts

- Hits (VM): `bakv2-r2.hits.jsonl` — 1,103,574 records
  {page, page_type_byte, page_type, offset_in_page, file_offset, term,
  strings_excerpt ≤2 KB on hot pages + first-5-per-term samples}.
  SHA-256 `c99486c19016ab77a097a246b07a91a605b84065f7fb3797563cfc99656b5be3`,
  verified after gzip transport (624,754,175 B original; SFTP was wedged, so the
  file moved as verified base64 chunks via codypc-exec and the hash was checked
  end-to-end after decompression).
- Summary (VM): `bakv2-r2.summary.json` (full hot-page list).
- On codypc (scratch, originals untouched): `C:\Users\cody\womb\scratch\carve\`
  holds `carve_bakv2_r2.py`, `bakv2-r2.hits.jsonl`, `bakv2-r2.summary.json`.

## Incident note

The first launch (detached `Start-Process`, PID 7064) died silently — empty
log, empty error file, no output — cause not identified. The scan was re-run
in the foreground over codypc-exec and completed cleanly (exit 0, CARVE_DONE);
all numbers above are from that verified run.
