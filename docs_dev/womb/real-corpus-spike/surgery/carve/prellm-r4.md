# Carve P4 — pre-llm backup registry, range [3/7, 4/7)

**Verdict: ZERO — the entire range is zero-filled bytes. No pages, no rows,
nothing to map.** Proven two independent ways (below), not a scanner miss.

## Target

- File: `C:\Users\cody\Documents\WA LAW ALL FILES\genie\backups\genie-registry.pre-llm-20261014-183744.db`
  (NTFS copy; SHA-256 begins `0ccc7c49…` per registry-hunt.md; byte-identical to the F: ext4 source)
- File size: 13,458,956,288 B — page size 4,096 (header offset 16) → 3,285,878 pages, remainder 0
- Range: pages **1,408,233 – 1,877,643** (start 1,408,233, end exclusive 1,877,644)
  = **469,411 pages = 1,922,707,456 bytes**
- Method: read-only Python byte scan of the original (`'rb'` only), run on
  codypc, identity-guarded every connection (DESKTOP-B6NEHFT / cody /
  Ryzen 7 3700X). Original never opened writable, never modified.

## Scan results (scanner: `carve_prellm_r4.py` on codypc)

| Measure | Count |
|---|---|
| Pages scanned | 469,411 |
| First byte 0x0D (table leaf) | 0 |
| First byte 0x0A (index leaf) | 0 |
| First byte other (all 0x00) | 469,411 |
| HOLDING / ANALYSIS / ORDER / FACTS / BACKGROUND | 0 / 0 / 0 / 0 / 0 |
| PROCEDURAL_HISTORY / STANDARD_OF_REVIEW / OTHER | 0 / 0 / 0 |
| Tier string `ai_adjudicated_candidate_not_human_gold` | 0 |
| Pages with any term | 0 |
| Hits recorded (prellm-r4.hits.jsonl) | 0 lines (empty file, as written) |

## Instrument verification — the zero is real

An all-zero result from a byte scanner demands the instrument be checked.
Independent diagnostic (`carve_r4_diag.py`, separate code path, full-range
chunked read):

- **Nonzero bytes in the whole 1,922,707,456-byte range: 0.**
- 200 evenly sampled pages: all 200 have first byte 0x00 and 0 nonzero bytes.
- Case-insensitive full-range searches: `holding` 0, `sqlite` 0, ` the ` 0;
  UTF-16LE `holding` 0.

The range is a contiguous zero region — consistent with preallocated /
never-written space inside the file. No b-tree pages of any type exist in
this seventh of the pre-llm backup, so no resolved rows can be carved from it.

## Notes

- First launch via detached Start-Process died silently with empty logs
  (known codypc pattern); the scan was re-run synchronously via codypc-exec
  and completed in 4.0 s with the summary above.
- Artifacts on codypc: `C:\Users\cody\womb\scratch\carve\prellm-r4.hits.jsonl`
  (0 B), `prellm-r4.summary.json`; scripts in `C:\Users\cody\womb\scratch\`.
- Hits file mirrored to VM at
  `docs_dev/womb/real-corpus-spike/surgery/carve/prellm-r4.hits.jsonl` (empty).
