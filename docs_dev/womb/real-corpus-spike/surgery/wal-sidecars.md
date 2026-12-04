# Registry surgery — WAL / sidecar angle (2026-12-02)

**Verdict: DEAD END, proven at both ends.** Every `genie-registry` `-wal`
file on codypc is **0 bytes** — no header, no frames, no page images —
and was already 0 bytes at the F: ext4 source before the Dec 1 copy
(pour manifest sizes, below). The `-shm` files are 32,768-byte wal-index
shells containing no page data (an `-shm` never holds pages; it only
indexes WAL frames, and there are no frames to index). The missing-main
backups have nothing recoverable in their sidecars. A reconstruction
attempt was executed anyway and produced an empty database (0 tables).

Method: codypc identity guarded (DESKTOP-B6NEHFT / cody / Ryzen 7
3700X). Originals never opened writable, never checkpointed, never
modified. All sidecars were copied to `C:\Users\cody\womb\scratch\wal-*`
on codypc before any parsing; all parsing/reconstruction ran on the
scratch copies only.

## 1. Inventory — every genie-registry sidecar on codypc

NTFS tree: `C:\Users\cody\Documents\WA LAW ALL FILES\genie\`
(the Dec 1 pour destination `C:\data-rescue\WA LAW ALL FILES\genie\`
holds the same files; source sizes confirmed from the pour manifest,
§2). Live probe 2026-12-02:

| Sidecar | Size (B) | Main DB exists? | Main DB size (B) |
|---|---|---|---|
| `genie-registry.db-wal` | **0** | yes (malformed) | 28,999,168,000 |
| `genie-registry.db-shm` | 32,768 | yes | — |
| `genie-registry.db.pre-refine-20261011.bak-wal` | **0** | **NO — main missing** | — |
| `genie-registry.db.pre-refine-20261011.bak-shm` | 32,768 | NO | — |
| `genie-registry.db.pre-v2-stage2-20261127.bak-wal` | **0** | yes (malformed) | 28,785,713,152 |
| `genie-registry.db.pre-v2-stage2-20261127.bak-shm` | 32,768 | yes | — |
| `backups\genie-registry.pre-llm-20261011-045029.db-wal` | **0** | **NO — main missing** | — |
| `backups\genie-registry.pre-llm-20261011-051527.db-wal` | **0** | **NO — main missing** | — |
| `backups\genie-registry.pre-llm-20261013-162043.db-wal` | **0** | **NO — main missing** | — |
| `backups\genie-registry.pre-llm-20261013-183422.db-wal` | **0** | **NO — main missing** | — |
| `backups\genie-registry.pre-llm-20261013-214547.db-wal` | **0** | **NO — main missing** | — |
| `backups\genie-registry.pre-llm-20261013-214547.db-shm` | 32,768 | NO | — |
| `backups\genie-registry.pre-llm-20261014-183744.db-wal` | **0** | yes (malformed) | 13,458,956,288 |
| `backups\genie-registry.pre-llm-20261014-183744.db-shm` | 32,768 | yes | — |

Totals: **9 `-wal` files, all 0 bytes. 5 `-shm` files, all 32,768 bytes.**
Six main DBs are missing (pre-refine .bak + five pre-llm backups dated
20261011×2, 20261013×3); their surviving sidecars are the empty WALs
above (four of the missing mains have no `-shm` at all).

## 2. The WALs were empty at the source — pour manifest proof

`C:\data-pour\pour-wa-law.manifest.jsonl` records the F: ext4 source
size for every sidecar at copy time. Every `-wal` entry: `"size": 0`.
Every `-shm` entry: `"size": 32768`. The emptiness is not a copy
artifact and not something that happened on Windows — the WALs held
nothing on the Linux volume either. (This also means no un-checkpointed
transactions were lost in the transfer: there were none in the files.)

## 3. Sidecar contents — parsed on scratch copies

Scratch copies in `C:\Users\cody\womb\scratch\wal-*` (parser:
`wal_parse.py`, uploaded base64, SHA-256 verified after upload).

- **Every `-wal`:** 0 bytes → no 32-byte WAL header, 0 frames,
  0 page images. Frame-carving has nothing to carve; the WAL frame
  format (24-byte frame header + one page image) never occurs.
- **Every `-shm`:** 32,768 bytes, of which only **40 bytes are
  nonzero**, and the first 64 bytes are **identical across all five
  files** — a near-empty wal-index shell. (First-64 hex, all five:
  `18e22d00…01000000…38071806 3593db09 18e22d00…`.) Even a healthy
  `-shm` contains zero page images by design — it is a hash index of
  (page number → frame offset) into the `-wal`. With the WAL empty,
  the index points at nothing.

## 4. Reconstruction attempt — executed, empty result

Target: `genie-registry.pre-llm-20261013-214547.db` (the one missing
main with both sidecars present). Technique: scratch dir
`C:\Users\cody\womb\scratch\recon-214547\` — empty `recon.db` created,
the copied `-wal`/`-shm` paired beside it under matching names, opened
with Python sqlite3.

Result: SQLite opened it as an **empty database — `sqlite_master`
count = 0 tables**, `recon.db` still 0 bytes after open. No schema to
read, no label tables, no rows. The `.recover`-against-WAL-pairing and
direct frame-carving techniques both reduce to the same input — a
0-byte WAL — so neither was pursued further; there is no variant of
this technique that manufactures pages a 0-byte file does not contain.

**No reconstructed database yielded anything. No row counts exist to
report because no table exists in any reconstruction.**

## 5. Flag for the sibling .recover agents (existing DBs)

The three existing (malformed) DBs **do** have sidecars beside them,
but there is **no live un-checkpointed WAL for any of them**: each
`-wal` is 0 bytes (and was 0 at the ext4 source). Siblings recovering
from scratch copies of the main files lose nothing by copying the main
file alone — no committed pages sit outside the main files. The main
DB's `-shm` has a newer timestamp (Dec 1 22:58) than its `-wal`
(11:10); its contents are the same near-empty 40-nonzero-byte shell as
every other `-shm`, consistent with a shell regenerated by later
read-only opens, not with pending data.

## Conclusion

The WAL/sidecar angle is closed. The missing backups' mains were
already gone on the Linux volume and their WALs were already empty
there — no committed pages survive in any sidecar, for missing or
existing mains alike. Whatever the surgery recovers must come from
the three main files themselves (the sibling `.recover` work) or from
regeneration.
