# E1 remote replica resync and T10 rerun — 2026-12-08, 783 records

## Live measurement

Identity guard: `ssh juno-admin hostname` returned exactly `htch-runtime` before Juno reads and writes. Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 783 | 261,237 | `2a30c0273b36cc2d04f9119ec8df2b27fa37729db3742c3a979c663617c9a84d` | `40fb2a9d0ea3ff773fbf7b190f123cb330edd453` | `a7522c4e335c1552b22abe47467ca8a8e605cde2df820ae9aa643c61f3c5b032` |

The measured live head matched the required 783-record target. No write targeted the live ledger.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Commit |
| --- | ---: | ---: | --- | --- | --- |
| Juno off-machine `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 783 | 261,237 | `2a30c0273b36cc2d04f9119ec8df2b27fa37729db3742c3a979c663617c9a84d` | `40fb2a9d0ea3ff773fbf7b190f123cb330edd453` | N/A; file replica |
| Juno versioned-remote `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 783 | 261,237 | `2a30c0273b36cc2d04f9119ec8df2b27fa37729db3742c3a979c663617c9a84d` | `40fb2a9d0ea3ff773fbf7b190f123cb330edd453` | N/A; file replica |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` read-only read-back | 783 | 261,237 | `2a30c0273b36cc2d04f9119ec8df2b27fa37729db3742c3a979c663617c9a84d` | `40fb2a9d0ea3ff773fbf7b190f123cb330edd453` | N/A; file replica; no write attempted |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` fetch-back | 783 | 261,237 | `2a30c0273b36cc2d04f9119ec8df2b27fa37729db3742c3a979c663617c9a84d` | `40fb2a9d0ea3ff773fbf7b190f123cb330edd453` | `bcb3c98b72ba608bf7e07da0755b43d0e6271198` |

Both Juno mirrors were copied from live bytes and re-read. The VPS was read-only and already matched; it was not synchronized from codypc. The exact SFTP-pulled Juno mirror measured 261,237 bytes, 783 records, SHA-256 `2a30c0273b36cc2d04f9119ec8df2b27fa37729db3742c3a979c663617c9a84d`, and Git blob `40fb2a9d0ea3ff773fbf7b190f123cb330edd453`.

GitHub `kingcinder/womb-ledger` `main` before update: `8545314fba98e483c86ce6ffd9678ca7534cf7a3`. Created tree `42f87af4b50b4a4a8d47ad400e4f138ac2d7ae5e` and commit `bcb3c98b72ba608bf7e07da0755b43d0e6271198`; updated `main` with expected old head and `force=false`. The created blob SHA `40fb2a9d0ea3ff773fbf7b190f123cb330edd453` matched expected `40fb2a9d0ea3ff773fbf7b190f123cb330edd453` before commit creation. Fetch-back from `main` was decoded to bytes locally; PowerShell SHA-256 verified `2a30c0273b36cc2d04f9119ec8df2b27fa37729db3742c3a979c663617c9a84d`, 261,237 bytes, 783 records, and Git blob `40fb2a9d0ea3ff773fbf7b190f123cb330edd453`.

## T10 divergence-refusal rerun

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Drills used scratch files under `%TEMP%/womb-t10-783-20261208`; live ledger and replicas remained read-only.

1. Matching scratch copies of the measured ledger were accepted with `ok: true` and no findings. All three heads matched `a7522c4e335c1552b22abe47467ca8a8e605cde2df820ae9aa643c61f3c5b032`.
2. The valid 772-record prefix was refused with `ledger_head_diverged`; prefix head `1fdfd4eef764af0add128fd0e11ac64300797f9a8728e6aaf6df6dde7eb7c873`.
3. The valid one-entry scratch fork was refused with `ledger_head_diverged`; fork head `dad59a6598ca779a5ebec3ba10d2da6bbd5b446bbb53d067e887c206c23c5fde`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.05s`.

**T10 PASS at the measured 783-record head. E1 closes at 783 because all four replicas verify byte-identical.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.