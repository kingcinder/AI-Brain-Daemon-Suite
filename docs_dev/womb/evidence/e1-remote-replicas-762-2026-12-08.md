# E1 remote replica resync and T10 rerun — 2026-12-08, 762 records

## Live measurement and stop rule

Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`, accessed through `ssh juno-admin`. Each SSH connection began with `ssh juno-admin hostname`; exact output was `htch-runtime`.

| Records | Bytes | SHA-256 | mtime (UTC) | Head entry hash |
| ---: | ---: | --- | --- | --- |
| 762 | 252,094 | `146e1dff7203a3a747bdd9f4c6402e40520a468235503e33f613f39f16075a68` | `2026-12-09T00:29:47.977960166Z` | `452510ac41c6766582bfe871d1e46c66155b6002341d9db876ba63cb86ec2c05` |

The remeasurement immediately before the Juno replica writes matched the first count, byte size, and SHA-256. A final re-read after replica synchronization and before receipt writing also matched. No live-ledger writes occurred.

## Replica resync and fetch-back

| Replica | Path/ref | Result |
| --- | --- | --- |
| Juno off-machine | `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 762 records / 252,094 bytes / SHA-256 `146e1dff7203a3a747bdd9f4c6402e40520a468235503e33f613f39f16075a68`; source copied after a same-head guard and re-read hash matched |
| Juno versioned-remote | `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 762 records / 252,094 bytes / SHA-256 `146e1dff7203a3a747bdd9f4c6402e40520a468235503e33f613f39f16075a68`; source copied after a same-head guard and re-read hash matched |
| VPS | `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 762 records / 252,094 bytes / SHA-256 `146e1dff7203a3a747bdd9f4c6402e40520a468235503e33f613f39f16075a68`; fetched-back `wc` and SHA-256 match |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | branch `main` | 762 LF records / 252,094 bytes / SHA-256 `146e1dff7203a3a747bdd9f4c6402e40520a468235503e33f613f39f16075a68`; branch-ref fetch-back returned the newly created blob `07b6be372ee2fd29aa5acc9e3537b943f4ae3968`, identical to the blob created from the staged source bytes |

The GitHub branch lookup found `main` at `0d7dcd6c2a1684e991cecb7f70f1791350c8d266`; its commit object supplied base tree `a597ddab4e60fb217fc3434cc4d19fca4a32bef6`. Created replacement blob `07b6be372ee2fd29aa5acc9e3537b943f4ae3968`, tree `9e6275a90528904fb8838e4645d67fad34f6b115`, and commit `80aab8a7ecccef9a3312e14abff74d15a075a47f`. Updated `main` with `expected_sha=0d7dcd6c2a1684e991cecb7f70f1791350c8d266` and `force=false`; MCP returned success. Fetch-back by branch ref returned the same blob SHA. The source bytes for that blob were staged from the guarded live path and measured at the tabled SHA-256.

During VPS transfer, an initial SSH command opened the replica path with `cat > ...` but supplied no input; the session was stopped. The replica was then replaced from the staged live bytes and read back at the exact measured count, byte size, and SHA-256 above.

## T10 divergence-refusal rerun

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`, with registry v2, SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. All drill files were under `%TEMP%/womb-t10-762-20261208`; live ledger and replicas were read-only.

1. **Matching scratch replicas accepted.** Local, off-machine, and versioned-remote scratch copies each contained the measured 762-record ledger. Reconciler returned `ok: true`, no findings, and head `452510ac41c6766582bfe871d1e46c66155b6002341d9db876ba63cb86ec2c05` for all three.
2. **Valid 741-record prefix refused.** The first 741 LF records formed a valid 741-record chain with head `bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63`; reconciliation returned `ok: false`, reason `ledger_head_diverged`.
3. **Valid one-entry fork refused.** Restored the scratch replica from the 762-record bytes, then appended only `{"action":"t10_scratch_divergence_control"}`. The valid 763-record scratch chain had head `85c5ca8884948e15825d2b8c091fb1822e21caa941ee59b434a964e225192587`; reconciliation returned `ok: false`, reason `ledger_head_diverged`.
4. **Regression:** `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.06s`.

**T10 PASS at the measured 762-record head. E1 and T10 are closed only at this measured head.** Later ledger movement requires a new measurement, resync, and T10 run. No scoring, training, checkpoint, tier/diet decision, signing, or birth step ran.
