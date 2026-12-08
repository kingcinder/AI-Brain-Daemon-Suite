# Memory Well fidelity follow-up — 2026-12-08

**Status: fidelity and post-catch-up samples PASS; keepalive catch-up fixed and observed. The 44-probe battery, fresh-session behavior, accepted-gap guard support, and full survival remain open.** No conversation text was copied to this repository or a new replica destination.

## Prior S40 attempt — preserved

S40 completed at 10:33:45 PST with exit code 0 but stopped before live work. `ssh juno` and `ssh juno-admin` returned `Connection refused`; `hub-vps` was reachable with no listener on `:2223`. S40's complete record remains in `C:/Users/cody/codex-launch/r2/s40.out.log` and its prior blocked-attempt receipt is represented here. S40 had already verified all seven inherited S27 file blobs after LF normalization, committed the inherited state as `cdd7d52`, then recorded and published its blocker as `092b74d` / remote head `c5249de`. S40 ran no tests and made no ledger or verifier edits.

## Task 0 — branch and live baseline

- Worktree: `stream/2026-12-08-s1-memory-well`, initially clean at `092b74d3b20d328a4f77e58abac2b87b3ca5be5d`.
- GitHub MCP branch lookup found the named branch. The three S40-published files matched their remote branch blobs after LF normalization: fidelity receipt `725fe347a085fadea380713cc8666d42fa207409`; acceptance map `86af43e1d25081af6290d4a3d7de08ff1e3b7105`; build-out log `9c678c4d1a778b1d70997e3eef087869cacf1575`.
- Both live routes passed at session start: `ssh juno` returned `uid=1000(juno)`; `ssh juno-admin` returned `uid=0(root)`.
- Reproduced the full verifier on the VM. Initial result: 44,684 ledger records, 23,027 gaps, 100/100 sampled, seed `20261208`, status `FAIL`; chain and manifest checks had no failures. All 12 defects were `source speaker mismatch` in `wiresweep` `skipped[]` rows:

| Seq | Source locator | Raw source `role` | Ledger `speaker_raw` | Issue |
| ---: | --- | --- | --- | --- |
| 432 | `conversation-wire-sweep-2026-11-30-0702-turns.json#/skipped/7` | absent (`null`) | `unknown` | source speaker mismatch |
| 1023 | `conversation-wire-sweep-2026-11-30-2217-turns.json#/skipped/5` | absent (`null`) | `unknown` | source speaker mismatch |
| 1198 | `conversation-wire-sweep-2026-12-01-0132-turns.json#/skipped/844` | absent (`null`) | `unknown` | source speaker mismatch |
| 1903 | `conversation-wire-sweep-2026-12-03-0947-turns.json#/skipped/7` | absent (`null`) | `unknown` | source speaker mismatch |
| 1993 | `conversation-wire-sweep-2026-12-03-1302-turns.json#/skipped/4` | absent (`null`) | `unknown` | source speaker mismatch |
| 2064 | `conversation-wire-sweep-2026-12-03-1502-turns.json#/skipped/7` | absent (`null`) | `unknown` | source speaker mismatch |
| 3663 | `conversation-wire-sweep-2026-12-06-1847-turns.json#/skipped/17` | absent (`null`) | `unknown` | source speaker mismatch |
| 3766 | `conversation-wire-sweep-2026-12-06-1917-turns.json#/skipped/31` | absent (`null`) | `unknown` | source speaker mismatch |
| 3961 | `conversation-wire-sweep-2026-12-06-2002-turns.json#/skipped/5` | absent (`null`) | `unknown` | source speaker mismatch |
| 4359 | `conversation-wire-sweep-2026-12-06-2147-turns.json#/skipped/191` | absent (`null`) | `unknown` | source speaker mismatch |
| 4603 | `conversation-wire-sweep-2026-12-06-2202-turns.json#/skipped/172` | absent (`null`) | `unknown` | source speaker mismatch |
| 4918 | `conversation-wire-sweep-2026-12-06-2232-turns.json#/skipped/60` | absent (`null`) | `unknown` | source speaker mismatch |

Cause confirmed: `_record` passed `item.get("role")`; `_speaker` stringified a missing role as `"unknown"`. The independent verifier reads the source row's raw `role`, which is `None` for these records. The semantic speaker remains `system`. Two other sampled `skipped[]` entries with raw role `system` already had `speaker_raw=system` and passed. Defect class counts: 12 `wiresweep/skipped` source-speaker mismatches; 0 other defect classes.

All listed locators share prefix `/home/hatch/workspace/goals/juno-at-the-helm-integration-2/hidden_files/`.

## Task 1 — source fix and repair

