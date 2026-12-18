# E1 remote replica resync and T10 rerun — 2026-12-08, 788 records

## Live measurement

Identity guard: `ssh atlas-admin hostname` returned exactly `htch-runtime` before the Atlas read and mirror writes. Read-only source: `/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl`.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 788 | 263,265 | `42e59c3039e95d8aab7256735f15863e5684baf6fd7e548d0622b6b85e9511b1` | `f524f2975d6f4bbe5e13208b1590e3a8ebcf6ba5` | `b863591ca1fdb74ffed579210a891baa6457e5877f6ca20046687e4a673e3ae3` |

The measured head matched the required 788-record target. No write targeted the live ledger. The five records after S108 were routine daemon round `round_20261209T052924Z`: `barrier_probe` leaked 0, `consolidation_cycle`, `round_completed` conservation OK, 1 still in gestation, 0 born.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Commit |
| --- | ---: | ---: | --- | --- | --- |
| Atlas off-machine `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 788 | 263,265 | `42e59c3039e95d8aab7256735f15863e5684baf6fd7e548d0622b6b85e9511b1` | `f524f2975d6f4bbe5e13208b1590e3a8ebcf6ba5` | N/A; file replica |
| Atlas versioned-remote `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 788 | 263,265 | `42e59c3039e95d8aab7256735f15863e5684baf6fd7e548d0622b6b85e9511b1` | `f524f2975d6f4bbe5e13208b1590e3a8ebcf6ba5` | N/A; file replica |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` read-only read-back | 788 | 263,265 | `42e59c3039e95d8aab7256735f15863e5684baf6fd7e548d0622b6b85e9511b1` | `f524f2975d6f4bbe5e13208b1590e3a8ebcf6ba5` | N/A; file replica; no write attempted |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` fetch-back | 788 | 263,265 | `42e59c3039e95d8aab7256735f15863e5684baf6fd7e548d0622b6b85e9511b1` | `f524f2975d6f4bbe5e13208b1590e3a8ebcf6ba5` | `e643bcfbfa4659a6c93beee83ce2f620d8a56f3b` |

Both Atlas mirrors were copied from the live file bytes and re-read. VPS read-back already matched; no VPS write was attempted. The off-machine Atlas mirror was pulled to codypc via SFTP. Pulled bytes verified at 263,265 bytes, 788 records, SHA-256 `42e59c3039e95d8aab7256735f15863e5684baf6fd7e548d0622b6b85e9511b1`, Git blob `f524f2975d6f4bbe5e13208b1590e3a8ebcf6ba5`.

GitHub `kingcinder/womb-ledger` `main` before update: `bcb3c98b72ba608bf7e07da0755b43d0e6271198`. The create-blob response was `f524f2975d6f4bbe5e13208b1590e3a8ebcf6ba5`, equal to the expected blob before commit creation. Created tree `0e0e625b2104862b044a39c2148cb89c79d12a88`; commit `e643bcfbfa4659a6c93beee83ce2f620d8a56f3b`; updated `main` with expected old head and `force=false`. Fetch-back from `main` was decoded to bytes and verified at SHA-256 `42e59c3039e95d8aab7256735f15863e5684baf6fd7e548d0622b6b85e9511b1`, 263,265 bytes, 788 records, Git blob `f524f2975d6f4bbe5e13208b1590e3a8ebcf6ba5`.

## T10 divergence-refusal rerun

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Drills used scratch files under `%TEMP%/womb-t10-788-20261208`; live ledger and replicas remained read-only.

1. Matching scratch copies of the measured ledger were accepted with `ok: true` and no findings. All three heads matched `b863591ca1fdb74ffed579210a891baa6457e5877f6ca20046687e4a673e3ae3`.
2. The valid 783-record prefix was refused with `ledger_head_diverged`; prefix head `a7522c4e335c1552b22abe47467ca8a8e605cde2df820ae9aa643c61f3c5b032`.
3. The valid one-entry scratch fork was refused with `ledger_head_diverged`; fork head `b3bd8cba3a5d623e53926cb130292a8f1f18ac2a854f590f878ebb41a11146ec`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.05s`.

**T10 PASS at the measured 788-record head. E1 closes at 788 because all four replicas verify byte-identical.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.

