# Registry Hunt — a healthy genie-registry.db (2026-12-02)

**Verdict: PROVEN NEGATIVE.** No healthy copy of `genie-registry.db` exists in
any searched location. Every copy that exists is byte-identical to, or itself,
one of the three damaged files — and the damage predates the Dec 1 transfer:
the F: ext4 originals hash **exactly** to the NTFS copies that fail schema
read. The pour was faithful; the registry was already unreadable on the
Linux volume. The 1,185 resolved wa-appellate rows cannot be recovered from
a registry copy. The remaining unblock path is regeneration (owner's call).

Method note: originals were never modified, moved, or opened writable.
codypc identity was guarded on every connection (DESKTOP-B6NEHFT / cody /
Ryzen 7 3700X). ext4 volumes were read through the existing read-only
pure-Python channel (`C:\data-pour` devstream/ext4, device opened `'rb'`).

---

## The decisive evidence — F: ext4 originals are the same bytes

SHA-256 of each registry file read **at its ext4 source on F:** via the
data-pour channel (`hunt_f2.py`, hashes in `C:\data-pour\hunt-f-hashes.json`
on codypc), compared to the NTFS copies (hashes from
`C:\data-pour\hash-wa-law.jsonl`, the post-copy NTFS hash walk):

| File | Size (B) | F: ext4 SHA-256 | NTFS SHA-256 | Match |
|---|---|---|---|---|
| `genie/genie-registry.db` | 28,999,168,000 | `17477025e7bb0b2f…` | `17477025e7bb0b2f…` | **identical** |
| `genie/genie-registry.db.pre-v2-stage2-20261127.bak` | 28,785,713,152 | `c48c218473b62fc7…` | `c48c218473b62fc7…` | **identical** |
| `genie/backups/genie-registry.pre-llm-20261014-183744.db` | 13,458,956,288 | `0ccc7c4925fbba2d…` | `0ccc7c4925fbba2d…` | **identical** |

(Full hashes in the JSON named above; F: main hash in full:
`17477025e7bb0b2f71afc14d4cb03b9b4b36394d595b1bccd7caecc5a3614a48`.)

Independent re-verification this run (Python sqlite3, `immutable=1`
read-only URI, in place): all three NTFS copies fail
`SELECT count(*) FROM sqlite_master` with **"database disk image is
malformed"** — the spike's verdict, reproduced, not inherited. Since the
F: bytes are the same bytes, no extraction-and-retest of the F: files could
produce a different result; none was performed, to avoid a pointless 71 GB
of scratch copies.

Also identical at the source: the F: genie directory inventory matches the
NTFS tree file-for-file, including the absences — `genie-registry.db.pre-refine-20261011.bak`
and the four older `pre-llm-*` backups exist on F: **only as -wal/-shm
sidecars**; their main files were already gone on the Linux volume.
`genie_registry.db` and the root-level `genie-registry.db` are 0 bytes on
both. F: `lost+found` is empty; F: `.Trash-1000` holds no large/db files.

## Coverage — every space searched

### 1. codypc NTFS volumes (C:, E:, I:; G:/H: report 0 GB, empty)
Full metadata walks (reparse points skipped), patterns: `*registry*.db*`,
`*genie*.db*`, any `*.db` > 500 MB, archives > 200 MB.
- C: (`C:\Users`, `C:\data-pour`, `C:\serpent-backfill`, `C:\atlas-stage`
  walked junction-safe; `C:\data-rescue` walked): only the three known
  damaged copies + 0-byte stubs. Other large DBs are other projects':
  `case-law\wa-corpus-2026-09-30.db` (5.39 GB — schema reads, holds
  opinions/citations/dockets, **no label tables**, and its `opinions`
  count itself fails malformed), `C:\serpent-backfill\fresh\serpent.db`.
- I: (Ark, 1.86 TB, full walk): **no genie/registry DB**. Only serpent.db
  copies (60.3 GB hollow tree copy, 15.5 GB backfill copy, 1.02 GB
  2026-11-17 backup in data-rescue) and archives (below).
- E: (Ventoy stick, full walk): nothing.
- VSS shadow copies of C: (2026-12-01 00:32 / 01:11 / 06:39): all three
  **predate** the WA LAW tree landing in Documents (~11:10–11:28); no
  registry files in any shadow's genie path. Dead lead, checked.

### 2. Archives (listings only, nothing extracted)
- `wa-law.org-main.zip` (C: and I: copies, 103,740 entries each): the only
  "registry" hits are RCW statute web pages (`26.23_state_support_registry`).
  No .db, no genie.
- `The Epics - Complete Repo.zip` (9,796 entries): only freebuff desktop DBs.
- Toyota ISTA zip (61 entries): no db/genie entries.
- `MediCat.USB.v21.12.7z` (34,395 entries, 7z listing verified): 36 .db
  hits, all portable-app data (FreeTube, Driver Booster, Driver Talent).
- Remaining I: archives are phone-firmware and driver packages by name,
  path, and size — no user-data backup among them.

### 3. This VM
`find` over `~/.atlas-brain` + `~/workspace`: no `*registry*.db`, no
`*genie*.db`; the only .db > 100 MB is a serpent backup. The VM root fs is
7.5 GB — a 29 GB registry could not hide here regardless.

### 4. Oracle VPS (141.148.152.198, via vps.py)
Full-filesystem find for registry/genie names and .db > 100 MB: only
`/opt/serpent` serpent.db files and a mime-type XML. Negative.

### 5. Attached / USB volumes
I: (Ark USB) and E:/H: (Ventoy stick) walked — see (1). Nothing.

### Beyond the brief — the two ext4 volumes
- **F:** (931 GB Data volume): root listing complete; genie dir listed
  in full; `cody-home-rescue-2026-11-28` and `main-drive-extras-2026-11-28`
  dumped (no registry DB; rescue holds a 1.02 GB serpent backup only);
  the Dec 1 pour manifest (`pour-wa-law.manifest.jsonl`) cross-checked —
  every registry-named source file in it is one of the accounted-for
  three copies or a 0-byte stub/sidecar. Hashes above.
- **D:** (1.40 TB, disk 0 — the "recordings" volume is a full Linux-era
  Data tree): name hunt over 2,465 dirs / 216,615 files (depth ≤ 5) plus
  full dumps of the promising dirs. **No registry copy.** Findings:
  - `codex-wa-rhetorical-role-v1-data-20261019/` — the dataset build
    itself, but `labels_audit.jsonl`, `gold_train.jsonl`,
    `sft_gold_train.jsonl` etc. are **0 bytes here too** — empty at the
    source, same as the exports.
  - `codex-wa-rhetorical-role-v1-checkpoints-20261019/staging.jsonl`
    (658,430,840 B) + `checkpoint.json` — a staging artifact, **not a
    registry**; not inspected further (out of scope), named here as an
    adjacent lead for the regeneration path.
  - `genie-train/` is only a torch venv. `.Trash-1000` and `lost+found`
    on D: are empty. `.storage-migration-Data-20261008` holds only
    System Volume Information remnants.

### One red herring, identified
`C:\data-pour\part-r0.bin` (10,066,329,600 B) has a real `SQLite format 3`
header — it is a piece of the ~60 GB serpent.db fresh pull (Hype-Coin
lane's piece-build), not a genie file; its schema read fails malformed
because it is a truncated piece. Not a candidate.

## Conclusion

There is no healthy genie-registry.db to find: three copies exist, all
byte-identical across both filesystems, all unreadable, and the loss
predates every copy operation this hunt could audit. Recovery-from-copy
is closed. What remains is the path not taken: regenerate the resolved
set from the surviving passages + proposals (the D: codex data dir and
the 658 MB staging file are the raw material), tier and validator caveat
intact — or database *repair* (.recover) on a scratch copy of the main
registry, which is a different operation from this hunt and was not
attempted.

## Artifacts of this hunt (all on codypc, in `C:\data-pour\`)
`hunt_f1.py` / `hunt_f1b.py` / `hunt_f2.py` (+ `hunt-f.log`, `hunt-f1b.log`,
`hunt-f2.log`, `hunt-f-hashes.json`), `hunt_d.py` / `hunt_d2.py`
(+ `hunt-d.log`, `hunt-d2.log`), `hunt_i.ps1` (+ `hunt-i.log`).
Nothing on codypc was modified, moved, or deleted by this hunt; the only
writes were these scripts and logs.