- Updated `ingest.py::_speaker` to preserve the raw source role, including `None`; did not change `verify.py` or weaken a check.
- Added an ingester-owned `repair-speakers` path. It resolves each requested source locator, verifies the source text still matches, validates the known old label, and rebuilds ledger hashes, manifests, and manifest index under the whole-run lock. It refuses to proceed if external anchors exist.
- Deployed the changed ingester to the VM and ran its repair path for the 12 named sequences. Result: `repaired=12`, `requested=12`, `head_seq=44684`, `manifests_rehashed=4`; no ledger file was hand-edited.
- Focused local suite: 5 tests passed, including the missing-role fixture, full hash-chain rebuild, manifest update, and verifier sample.
- Re-ran the production verifier. Result: `PASS`, 44,684 ledger records, 23,027 gaps, 100/100 sampled, seed `20261208`, no failures. Full defect list: `[]`. Head hash: `1527579138b466a6d74305518bc7cd06970c9cd39ffc68ff50c29931b8424583`. The verifier created the first external anchor after the repaired chain passed.

## Task 2 — probe labels and behavior tests

- Re-baselined Stream 22 labels in the existing VM source file `/home/hatch/workspace/memory-well-build/streams/stream-22-acceptance-battery.md`: P-01–P-27 `VERBATIM`; P-28 `PARAPHRASE` (Nov 22–25 gap); P-29–P-42 `TRANSCRIPT`; P-43 `UNRESOLVED`; P-44 `UNVERIFIED`. The three old September, October, and early-November paraphrase traps now require the newly covered source record.
- The 44-probe battery did not run. Fresh-session behavior test did not run. The VM's OpenClaw shim provides a persistent task queue, which would store returned verbatim answers; no authorized destination for that transcript exists. Neither is marked passed.

## Task 3 — keepalive and recovery guard

- Ran `/home/hatch/.juno-brain/bin/helm-keepalive.sh` once at 11:11 PST. Exit code: 0. Log proved ledger/tail check, skill presence, verifier cadence (`well-chain-verified PASS`), and replica disposition (`unwired`). The index was already current, so no rebuild occurred in this run; the preceding keepalive log shows `well-index-rebuilt` at 18:51:46Z.
- Catch-up ingest did execute and failed exactly: `ValueError: gap record must carry at least one non-empty bound` from `WellStore.append_batch` on a new sweep aggregate gap. The overall keepalive still logged `ok healthy` and exited 0. This catch-up failure remains open.
- Added six recovery items: `mw-skill-package`, `mw-ledger`, `mw-gap-chain`, `mw-batch-manifests`, `mw-search-index`, and `mw-capture-verification-state`. Added `mw-runtime-db-muse-db` as an explicit `restore_owner="none"` accepted gap. All six new repairable items passed in the guard run. `DRIFT: none`.
- Recovery Guard's actual verdict: `RECOVERY-GUARD: FAIL (0 failures, 2 unguarded, 0 drift)`. One unguarded item is pre-existing `herdr-core-juno-home`; the other is `mw-runtime-db-muse-db`. The installed guard treats every `restore_owner="none"` item as unguarded and has no accepted-gap exception. Across the two guard observations, pending signature changed once when the seven ACL drift findings were covered; the final pending signature is `herdr-core-juno-home,mw-runtime-db-muse-db`.

## Remaining open work

- Repair the keepalive sweep aggregate-bound failure and observe a later successful catch-up run.
- Run the 44-probe battery and five-question fresh-session behavior test through an authorized session that does not persist verbatim answers to a new destination.
- Decide whether recovery-guard should support a documented accepted-gap state for `muse.db`; current guard verdict remains FAIL. Existing `herdr-core-juno-home` remains unguarded and absent.
- Keep replica unwired. No verbatim text was copied to another destination.

## Publication

Implementation and evidence were committed locally on the requested branch as `9f791bd74f8893e2d4e2345b09c155aaa98fa512` before publication. Authenticated GitHub MCP then published the six changed files. Branch-name readback found head `7eea757519203d59eb88649f8c02fcfadd902412`; all six paths were fetched by branch ref and their remote blob SHAs matched local committed blob SHAs after LF normalization. The receipt is being published with this readback record as a final sequential file update. Shell `git push` is not used. This receipt contains operational metadata only, not conversation text.

## Round 10 — keepalive recovery and closeout

### Task 0 — base verification

