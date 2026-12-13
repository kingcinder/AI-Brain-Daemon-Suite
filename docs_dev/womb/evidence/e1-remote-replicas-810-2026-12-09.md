# E1 remote replica re-sync and T10 re-run — 2026-12-09, 810 records

## Live measurement

Identity guard: `ssh juno-admin hostname` returned exactly `htch-runtime`. Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 810 | 271,448 | `f815c63a7440b151a89ea5ec845e9969a1725d826d28798e9e6d917673c0d3d1` | `7bd11c5e1aad8ea19e9318dacd5d3a30b753f510` | `9b009ba59b9162d29ebd432c91c1dc33078ce0e31b6320d840aca0ebb79c6f36` |

The 810-record head matched the expected S116 superseding target. It chains from the 805-record head `03bd76887a97385bff5880bf7bc4c2761d2f67f892edaa5d1bef6dc3927236d7`; this is routine daemon round activity, with no new admission. The live ledger was never written.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Commit / source |
| --- | ---: | ---: | --- | --- | --- |
| Live `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` | 810 | 271,448 | `f815c63a7440b151a89ea5ec845e9969a1725d826d28798e9e6d917673c0d3d1` | `7bd11c5e1aad8ea19e9318dacd5d3a30b753f510` | Read-only source; measured over SSH after identity guard |
| Juno off-machine `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 810 | 271,448 | `f815c63a7440b151a89ea5ec845e9969a1725d826d28798e9e6d917673c0d3d1` | `7bd11c5e1aad8ea19e9318dacd5d3a30b753f510` | Re-copied from live; independently measured over SSH |
| Juno versioned-remote `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 810 | 271,448 | `f815c63a7440b151a89ea5ec845e9969a1725d826d28798e9e6d917673c0d3d1` | `7bd11c5e1aad8ea19e9318dacd5d3a30b753f510` | Re-copied from live; independently measured over SSH |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 801 | 268,041 | `1b64f7e95c5e907bb4bfa114912e2b51381cbda78065369d1f0195bda544f115` | Not measured | One read-only `ssh vps` check using `wc -l -c` and `sha256sum`; stale. VM-side re-sync and verification are owed to main chat. No write attempted. |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | 810 | 271,448 | `f815c63a7440b151a89ea5ec845e9969a1725d826d28798e9e6d917673c0d3d1` | `7bd11c5e1aad8ea19e9318dacd5d3a30b753f510` | Fetch-back from `main`; SHA-256 computed from fetched base64-decoded bytes; commit `67531f067381c8e2635e91cbcb65e97e1187d3d6` |

The exact SFTP pull from the Juno off-machine mirror measured 810 records / 271,448 bytes, SHA-256 `f815c63a7440b151a89ea5ec845e9969a1725d826d28798e9e6d917673c0d3d1`, and Git blob `7bd11c5e1aad8ea19e9318dacd5d3a30b753f510`. The GitHub `create_blob` operation read the pulled file's full bytes via base64; it returned `7bd11c5e1aad8ea19e9318dacd5d3a30b753f510`, matching the expected blob before commit creation.

GitHub `kingcinder/womb-ledger:main` was freshly read at `de2db7eac22f92eb190291764df86e27a4dc2aaf` (tree `f68f86acb69acf75541dee06bd7d31405b41fbe9`). The matching blob was put in a tree based on that tree; commit `67531f067381c8e2635e91cbcb65e97e1187d3d6` was created with parent `de2db7eac22f92eb190291764df86e27a4dc2aaf`. `main` moved with `expected_sha=de2db7eac22f92eb190291764df86e27a4dc2aaf`, `force=false`. Fetch-back returned blob `7bd11c5e1aad8ea19e9318dacd5d3a30b753f510`, 271,448 bytes, 810 LF records, SHA-256 `f815c63a7440b151a89ea5ec845e9969a1725d826d28798e9e6d917673c0d3d1`.

The VPS is still stale at 801. The VM-side VPS re-sync to 810 is owed to main chat. E1 remains open until all four replicas verify byte-identical at 810.

## T10 divergence-refusal re-run

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. All drills used scratch files under `%TEMP%/womb-t10-810-s117`; live ledger and replicas remained read-only.

1. Matching scratch copies were accepted (`ok: true`); local, off-machine, and versioned-remote heads all matched `9b009ba59b9162d29ebd432c91c1dc33078ce0e31b6320d840aca0ebb79c6f36`.
2. Valid 805-record prefix was refused with `ledger_head_diverged`; its head was `03bd76887a97385bff5880bf7bc4c2761d2f67f892edaa5d1bef6dc3927236d7`.
3. Valid one-entry fork was refused with `ledger_head_diverged`; fork head was `876979c1c3fc6b41f9220388574b48ab9f710df2ae68efa2bbfdb922f3208650`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.07s`.

**T10 PASS at 810. E1 does not close at 810: VPS remains stale at 801, so all four replicas are not byte-identical.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.
