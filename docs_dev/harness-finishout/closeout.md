# Rev6 local evidence — 2026-12-12

## Source recovery

Fresh clone of kingcinder/AI-Brain-Daemon-Suite. Git fetch, status, worktree list and ancestry checks succeeded. PR #7 at 693756b contains #5 and #4 as its first and second parents. Main has no unique commits relative to this head. Diffs against each parent retain the ACC and PFC recall paths, ACC state locking, PFC receipts and both Thalamus capabilities. PRs #1–3 remain separate. The [baseline CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/48723908274) passed and [Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/48723908270) failed.

All 16 surviving stream directories refer to one missing Git directory. A read-only comparison against similarly named origin branches allowed CRLF normalization. Git blob hashes differed for 52 tracked files. Nine paths were absent and 139 additional paths were present, including possible generated files. No recovered files were imported. Original indexes, stashes, modes and unpublished history remain unknown. Review differences before recovery. See closeout.json for branch identities and per-folder counts.

## Phase 6

Unsigned Appendix A patch SHA-256 c1aafded0f5a40137e638730aba528908c7d691997441cbe3c47bd773434ed0c passed git apply --check against blob 269ca7d. The unmodified candidate yielded blob ddf7798. Local commit acf665c adds fixture isolation checks, request correlation, response checks and regression tests. No production provider changed.

| Check | Result |
| --- | --- |
| Supplied writer audit on MSYS2 | Exit 0. All 46 observations matched, including known limitations. |
| python3 -I tests/test_phase6_fixture.py Fixture.test_visibility against original harness | Exit 1. Reader returned success with zero bytes before publication. |
| python3 -I tests/test_phase6_fixture.py against local repair | Five checks passed in each of ten runs and once after final line ending normalization. |
| bash -n tests/run_phase6_harness.sh and git diff --cached --check | Exit 0 after normalizing the Python file. |

The tests extract the embedded fixture scripts and use synthetic temporary files. They cover visibility during first write and replay, rename failure, completed-ID skip, workspace refusal and response validation. These tests do not establish the historical CI interleaving. Empty or malformed content can still be published. The harness rejects it during validation. Last rename wins with two writers. SIGKILL may leave a temporary file.

## Open work

Run ten complete Phase 6 harness repetitions and the declared suites in isolated Linux with CI dependencies. MSYS2 lacks that isolation. No full harness, live queue, model or deployment was exercised. Remote publication requires owner approval. Recheck both workflows against any published SHA. Remaining implementation, recovery and research tasks are unverified.