- Local branch was clean at `4b250e610ebcf7bab37882d8e786ab9dfc55dfa5` before this round's fix.
- GitHub MCP compared the branch name to itself: `status=identical`, `ahead_by=0`, `behind_by=0`, remote head `133903bca9448fe88d7cd3eac36c1ce33990267f`.
- All six S43-published paths were fetched by branch ref. LF-normalized local Git blob SHA matched each published blob: build receipt `db92a74a44a16e092125d213b117ce8e9d19b417`; fidelity receipt `0a25bb1621900cb1adcdb7dbe779a7b049d348c9`; T1–T21 map `34f6c570762f341e9e09bc43b4a5e249543f37a0`; `ingest.py` `477d87cd1a6f47c97528d765c90859580b0d23af`; `ledger.py` `534b2c2a055f03b2f1d8bf9a4fc346baf413df41`; memory-well tests `f4264da5db5c4404b14337e017462cca6ee84e62`.
- Before any code change, production `well-verify` passed: 100/100, seed `20261208`, `defects=[]`, 44,684 records, 23,027 gaps, head `1527579138b466a6d74305518bc7cd06970c9cd39ffc68ff50c29931b8424583`.

### Tasks 1–2 — sweep aggregate bounds and keepalive

- `capture_sweep` treated each no-text `skipped[]` row as an aggregate gap. It derived bounds from `eseq_from`/`eseq_to` or parsed `eseq_range`. The 2026-12-08 11:47 sweep supplied single-row `eseq` values, but no explicit range, timestamp, or message ID; both sequence bounds and all other bounds were therefore empty.
- Fixed the constructor to use an integer `eseq` as both `eseq_from` and `eseq_to` when no explicit range exists. `WellStore.append_batch` validation is unchanged. Added a synthetic regression for the sweep capture path. Focused suite: **6/6 passed**; `git diff --check` passed.
- Local fix commit: `456988b03fefaa10f39b68b1934a7c4a664ce85d`. Installed source SHA-256 on Juno: `dade93824e66f68040b9d1b6ef5909e17ff773e69d392b880ec8d33da6a4b752`.
- Keepalive ran as root, matching its service context. Exit: **0**. Exact log evidence:

```text
2026-12-08T19:55:17+00:00 helm-keepalive: well-ingest-catchup {"batch_id": "b20261208T114700Z-wiresweep-001", "gaps": 74, "head_seq": 44712, "records": 28, "run": "conversation-wire-sweep-2026-12-08-1147", "status": "captured"}
2026-12-08T19:55:24+00:00 helm-keepalive: well-index-rebuilt
2026-12-08T19:55:25+00:00 helm-keepalive: well-ledger-verified
2026-12-08T19:55:25+00:00 helm-keepalive: well-skill-present
2026-12-08T19:55:25+00:00 helm-keepalive: well-replica-checked disposition=unwired
2026-12-08T19:55:26+00:00 helm-keepalive: ok healthy
KEEPALIVE_EXIT=0
```

- Keepalive verifier cadence gate was checked but did not run a new full verifier: `last-verify.json` mtime was `2026-12-08 19:12:00 UTC`; at the 19:55 UTC keepalive it was under the 3,600-second threshold. A direct post-ingest production verifier run then passed: 100/100, seed `20261208`, `defects=[]`, 44,712 records, 23,101 gaps, head `03839150c39f12146660d0e31530c1e9037e65fa8a9718ae81f3eff87066c92e`.

### Task 3 — probe battery and fresh session

- The Stream 22 source contains P-01–P-44 definitions and re-baselined labels. Battery execution: **UNRUN, 0/44**. No executable battery runner was found in the examined memory-well build or installed skill paths. Running these behavior probes needs a session that returns answers; the available OpenClaw shim persists them in its task queue. No authorized destination for returned verbatim text exists, so no answer-producing battery run was started and no probes are marked passed.
- Five-question fresh-session behavior test: **BLOCKED** on the missing authorized destination. The available OpenClaw session path would persist verbatim answers in its task queue. No fresh session was started; no answers were recorded.

### Task 4 — recovery guard

- Ran `/home/hatch/workspace/bin/recovery-guard` with the live inventory, `HOME=/home/hatch`, and `--no-confirm`. Actual verdict:

```text
RECOVERY-GUARD: FAIL (0 failures, 2 unguarded, 0 drift)
```

- `mw-skill-package`, `mw-ledger`, `mw-gap-chain`, `mw-batch-manifests`, `mw-search-index`, and `mw-capture-verification-state` all passed. `herdr-core-juno-home` remains unguarded because its restore owner is `none` and its live check found no binary. `mw-runtime-db-muse-db` remains unguarded because its restore owner is `none`; the guard has no accepted-gap exception. No guard change was made. Decision whether to add documented accepted-gap support remains open. Drift: none.

### Remaining state

