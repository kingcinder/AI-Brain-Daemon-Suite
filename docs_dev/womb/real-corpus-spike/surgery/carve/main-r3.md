# Carve M3 — MAIN genie-registry.db, page range [2/10, 3/10)

**Verdict: range fully scanned — ZERO hits. The entire tenth is a zero hole:
every byte in the range is 0x00.** No resolved rows, no fragments, no tier
text — no data of any kind in this range.

## Target

- File: `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db`
  (NTFS copy; SHA-256 per registry-hunt.md:
  `17477025e7bb0b2f71afc14d4cb03b9b4b36394d595b1bccd7caecc5a3614a48`)
- File size: 28,999,168,000 B. Page size 4,096 (read from DB header
  offset 16). Total pages: 7,079,875.
- **Range scanned: pages 1,415,975 – 2,123,962** (fractions [0.20, 0.30)),
  707,987 pages, 2,899,914,752 bytes. Executed as five foreground sub-runs
  of 0.02 width each (parts 1–5), all on codypc with Python 3.12.10,
  source opened `'rb'` only — never written, never checkpointed.
- Identity guarded on every connection: DESKTOP-B6NEHFT / cody /
  AMD Ryzen 7 3700X.

## Results

| Pattern | Raw matches |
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

- Hit records (clustered, ≤2 KB excerpts): **0** — `main-r3.hits.jsonl`
  is an empty file, concatenated from the five per-part outputs, each
  itself 0 bytes.
- Hit density: **0.0 per 1,000 pages**.
- Page first-byte census over all 707,987 pages in range:
  0x0D (table leaf) 0 · 0x0A (index leaf) 0 · 0x05 (table interior) 0 ·
  0x02 (index interior) 0 · other 707,987 — the "other" byte is 0x00 in
  every sampled case (see diagnostic).

## Diagnostic (why zero is a true negative, not a scanner failure)

A follow-up diagnostic pass over the same range found:

- **All 2,766 of 2,766 one-MiB blocks in the range are 100% zero bytes.**
- Sampled pages (first, middle, last of range; plus every 997th page,
  711 samples): 4,096/4,096 zero bytes each, first byte 0x00 in 711/711
  samples, printable ratio 0.0, distinct byte count 1.
- Control: the same page geometry applied to the first 2,000 pages of
  the file yields proper b-tree first bytes (pages 2–11: 0d 05 02 02 02
  05 02 02 05 0a) — page size and alignment are correct, and the scanner
  reads real structure where structure exists.

Interpretation, bounded to this range: pages 1,415,975–2,123,962 are a
zeroed / never-written span of the file (a sparse hole), not damaged
records. There is nothing in this tenth to carve, decode, or recover —
for the coordinator's map, M3's tenth contributes **no** resolved
wa-appellate rows and no partial fragments.

## Method note

Two detached launches of the scanner (Start-Process) died silently
under the 30-agent load on codypc and produced no output; the scan was
therefore run as five foreground sub-range invocations via
codypc-exec, each printing its summary JSON directly (per-part scan
time ~1.5 s; per-part summaries and hits files were retrieved from
`C:\Users\cody\womb\scratch\carve\` and are the basis of the totals
above). Scanner: `carve_m3.py` (byte search over page-aligned blocks
with cross-block overlap; matches clustered within 2,048 B; excerpt
window up to 2 KB) + `diag_m3.py` for the zero-block profile.
