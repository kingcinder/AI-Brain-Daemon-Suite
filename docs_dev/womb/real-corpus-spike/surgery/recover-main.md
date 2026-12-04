# Surgery — .recover on the MAIN genie-registry.db (2026-12-02)

**Verdict: recovery RAN CLEAN and salvaged 9,834,319 rows — but the schema
did not survive, and no resolved/adjudicated wa-appellate label set is
identifiable in the salvage. Resolved-label count found: 0 (see §5).**

One of six parallel surgery agents; this one covers the MAIN copy only.
codypc identity guarded on every connection (DESKTOP-B6NEHFT / cody /
AMD Ryzen 7 3700X). The original registry was never opened by sqlite and
never modified; all work ran against a hash-verified scratch copy.

## 1. Target and scratch copy

- Original: `C:\Users\cody\Documents\WA LAW ALL FILES\genie\genie-registry.db`
  (28,999,168,000 B).
- Scratch: `C:\Users\cody\womb\scratch\genie-registry-main-scratch.db`.
  C: free before copy: 175,063,511,040 B.
- **First copy attempt was corrupt and the hash check caught it.** A
  detached `Copy-Item` died mid-stream leaving a full-length file whose
  SHA-256 (`CF6B2BE3…4364`) did not match. Re-copied in-session (68.6 s)
  and re-verified, both hashes computed fresh this run and read back
  from files written on the PC (`src-hash.txt` / `dst-hash.txt`):
  - SRC SHA-256 = `17477025E7BB0B2F71AFC14D4CB03B9B4B36394D595B1BCCD7CAECC5A3614A48`
  - DST SHA-256 = `17477025E7BB0B2F71AFC14D4CB03B9B4B36394D595B1BCCD7CAECC5A3614A48`
  - Identical, and identical to the hunt's established value.

## 2. Tooling

sqlite3 CLI was not installed on codypc. Official
`sqlite-tools-win-x64-3500400.zip` fetched from sqlite.org
(6,430,656 B; SHA-256 VM-side
`8ce18347ea86a1ce65f33b533d2f144d8d1237140529fbf818574ca11fa13ad5`,
PC-side hash matched after SFTP transfer). `sqlite3.exe` = **3.50.4**.

## 3. The .recover run

Command (against the scratch copy only):

```
sqlite3 genie-registry-main-scratch.db ".recover --lost-and-found lost_and_found"
```

- First invocation with a bare `--lost-and-found` failed in 1 s, stderr
  verbatim: `unexpected option: --lost-and-found` (3.50.4 requires the
  table-name argument). Fixed to `--lost-and-found lost_and_found`.
- Two detached launches via `Start-Process` were silently reaped with
  their sessions (the house detached-jobs failure mode). The successful
  run was launched via `Win32_Process.Create` (WMI), START
  2026-12-02T06:55:30-08:00, **EXIT=0** at 07:10:59-08:00 (~15.5 min).
- Output SQL: `C:\Users\cody\womb\scratch\recovered-main.sql` =
  **14,793,141,892 B**.
- **stderr: 0 bytes.** .recover emitted no row/page loss messages to
  stderr in this run — the loss is expressed structurally instead:
  every salvaged row landed in lost_and_found (§4).

## 4. Load and what the recovered DB contains

Load: `sqlite3 recovered-main.db ".bail off" ".read recovered-main.sql"`
→ EXIT=0, load stderr 0 bytes (no failed inserts).

- Recovered DB: **`C:\Users\cody\womb\scratch\recovered-main.db`**
  (9,065,181,184 B).
- `PRAGMA integrity_check` → **ok**; `PRAGMA quick_check` → **ok**.
- **Tables recovered: exactly 1 — `lost_and_found`.** The schema did
  not survive: zero salvaged rows carry rootpgno=1 (sqlite_master), so
  .recover could reconstruct no original table; **100% of salvaged rows
  are orphans** in `lost_and_found(rootpgno, pgno, nfield, id, c0..c12)`.
- **Total salvaged rows: 9,834,319** across 72,720 distinct rootpgno
  values (most are page-level orphans of the big tables).
- nfield distribution (sums exactly to the total): 2→4,256,134;
  3→2,840,733; 7→956,665; 5→908,632; 13→447,409; 10→225,770;
  6→141,371; 8→40,891; 4→8,360; 9→8,253; 11→101.
- Identifiable original tables by root page + content shape:
  - root 2 — court-authority tiers, **8 rows** ("WA Supreme Court —
    binding", "WA Court of Appeals, published", …).
  - root 3 — document registry, 446,006 rows, 13 fields (`op:NNNNNNN`,
    type, …).
  - root 4 — document→page-count map, 448,366 rows, 2 fields.
  - root 5 — type→count pairs, 428,833 rows, 2 fields.
  - root 6 — numeric pairs, 451,162 rows, 2 fields.
  - root 7 — document segments with section labels, 834,188 rows,
    7 fields; label column vocabulary includes ANALYSIS 42,761,
    FACTS 20,484, DISCUSSION 19,467, ORDER 13,878, CONCLUSION 9,787
    (503,266 rows NULL — raw heading text, not adjudications).
  - root 13 — status/index-shaped rows, 38,957 rows, 3 fields
    (leading code distribution: 9→19,685; 6→15,746; 1→2,524; 11→805).
  - root 14 — binary payload rows, 1,021,063 rows, 2 fields
    (FTS/content-shadow shaped).
  - roots 6992264 / 7003837 / 7012622 / 7012623 — 225,770 rows each,
    10 fields (FTS5-shadow shaped).

## 5. The target: resolved wa-appellate labels

Content probes over the salvaged rows (counts only; no extraction —
that is a sibling's job against the merged picture):

| Probe (columns c0–c6 unless noted) | Hits | Where |
|---|---|---|
| exact tier string `%not_human_gold%` (c0–c9) | **0** | — |
| `%wa-appellate%` (c0–c5) | **0** | — |
| `%adjudicated%` (c0–c5) | 8 | 3 status fragments in root 13 (`0adjudicated` ×2, `0readjudicated` ×1); 5 in segment text |
| `%rhetorical%` (c0–c5) | 3 | all passage text ("rhetorical sleight-of-hand") |
| `%resolved%` | 14,686 | 12,885 inside root-7 segment *text*; rest in segment orphan pages |
| `%gold%` | 8,563 | root 7 text 6,249; root 3 text 931 — content words, not tier values |
| `%annotat%` | 1 | — |
| `%propos%` | ~700 | root 7 text 411 + segment orphans — text, not a proposals table |

**Count of anything that looks like a resolved/adjudicated
wa-appellate label set: 0.** No table, root cluster, or status subset
in the main copy's salvage carries adjudicated labels, tier markers,
or the dataset name. The nearest artifacts are the 3 root-13
'adjudicated' status fragments — a log trace, not a label set.

This is consistent with the spike's export-manifest evidence:
`labels_audit` was already empty (SHA-256 of empty input) at export
time on 2026-10-20. The 1,185 resolved rows appear to have been a
pipeline/export artifact, never a materialized table in this registry
— so there was nothing for .recover to find, however much of the
corpus around them survived.

## 6. State left behind

- codypc scratch (`C:\Users\cody\womb\scratch\`): verified scratch copy
  of the main DB, `recovered-main.sql`, `recovered-main.db`,
  sqlite-tools, wrapper scripts and status/hash logs for audit.
- C: free at end of this run: 31,259,246,592 B (sibling surgery outputs
  share the volume).
- Original registry untouched: same bytes, same hash as §1.