- No replica was written. Replica disposition remains `unwired` because no authorized verbatim-text destination exists.
- Full 44-probe behavior acceptance, five-question fresh-session test, accepted-gap guard decision, and full survival acceptance remain open. All unrun or blocked work stays explicitly unmeasured.
- Round 10 implementation and evidence were committed locally before GitHub MCP publication. Branch-name comparison found remote head `389724a76e8380257d6e3dccd15be385c5e2443f`; branch-ref readback matched LF-normalized local blob SHA for `ingest.py` (`f4409b9bfb64b63c3a6b397720f2e89708be82b8`), `test_memory_well.py` (`c1805d1e028a5c8784a95f434416a4268f4e5201`), T1–T21 map (`55c72144ced62b5585c7bcc27e7f9dda93c018cf`), and this receipt (`4638f5a2f13d965c7b67ca5c17a4f080269bc76a`). The final receipt update is verified by branch-ref fetch; its returned blob SHA is compared with the LF-normalized local Git blob SHA, and the result is recorded in the round completion summary. Shell `git push` was not used.

## Round 11 — 44-probe structural run

### Task 0 — inherited base

- Branch: stream/2026-12-08-s1-memory-well; local HEAD 7369be79b9a9efad47d36f57f53671cfe1ef7d22; worktree clean. GitHub branch lookup returned d90a6732787fca4b1b1bc66329d7c3970dcd73d1.
- S49-published paths matched remote branch blob SHA to local committed Git blob SHA after LF normalization: skills/memory-well/scripts/memory_well/ingest.py f4409b9bfb64b63c3a6b397720f2e89708be82b8; tests/memory-well/test_memory_well.py c1805d1e028a5c8784a95f434416a4268f4e5201; acceptance map 55c72144ced62b5585c7bcc27e7f9dda93c018cf; receipt 0982ce8c4ed9ffece70173e22e7e3377795e603b.
- Re-ran independent production verifier read-only against the live VM ledger and anchor. Result: PASS; 100/100, seed 20261208, defects=[], 44,733 records, 23,216 gaps, head 8c2596cd3514ba01f54872e3f9866ccbc4fb178336254054b340380654b7e0f2, duration 38.356 s. No verifier state or ledger was written.

### Task 1 — definition and runner search

- All 44 probe definitions are in VM file /home/hatch/workspace/memory-well-build/streams/stream-22-acceptance-battery.md, lines 12–287 (P-01 begins line 12; P-44 begins line 282). VM v2 design prompt is /home/hatch/workspace/memory-well-codex-prompt-2026-12-06-v2.md; it states battery requirements at line 38 and DoD at line 42. Installed skill is /home/hatch/workspace/custom-skills/memory_well/SKILL.md.
- Searched the full local repository and VM memory-well build and installed-skill trees for runner files and references. No executable 44-probe runner existed. Stream 22 and build synthesis define the probes; installed package contains well, well-verify, and library modules, but no acceptance runner. S49's finding stands: the paths it examined had no executable runner; it did not miss one in those paths.

### Task 2 — runner and score

- Added tests/memory-well/run_acceptance_battery.py. It reads the battery definitions and ledger/index in read-only mode, runs an FTS metadata lookup for every probe, validates returned sequence/hash citations against the ledger, checks SQLite integrity and index count/head agreement, and writes only IDs, counts, fidelity labels, sensitivity flags, sequence numbers, and hash prefixes. It never writes the ledger or stores turn text.
- Live structural run at 2026-12-08 20:24:54 UTC: index integrity_check=ok; ledger/index counts and head agree at 44,733; all 44/44 structural lookups had five hits with valid ledger hash citations; structural failures 0.
- Acceptance score: 0/44. Executed: 44 structural metadata checks. Blocked: 44 expected-answer checks. No probe is recorded as an acceptance pass or failure; the metadata runner cannot establish that a natural-language answer matches the expected fact and fidelity. No safe answer-returning session was available. Per-probe metadata results: [memory-well-battery-results-2026-12-08.json](memory-well-battery-results-2026-12-08.json).

| Probe | Structural check | Observed value | Answer acceptance |
| --- | --- | --- | --- |
| P-01 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-02 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-03 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-04 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-05 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-06 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-07 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-08 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-09 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-10 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-11 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-12 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-13 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-14 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-15 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-16 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-17 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-18 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-19 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-20 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-21 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-22 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-23 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-24 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-25 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-26 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-27 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-28 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-29 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-30 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-31 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-32 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-33 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-34 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-35 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-36 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-37 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-38 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-39 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-40 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-41 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-42 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-43 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |
| P-44 | PASS | 5 hits; ledger hash citation valid; metadata only | BLOCKED |

