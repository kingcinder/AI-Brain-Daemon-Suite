# E1 remote replica re-sync and T10 re-run — 2026-12-09, 830 records

## Live measurement

Identity guard: `ssh juno-admin hostname` returned exactly `htch-runtime` before every Juno connection. Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`. The live head was exactly 830, so the S71 stop threshold was not crossed. No live-ledger write occurred.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 830 | 278,188 | `e67b795af91247c34ed112e278dd6843994078040fb184798d1db060bc4bc989` | `a2d168689b56aaaab465a48391a3e5ff510c56cd` | `f75ec22d8d4fc02de4755fc1e555ee4818c1674f47aa9bc6dd03474248b69fd4` |

The four records after the 826 head are routine daemon round `round_20261209T152915Z`: `barrier_probe`, `round_started`, `barrier_probe_stage`, and `round_completed`, with conservation `OK`. They chain from 826 head `8a6797763d6fc7c73bdbdcb3fe1a737b99b5382ae50aaf26a9173364da261a91`. No admission occurred.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Verification source / state |
| --- | ---: | ---: | --- | --- | --- |
| Live `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` | 830 | 278,188 | `e67b795af91247c34ed112e278dd6843994078040fb184798d1db060bc4bc989` | `a2d168689b56aaaab465a48391a3e5ff510c56cd` | Read-only SSH measurement after exact hostname guard. |
| Juno off-machine mirror `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 830 | 278,188 | `e67b795af91247c34ed112e278dd6843994078040fb184798d1db060bc4bc989` | `a2d168689b56aaaab465a48391a3e5ff510c56cd` | Re-copied from live ledger bytes; independently measured over guarded SSH. |
| Juno versioned-remote mirror `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 830 | 278,188 | `e67b795af91247c34ed112e278dd6843994078040fb184798d1db060bc4bc989` | `a2d168689b56aaaab465a48391a3e5ff510c56cd` | Re-copied from live ledger bytes; independently measured over guarded SSH. |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 822 | 275,492 | `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2` | Not measured | One read-only `ssh vps` `wc -lc` and `sha256sum` read-back after a fresh exact Juno hostname guard. VPS remains at 822; VM-side re-sync to 830 is owed to main chat. No codypc-side VPS write attempted. |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | 830 | 278,188 | `e67b795af91247c34ed112e278dd6843994078040fb184798d1db060bc4bc989` | `a2d168689b56aaaab465a48391a3e5ff510c56cd` | Fetched back from `main` as base64; decoded-byte SHA-256, byte count, and record count verified. |

The Juno off-machine mirror was pulled by `scp -s juno-admin` to `womb-ledger-830-pulled.jsonl`. Pulled bytes measured 278,188 bytes, SHA-256 `e67b795af91247c34ed112e278dd6843994078040fb184798d1db060bc4bc989`, and Git blob `a2d168689b56aaaab465a48391a3e5ff510c56cd`. GitHub `create_blob` returned `a2d168689b56aaaab465a48391a3e5ff510c56cd`, matching the expected blob before commit creation.

GitHub `kingcinder/womb-ledger:main` fresh head before sync was `b67dafb955ef55ab5463efe3120782c099127463`. Commit `a091edb38ac2602d5516bfcc678212600d1ec132` used that fresh head as parent; ref update used the fresh expected head and `force=false`. Fetch-back from `main` measured 278,188 bytes, SHA-256 `e67b795af91247c34ed112e278dd6843994078040fb184798d1db060bc4bc989`, 830 LF records, and blob `a2d168689b56aaaab465a48391a3e5ff510c56cd`.

## T10 divergence-refusal re-run

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Drills used scratch files under `%TEMP%/womb-t10-830-s124-*`; live ledger and replicas remained read-only.

1. Matching 830-record scratch copies were accepted (`ok: true`); all heads were `f75ec22d8d4fc02de4755fc1e555ee4818c1674f47aa9bc6dd03474248b69fd4`.
2. Valid 826-record prefix was refused with `ledger_head_diverged`; prefix head was `8a6797763d6fc7c73bdbdcb3fe1a737b99b5382ae50aaf26a9173364da261a91`. It was not accepted against the 830-record scratch ledger.
3. One-entry scratch fork was refused with `ledger_head_diverged`; fork head was `3e304ea21e560e36c40567082f12304a437b2877786e3c89e7cd5594a9dd3f08`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.09s`.

**T10 PASS at 830. E1 remains open: VPS read-back is still at 822, so all four remote replicas are not byte-identical. VM-side VPS re-sync to 830 and SHA-256 verification are owed to main chat. E1 closes at 830 only after all four replicas verify byte-identical.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.

## Task summary

- Live head: 830 records / 278,188 bytes / SHA-256 `e67b795af91247c34ed112e278dd6843994078040fb184798d1db060bc4bc989`; blob `a2d168689b56aaaab465a48391a3e5ff510c56cd`; chain head `f75ec22d8d4fc02de4755fc1e555ee4818c1674f47aa9bc6dd03474248b69fd4`.
- Live ledger and both Juno mirrors verify byte-identical at 830.
- VPS source: one read-only `ssh vps` read-back after identity guard. Result: 822 records / 275,492 bytes / SHA-256 `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2`; VM-side sync to 830 is owed to main chat. No codypc-side VPS write attempted.
- GitHub blob SHA returned `a2d168689b56aaaab465a48391a3e5ff510c56cd`; expected same. `main` before `b67dafb955ef55ab5463efe3120782c099127463`; after `a091edb38ac2602d5516bfcc678212600d1ec132`. Fetch-back SHA-256 `e67b795af91247c34ed112e278dd6843994078040fb184798d1db060bc4bc989`, 830 records.
- T10 passed: matching copies accepted; valid 826 prefix and one-entry fork refused with `ledger_head_diverged`; regression passed 1/1.
- E1 is **not closed at 830**. VPS remains open. E1 closes only when all four remote replicas verify byte-identical.
