# E1 remote replica resync and T10 rerun — 2026-12-08, 767 records

## Live measurement and stop rule

Read-only source: `/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl`. Every Atlas SSH connection began with an `htch-runtime` identity guard; `ssh atlas-admin hostname` returned exactly `htch-runtime`.

| Records | Bytes | SHA-256 | Chain head |
| ---: | ---: | --- | --- |
| 767 | 254,196 | `4c4486547bf8a20fd1bf862713313088b62e9eec6f7407d79c7c612e5bac0245` | `f4fb33190d67d54ccd6da83c8ab9cbb6e7c3eab25f0200760413d67bac09ada3` |

The live source was re-measured before replica writes and after synchronization. Both readings remained 767 records / 254,196 bytes / the same SHA-256. No live-ledger writes occurred.

## Replica resync and fetch-back

| Replica | Path/ref | Result |
| --- | --- | --- |
| Atlas off-machine | `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 767 records / 254,196 bytes / SHA-256 `4c4486547bf8a20fd1bf862713313088b62e9eec6f7407d79c7c612e5bac0245`; post-copy read-back matched |
| Atlas versioned-remote | `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 767 records / 254,196 bytes / SHA-256 `4c4486547bf8a20fd1bf862713313088b62e9eec6f7407d79c7c612e5bac0245`; post-copy read-back matched |
| VPS | `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 767 records / 254,196 bytes / SHA-256 `4c4486547bf8a20fd1bf862713313088b62e9eec6f7407d79c7c612e5bac0245`; fetched-back `wc` and SHA-256 matched |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | branch `main`, commit `8ad6ef5148745e43b4ec541b591e90feb7bf6e67` | 767 LF records / 254,196 bytes / SHA-256 `4c4486547bf8a20fd1bf862713313088b62e9eec6f7407d79c7c612e5bac0245`; branch-ref fetch-back returned blob `44154bfcfbd9c8a66411c0ccb463f3c21914a41e`, matching the created source blob |

GitHub `main` was freshly read at `80aab8a7ecccef9a3312e14abff74d15a075a47f`, the S99 head. Its commit object supplied base tree `9e6275a90528904fb8838e4645d67fad34f6b115`. Created source blob `44154bfcfbd9c8a66411c0ccb463f3c21914a41e`, tree `e776f4bf405e26343a4752926eca72610983db8a`, and commit `8ad6ef5148745e43b4ec541b591e90feb7bf6e67`. Updated `main` with `expected_sha=80aab8a7ecccef9a3312e14abff74d15a075a47f` and `force=false`; MCP returned success. Branch-ref fetch-back returned the same blob SHA.

## T10 divergence-refusal rerun

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`, registry v2, SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. All drills used scratch files under `%TEMP%/womb-t10-767-20261208`; live ledger and replicas stayed read-only.

1. **Matching scratch replicas accepted.** Local, off-machine, and versioned-remote copies each contained the measured ledger and registry. Reconciliation returned `ok: true`, no findings; all three observed ledger heads were `f4fb33190d67d54ccd6da83c8ab9cbb6e7c3eab25f0200760413d67bac09ada3`.
2. **Valid 762-record prefix refused.** The exact prior head prefix was a valid chained ledger with head `452510ac41c6766582bfe871d1e46c66155b6002341d9db876ba63cb86ec2c05`. Reconciliation returned `ok: false`, reason `ledger_head_diverged`.
3. **Valid one-entry fork refused.** Restored the scratch replica from the measured 767-record bytes, then appended only `{"action":"t10_scratch_divergence_control"}` via `womb_ledger.append`. The valid fork head was `7b92e42161e22a543803fdc28645af87d634f72990129f5a89cc54db0098c467`; reconciliation returned `ok: false`, reason `ledger_head_diverged`.
4. **Regression:** `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.06s`.

**T10 PASS at the measured 767-record head. E1 and T10 are closed only at this measured head.** Later ledger movement needs a new measurement, resync, and T10 run. No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.