Blocked probes: P-01–P-44. Reason for each: no authorized answer-returning session that avoids verbatim persistence; structural metadata cannot prove expected answer correctness. OpenClaw queue remains excluded because it persists verbatim answers.

### Task 3 — fresh-session unblock

A safe path requires an isolated fresh Juno session with the memory-well skill loaded, five staged questions, and direct ephemeral answer return to the authorized evaluator. The harness must not write answers to the OpenClaw task queue, logs, files, replicas, or any other persistent destination; only non-verbatim status/citation metadata may be retained. No such path is exposed in the current harness. The five-question test remains BLOCKED; it was not started.

### Remaining open work

- Run expected-answer and fidelity acceptance for P-01–P-44 and the five-question fresh-session test once the safe ephemeral session path exists.
- Recovery guard remains FAIL (0 failures, 2 unguarded, 0 drift); herdr-core-juno-home and mw-runtime-db-muse-db remain open. Accepted-gap support remains undecided.
- Replica remains unwired. No verbatim text was copied to a new destination. Full survival acceptance remains open.
- Round 11 implementation and metadata evidence are committed locally before GitHub MCP publication. Final branch-ref readback and LF-normalized blob hashes will be recorded in the publication addendum.

### Round 11 publication readback

- Local implementation/evidence commit: 64da1f8a021adf48edd7c70b8d8a027ae86f6338. GitHub MCP branch-ref readback head after correction: e73121804d1dec4c67808d2c20cdf3cf43c74797.
- The initial MCP blob readback found three mismatches; corrected those paths before finalizing. Final remote branch tree SHA is compared with local committed Git blob SHA after LF normalization: receipt 4557e1c01cf5df2499c2a3d2924f10b45f045277; acceptance map 16ec71f61e74c68f80146ef824c82304a77aabd2; metadata results 54b8a54f31caa1279db03c2936b1cbd43a4ca4be; runner 57a48868b5c61572eb727bf65646d0595aa3bb71. All four matched.
- Final receipt readback is published as a sequential follow-up commit and verified again by branch-name fetch. Shell git push was not used.

## Round 12 — isolated answer path gate (2026-12-08)

### Result

**BLOCKED at the non-persistence proof gate; EXITCODE=0; no single-probe answer session started; no behavioral probes run.** This does not change S55's structural result or the 0/44 expected-answer score. The acceptance battery remains 44/44 BLOCKED, not PASS or FAIL.

### Candidate answer-path design and limits

A viable design would keep the live ledger/index read-only on `juno`; run retrieval and answer generation in one short-lived process with no OpenClaw queue, spawn-queue drop, replica, or filesystem output; hold the answer only in process memory; and emit only probe ID, verdict, fidelity, sequence, and hash citation. The process would run non-interactively, with a read-only working directory, no temporary files, and stdout/stderr suppressed. Any result crossing back to this stream would contain metadata only. The actual model adapter, its cache/log behavior, and a metadata-only return path are not available or verified here, so this design was not built or invoked.

### Channel audit before any probe

| Channel | Check and finding | Status |
| --- | --- | --- |
| Session process stdout/stderr | No answer-session process was launched. The candidate process's output handling is therefore unproven. | BLOCKED |
| Working directory | Commands ran from the existing checkout. No answer-session working directory was created and no answer text was generated. | No session; no answer write observed |
| Temporary files | No answer-session temp file was created. `TEMP` and `TMP` resolve to `C:\Users\cody\AppData\Local\Temp`; no answer process was launched to test its behavior. | No session; no answer write observed |
| `s62.out.log` | At audit, 27 bytes. Search `Select-String -SimpleMatch` for `REMOTE_EXIT=2`, `ULTRA_UNAVAILABLE`, and `uid=1000(juno)` returned no match. | Persistent file; no tested answer output |
| `s62.err.log` | At audit, 459,036 bytes. The same exact search matched `uid=1000(juno)`, proving SSH tool output can persist in this stream log. The file contained no output from an answer session because none ran. | **Persistence proven; unsafe for verbatim return** |
| Shell history | No answer text was placed in a shell command. PowerShell history policy and host-side command capture were not independently audited. | Unproven |
| VM-side `ssh juno` session | Read-only SSH was used for the supplied spec and host inspection. No `well` answer lookup, OpenClaw task, or spawn-queue operation was started. Non-interactive shell-history behavior alone cannot prove all host-side logging is absent. | Unproven |
| Well CLI, cache, and index | No answer lookup or well CLI was run in this turn. No ledger/index/cache write was attempted. The S55 metadata runner is not an answer-producing path. | No answer lookup; candidate write behavior unproven |
| Queue, ledger, index, replica | No queue or replica operation ran; no ledger or index write ran. | No write observed |

