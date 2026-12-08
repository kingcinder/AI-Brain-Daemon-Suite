# Memory Well fidelity follow-up — 2026-12-08

**Status: fidelity sample fixed and PASS; acceptance battery, fresh-session behavior, and recovery-guard closure remain open.** No conversation text was copied to this repository or a new replica destination.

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
