# Carve B6 — pre-v2 backup registry, page range [5/7, 6/7)

**File:** `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db.pre-v2-stage2-20261127.bak`
**SHA-256 (per hunt, NTFS = F: ext4 source):** `c48c218473b62fc7…`
**Size:** 28,785,713,152 B — matches the hunt record exactly.
**Identity guard:** DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X, verified on the locating connection.
**Method:** read-only Python byte scan (`'rb'` only) of the ORIGINAL file on codypc. Nothing on codypc was modified; scratch outputs live in `C:\Users\cody\womb\scratch\carve\` (`carve_bakv2_r6.py`, `bakv2-r6.status.json`, `bakv2-r6.progress.json`, `bakv2-r6.hits.jsonl`).

## Range

- Page size (header offset 16): **4096 B**
- Total pages: **7,027,762** (size remainder 0)
- Range fraction [5/7, 6/7) → pages **[5,019,830, 6,023,796)** = **1,003,966 pages**
- Byte range: **[20,561,223,680, 24,673,468,416)** = 4,112,244,736 B
- Scan elapsed: 389.1 s (disk shared with 29 sibling agents)

## Page-type census (first byte of each page in range)

| Signature | Pages |
|---|---|
| 0x0D leaf-table | 120,083 |
| 0x0A leaf-index | 12,444 |
| 0x05 interior-table | 346 |
| 0x02 interior-index | 65 |
| other (0x00) | 871,028 |

86.8% of pages in this slice begin 0x00 — zeroed/free pages or overflow-content pages (whose first byte is payload, not a b-tree signature). Real b-tree structure is present (132,938 leaf/interior pages) but is the minority of the slice.

## Pattern hits — ZERO (validated)

Byte-search over the full range for the 8 role words + the tier string:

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

**Scanner validation (zero is a measurement, not a malfunction):** the identical regex was run against a ground-truth window taken from sibling agent bakv2-r2's hits — it found `ORDER` at file offset 4,112,258,201, exactly the offset r2 recorded (`TARGET_IN True`). The scanner finds these patterns where they exist; in the [5/7, 6/7) slice of the pre-v2 file, they do not exist as raw bytes — despite 120k table-leaf pages, none of their cell content carries the uppercase role vocabulary or the tier string in plain ASCII. Whatever occupies this slice (overflow/passage payload in non-plain form, plus the dominant 0x00 pages) is not where resolved-row label text lives in this file.

## Deliverables

- Hits: `bakv2-r6.hits.jsonl` — **0 bytes, 0 hits** (byte-identical copy of the codypc output; the remote original is also 0 bytes).
- Status JSON on codypc: `C:\Users\cody\womb\scratch\carve\bakv2-r6.status.json`.

## Run notes

- First launch (Start-Process, PID 10268) died silently ~1–5 min in — process gone, no status, empty stderr, 0 hits flushed. Cause not established; session-attached launch is the suspect (siblings using other launchers completed).
- Relaunch ran under a one-time scheduled task (survives session teardown) with unbuffered output + per-chunk progress file; completed cleanly. The task was deleted afterward so it cannot refire at its 23:59 trigger.