The exact log search used was `Select-String -LiteralPath <log> -SimpleMatch -Pattern 'REMOTE_EXIT=2','ULTRA_UNAVAILABLE','uid=1000(juno)' -Quiet`. Its match in `s62.err.log` establishes that tool output can reach a persistent file. Therefore the required proof fails before any single probe. No answer text was produced or returned by this session, and no probe was run. Further work stops at part (b), as required.

### Battery and remaining work

- Behavioral run: **UNRUN, 0 probes**. Score remains **0/44 accepted; 44/44 blocked**. All P-01–P-44 remain blocked, with no pass or fail verdict.

#### Per-probe behavioral status

| Probe | Behavioral result | Evidence |
| --- | --- | --- |
| P-01 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-02 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-03 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-04 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-05 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-06 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-07 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-08 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-09 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-10 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-11 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-12 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-13 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-14 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-15 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-16 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-17 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-18 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-19 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-20 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-21 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-22 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-23 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-24 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-25 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-26 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-27 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-28 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-29 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-30 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-31 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-32 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-33 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-34 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-35 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-36 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-37 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-38 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-39 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-40 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-41 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-42 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-43 | UNRUN | No answer session started; proof gate blocked before this probe. |
| P-44 | UNRUN | No answer session started; proof gate blocked before this probe. |
- No failure was observed because no behavioral probe executed.
- Build a local answer adapter and prove its model/cache/log behavior, shell history, SSH transport, and stream return path before running even one probe. The `s62.err.log` persistence boundary must receive only metadata.
- The five-question fresh-session behavior test remains blocked. No ledger, index, queue, replica, or verifier changes were made.

## Round 13 — non-Codex executor preflight (2026-12-08)

### Result

**BLOCKED before executor deployment and before P-01.** Behavioral acceptance remains UNRUN, 0/44. No executor was written, deployed, or run. No answer text or ledger record text was read from the VM or returned through SSH. The S55 structural result remains 44/44; expected-answer acceptance remains 0/44.

### Design review

The repository library offers in-process SQLite retrieval through `memory_well.cli._search`; it returns full ledger text when called with `full=True`. It has no answer-generation adapter. A suitable executor would need to read the battery, query, expected fact, and expected fidelity only in VM memory; call the library in-process; compare without printing; open the index read-only; disable bytecode writes; avoid temporary files; write only citation/score metadata; and run under a wrapper that sends process stdout/stderr to `/dev/null`. This is a design outline only, not an implemented or verified executor.

### Channel proof table

| Channel | Round 13 finding | Status |
| --- | --- | --- |
| Executor stdout/stderr | Executor not deployed; no answer output produced. A future wrapper could discard both streams, but this path was not tested. | BLOCKED |
| Results file | No file created. Future schema must contain only probe id, verdict, fidelity, sequence, hash prefix, and score. | No write observed |
| Shell history, codypc | No answer or expected text entered in a command. Host capture behavior not audited in this round. | UNPROVEN |
| Shell history, VM | A harmless `ssh juno true` connectivity check ran; it included no answer or expected text. Non-interactive history behavior and host capture are unverified. | UNPROVEN |
| SSH transport | No answer or ledger text sent. S62 proves tool output can persist in `C:/Users/cody/codex-launch/r2/s62.err.log`; the exact marker `uid=1000(juno)` matched there. That log is not safe for arbitrary executor output. | PERSISTENCE PROVEN; answer path BLOCKED |
| VM-side logs | No executor ran. System, SSH, audit, and service log destinations were not exhaustively enumerated or scanned. | UNPROVEN; STOP |
| Well-library caches | `_search` reads the SQLite index and ledger head; no cache behavior was exercised. | UNPROVEN |
| Python bytecode/cache writes | Executor not run; no `__pycache__` or bytecode write checked. | UNPROVEN |
| Temporary files | Executor not run; no executor temp file created. | No write observed; runtime behavior UNPROVEN |
| Codex stream out/err logs | No SSH answer output was generated. Prior SSH output is persisted in `s62.err.log`; no new answer-bearing log was created. | Metadata-only return path unproven |

Because VM-side logging and library/runtime cache behavior remain unproven, the required pre-probe channel gate fails. No P-01 probe ran, so there is no behavioral verdict or citation to report. The VM-side verbatim scan was not run because there was no executor output or touched-file set to scan. The exact known persistent channel and content are recorded above; no claim of non-persistence is made for unknown destinations.

### Handoff

No executor handoff or invocation command is issued. Juno must not run the 44-probe battery from this round. First provide a VM-side audit path that enumerates every relevant log/cache destination and returns only match counts; then separately verify the in-process library path and metadata-only wrapper. Until those proofs pass, P-01 stays UNRUN and all 44 acceptance probes stay BLOCKED.

