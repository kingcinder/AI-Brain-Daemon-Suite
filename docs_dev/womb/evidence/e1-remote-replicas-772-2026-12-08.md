# E1 remote replica resync and T10 rerun — 2026-12-08, 772 records

## Live measurement

Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`. Identity guard returned exactly `htch-runtime` with `ssh juno-admin hostname`.

| Records | Bytes | SHA-256 | Chain head |
| ---: | ---: | --- | --- |
| 772 | 256,295 | `e442918db1cd25c7d4a433a1efdccedb0b2d213aae3349fb0f46235901e073c1` | `1fdfd4eef764af0add128fd0e11ac64300797f9a8728e6aaf6df6dde7eb7c873` |

The live source was measured before synchronization and again afterward. Both readings matched exactly. No write targeted the live ledger.

## Replica synchronization

| Replica | Result |
| --- | --- |
| Juno off-machine `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 772 records; SHA-256 `e442918db1cd25c7d4a433a1efdccedb0b2d213aae3349fb0f46235901e073c1`; read-back matched |
| Juno versioned-remote `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 772 records; SHA-256 `e442918db1cd25c7d4a433a1efdccedb0b2d213aae3349fb0f46235901e073c1`; read-back matched |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | Updated commit `8545314fba98e483c86ce6ffd9678ca7534cf7a3`; blob `ce485bcb80abc6d41a4656ab4649b28227808d2a`; fetched file verified as 772 records / 256,295 bytes / SHA-256 `e442918db1cd25c7d4a433a1efdccedb0b2d213aae3349fb0f46235901e073c1` |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | Not synchronized. SCP returned `dest open "/home/ubuntu/womb-ledger/womb-ledger.jsonl": Permission denied`; `sudo -n install` returned `sudo: a password is required`; read-back returned `wc: /home/ubuntu/womb-ledger/womb-ledger.jsonl: Permission denied`. VPS is unverified and remains open. |

Main-chat verification found S106's original GitHub row was wrong: the recorded blob did not match the source bytes. This version corrects that row. After the table measurement, the VPS was synced from the VM side and read-back verified at 772 records / 256,295 bytes / SHA-256 `e442918db1cd25c7d4a433a1efdccedb0b2d213aae3349fb0f46235901e073c1`.

## T10 divergence-refusal rerun

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`, registry v2, SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. All controls used temporary scratch files only. The live ledger and production replicas stayed read-only during the drills.

1. Matching 772-record scratch replicas were accepted with no findings; head `1fdfd4eef764af0add128fd0e11ac64300797f9a8728e6aaf6df6dde7eb7c873`.
2. Valid 762-record prefix refused with `ledger_head_diverged`; prefix head `452510ac41c6766582bfe871d1e46c66155b6002341d9db876ba63cb86ec2c05`.
3. Valid one-entry scratch fork refused with `ledger_head_diverged`; fork head `4e1b58faac488889c265685731725c560e8d69abf8b3319f6a34399803ee0672`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.05s`.

**T10 PASS at the measured 772-record head. T10 is closed only at this measured head. E1 closes at 772 after all four replicas verify byte-identical.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.
