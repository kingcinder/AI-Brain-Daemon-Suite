> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Relocation banner below claims `~/.agents/skills/serpent-circle`; that path, `skills/serpent-circle`, and `tests/test_serpent_circle.sh` are all absent on this host 2026-12-13, so the re-run command is dead here; 309 shell/4 Python and 52/52 counts are stale. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Serpent Circle — Renovation Pass 2026-08-25

> **RELOCATED 2026-08-26:** the Serpent Circle skill no longer lives in this
> repo. It moved to the Freebuff global skills home:
> `~/.agents/skills/serpent-circle`. This
> document is a historical record of the renovation pass the skill executed
> against this repo.

The first executed run of the **Serpent Circle** meta-skillchain skill
(`skills/serpent-circle/`), chaining: brainstorm (architecture + performance)
→ writing-plans → executing-plans → systematic-debugging → cleanup →
commit+push. This pass ran with the then-current safety gate (dry-run plan
first, then execution). **Policy change (2026-08-26):** the skill now runs
FOR REAL whenever invoked — no dry-run-first step. See
`docs/2026-08-26-serpent-circle-real-run.md`.

## What the chain did

| Stage | Work |
|-------|------|
| 1 · Brainstorm | Scanned the suite: 309 shell scripts dominate, 4 Python files, self-mod pipeline = highest-risk surface. Design → `.serpent-circle/01-design/design.md`. |
| 2 · writing-plans | Step-by-step execution plan → `.serpent-circle/02-plan/plan.md`. |
| 3 · executing-plans | The architecture/perf improvements were already implemented and validated in the preceding hardening effort (security hardening, shellcheck hygiene, new tests); cleanup executed this pass (below). |
| 4 · systematic-debugging | Full validation sweep: ci-gate green, 52/52 unit tests, 215/215 shellcheck — zero failures. |
| 5 · Cleanup | Removed 11 tracked zero-byte artifacts under `docs/verification/`; kept `legacy-IGNORE/` by design (rollback quarantine); documented this pass here + BUGFIX_HISTORY. |
| 6 · Commit + push | Three logical commits, pushed to `origin/main` (explicitly requested). |

## Key decisions

- **Empty verification artifacts removed.** The 11 deleted files were
  zero-byte `deploy.err`/`rollback.err`/`rank.err`/`evaluate.err`/
  `failures.txt`/`llm_*_stdout.json` strays; every GREEN pack directory
  retains its substantive content.
- **`legacy-IGNORE/` retained.** The README documents it as the rollback
  quarantine for the pre-Python bash daemon; removing it would destroy the
  documented rollback path. Flagged as bloat by the scan, deliberately kept.
- **Performance verdict:** no further optimization warranted at this stage —
  Python is already optimized (epoll/pidfd/async), and the shell surface was
  made shellcheck-clean with the worst bash-perf hazards (per-iteration
  subshell forks, `ls | grep`) eliminated.

## Chain workspace

`.serpent-circle/` holds the ledger (gitignored): `repo-inventory.txt`,
`state.json`, `chain-plan.md`, `01-design/design.md`, `02-plan/plan.md`.
Re-run the whole circle (from its new home) with `bash
~/.agents/skills/serpent-circle/scripts/serpent-circle.sh --repo "$PWD"`
(no flags = REAL RUN; `--dry-run` is explicit opt-in only).