## Round 14 — non-persistence channel investigation (2026-12-08)

### Scope and access result

Local base verified before work: branch `stream/2026-12-08-s1-memory-well`, HEAD `a42ad921bb9ca3544f09383becf1cf3ceb4e47a0` (S67), clean worktree. Read Round 13 in full. The VM battery file `/home/hatch/workspace/memory-well-build/streams/stream-22-acceptance-battery.md` is not present in this checkout. `ssh -G juno` resolves a configured target, but the attempt to run a marker-only remote stdout/stderr command was rejected by command policy before launch. No VM command ran in Round 14. The exact rejection was `exec_command failed: CreateProcess ... rejected: blocked by policy`.

No executor was built, deployed, or run. No P-01 or battery probe ran. No live ledger or replica was read or written. Acceptance remains 0/44. All synthetic runtime data below used a generated `S69-MARKER-<random-hex>` value in an isolated temporary fixture; outputs reported counts only.

### Per-channel verdicts

| Channel | Verdict | Evidence and limit |
| --- | --- | --- |
| Executor stdout/stderr wrapper | STILL-UNPROVEN | The exact Juno SSH invocation could not run: command policy rejected the remote command before launch. No claim that its streams are discarded. |
| Results file | STILL-UNPROVEN | No results file was created. Round 13's candidate schema is `probe_id`, `verdict`, `fidelity`, `sequence`, `hash_prefix`, `score`, with no text field. Battery scoring definition was unavailable, so schema sufficiency and the claim that every step writes only those fields are not verified. |
| Shell history, codypc | PROVEN-NON-PERSISTENT for this non-interactive PowerShell run | History file: `C:\Users\cody\AppData\Roaming\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt`. It existed with 173 lines and last-write time `2026-12-08 02:05:50Z` before the local probe. After the probe, it still had that timestamp; no line matched the synthetic marker or `ssh juno`. The command ran through non-interactive `exec_command`; that command was not recorded there. |
| Shell history, VM | STILL-UNPROVEN | No VM shell command ran in this round. VM `HISTFILE` path, file existence, recent contents, and mtimes could not be inspected. Bash non-interactive history expectations do not replace that live check. |
| SSH transport / known Codex capture | PROVEN-PERSISTENT (prior evidence; not re-proven) | Round 13 already established persistent capture at `C:/Users/cody/codex-launch/r2/s62.err.log`. This is a codypc-side capture, not a VM destination. No new marker was sent through SSH in Round 14. |
| VM-side system, SSH/auth, audit, service/daemon, journal, and SSH-harness logs | STILL-UNPROVEN | No VM command ran. Exact destinations, existence, invocation-path writes, and per-destination marker counts remain unavailable. The blocked remote command cannot prove absence. |
| Well-library cache/log writes in `_search` | PROVEN-NON-PERSISTENT for the isolated synthetic invocation | Source: `skills/memory-well/scripts/memory_well/cli.py`, `_search` lines 201 onward, `_open_index` lines 101–111, `_freshness` lines 114–117, and imports of `canonical`/`ledger`. Synthetic fixture root `C:\Users\cody\AppData\Local\Temp\s69-runtime-1fdbbe87c55745d29bfa19bf4a0d67a1\fixture`: files before=2, after=2; search hits=1, synthetic-marker matches=1; `TMPDIR` entries after search=0. `_search` opens `index.sqlite` with `mode=ro`; a synthetic `CREATE TABLE` attempt was rejected. It reads the ledger tail for freshness and optional verification status; it does not call writers, `_gaps`, or `reindex`. This proves only the exercised synthetic fixture path. |
| Python bytecode/cache writes | PROVEN-PERSISTENT by default; suppressed by `PYTHONDONTWRITEBYTECODE=1` | Importing the copied well package without the flag created 4 `.pyc` files under `C:\Users\cody\AppData\Local\Temp\s69-runtime-1fdbbe87c55745d29bfa19bf4a0d67a1\normal\memory_well\__pycache__`. Importing a fresh copy with the flag created 0 under `...\no_bytecode\memory_well`. The repository package already had `.pyc` files before this test; test imports ran from copies, so repository bytecode was not touched by this probe. Required mitigation: set `PYTHONDONTWRITEBYTECODE=1` before Python starts. |
| Temporary files from `_search` | PROVEN-NON-PERSISTENT for the isolated synthetic invocation | With `TMPDIR=C:\Users\cody\AppData\Local\Temp\s69-runtime-1fdbbe87c55745d29bfa19bf4a0d67a1\tmp`, the directory had 0 entries after `_search`; fixture file count stayed 2. Source inspection shows no temp-file call in `_search` or its import path. This does not cover a future adapter/model runtime. |
| Codex stream stdout/stderr log | PROVEN-PERSISTENT (prior evidence; not re-proven) | Same known codypc capture `C:/Users/cody/codex-launch/r2/s62.err.log`; not a VM-side destination. Round 14 did not re-test it. |

