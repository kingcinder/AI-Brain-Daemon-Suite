# E1 remote replica re-sync and T10 re-run — 2026-12-09, 801 records

## Live measurement

Identity guard: `ssh juno-admin hostname` returned exactly `htch-runtime`. Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 801 | 268,041 | `1b64f7e95c5e907bb4bfa114912e2b51381cbda78065369d1f0195bda544f115` | `c6ac504453d52cbe6c03cd3ce3bcb1f14d9fd053` | `61bd10cee11100cf7e2aebe23523935c32b756414c82d00da852518d867916f3` |

The live head is 801. The four new records are routine daemon round `round_20261209T082909Z` (`barrier_probe`, `round_started`, `barrier_probe_stage`, `round_completed`), with conservation `OK`; they chain from the 797 head `62cbde092bb301ca3ad3acfd0454fc4100c4d0e561d23f53b40df30d8a74b35b`. No write targeted the live ledger.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Commit / source |
| --- | ---: | ---: | --- | --- | --- |
| Live `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` | 801 | 268,041 | `1b64f7e95c5e907bb4bfa114912e2b51381cbda78065369d1f0195bda544f115` | `c6ac504453d52cbe6c03cd3ce3bcb1f14d9fd053` | Read-only source |
| Juno off-machine `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 801 | 268,041 | `1b64f7e95c5e907bb4bfa114912e2b51381cbda78065369d1f0195bda544f115` | `c6ac504453d52cbe6c03cd3ce3bcb1f14d9fd053` | Re-copied from live; independently measured |
| Juno versioned-remote `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 801 | 268,041 | `1b64f7e95c5e907bb4bfa114912e2b51381cbda78065369d1f0195bda544f115` | `c6ac504453d52cbe6c03cd3ce3bcb1f14d9fd053` | Re-copied from live; independently measured |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 797 | 266,693 | `ed30c5a031323ea88deb4628d01b207a3fe09929eed22e1857690f9016548cf0` | Not measured | One read-only `ssh vps` read-back: `wc -l -c` and `sha256sum`; stale at 797 |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | 801 | 268,041 | `1b64f7e95c5e907bb4bfa114912e2b51381cbda78065369d1f0195bda544f115` | `c6ac504453d52cbe6c03cd3ce3bcb1f14d9fd053` | Commit `de2db7eac22f92eb190291764df86e27a4dc2aaf`; fetch-back from `main`, SHA-256 computed from fetched UTF-8 bytes |

The exact SFTP pull from the Juno off-machine mirror measured 801 records / 268,041 bytes, SHA-256 `1b64f7e95c5e907bb4bfa114912e2b51381cbda78065369d1f0195bda544f115`, Git blob `c6ac504453d52cbe6c03cd3ce3bcb1f14d9fd053`. The first UTF-8 `create_blob` attempt returned `f7981eee4a3b1c78a6d91c0f1b5b2c4eddf2b45b`, not expected; no commit was made from it. One alternate byte-exact read encoded the pulled file's raw bytes as base64; `create_blob` returned expected `c6ac504453d52cbe6c03cd3ce3bcb1f14d9fd053` before commit creation.

GitHub `kingcinder/womb-ledger:main` was freshly read at `99909871e479a6c47567ea305dc4eb17dd70e27f` (tree `74d1f2ce20963c6c9584482074e800db5938e5cc`). The matching blob was put in a tree based on that tree; commit `de2db7eac22f92eb190291764df86e27a4dc2aaf` was created with parent `99909871e479a6c47567ea305dc4eb17dd70e27f`. `main` moved with `expected_sha=99909871e479a6c47567ea305dc4eb17dd70e27f`, `force=false`. Fetch-back returned blob `c6ac504453d52cbe6c03cd3ce3bcb1f14d9fd053`, 268,041 bytes, 801 records, SHA-256 `1b64f7e95c5e907bb4bfa114912e2b51381cbda78065369d1f0195bda544f115`.

The VPS read-back is stale at 797. The VM-side VPS re-sync to 801 is owed to main chat. No VPS write was attempted. E1 remains open until VPS verifies byte-identical at 801.

## T10 divergence-refusal re-run

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. All drills used scratch files under `%TEMP%/womb-t10-801-*`; live ledger and replicas remained read-only.

1. Matching scratch copies were accepted (`ok: true`); all three heads matched `61bd10cee11100cf7e2aebe23523935c32b756414c82d00da852518d867916f3`.
2. Valid 797-record prefix was refused with `ledger_head_diverged`.
3. Valid one-entry fork from that prefix was refused with `ledger_head_diverged`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.06s`.

**T10 PASS at 801. E1 does not close at 801: VPS remains at 797, so all four replicas are not byte-identical.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.
