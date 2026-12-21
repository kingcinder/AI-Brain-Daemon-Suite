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

## Post-merge branch reconciliation — 2026-12-12 PST

PR [#8](https://github.com/kingcinder/AI-Brain-Daemon-Suite/pull/8) merged into `main` at `9e247f0996cb6fae5fa61f7f5f61effae9873954` (2026-12-12 21:18:08 PST). The reviewed head was `7556886d7911ff7511177ba8695478c62151550f`. All 25 remote project branch refs were ancestors of that head; PRs #1–#8 are merged, no remote project branch remains unmerged from `main`, and no PR is open. Branch refs were retained.

Checks passed on the reviewed head:

- [Push CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49070529009): 64 shell tests passed; Phases 1–7 passed, including Phase 6 at 15/15 and Phase 7 at 15/15.
- [Pull-request CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49070533474): same full regression suite passed.
- [Manifest-driven Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49070533436): 53 declared tests passed, zero failed; capability/job validation and ShellCheck passed.

The reconciliation also restored executable modes for five tracked scripts lost in the upstream mode-only merge and added a current `created_at` to the Phase 8 proposal fixture. No live service, private source, model, deployment, or custody transfer was used. Post-merge [CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49070944203) passed at merge SHA `9e247f0996cb6fae5fa61f7f5f61effae9873954` (64 shell tests, Phase 6 15/15, Phase 7 15/15). The PR Verification Gate passed on the reviewed head. The merge closes T12; other open, blocked, or authorization-gated tasks remain listed in `status.json`.

## PR 9 integration — 2026-12-12 PST

PR [#9](https://github.com/kingcinder/AI-Brain-Daemon-Suite/pull/9) merged the closeout hardening at `dfd042c88c33f37bb96a2c76dd38402705709a3b` on 2026-12-12 22:27 PST. It integrated then-current `main` `2d93049b0318a09460d5e8b0cd55bfdb8ed0f220`. That base commit had removed executable modes from the scheduled Thalamus gate and snapshot engine; PR 9 restored both. CI now installs `bc`, required by gate fixtures.

The reviewed head was `16e57fe4d18af6342975cdfd434b4e3eefe46fb4`. Exact-head checks passed:

- [Push CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49075636715) and [pull-request CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49075641116): 64 unit tests; Phases 1–7 passed (27, 19, 38, 16, 16, 16, and 15 assertions respectively).
- [Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49075641130): ten fresh-workspace Phase 6 runs passed; Turn Boundary pytest passed 15 tests; 54 declared tests passed; ShellCheck clean.

Post-merge [main CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49076691735) passed at `dfd042c88c33f37bb96a2c76dd38402705709a3b` with 64 unit tests and Phases 1–7 all passing.

The queue client now bounds enqueue, optional deferred registration, result polling and final check with a monotonic per-attempt deadline; it kills and reaps shim process groups on timeout or catchable signals. A no-ID enqueue is `UNCERTAIN` and never retried. Explicit retries after a known ID remain at-least-once and can duplicate queued work. Empty successful result reads are treated as pending. The generator now prefers the canonical prefrontal queue client; its anterior-cingulate compatibility copy is synchronized and contract-tested. These checks are offline fixtures; no live Juno queue was used.

After PR 9, PRs #1–#9 are merged and no other open PR remains. Remote branch refs are retained; the remote project branches were checked as ancestors of `main` at `dfd042c`.

## Remaining charter gates

The green merge gates establish declared fixture behavior on the reviewed source. They do not close every charter item. T00 remains blocked because the original worktree Git metadata was not recovered. T02 still needs an authorized source inventory and independent 100-record fidelity sample; T03 live acceptance remains `NOT_AUTHORIZED`. The T04 source agent prompt and upgrade/architecture guidance now use the claim/commit API in the review branch; installed prompts, scheduled entrypoints and legacy migrations still need read-only inventory. T05 semantic citation review remains with the evidence owner. T06 automatic classification stays off without independent held-out evidence and an approved threshold. T08 still lacks a bounded retention/throughput budget and complete downstream application-ack evidence. T10 still needs a current authorized host identity check and review of skipped parent-hash/birth-gate coverage. No live memory, model, deployment, birth or custody action is included.

PR 9’s bounded Phase 6 fixtures, ten fresh-workspace repetitions, Turn Boundary pytest step, manifest sweep and ShellCheck all passed at the reviewed head. Queue-side idempotency/correlation remains unsupported. The organ suite covers eleven offline consumers, including selective and disabled paths, invalid labels, cooldown and interrupted replacement. It samples concurrency and does not prove every schedule or installed deployment. The earlier cohesion and compatibility evidence uses a multi-revision fixture overlay and same-revision structural comparison; it is not a complete frozen current-main 8A/8B matrix or model-level inheritance evidence.


## PR 10 and current-main closeout refresh

PR 10 merged as `3b64869b6535fe267c26bdabf9041aa281756842`. Its exact-head [CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49078088575), [pull-request CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49078103325), and [Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49078103324) passed. Merged-main [CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49078939066) passed at the merge commit. PRs #1–#10 are merged; no open PRs or remote branches ahead of main were found.

PR 10 updates the installed Hippocampus schedule prompt to use the batch claim/commit protocol and checks the prompt in its storage regression test. It synchronizes the VTA reward/recall test start and makes Claustrum binding output safe for Windows `cp1252` consoles. The Windows Python 3.12 Womb fixture passed 54 checks, including the real, swapped, and deleted parent-hash controls. The membrane test file passed 7 checks with 3 POSIX-only skips on Windows.

The current static T08 inventory check reports 39 routes, 12 handlers, 77 registry flows, 39 configured acknowledgement targets, zero exit-only routes, and zero missing handlers. It proves configured registration and fixture behavior; downstream application receipts remain unverified. Retention and throughput budgets remain operator decisions. The 11 membrane consumers have offline fixture contracts; this does not establish full lifecycle behavior for all 20 rostered organs.

## Remaining gates

T00 original Git metadata, T02 authorized source inventory and independent sample, T03 live acceptance (not authorized), T04 authorized installed-host inventory, T05 evidence-owner citation review, T06 held-out classifier evidence and threshold, T08 live downstream acknowledgements and operator budgets, T10 authorized host identity and live custody, and the full frozen 8A/8B integration and compatibility matrix remain incomplete. No model transfer, live activation, birth, or custody action was performed.

## PR 11 and current acceptance scope — 2026-12-13

PR [#11](https://github.com/kingcinder/AI-Brain-Daemon-Suite/pull/11) merged at `2e214cd6946a4daad2ca63df247c0b7efed8bfef`. Its exact reviewed head was `f0039e3ddda9b9926c5b2c8ba0d7a0b5eb54d8f9`. Push CI [49081822083](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49081822083), PR CI [49081825717](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49081825717), and Verification Gate [49081825767](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49081825767) passed. The gate passed ten fresh-workspace Phase 6 repetitions, Turn Boundary fixtures, every declared module suite, and ShellCheck. Merged-main [CI 49082811725](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/49082811725) passed at the merge commit.

The changes add the pending-publication/index-watermark crash recovery fixture, partial-writer SIGKILL and worker cleanup coverage, bounded known-ID retry checks, a one-drainer terminal-skip fixture, a synthetic memory-well cohesion slice, and isolated `brain-daemon.sh --check` verification. The cohesion slice proves only its listed synthetic paths; it is not the full frozen 8A/8B matrix.

The Verification Gate exercised declared offline suites for all 20 rostered packages (the original 19 plus `womb-memory`; the immune fixture is covered by `tests/test_organ_roster.sh`). `status.json#organ_roster` records each package and its suite evidence. The separate lifecycle matrix still covers eleven membrane consumers. These results show passing package fixtures; they do not prove every organ's full lifecycle, installed deployment, or live operation.

The T04 pending/index crash boundary is now tested and passes. The scoped read-only searches of `.openclaw/workspace` and `.juno-brain/workspace` found no candidate prompt or schedule files, but do not constitute a complete authorized-host inventory. T04 therefore remains open for that inventory. The other remaining owner or live gates are T00 source metadata recovery, T02 authorized source counts and independent sample, T03 explicitly not authorized, T05 evidence-owner citation review, T06 independent held-out evaluation and threshold approval, T08 downstream application receipts and operator budgets, and T10 authorized host identity/custody review. No live memory, classifier activation, model transfer, birth, deployment, or custody action was performed.

PRs #1–#11 are merged. At this checkpoint there are no open PRs or remote branches ahead of `main`.
## Remaining-gate attempt

Candidate source `bd0ebf64a927b66fbcd98bd621d6f31624ee9ef7` contains the scoped fixes and tests. The [status ledger](status.json#completion_order) records the A/B rows, nine counterfactuals, commands, fixture hash and limits. The [dependency map](dependency-map.json) covers 24 packages and 80 registered flows. Six field contracts have source references. The remaining 74 stay unknown pending reader review.

The Well reference reader now checks local chain and manifest integrity under the writer lock. The selected-evidence surface uses the same check. Degraded health statuses survive the receiver and binding, and patrol rejects inconsistent healthy receipts. The pulse rider was applied only in a disposable fixture and reversed. No deployed configuration changed.

Scoped fixtures passed for structural reconstruction, pulse behavior, selected-evidence reversion, custody metadata, health handling and PFC reader response. The Windows health fixture substitutes filesystem sync, and the shell fixtures substitute locks where unavailable. These results do not establish POSIX durability or concurrency. The full integrated matrix remains open, particularly all-route ingress/ACK/restart, the fully disabled baseline and cross-revision comparisons.

The [measurement](../signal-flow-audit/measure_route_metadata.py) prepared 12 events per case, with fanouts of 1, 2 and 1. Windows timings with sync substituted ranged from 2.677 to 2.811 ms median and 3.432 to 3.684 ms p95. Receipt storage was 6,384, 10,382 and 6,047 bytes respectively. These are preparation measurements only. Dispatch, quiescence and live budgets remain open.

Checkpoint pushes used `[skip ci]` because the existing CI invokes GPU-querying tests. No candidate CI pass or merge is claimed. The repository owner must provide an approved path that excludes prohibited GPU access before running required checks and requesting review.

### Operator handoff

The repository owner must recover the original Git metadata for T00. The evidence owner must inventory authorized sources and independently sample 100 records for T02, and review selected interpretations locally for T05. The host owner must authorize T03 live observation, inventory installed prompts and writers for T04, and establish host identity, isolation and custody authority for T10. T08 requires operator-approved retention, latency and throughput budgets, reconciliation policy and real downstream observation. Keep all live actions disabled until authorized.

For optional T06, freeze a separate held-out corpus and its hash before evaluation. Have an independent reviewer adjudicate labels and abstentions, and have the owner approve thresholds before seeing results. Compare literal-v1 against explicit choices on identical cases. Report precision, coverage, abstention and errors with the corpus identity. The existing handcrafted cases do not establish independent quality. Automatic classification stays off pending approval. No new provider or training is required.