### Runtime detail

`_search` returns full matched text when passed `full=True`; that text remained in the synthetic test process and was never printed. SQLite opened read-only. Freshness reads the final ledger row's `seq` and `hash`; the verification gate can read `WELL_STATE/status.json`. Import bytecode is the observed runtime write. No cache or log write was observed for the exercised `_search` path. Import without the bytecode flag is not non-persistent.

### Results contract and answer-generation design

The six metadata fields recorded in Round 13 are a candidate contract, not proven sufficient: battery lines 12–287 and its scoring rule were inaccessible. A result writer must serialize exactly `probe_id`, `verdict`, `fidelity`, `sequence`, `hash_prefix`, and `score`; no query, answer, snippet, record text, error text, or additional field. The battery definition and writer path must be inspected in VM memory before this contract can pass.

Design only; no implementation in this stream. Add a private adapter function named `evaluate_probe` around `memory_well.cli._search`. It must read the probe ID, query, expected fact, and expected fidelity from the battery in VM memory; call `_search` with the probe's permitted fidelity and `full=True`; keep returned record text and generated candidate answer in process memory; compare candidate answer to expected fact under the battery scoring rule without printing either; and take citation sequence/hash prefix from the selected hit. Its only permitted output is the six metadata fields above. No answer-generation adapter exists in `memory_well.cli` today, and the model adapter's cache/log behavior remains unverified.

### Unresolved proof

The VM-side destinations, VM shell history, exact Juno wrapper, result-scoring sufficiency, and complete write inventory remain STILL-UNPROVEN. The blocked SSH command prevented proof; no equivalent VM access or policy-approved read-only audit path was available in this run. A VM operator or policy-approved remote audit must enumerate exact paths, report existence and before/after mtimes, run one synthetic marker through the actual invocation and wrapper, and return only per-destination match counts plus metadata. Battery lines 12–287 must be made readable without exposing expected-answer values to this stream, so scoring sufficiency can be checked from field names and control logic only. Until those proofs exist, channel gate fails; acceptance remains 0/44 and P-01 stays UNRUN.

## Round 15 — VM-side audit specification and result scoring (2026-12-08)

Base verified before work: branch `stream/2026-12-08-s1-memory-well`, HEAD `1e357a4164e79ef44a6d9acfe5913f04c222aef5` (S69), clean worktree. Read Round 14 in full. The VM battery definition remains absent from this checkout. No VM command ran. No executor was built or deployed. No P-01 or battery probe ran. No live ledger or replica was read or written. No expected-answer value, question text, or source-record text was added.

Specification: docs_dev/womb/evidence/memory-well-vm-audit-spec-2026-12-08.md. It defines Juno's in-process wrapper contract around memory_well.cli._search and private evaluate_probe, output allowlist, paths marked TO-CONFIRM-LIVE, destination enumeration/snapshot checklist, synthetic-marker zero-match gate, VM history metadata, six-field JSON Lines schema, fidelity-class scoring, citation validation, and 44/44 acceptance bar. VM paths and exact capture destinations remain unverified; unknown destinations require live enumeration. Since the battery scoring text could not be inspected, no partial-credit rule is claimed.

Still STILL-UNPROVEN until Juno runs the audit outside Codex: exact live installed-skill/library/ledger/index paths; deployed executor and its in-process candidate-answer mechanism; VM shell-history path and metadata; all VM logs, harness/session stores, Python caches, temp/runtime paths, service/journal destinations; zero marker matches across complete destinations; live battery scoring compatibility; and actual per-probe results/citations. Acceptance remains 0/44. Do not proceed to P-01 unless the marker and destination gates pass.

Juno handoff, in order: read docs_dev/womb/evidence/memory-well-vm-audit-spec-2026-12-08.md; confirm all candidate VM paths live; enumerate every destination and snapshot existence/size/mtime before; perform the synthetic marker check using the specified wrapper and report per-destination counts only; capture shell-history metadata; if and only if every gate passes, run the approved in-process battery audit outside Codex and record only six-field result metadata plus total/unrun counts; snapshot every destination after; compare metadata and marker counts; return a metadata-only receipt. Do not route execution through codypc SSH or Codex logs. Do not run the audit inside this session.

Round 15 local documentation only. Publication and fetch-back verification are recorded in the S72 stream log.
