> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Dated 2026-12-12 snapshot pinning PR #7 at `693756b` with PRs #1–3 open; later heads exist — stale as status, correct only as history. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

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

## Linux verification

The disposable QEMU guest used Alpine Linux 3.22 with Python 3.12.16, Bash 5.2.37 and jq 1.8.2. It had no network, host filesystems, persistent disks or credentials. Git archives supplied only the code needed by each test. Each Phase 6 invocation created a fresh workspace. The first image omitted core/runtime and failed five checks on import. After including that dependency, the focused tests and ten consecutive invocations of bash tests/run_phase6_harness.sh passed at acf665c. See [serial output](phase6-linux.txt). These repetitions share a VM and do not establish a reliability bound.

GitHub [CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49013105731) and [Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49013105749) passed at acf665c. Later commits require fresh checks.

## Recovery

At 496ea3b, bash tests/memory-well/run-tests.sh passed all 28 tests in a separate guest. See [serial output](memory-linux.txt). The initial image omitted recall interfaces. The original one-turn fixture also failed the real verifier's minimum sample. The corrected fixture supplies 100 synthetic turns and obtains its status and anchor from the independent verifier. Preflight compares ordered index keys and hashes, validates the latest external anchor against the verification receipt, and checks capture timestamps against the watermark. It does not verify the entire historical chain or certify restore performance on production data.

GitHub [CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49013895780) and [Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49013895776) passed at 8f38aa0.

## Index transactions

At c84d16d the isolated Linux guest passed bash tests/test_hippocampus_load_core.sh and 36 tests in bash tests/memory-well/run-tests.sh. The [output](index-linux.txt) covers competing commits, a simulated acknowledgement failure, denied replacement, stale adjustments, citation rejection, preservation across concurrent reconsolidation, decay and consultation, and an encoder appending to a claimed backlog. GitHub [CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49014533194) and [Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49014533222) passed at 0aef2d4.

The restricted run_suite_script interface caps output and has no standard input channel for commits. An incomplete batch remains pending for an operator. Its permissions were not expanded. Existing external jobs and installed prompts still require inventory before live enablement.

## Recall

At bcf3d8d the [Linux guest](recall-linux.txt) passed all 37 tests in bash tests/memory-well/run-tests.sh and the load-core shell test. A synthetic cycle dispatched through all eleven shell entrypoints in order. All returned applied, followed by cooldown on a second cycle. Another test interrupted the first dispatch and verified that a status check and duplicate request did not replay it. These tests establish neither classifier quality nor live acceptance.

## Shared state and delivery

