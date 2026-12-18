# Memory Well and harness incidentals — 2026-12-09

This note records repository and runtime findings from the Memory Well completion pass. It contains no ledger rows, conversation text, battery answers, credentials, or queue payloads.

## Memory Well implementation

- The CLI feature branch supplied the initial package, ledger, parser, verifier, index, skill, and acceptance runner. It had no coverage for sensitive-output redaction, multimodal-only sweep turns, interrupted append recovery, or lock contention.
- Fixed those code paths and added regression tests. Local Memory Well suite: 10/10 pass. Full harness CI: 61/61 skill tests and 50/50 declared tests pass. ShellCheck was unavailable and skipped. Python compile check and `git diff --check` pass.
- The prior S1 receipt says 13/44; the stricter S72 audit spec says formal acceptance remains 0/44 until an admissible audit receipt. Neither was rerun here. The 1,000-item parser fidelity result is a parser result, not semantic accuracy for every backlog item.
- Full source census, fresh-session behavior, 24-hour forward-capture proof, VM replacement, recovery guard, and live scheduling remain unproven. No ledger data was copied into this repository.
- Hippocampus now routes exact historical claims to Memory Well and treats summaries as non-verbatim.

## Harness and CLI state

- Local `main` was 11 commits behind GitHub `main`; work started from fetched `origin/main` at `ff90890709d5fc8f6b6a1e87c646a8f7c5d2e68c`.
- The newest S2 CLI replica receipt reports the Womb E1 state at 834 records: live and three replicas match, while VPS read-back remains at 822. E1 is still open. The main acceptance map previously ended at 814, and the long-form progress file still described a 349-record snapshot. Those summaries are corrected to the latest receipt while preserving historical receipts.
- A read-only `ssh atlas` probe during this pass failed with `channel 0: open failed: connect failed: Connection refused`. No live queue, cron, deployment, ledger, or decay script was changed in this pass.
- Git Bash resolved to a WSL launcher with no installed distribution. The harness's full CI gate passed under MSYS2, where required tools such as `flock` are available.

## Open work

Current queue depth and processor schedule are not established from a live read. The persistent processor and its monitor are not shown installed by this pass. Resume live operations only after the VM route is available; keep queue and well records out of repository commits.
