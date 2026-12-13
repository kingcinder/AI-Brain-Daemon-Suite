# E1 remote replica re-sync and T10 re-run — 2026-12-09, 826 records

## Live measurement

Identity guard: `ssh juno-admin hostname` returned exactly `htch-runtime` before the Juno reads and writes. Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`. The live head was still exactly 826, so the S71 stop threshold was not crossed. No live-ledger write occurred.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 826 | 276,840 | `def5ab04addbb70ee8f99df229f2dd5b7b04551fac2ff2732776841139455189` | `2c9d2d520a02cf92fe83583fb51b80d2e4bbff92` | `8a6797763d6fc7c73bdbdcb3fe1a737b99b5382ae50aaf26a9173364da261a91` |

The four records after the 822 head are routine daemon round `round_20261209T143952Z`: `barrier_probe`, `round_started`, `barrier_probe_stage`, and `round_completed`, with conservation `OK`. They chain from 822 head `d030f03264fbb1d7ba3c376b43ea4cab6808205c95f4b71fc0857f94f2d38bee`. No admission occurred.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Verification source / state |
| --- | ---: | ---: | --- | --- | --- |
| Live `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` | 826 | 276,840 | `def5ab04addbb70ee8f99df229f2dd5b7b04551fac2ff2732776841139455189` | `2c9d2d520a02cf92fe83583fb51b80d2e4bbff92` | Read-only SSH measurement after identity guard; source remains unchanged. |
| Juno off-machine mirror `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 826 | 276,840 | `def5ab04addbb70ee8f99df229f2dd5b7b04551fac2ff2732776841139455189` | `2c9d2d520a02cf92fe83583fb51b80d2e4bbff92` | Re-copied from live bytes; independently measured over guarded SSH. |
| Juno versioned-remote mirror `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 826 | 276,840 | `def5ab04addbb70ee8f99df229f2dd5b7b04551fac2ff2732776841139455189` | `2c9d2d520a02cf92fe83583fb51b80d2e4bbff92` | Re-copied from live bytes; independently measured over guarded SSH. |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 822 | 275,492 | `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2` | Not measured | One read-only `ssh vps` `wc -lc` and `sha256sum` read-back, after `ssh juno-admin hostname` returned `htch-runtime`. Still at 822. VM-side re-sync to 826 is owed to main chat. No VPS write attempted. |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | 826 | 276,840 | `def5ab04addbb70ee8f99df229f2dd5b7b04551fac2ff2732776841139455189` | `2c9d2d520a02cf92fe83583fb51b80d2e4bbff92` | Fetched back from fresh `main`; downloaded base64 bytes independently measured. |

The Juno off-machine mirror was pulled to `womb-ledger-826-pulled.jsonl` by SFTP (`scp -s juno-admin`) after the identity guard. Pulled bytes measured 276,840 bytes, SHA-256 `def5ab04addbb70ee8f99df229f2dd5b7b04551fac2ff2732776841139455189`, and Git blob `2c9d2d520a02cf92fe83583fb51b80d2e4bbff92`. GitHub `create_blob` returned `2c9d2d520a02cf92fe83583fb51b80d2e4bbff92`, matching the expected blob before commit creation.

GitHub `kingcinder/womb-ledger:main` fresh head before sync was `b0fcfa265e040fd93b8fbc52bad7cde40bb43e17`. Commit `b67dafb955ef55ab5463efe3120782c099127463` used that fresh head as parent; ref update used the fresh expected head and `force=false`. Fetch-back from `main` measured 276,840 bytes, SHA-256 `def5ab04addbb70ee8f99df229f2dd5b7b04551fac2ff2732776841139455189`, 826 LF records, and blob `2c9d2d520a02cf92fe83583fb51b80d2e4bbff92`.

## T10 divergence-refusal re-run

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Drills used local scratch files under `%TEMP%/womb-t10-826-s122-*`; live ledger and replicas remained read-only.

1. Matching 826-record scratch copies were accepted (`ok: true`); all heads were `8a6797763d6fc7c73bdbdcb3fe1a737b99b5382ae50aaf26a9173364da261a91`.
2. Valid 822-record prefix was refused with `ledger_head_diverged`; prefix head was `d030f03264fbb1d7ba3c376b43ea4cab6808205c95f4b71fc0857f94f2d38bee`. It was not accepted against the 826-record scratch ledger.
3. One-entry scratch fork was refused with `ledger_head_diverged`; fork head was `b84570df59666ceec9de91b738b7502731d6adef81871e20b7e0732ce4d54990`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.09s`.

**T10 PASS at 826. E1 remains open: VPS read-back is still at 822, so the four remote replicas are not byte-identical. Main chat must complete VM-side VPS re-sync to 826 and verify its SHA-256 before E1 closes.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.

## Task summary

- Live head: 826 records / 276,840 bytes / SHA-256 `def5ab04addbb70ee8f99df229f2dd5b7b04551fac2ff2732776841139455189`; blob `2c9d2d520a02cf92fe83583fb51b80d2e4bbff92`; chain head `8a6797763d6fc7c73bdbdcb3fe1a737b99b5382ae50aaf26a9173364da261a91`.
- Live ledger and both Juno mirrors verify byte-identical at 826.
- VPS source: one read-only `ssh vps` read-back after identity guard. Result: 822 records / 275,492 bytes / SHA-256 `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2`; VM-side sync to 826 is owed to main chat. No codypc-side VPS write attempted.
- GitHub blob SHA returned `2c9d2d520a02cf92fe83583fb51b80d2e4bbff92`; expected same. `main` before `b0fcfa265e040fd93b8fbc52bad7cde40bb43e17`; after `b67dafb955ef55ab5463efe3120782c099127463`. Fetch-back SHA-256 `def5ab04addbb70ee8f99df229f2dd5b7b04551fac2ff2732776841139455189`, 826 records.
- T10 passed: matching copies accepted; valid 822 prefix and one-entry fork refused with `ledger_head_diverged`; regression 1/1 passed.
- Receipt and map are published to `stream/2026-12-08-s2-e1-sync`; publication commit SHAs are recorded in the task output.
- E1 is **not closed at 826**. VPS remains the open item. E1 closes only when all four remote replicas verify byte-identical.