GitHub CI and Verification Gate passed at [509c4cb](https://github.com/kingcinder/AI-Brain-Daemon-Suite/commit/509c4cb21cc3d3e460a702136a4330a59b4f70a4). The gate at 64055a5 was cancelled on the next push. Both checks passed on its successors [c8135ce](https://github.com/kingcinder/AI-Brain-Daemon-Suite/commit/c8135ce82c54b157a19862470a6ea30807ce4a5c) and [d6b0888](https://github.com/kingcinder/AI-Brain-Daemon-Suite/commit/d6b0888274021f4a4fe0970de54eeeb29dd4280f).

The isolated guest [test log](delivery-linux.txt) covers 38 Python tests, 12 organ shell tests, nine delivery tests and the 20 verification-region assertions. The first verification-region attempt lacked /dev/fd in the guest, preventing Bash process substitution. The corrected guest links it to /proc/self/fd. The route fixture invokes recipient handlers with synthetic arguments and test manifests. It does not exercise every producer or the full dispatch path. No claim of exactly-once effects, downstream consumption or live migration is made.

## Organ and queue checks

The route fixture exercised 39 registered paths through 12 handlers at de59dd1. The queue journal at 066ff25 and the effect guard at c1a8f45 passed CI and Verification Gate. Seven queue fixtures cover concurrent append, partial writes, recovery, cursor replacement and conflicting IDs. Direct ingress, repeated ingress, stdin, scan and cursor loss produced one score. A pending effect requires manual review. ID-less rows have no deduplication guarantee. Scheduled retry of a suppressed signal is a separate scoring attempt. A completed gate record does not establish broadcast delivery or recipient completion.

At [2f7a475](https://github.com/kingcinder/AI-Brain-Daemon-Suite/commit/2f7a4756d6c3a2243a5530cb7b56ef791e8e7388), [CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49047895295) and [Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49047895188) passed. The guest passed 38 memory tests and nine delivery tests. The full cycle checks state deltas and counters, cooldown, conditional readers and separate recall contributions. It exercises competing requests, invalid labels, disabled entrypoints and interrupted snapshot replacement for each organ. The selective case changes only the Claustrum response and cycle receipt. Only the VTA mixed firsthand and recall race has a dedicated concurrent fixture here. Explicit skill links allow rehearsal to break a greedy tie while preserving the no-go threshold.

The roster fixture checks the 19 documented packages and three supporting skills. It verifies declared test paths and the eleven shell entrypoints. The immune fixture covers clean, held and quarantined records, a three-observation escalation and a clear observation. No additional modification or remediation permissions were granted.

## Separate review fixtures

An isolated archive of the consolidated checkout received the turn-boundary directory at 887b405 and selected Womb and telemetry changes from f631c42 and 72fffae. These branches remain separate. Windows Python 3.12.10 with pytest plugin autoload disabled passed all eight turn-boundary, two identity and five read-only custody checks. An earlier run reported all tests passing but errored during pytest teardown. The isolated rerun exited zero.

The rider passed git apply --check, application and Bash syntax validation. In the Linux guest, the extracted block ran adjudication then packet generation with explicit workspace and 30-second limits. Forced timeouts were nonfatal but could leave no exit diagnostic. No live heartbeat or telemetry was started. The first guest run encountered Windows CRLF in patched files. After LF normalization the POSIX refusal suite passed 39 checks and skipped foundation parent-hash checks because the guest lacks PyTorch. These checks do not attest host authorization or establish custody.

## Consolidated offline results

The [current task ledger](status.json) supersedes interim task dispositions in closeout.json. It is pinned to source 67c36478b72fdfddba378e4e863c378aa0455cbf. [PR CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49049663655), [push CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49049660001) and [Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49049663541) passed. Locate the evidence commit with `git log -1 --format=%H -- docs_dev/harness-finishout/status.json`. No post-merge result or independent approval is implied.

GitHub cancelled the gate at 14f3e68 when f3cde8d landed. At f3cde8d both scheduled gate jobs failed daemon validation because gate.sh lost execute permission. The successor restores that permission, preserves the duplicate response marker and refuses automatic replay of legacy ID-only claims. The [delivery report](../signal-flow-audit/delivery-receipts.md) includes measured overhead and the limitations of retention.

The offline guest repeated the focused Phase 6 test and ten complete fresh-workspace Phase 6 runs at 14f3e68. All five focused tests and 15 checks in each complete run passed. The selected archive paths had no diff through 67c3647. These repetitions do not establish that the historical failure had only one cause.

The [combined run](overlay-linux.txt) used an isolated archive of 67c3647 with the turn-boundary directory from dd63588, Womb file changes from f631c42 and 0a49dd8, and a temporary application of the rider. It did not combine Git histories. The two forced 124 results are expected timeout diagnostics. The test substituted a shell function for timeout only on the failure pass. No full live pulse ran. The parent-hash group skipped for missing PyTorch. On Windows, pytest with a fresh base directory separately passed 12 turn-boundary checks and 16 lifecycle and custody checks. An earlier default pytest directory had an inaccessible pytest-current link. The lifecycle test uses a dictionary containing an identifier and synthetic records. No model was launched for that test.

### Compatibility and scope

| Check | Observation | Boundary |
| --- | --- | --- |
| Same revision, manifest and flow version 1 | `python -I docs_dev/harness-finishout/compare_contracts.py` compared 22 packages, 52 distinct skill test paths and 77 flows with a fresh archive. Three negative controls were rejected. | JSON key order and formatting are normalized. Array order is significant. No general schema migration or installed-host comparison. |
| Full and selective cycles | Eleven consumers produced bounded receipts. Matched controls changed only the tested reader outputs. | Ordinary mixed-writer coverage is partial. Only VTA has a direct concurrent firsthand/recall fixture here. |
| Recall proposal controls | Eight exact matches from nine positives, zero emissions on ten other cases. | Explicit controls covered all nine. Literal matching remains separately opt-in. No independent quality claim. |
| Instrument calibration | [Independent branch](https://github.com/kingcinder/AI-Brain-Daemon-Suite/tree/7819032f269f234132782be9403c313100a60f4f/docs_dev/rev6-inert-diagnostics) records exact finite comparisons and negative controls. | Inert values only. No tensor-level, cross-backend, model inheritance or identity claim. |

## Mixed-writer follow-up

At dd96e839f14705a2d69aa1d28f6b4153531068a1 the Linux guest ran \`bash tests/memory-well/run-tests.sh\` three times. All 40 tests passed each time. The [combined run](combined-linux.txt) also repeated the overlay above at this revision with the same outcomes, ignoring durations. The status ledger retains the earlier GitHub snapshot and identifies this subsequent test revision separately.

The new fixture starts each ordinary operation and the corresponding recall at a barrier. Six cases exercise the shared snapshots for affect, interoception, relationships, calibration, habits and index consultation. Four cases exercise independent state ownership for attention flags, PFC uncertainty, Thalamus focus and Claustrum binding. VTA retains the separate six-writer test. Assertions check ordinary counts or outputs and one recall receipt. This samples scheduling interleavings and does not prove every possible schedule.

The first run exposed exit 126 after a habit write because the event helper lacked execute permission. The writer now calls the Bash helper explicitly. Initial fixture runs also needed a conflict-state seed and the correct gate entrypoint for the ordinary boost. No deployed files changed.

## Open work

Preserve the recovered streams until the original Git metadata can be reconciled. Audit installed writers and prompts, review installed lock compatibility and set storage and latency budgets. The [live runbook](../womb/evidence/memory-well-live-acceptance-runbook.md) starts with host identity and read-only inventory. The original private probes and an authorized 24-hour observation including a real replacement are outstanding. No private records, credentials, deployment, live activation or custody transfer are part of this evidence.
