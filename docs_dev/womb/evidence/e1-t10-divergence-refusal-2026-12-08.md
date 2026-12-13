# E1/T10 divergence-refusal acceptance — 2026-12-08

## Code-defined controls

`skills/womb-memory/scripts/womb_ledger.py::reconcile` reads the local chain and both paper replicas, then returns `ok: false` with a finding when a replica head differs. A valid differing chain yields `reason: ledger_head_diverged`; invalid or missing replica data yields `paper_verification_failed`.

The acceptance map names `test_womb_reconcile.py`, but that file defines only `test_freeze_hash_is_the_shared_readiness_scheme`, `test_corpus_jsonl_only_mutation_breaks_freeze`, and `test_probe_stage_runs_before_readiness_pass`; it has no ledger-reconciliation control. The existing ledger regression is `skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence`. It seeds a historical local record, appends a chained event, copies it to both replicas, asserts matching reconciliation returns `ok`, appends one valid event to the scratch `off_machine` copy, asserts `ledger_head_diverged`, verifies the divergent scratch bytes remain unchanged by reconciliation, then tampers with the local record and asserts `womb_ledger.read` raises `ledger_chain_broken`.

## Fresh live reference and scratch setup

Read-only `ssh juno` measurement of `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` returned 724 non-empty records, 236,627 bytes, and SHA-256 `3970e43237fde34419fa59d118b2e82742a1d72615eeaaf32636be4328b3a7ea`. `sha256sum` and `wc -lc` independently reported the same values. The final chain head was `555b69a68559242da9aaf848141bc3331fb0acb99fbb70d0264c9a6819060978`.

Fetched the live file over read-only SSH as base64 into a temporary directory under `%TEMP%`. The decoded scratch copy independently measured 724 records, 236,627 bytes, and the same SHA-256. All reconciler inputs and mutations below were confined to this temporary directory. The live ledger and live replicas remained read-only.

## Results

1. **Matching replicas accepted.** Copied the current scratch ledger to scratch local, `off_machine`, and `versioned_remote` locations and copied the local bar registry to each scratch replica. `womb_ledger.reconcile` returned `ok: true`, `findings: []`; all three observed heads were `555b69a68559242da9aaf848141bc3331fb0acb99fbb70d0264c9a6819060978`.
2. **Stale copy refused.** Replaced only the scratch `off_machine` ledger with the first 235,279 bytes of current live, the exact S10 720-record prefix. Prefix SHA-256 was `1415f8d311232bbb72fcc79505ff3896bbb25c8310d2def34edbfad93f79c81a`; it remained a valid chained ledger. Reconciliation returned `ok: false`, finding `location: off_machine`, `reason: ledger_head_diverged`, observed head `c09683417e7a641c838cfb292f5aa1fe59cd9362912a7dc19e40f4e0c4f6dc94`, local head `555b69a68559242da9aaf848141bc3331fb0acb99fbb70d0264c9a6819060978`.
3. **Valid one-entry divergence refused.** Restored the scratch `off_machine` ledger to current bytes, then called `womb_ledger.append` on that scratch file with `{"action":"t10_scratch_divergence_control"}`. `womb_ledger.read(..., require_chain=True)` accepted the resulting fork as valid. Reconciliation returned `ok: false`, finding `location: off_machine`, `reason: ledger_head_diverged`, observed fork head `10f11dc6c3fd5a40d98cc3b6a73886a0824022d8551dab1ef8e68aad6354dde3`, local head `555b69a68559242da9aaf848141bc3331fb0acb99fbb70d0264c9a6819060978`.

Ran the existing ledger regression directly: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — **1 passed in 0.12s**.

## Acceptance

**T10 PASS for chain, matching-replica acceptance, stale-copy refusal, and valid one-entry divergence refusal against the freshly measured 724-record live state.** No divergent write targeted the live ledger or any live replica. The acceptance-map test reference was corrected to the file and test that actually contain the reconciliation regression.
