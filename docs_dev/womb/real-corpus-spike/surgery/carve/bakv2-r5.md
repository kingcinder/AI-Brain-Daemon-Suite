# Carve B5 — pre-v2 backup registry, page range [4/7, 5/7)

**Verdict: range scanned in full — ZERO hits. True negative, method-validated by controls.**

## Target
- File (codypc, read 'rb' only, never written): `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db.pre-v2-stage2-20261127.bak`
- File size: 28,785,713,152 bytes (matches hunt record; SHA family c48c2184…)
- Identity guard on every connection: DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X — passed
- Page size (header offset 16): 4096 → total pages 7,027,762
- Range [4/7, 5/7): pages **4,015,864 – 5,019,829** (1,003,966 pages, ~4.11 GB), scanned byte-for-byte including page-boundary overlap

## Page map (first-byte classification over the range)
| First byte | Pages |
|---|---|
| 0x0D (table leaf) | 261,157 |
| 0x0A (index leaf) | 26,888 |
| other (interior / overflow / zero / binary) | 715,921 |

## Pattern counts (byte search, case-sensitive)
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

Hits file `bakv2-r5.hits.jsonl` is therefore empty (0 lines) — no excerpts to map.

## Why zero is believed (controls, same file, same method)
- Control A — first 2,000 pages: 78.0% printable ASCII, `the` ×1,517 → the scanner finds plain text where plain text exists.
- Control B — 2,000 pages sampled evenly across this range: 12.6% printable, `the` ×0, `ORDER` ×0 → this range is predominantly non-text bytes (binary/BLOB-like), not readable passage or label text.
- Control C — 2,000 pages immediately before this range: 0.0% printable.

So the absence is a property of the range, not of the scan: whatever occupies pages 4,015,864–5,019,829 of the pre-v2 backup, it is not stored as plain-text role labels or tier strings. If resolved rows exist in this copy, their text lives in another page range (the other carve agents' slices) or in non-plaintext form.

## Run notes
- First detached launch (Start-Process) died silently with the SSH session — empty logs, no summary; noted, not trusted. The counted result above is from a synchronous foreground run (exit 0, summary written on codypc at `C:\Users\cody\womb\scratch\carve-bakv2-r5.summary.json`, hits at `carve-bakv2-r5.hits.jsonl`, 0 bytes), elapsed 12.9 s.
- Scanner: `carve_bakv2_r5.py` on codypc (sha256 85caa3c9… verified after upload). Original registry file was opened read-only only.
