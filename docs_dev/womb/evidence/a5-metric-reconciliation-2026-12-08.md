# A5 metric reconciliation — 2026-12-08

## Decision

A5 now measures the owner-defined per-organ battery fraction:

`score = checks passed / checks in battery`.

Each check scores 1 only when its named instrument runs and its named bar is observed. Checks that cannot run score 0 and stay in the denominator. Organ floors remain the owner `f0_floor`. Scores are measurements only; they do not establish floor passage, review, or certification.

Evidence supports this decision:

- S34 receipt `a5-owner-cases-2026-12-08.md` was read in full. Its per-organ table shows no derivable prompt/expected cases. Its mismatch section establishes that owner battery fractions and per-token log-likelihood measure different quantities. No contradiction was found in the available receipt.
- The cited S23 `conformance-audit-2026-12-08.md` is not present in this checkout, so its text could not be independently reviewed here. The A5 divergence cited in the supplied context agrees with S34 and the earlier receipts.
- S30's prior suite bundle has 20 organs and empty `examples`. The S34 receipt records 20 owner instruments with 92 operational checks and zero prompt/expected fields.
- The owner source defines each score as the fraction of passed binary checks, retaining non-runnable checks in the denominator. Its separate sealed 10,214-item suite is a global mean-per-token log-likelihood instrument, not an organ battery.

Rejected alternative: retain likelihood scoring and ask the owner to author held-out text cases. Those cases would measure text likelihood, not operational check outcomes. A passing text-likelihood score could never establish an organ's defined battery fraction.

## Source verification and bundle

- Expected and previously authenticated owner source SHA-256: `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961` (66,007 bytes; source version `1.0.0`).
- Local convenience copy `C:/Users/cody/codex-launch/r2/organ-suites.json` independently hashes to that exact SHA-256 and parses as 20 organs / 92 checks. Mechanical comparison confirms the bundle's `checks` arrays are verbatim copies of the source; all check objects have exactly `id`, `instrument`, `bar`, `measures`, `status`.
- Fresh `ssh.exe -o BatchMode=yes -o ConnectTimeout=8 juno-admin` verification could not connect. Output: `channel 0: open failed: connect failed: Connection refused` and `stdio forwarding failed`. This is an access failure, not a hash mismatch. Prior authenticated receipt supports the same hash. This run records the limit and does not claim a fresh live read.
- New bundle: `a5-organ-suites-v2-2026-12-08.json`, schema 2, 20 suites, 92 verbatim checks, owner suite versions and floors. Shared `MOD-PROBE` IDs recur across organs by owner definition; IDs must be unique within each organ.

## Contract v2 and runner

New contract: `docs_dev/womb/a5-suite-contract-v2.md`. It supersedes v1 for scoring while leaving v1 untouched as the historical likelihood contract. V2 keeps the tier manifest fields and binds checkpoint, tokenizer, and exact suite bytes. Tokenizer hash remains a provenance binding because the evaluated checkpoint and eligibility authorization pin it; it is not used in the battery-fraction calculation. Output keeps DRAFT2 `per_organ_measurements` entries (`score`, `suite_version`, `evidence_hash`), adds embedded per-check evidence for replay, and leaves all signature/review fields null.

`skills/womb-memory/scripts/a5_score.py` now validates schema 2, rejects v1 scoring, verifies the checkpoint hash and known untrained seed, requires positive eligible-token count and all manifest bindings, computes binary-check fractions, and emits per-check bar/outcome evidence hashes. It runs MOD-PROBE against loaded checkpoint organ modules. Direct instrument data files can be observed without writes; owner-driver scripts requiring scratch fixtures are not executed by the generic scorer and are recorded as not run / outcome 0 until a safe owner driver is available. No real scoring was run in this stream.

## Reframed runner dry-run

Command:

