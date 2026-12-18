# E1 remote replica resync and T10 rerun — 2026-12-08, 793 records

## Live measurement

Identity guard: `ssh atlas-admin hostname` returned exactly `htch-runtime` before each Atlas SSH connection. Read-only source: `/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl`.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 793 | 265,345 | `b3691ece3581ea8b156b5cb8b5cce1e8f5f25b8786c8b492bb9e1f4ffcc3d89b` | `eadd0f280e9828a4dba6f2ef30862489845d4612` | `d727d7fb84c7598001ac280cdb20f1500f056cfc5aa1b0516560003c3a2c35ae` |

The head did not move past the requested 793 records. The five new entries since the 788 receipt are routine daemon round `round_20261209T062929Z`: barrier probe leaked 0, consolidation cycle, and round completion with conservation OK, 1 still in gestation, 0 born. No write targeted the live ledger.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Commit |
| --- | ---: | ---: | --- | --- | --- |
| Atlas off-machine `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 793 | 265,345 | `b3691ece3581ea8b156b5cb8b5cce1e8f5f25b8786c8b492bb9e1f4ffcc3d89b` | `eadd0f280e9828a4dba6f2ef30862489845d4612` | N/A; file replica |
| Atlas versioned-remote `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 793 | 265,345 | `b3691ece3581ea8b156b5cb8b5cce1e8f5f25b8786c8b492bb9e1f4ffcc3d89b` | `eadd0f280e9828a4dba6f2ef30862489845d4612` | N/A; file replica |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` read-only read-back | 793 | 265,345 | `b3691ece3581ea8b156b5cb8b5cce1e8f5f25b8786c8b492bb9e1f4ffcc3d89b` | `eadd0f280e9828a4dba6f2ef30862489845d4612` | N/A; file replica; no write attempted |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` fetch-back | 793 | 265,345 | `b3691ece3581ea8b156b5cb8b5cce1e8f5f25b8786c8b492bb9e1f4ffcc3d89b` | `eadd0f280e9828a4dba6f2ef30862489845d4612` | `1ad626b024760fe0b30f322926a12252ee58f36c` |

Both Atlas mirrors were copied from the live file bytes and re-read. The VPS read-back already matched; no VPS write was attempted. The off-machine mirror was pulled to codypc over the SSH hub's SFTP transport. Pulled bytes verified at 793 records / 265,345 bytes, SHA-256 `b3691ece3581ea8b156b5cb8b5cce1e8f5f25b8786c8b492bb9e1f4ffcc3d89b`, Git blob `eadd0f280e9828a4dba6f2ef30862489845d4612`.

GitHub `kingcinder/womb-ledger` `main` before update: `e643bcfbfa4659a6c93beee83ce2f620d8a56f3b`. The create-blob response was `eadd0f280e9828a4dba6f2ef30862489845d4612`, matching the expected blob before commit creation. Tree: `ae666826396fdb6f9d8eb893b294abd4f7838c3a`; commit: `1ad626b024760fe0b30f322926a12252ee58f36c`; `main` updated with expected old head and `force=false`. Fetch-back from `main` decoded to 265,345 bytes and verified SHA-256 `b3691ece3581ea8b156b5cb8b5cce1e8f5f25b8786c8b492bb9e1f4ffcc3d89b`, 793 records, Git blob `eadd0f280e9828a4dba6f2ef30862489845d4612`.

## T10 divergence-refusal rerun

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Drills used scratch files under `%TEMP%/womb-t10-793-*`; live ledger and replicas remained read-only.

1. Matching scratch copies of the measured ledger were accepted with `ok: true` and no findings. All three heads matched `d727d7fb84c7598001ac280cdb20f1500f056cfc5aa1b0516560003c3a2c35ae`.
2. The valid 788-record prefix was refused with `ledger_head_diverged`; prefix head `b863591ca1fdb74ffed579210a891baa6457e5877f6ca20046687e4a673e3ae3`.
3. A valid 793-record one-entry fork from the 792-record prefix was refused with `ledger_head_diverged`; fork head `d42d87ea12b4cc4335dcd271e56242e9a7a86ae9d45f6f0e65ccc317b3475178`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.05s`.

**T10 PASS at the measured 793-record head. E1 closes at 793 because all four replicas verify byte-identical.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.

