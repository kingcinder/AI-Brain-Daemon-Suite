# `evaluate-proposal.sh` EXIT-trap fix — 2026-12-08

Branch: `stream/2026-12-08-s8-eval-trap`

## Path map

- `core/self-mod/evaluate-proposal.sh`: target evaluator and temporary-workspace owner.
- `tests/run_phase3_harness.sh`: existing self-mod test harness, extended with cleanup assertions.
- `docs_dev/womb/evidence/evaluate-proposal-trap-fix-2026-12-08.out`: captured phase 3 harness output.

The evaluator has two temporary directories: `BWS` (`aibrain-baseline.*`) during baseline measurement and `SB` (`aibrain-eval.*`) for sandbox evaluation. Previously it installed `trap cleanup EXIT` only after baseline work and after `SB` was created. Any exit or interruption during baseline work skipped cleanup; the late cleanup also referenced unset `SB` under `set -u` if invoked early.

## Exit paths

- Missing or invalid proposal setup: explicit exit 2, before temporary paths are allocated.
- `check-target` rejection: explicit exit 1, before temporary paths are allocated.
- Baseline measurement: `BWS` may exist. Errexit and default-terminating signals now reach the already-installed EXIT handler. Normal baseline completion removes `BWS` in place; handler removal is safe to repeat.
- Sandbox evaluation: `SB` may exist. `apply-patch` rejection explicitly exits 1; later command failures can trigger errexit. Both reach the EXIT handler.
- Regression/job-table rejection: reported in the JSON result, then normal exit 0. EXIT cleanup runs.
- Accepted evaluation: final explicit exit 0. EXIT cleanup runs.
- Catchable default-terminating signals use Bash's EXIT trap. TERM was exercised. SIGKILL and SIGSTOP cannot be trapped by the process.

## Fix

Initialize `BWS` and `SB` to empty and register cleanup immediately after strict shell mode starts. Cleanup captures `$?`, disables its own EXIT trap, removes each non-empty path independently, ignores cleanup-command errors, and exits with the captured status. Evaluation decisions, JSON, and evaluator exit statuses remain unchanged.

## Verification

Executed with Git Bash on Windows, the harness-bundled `jq` 1.7.1, Python 3.12.10 shim, and `TMPDIR=/tmp`.

- `bash -n core/self-mod/evaluate-proposal.sh tests/run_phase3_harness.sh`: passed (exit 0).
- `bash tests/run_phase3_harness.sh`: focused evaluator cleanup cases passed:
  - Accepted evaluation: accepted result; baseline and sandbox temp dirs absent after exit.
  - Rejected regression evaluation: `.accepted=false`, nonzero `regression_exit`; baseline and sandbox temp dirs absent after exit.
  - Forced post-allocation `cp` error: evaluator returned original status 97; baseline and sandbox temp dirs absent.
  - TERM during baseline harness: evaluator returned 143; baseline and sandbox temp dirs absent.
- Full phase 3 harness summary: 21 passed, 9 failed (exit 1). The nine unrelated failures were one empty-ranked-list assertion and deploy/rollback/monitor/pipeline failures caused by this Windows Git Bash environment lacking `flock`. Evaluator success, rejection, and cleanup assertions all passed.
- Post-run search for `/tmp/aibrain-baseline.*` and `/tmp/aibrain-eval.*`: no leftovers.
- `git diff --check`: passed.

Raw run output, including the unrelated harness failures, is in the adjacent `.out` file. No verification output was inferred or fabricated.
