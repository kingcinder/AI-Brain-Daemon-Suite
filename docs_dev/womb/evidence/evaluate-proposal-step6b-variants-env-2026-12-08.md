# Step 6b timestamp variants and phase-3 environment resolution — 2026-12-08

Branch: `stream/2026-12-08-s8-eval-trap`
Repository: `kingcinder/AI-Brain-Daemon-Suite`

## Timestamp variants

Added four fail-closed cases to `tests/run_phase3_harness.sh`. Each uses the real evaluator and legal `demo-mod` target fixture. All four returned exit 0 with `accepted:false`, `stage:"age-gate"`, and `route:"manual-review"`:

| Variant | `created_at` | Result |
| --- | --- | --- |
| Missing | field omitted | PASS — manual review |
| Invalid | `not-a-timestamp` | PASS — manual review |
| Timezone-naive | `2026-12-08T00:00:00` | PASS — manual review |
| Future | `2099-01-01T00:00:00Z` | PASS — manual review |

Exact harness assertions are in the adjacent `.out` log. No routing defect found.

## S16 phase-3 failures, diagnosed individually

The nine prior failures were environment/setup failures. The full rerun passed after selecting consistent MSYS2 executables and adding `/c/msys64/usr/bin` to `PATH`.

| Prior failed assertion | Diagnosis and rerun result |
| --- | --- |
| `rank prefers higher pre-utility (got ; … "ranked": [])` | Mixed Windows/MSYS path resolution caused tools to disagree on `/tmp` paths. With consistent MSYS2 `jq` and Python shim, `rank prefers higher pre-utility (prop_demo_ok first)` PASS. No fixture correction was needed. |
| `deploy exit 0` | `flock` was absent from active `PATH`; MSYS2 `flock` exists at `C:\msys64\usr\bin\flock.exe`. With it available, PASS. |
| `deploy applied hello-v2 content` | Downstream of the failed write lock; PASS. |
| `deploy record written` | Downstream of the failed write lock; PASS. |
| `rollback exit 0` | Deploy record was absent because deploy failed on missing `flock`; with lock available, PASS. |
| `deploy record marked rolled_back` | Deploy record was absent because deploy failed on missing `flock`; with lock available, PASS. |
| `monitor auto-rollback on task_success breach` | Deploy/monitor lock path failed on missing `flock`; with lock available, PASS. |
| `pipeline summary structure` | Empty ranking followed the mixed-path rank failure; with consistent MSYS2 paths, PASS. |
| `pipeline deploy record` | Empty ranking prevented pipeline evaluation/deploy; with consistent MSYS2 paths, PASS. |

No in-repo `flock` shim was needed. Verified executable: `flock from util-linux 2.42.4`. Verified Python: 3.12.10 through the temporary `python3` shim at `C:\Users\cody\AppData\Local\Temp\aibrain-python3-shim\python3`. `jq` resolved to MSYS2 jq 1.8.2. The first attempted rerun with mismatched paths produced spurious additional failures and is not counted.

## Phase-3 result

Command: `bash tests/run_phase3_harness.sh` under Git for Windows Bash with `PATH="/tmp/aibrain-python3-shim:/c/msys64/usr/bin:/c/Users/cody/AppData/Local/Microsoft/WinGet/Links:/usr/bin:/bin:$PATH"`.

Result: **35 passed, 0 failed**, exit 0. This includes all four invalid-timestamp cases, the existing below/boundary/above age cases, S8 EXIT-trap checks, ranking, deploy/rollback, monitor, and pipeline checks. Full output is in `evaluate-proposal-step6b-variants-env-2026-12-08.out`.

## Acceptance-map update

Edited the existing Correction 3 row only. It now records the four fail-closed passes, all nine prior phase-3 failures resolved as environment/setup issues, and the current 35/0 result.

## Publish

Published through authenticated GitHub MCP. Branch-name lookup resolved pre-update head `b61788b3fb7a86ba5c9db3c26ed6f7963fe558b3`. Commit `72ac9e7aa1061823700dc6f598e0310ec5aae559` was created with that parent and moved onto the branch using expected-head guard `b61788b3fb7a86ba5c9db3c26ed6f7963fe558b3`, `force=false`. Branch-ref readback confirms head `72ac9e7aa1061823700dc6f598e0310ec5aae559` and exact file blobs: this receipt `dad30523e54d279d16d4fff886cf780b0e705439`, acceptance map `5b861e69d0f0c45113090b2121f8dd1159c3cfdc`, output log `17fa5d3365dbc5433bd04179cd7d9ac1235a8e25`. A final guarded follow-up will record this readback in the published receipt and map. No shell `git push` used.

## Open

None for the four timestamp variants or nine prior phase-3 cases. Final follow-up publication of the readback record remains open.