```text
python skills/womb-memory/scripts/a5_score.py --contract-version 2 --checkpoint F0.pt --tokenizer 'C:/Users/cody/Documents/The Biometronic Harness/feedstock-staging/a5-production-tokenizer-2026-12-05/verified-run/founding-tokenizer.json' --organ-suites docs_dev/womb/evidence/a5-organ-suites-v2-2026-12-08.json --tier-eligibility tier-eligibility.json --output a5-scores.json --dry-run
```

Exit code: `2`.

Complete runner output, verbatim:

```text
checkpoint: missing file
tier_eligibility_manifest: missing file (0 tier-eligible tokens established)
checkpoint_sha256: missing or malformed expected hash
```

No score artifact was written. No real scoring was run.

## Per-organ status

All 20 remain unmeasured. No score of zero is assigned; no floor result is claimed.

| Organ | A5 status |
| --- | --- |
| acc-error-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| amygdala-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| anterior-cingulate-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| basal-ganglia-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| cerebellum-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| claustrum-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| executive-function | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| glymphatic-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| heartbeat-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| hippocampus-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| hypothalamus-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| immune-system-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| insula-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| prefrontal-cortex-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| self-mod-runner | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| social-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| thalamus-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| verification-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| vta-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |
| womb-memory | unmeasured — awaiting evaluated checkpoint and positive eligibility manifest |

## Exact remaining unblock list

1. An authorized process must produce and identify an evaluated F0 checkpoint. The staged untrained seed (`4df8d0db35c1373453a5b6b762b68fdc16a3f5a41d3618bf23bad8d1115d1fd1`) is explicitly rejected and must not be substituted.
2. Supply that checkpoint's SHA-256 on the CLI.
3. An authoritative tier-eligibility manifest must establish a positive count and bind the exact checkpoint, tokenizer, and v2 suite bytes. Current established volume is 0; no manifest exists.
4. Provide safe owner drivers/scratch fixtures for the operational script checks that the generic scorer cannot execute. The current scorer records those checks as not run and 0 rather than claiming an unobserved bar.
5. Rerun dry-run. Run scoring only when all inputs validate and instrument execution is complete. Obtain independent replay and authorized gate review separately.

## Unchanged scope

The sealed 10,214-item global likelihood suite remains a separate instrument. Contract v1 remains untouched as the record of the superseded metric. S3's completion/survey receipt, S17's receipt, S30's receipt, and S34's receipt remain untouched. No certificate, signature, independent review, training, corpus acquisition, tokenizer retraining, birth-gate action, or Correction 3 threshold change occurred.

## Verification and completion

- Owner convenience-copy SHA-256 matched expected hash; live SSH probe failed as recorded above.
- Bundle validated as 20 suites / 92 checks, with exact owner check fields.
- Runner Python syntax compilation passed.
- Reframed dry-run refused with exit 2 and the verbatim output above.
- No real scoring or project-wide tests ran. No score artifact exists.
- Local commit: `045bb012b3cfca87eca4ad564bdaedda85685a18` (`feat(womb): reconcile A5 to battery fractions`).
- Authenticated GitHub MCP publication succeeded on `stream/2026-12-08-s3-a5-runner`. Branch-name lookup found expected head `18c198f1589a9661bda039dd2b5e740ca17ee235`; MCP created commit `e27ce1a067b47ba64be7ef90c9309b36770c2bd9`, and `update_ref` accepted the expected-head guard. Fetching all six published files by branch ref matched uploaded blob SHAs: v2 contract `167acd49246041f654cbe201892ef61ea53d9264`, receipt `0c1db555576476bb297963dcb368559a412be0ac`, suite bundle `369097ae691fcc368a2d4869b498e8f0ca84d333`, acceptance map `13eab27469936451b8edeb1cf7db92df2b96e714`, finish-out progress `8d5ec9674d26723ba5a48e4f34c932a011c86fbf`, and runner `cd76293477527a4c047dfe7fcf1bbdde7d27b372`.
