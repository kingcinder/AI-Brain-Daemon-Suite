# E1 remote replica re-sync and T10 re-run — 2026-12-09, 822 records

## Live measurement

Identity guard: `ssh juno-admin hostname` returned exactly `htch-runtime`. Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`. Live head measured at 822 records; the S71 stop threshold was not crossed. The ledger was never written.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 822 | 275,492 | `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2` | `9fdeee3dd4e89b170b5b945ef252b267ce64ebb7` | `d030f03264fbb1d7ba3c376b43ea4cab6808205c95f4b71fc0857f94f2d38bee` |

The four records since the 818 head are routine daemon round `round_20261209T132922Z`: `barrier_probe`, `round_started`, `barrier_probe_stage`, and `round_completed`, with conservation `OK`. They chain from the 818 head `9a17ab93163be940e84f03f8cacdce6c5fee822f720fbd5a276bc66ac1f919d9`. No admission occurred.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Commit / verification source |
| --- | ---: | ---: | --- | --- | --- |
| Live `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` | 822 | 275,492 | `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2` | `9fdeee3dd4e89b170b5b945ef252b267ce64ebb7` | Read-only SSH measurement after identity guard |
| Juno off-machine mirror | 822 | 275,492 | `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2` | `9fdeee3dd4e89b170b5b945ef252b267ce64ebb7` | Re-copied from live; independently measured over SSH |
| Juno versioned-remote mirror | 822 | 275,492 | `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2` | `9fdeee3dd4e89b170b5b945ef252b267ce64ebb7` | Re-copied from live; independently measured over SSH |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 818 | 274,144 | `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2` | Not measured | One read-only `ssh vps` `wc -l -c` and `sha256sum` read-back; stale at 818. VM-side re-sync to 822 is owed to main chat. No VPS write attempted. |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | 822 | 275,492 | `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2` | `9fdeee3dd4e89b170b5b945ef252b267ce64ebb7` | Fetch-back bytes verified; main commit `b0fcfa265e040fd93b8fbc52bad7cde40bb43e17` |

The off-machine mirror was pulled over SFTP (`scp -s juno-admin`) to `womb-ledger-822-pulled.jsonl`. It measured 275,492 bytes, SHA-256 `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2`, and Git blob `9fdeee3dd4e89b170b5b945ef252b267ce64ebb7`. GitHub `create_blob` returned `9fdeee3dd4e89b170b5b945ef252b267ce64ebb7`, matching expected before any commit was created.

GitHub `kingcinder/womb-ledger:main` fresh head before sync was `f5949e264116154714390d58b69997ed2e7a9c09`. Commit `b0fcfa265e040fd93b8fbc52bad7cde40bb43e17` used that fresh head as parent. Ref update used expected head and `force=false`. Fetch-back from `main` measured 275,492 bytes, SHA-256 `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2`, 822 LF records, and blob `9fdeee3dd4e89b170b5b945ef252b267ce64ebb7`.

## T10 divergence-refusal re-run

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Drills used scratch-only files under `%TEMP%/womb-t10-822-s120`; live ledger and replicas remained read-only.

1. Matching 822-record scratch copies were accepted (`ok: true`); all heads were `d030f03264fbb1d7ba3c376b43ea4cab6808205c95f4b71fc0857f94f2d38bee`.
2. Valid 818-record prefix was refused with `ledger_head_diverged`; prefix head was `9a17ab93163be940e84f03f8cacdce6c5fee822f720fbd5a276bc66ac1f919d9`. It was not accepted against the 822-record scratch ledger.
3. One-entry scratch fork was refused with `ledger_head_diverged`; fork head was `ed13f7e320632e1edbb786e7067a8c60a44910e27c7c852a8cb005f76c393400`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.07s`.

**T10 PASS at 822. E1 remains open: VPS read-back is stale at 818, so all four replicas are not byte-identical. Main chat must complete VM-side VPS re-sync and verify 822 bytes before E1 closes.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.

## Task summary

- Live head: 822 records / 275,492 bytes / SHA-256 `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2`; blob `9fdeee3dd4e89b170b5b945ef252b267ce64ebb7`; chain head `d030f03264fbb1d7ba3c376b43ea4cab6808205c95f4b71fc0857f94f2d38bee`.
- Live ledger and both Juno mirrors verify byte-identical at 822.
- VPS read-back source: one read-only `ssh vps` command. Result: 818 records / 274,144 bytes / SHA-256 `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2`; stale. VM-side sync to 822 is owed to main chat.
- GitHub blob SHA returned `9fdeee3dd4e89b170b5b945ef252b267ce64ebb7`; expected same. Main before `f5949e264116154714390d58b69997ed2e7a9c09`; after `b0fcfa265e040fd93b8fbc52bad7cde40bb43e17`. Fetch-back SHA-256 `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2`, 822 records.
- T10 passed: matching copies accepted; valid 818 prefix and one-entry fork refused with `ledger_head_diverged`; regression 1/1 passed.
- Receipt and map publication commits are recorded in the task output. Receipt/map target branch: `stream/2026-12-08-s2-e1-sync`.
- E1 is **not closed at 822**. The VPS is the open item. E1 closes only when all four replicas verify byte-identical.
