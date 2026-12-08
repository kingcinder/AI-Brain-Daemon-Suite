# A5 runner survey — 2026-12-08

## Scope and ground truth

This is a repository checkout survey plus runner design record. Juno's 2026-12-08 live verification reports 20/20 organ suites defined at v1.0.0 with floors, evaluator `a5-verifier-independent`, zero measured scores, zero tier-eligible tokens, no evaluated checkpoint, and an unsigned DRAFT2 certificate. Those live definitions and instruments were not present in this worktree. No score, token, suite instance, floor value, checkpoint, or certificate evidence was created here.

## Existing code

- `skills/womb-memory/scripts/womb_alphabet.py` exposes `inspect()`, loads and pins tokenizer bytes, checks founding F0 structure, and validates certificate identity plus all per-organ measurements.
- `womb_alphabet.validate_certificate()` requires the DRAFT2-style `per_organ_measurements` map; each organ entry needs finite numeric `score`, nonblank `suite_version`, and SHA-256 `evidence_hash`. It also requires checkpoint/tokenizer/alphabet/flow-map identities, bar registry, verifier, and signature fields. It is a validator, not a scorer.
- `skills/womb-memory/scripts/a5_batch.py` replays 77 public flows and probes 20 organ modules. Its `held_out` scores remain null. It does not run sealed organ suites.
- `skills/womb-memory/scripts/certify.py` validates and emits womb birth/stillbirth certificates from gestation records. It is not A5 DRAFT2 tooling.
- `skills/womb-memory/tests/test_womb_alphabet.py` tests malformed certificate measurements. `test_a5_batch.py` tests public flow plumbing and null score reporting.
- `MOD-PROBE` has no reference in current tracked source or docs. The tracked A5 references found by the survey are the public batch runner, alphabet inspection/validator, and historical suite/certificate notes.
- Historical evidence says the downloaded package's `lineage-measurements.json` was an inventory, not scores. The latest repository availability receipt says the actual organ suite bundle, evaluated F0, and DRAFT2 certificate were absent from this checkout. This agrees with Juno's live report that measured evidence is empty.

## New runner and placement

Added `skills/womb-memory/scripts/a5_score.py`, beside `a5_batch.py` and `womb_alphabet.py`. Womb's scripts and focused tests live under `skills/womb-memory/`; this location reuses its tokenizer and model loaders without changing certificate validation or the live gate. It accepts only a pinned checkpoint, runtime-hashed tokenizer, strict suite JSON, and a tier-eligibility manifest that binds all three input hashes. Dry-run names every absent or invalid input. Any refusal happens before output writing. Successful output contains DRAFT2 `per_organ_measurements` entries and empty signature/verifier fields.

The runner's repo-local contract is `a5-suite-contract-v1.md`. It requires 20 unique organ suite entries. Each suite has an opaque owner-supplied version, floor, and nonempty prompt/expected-text cases; the metric is mean per-token log probability of expected text conditioned on prompt. The tier-eligibility manifest binds checkpoint, tokenizer, and suite bundle hashes and reports positive eligible training-token count; held-out cases are not treated as training-eligible. This contract defines tooling shape only; it does not instantiate suites or attest that Juno's external suite package uses this schema. Adaptation may be needed when that package is available.

Tests use clearly named synthetic fixtures inside `skills/womb-memory/tests/test_a5_score.py` only. They are not evidence and are not written to `docs_dev/womb/evidence/`.

## Verification

Focused command: `CUDA_VISIBLE_DEVICES= HIP_VISIBLE_DEVICES= python -m pytest skills/womb-memory/tests/test_a5_score.py -q` (PowerShell equivalent sets both variables to empty strings). Result recorded during this work: 5 passed. It exercises missing checkpoint refusal, non-finite/null score refusal, checkpoint hash mismatch, dry-run missing-input names, and unsigned output shape with synthetic test-only data. No production scoring or GPU work ran.

## Limits

The new runner cannot produce real A5 scores until a real evaluated checkpoint, pinned tokenizer, owner suite bundle matching the documented contract, and positive tier-eligibility manifest exist. The evaluator remains independent and must review/replay output. The runner does not sign or validate a complete A5 certificate and does not alter A5/A6 gates.

