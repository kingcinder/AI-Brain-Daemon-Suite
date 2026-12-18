# womb/backups — index & restore warnings (added 2026-12-13, fix crew F9)

Pre-change backup snapshots, one directory per task. **These are evidence,
not a restore source of first resort.** Suffixes (`.pre`, `.precheck`,
`.pre-fix`, `.fixed`, `patched/`) are only meaningful within a single task
directory. Identical filenames in different task directories are usually
*different versions*; identical content under different names also occurs
(inspector P9: 16 exact-duplicate groups, 33 files).

## ⚠️ Known traps

1. **`task-preflight-fix/*.fixed` are NOT the latest fixed files.** They are
   byte-identical to the *unfixed* inputs of `task-parenthash/`; the real
   parenthash-fixed `birth-run.sh` (562 lines) and
   `test_womb_birth_gates.sh` (437 lines) are
   `task-parenthash/scripts/birth-run.sh.fixed` and
   `task-parenthash/tests/test_womb_birth_gates.sh.fixed`.
   See `task-preflight-fix/README.md` for hashes.
2. **`task-2/MANIFEST.sha256` lists `WOMB_STATE.md`, which is absent** from
   the backup and from the whole harness tree (verified 2026-12-13). That
   backup is incomplete relative to its own manifest; the other 17
   manifests verify (76/77 entries present and matching at inspection).
   The manifest was left untouched — it is evidence of what was captured.
3. **Duplicate script versions:** e.g. `gestation-sweep.py` exists in 6
   copies / 3 distinct versions (defectfix `patched/` differs); `task-10`
   vs `task-10b` duplicate each other under `.precheck`/`.pre` suffixes;
   `task-3` ≡ `task-45-reconcile` for `gestation.py` +
   `test_womb_gestation.py`. Diff before trusting any single copy; the
   `patched/` copy in `task-defectfix/` is the newer one where present.
4. **Revival hazards (inspector P9, unverified behavior):** 11
   `except …: pass` silent-swallow sites (heartbeat-check, certify.py,
   consolidate.py — including the patched consolidate), 16/19 shell files
   without `set -e`, hardcoded machine paths (`C:\Users\cody\…`,
   `~/.atlas-brain/…`), and most shebang files lack the executable bit.
   Review before reviving any backup script as live code.

## Restore procedure

1. Identify the task directory and read its `MANIFEST.sha256` first.
2. Check the traps above; for birth-run/test gates use `task-parenthash/`.
3. Diff the candidate against the live file in `skills/womb-memory/` —
   the live tree, not any backup, is canonical.
4. Verify hashes against the manifest after copying; restore the
   executable bit explicitly if needed.
