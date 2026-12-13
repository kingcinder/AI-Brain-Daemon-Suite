# ⚠️⚠️ WARNING — `.fixed` NAMING TRAP IN THIS DIRECTORY — READ BEFORE RESTORING ANYTHING ⚠️⚠️

**The files named `*.fixed` in THIS directory (`task-preflight-fix/`) are NOT
the latest fixed versions. Restoring them silently REVERTS a later fix.**

Verified by SHA-256 on 2026-12-13 (inspector P9, re-verified fix crew F9):

| File here | Lines | Byte-identical to | Meaning |
|---|---|---|---|
| `birth-run.sh.fixed` (`04328c9e…`) | 484 | `../task-parenthash/scripts/birth-run.sh` | the **UNFIXED** (pre-parenthash) birth-run |
| `test_womb_birth_gates.sh.fixed` (`e76cc410…`) | 296 | `../task-parenthash/tests/test_womb_birth_gates.sh` | the **UNFIXED** test |

The actual parenthash-fixed versions live in the sibling directory:

| Canonical fixed file | Lines | SHA-256 prefix |
|---|---|---|
| `../task-parenthash/scripts/birth-run.sh.fixed` | 562 | `54c505e6…` |
| `../task-parenthash/tests/test_womb_birth_gates.sh.fixed` | 437 | `459e0bef…` |

## Why

`task-preflight-fix/` captured an earlier fix round (`.pre-fix` → `.fixed`).
A later round (`task-parenthash/`) took this directory's `.fixed` output as
its **input** (hence the byte-identity above) and produced its own `.fixed`.
Suffixes (`.pre`, `.precheck`, `.pre-fix`, `.fixed`, `patched/`) are only
meaningful **within** one task directory — never across directories.

## Rules

- Do **not** restore `birth-run.sh.fixed` / `test_womb_birth_gates.sh.fixed`
  from this directory expecting the latest fix. Use `../task-parenthash/`.
- Nothing here was deleted or renamed: these files are evidence of the
  preflight fix round, and `MANIFEST.sha256` in this directory hashes them
  as-is. This README is the warning label, not a cleanup.
- See `../README.md` for the backups index and other duplicate hazards.
