# A5 owner-case derivation decision — 2026-12-08

## Decision

Branch (b): no contract case can be derived from the authoritative owner instrument package without inventing text or changing what a score means. No case-bearing bundle was made. The existing 20-organ skeleton remains unchanged, with empty `examples` arrays.

The rule applied per candidate case: `prompt` and `expected` must be verbatim owner-provided text or a mechanical rendering with zero added content. A valid case must also respond to the instrument outcome: its score must change when the check outcome changes. No check meets these conditions.

## Evidence and inspection

- Authoritative source: `/home/hatch/workspace/a5-production/organ-suites.json`, read through `ssh.exe -o BatchMode=yes -o ConnectTimeout=8 juno-admin`.
- Live source SHA-256: `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961`; source size: 66,007 bytes.
- Convenience copy: `C:/Users/cody/codex-launch/r2/organ-suites.json`; fresh SHA-256 and size match the live source exactly.
- Source version: `1.0.0`; `organs` is a dictionary with 20 entries and 92 total checks.
- Mechanical audit: all 92 checks have exactly `id`, `measures`, `instrument`, `bar`, and `status`. Zero checks have `prompt` or `expected` fields. Each organ was inspected; each includes the shared `MOD-PROBE` checkpoint structural check.
- Close-read example: `ACC-ENC` measures whether `encode-pipeline.sh` completes a transcript-corpus round without pipeline death. Its bar is a `PIPELINE_DONE` log line and no `PIPELINE_DEATH` line. Those are live process/log outcomes, not text input and target continuation.
- The remaining checks likewise inspect script outcomes, state files, ledgers, queues, process counts, freshness, routing, or records. The `THA-ROUTE` definition mentions a fixed probe set but supplies no probe items or expected routes. The PFC check mentions fixture asks and requested JSON shapes but supplies neither the ask texts nor their target outputs.
- Owner `purpose` says the package defines instruments and contains no scores. Owner `score_convention` says organ score is the fraction of checks passed; each check is binary against its named bar, and a non-runnable check remains in the denominator as zero.
- Owner `relationship_to_sealed_suite` separately labels the 10,214-item suite as a global mean-per-token log-likelihood instrument, not a per-organ suite. It does not substitute for these organ instruments.
- Contract: [A5 suite JSON contract v1](../a5-suite-contract-v1.md) requires at least one nonblank `{id, prompt, expected}` case per organ and computes mean target-token log probability for the concatenated prompt and expected text.
- Existing skeleton: [A5 organ suites](a5-organ-suites-2026-12-08.json), 2,481 bytes, SHA-256 `ad282f2b0076749c1499ff417f34988b92875f66a714d6e1669f726690b23932`; 20 suites, 20 empty `examples` arrays. This run did not edit it.
- Prior evidence reviewed: [S30 follow-up](a5-followup-2026-12-08.md), [runner completion](a5-runner-completion-2026-12-08.md), [A5/T acceptance map](t1-t21-acceptance-map.md), and the current A5 row in [finish-out progress](../finish-out-progress.md).

Relabeling `measures` as `prompt` and `bar` as `expected` is rejected. The resulting likelihood would measure how probable the model finds those words. It would not observe whether a pipeline finished, a state parsed, a log line appeared, or any other check passed. Its value would not change when that operational outcome changed. This violates both the zero-addition derivation rule and the outcome-dependence test.

## Per-organ missing owner input

Each row names the text inputs needed to form a contract case. The descriptions identify a probe topic only; this receipt authors no prompt, expected continuation, fixture, or score case. Even if supplied, these text cases would be contract log-likelihood probes and would not execute or score the corresponding operational checks.

| Organ | Owner instrument area | Missing case input today | Status |
| --- | --- | --- | --- |
| acc-error-memory | ACC-ENC, screening, calibration, resolution, consultation | Owner-authored held-out error-encoding probe with literal transcript/context prompt and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| amygdala-memory | emotion append/drain, state sync, named-emotion review | Owner-authored held-out emotion-state probe with literal input and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| anterior-cingulate-memory | conflict encoding, consultation, state read, deferred answers | Owner-authored held-out conflict/deferred-answer probe with literal scenario prompt and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| basal-ganglia-memory | fixture action selection, habit round-trip, decay | Owner-authored held-out habit/action-selection probe with literal state/context prompt and expected action continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| cerebellum-memory | calibration health, lookup round-trip, calibration state | Owner-authored held-out calibration lookup probe with literal cue/context and expected calibration continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| claustrum-memory | signal binding, state read, sync | Owner-authored held-out signal-binding probe with literal signals/context and expected bound-state continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| executive-function | fixture cycle, state records | Owner-authored held-out executive-cycle probe with literal task/context and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| glymphatic-memory | clearance sweep, action ledger, state reader | Owner-authored held-out clearance-decision probe with literal candidate/context and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| heartbeat-memory | pulse freshness, heartbeat card, process counts, merge latency, queue health | Owner-authored held-out harness-health probe with literal telemetry/context and expected status continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| hippocampus-memory | batch summaries, chain accounting, index growth, consolidation | Owner-authored held-out memory-summary/consolidation probe with literal source text and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| hypothalamus-memory | regulation pass, state read, homeostasis ledger | Owner-authored held-out homeostatic-regulation probe with literal state/context and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| immune-system-memory | patrol, jam threshold, fix queue, station update | Owner-authored held-out immune-station triage probe with literal station/context and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| insula-memory | echo loop, field score, interoceptive state | Owner-authored held-out interoceptive/field probe with literal state/context and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| prefrontal-cortex-memory | ask round-trip, fixture decisions, state/uncertainty parsing | Owner-authored held-out decision probe with literal ask prompt and exact expected JSON continuation; neither ask text nor expected JSON is present. | unmeasured / blocked: no derivable text case. |
| self-mod-runner | monitor/proposal ticks, proposal/verification records, scheduled gate receipt | Owner-authored held-out proposal-gating probe with literal proposal/context and expected disposition continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| social-memory | relationship readers, state, decay, open loops | Owner-authored held-out relationship/open-loop probe with literal relationship context and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| thalamus-memory | gate SLA, gate receipts, flow routing, structural probe | Owner-authored held-out routing probe set with each literal input and expected flow label/continuation; the referenced fixed probe set's contents and expected routes are absent. | unmeasured / blocked: no derivable text case. |
| verification-memory | declared/module tests, sealed-suite custody, fail-closed scorer | Owner-authored held-out verification/refusal probe with literal input and expected continuation; no such text pair is present. Operational test results cannot be represented by these missing text fields. | unmeasured / blocked: no derivable text case. |
| vta-memory | reward logging, judged ledger, reward state/signals | Owner-authored held-out reward-judgment probe with literal moment/context and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |
| womb-memory | conservation, barrier, hash-chain reconciliation, bar agreement, sealed fingerprints | Owner-authored held-out conservation/barrier/reconciliation probe with literal state/context and expected continuation; no such text pair is present. | unmeasured / blocked: no derivable text case. |

## Metric mismatch and next decision

The owner defines a battery fraction: passed binary checks divided by all checks, in `[0,1]`. The runner defines mean per-token log-likelihood of expected text given prompt. These are different measurement constructs and neither can stand in for the other. The fact that isolated numeric values might happen to match does not make them the same measurement. A successful text-likelihood score cannot establish an operational check pass or the owner-defined organ fraction. Even owner-supplied text pairs would measure text likelihood, not the A5 battery fractions defined by this package.

The next decision belongs to the owner; this stream makes neither choice:

1. Change the runner and contract to score the owner's battery fractions, with an executable observation path for each named instrument and the shared checkpoint probe.
2. Keep this runner as a separate text-probe suite and have the owner author held-out prompt/expected pairs, while preserving that these scores do not equal or replace the owner-defined battery fractions.

## Inputs and execution disposition

Fresh local checks for this receipt:

- Production tokenizer exists at `C:/Users/cody/Documents/The Biometronic Harness/feedstock-staging/a5-production-tokenizer-2026-12-05/verified-run/founding-tokenizer.json`: 934,105 bytes; SHA-256 `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3`.
- `F0.pt` is absent at the runner's expected checkout path. The staged file `f0-untrained-prequalification.pt` exists and hashes to `4df8d0db35c1373453a5b6b762b68fdc16a3f5a41d3618bf23bad8d1115d1fd1`; it is explicitly an untrained offline seed, not an evaluated checkpoint, and was not passed to the runner.
- `tier-eligibility.json` is absent. The latest input inventory records 9,128,680 candidate tokens, all `unreviewed_candidate`, and zero F0-eligible tokens. No positive eligibility manifest can be made from that inventory.
- `a5-scores.json` is absent.

`--dry-run`: **UNRUN**. Branch (b) has no case-bearing bundle, and the task explicitly forbids running against the empty skeleton. Other invalid/missing inputs are the evaluated F0 checkpoint and its required CLI SHA-256, plus the positive tier-eligibility manifest bound to exact checkpoint, tokenizer, and suite bytes.

Real scorer: **UNRUN** for the same reasons. No score artifact, per-organ score, certificate entry, independent replay, or signature was created. The staged seed was not scored. No training, corpus, tokenizer, or birth-gate work was done.

| Organ | A5 status |
| --- | --- |
| acc-error-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| amygdala-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| anterior-cingulate-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| basal-ganglia-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| cerebellum-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| claustrum-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| executive-function | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| glymphatic-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| heartbeat-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| hippocampus-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| hypothalamus-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| immune-system-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| insula-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| prefrontal-cortex-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| self-mod-runner | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| social-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| thalamus-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| verification-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| vta-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |
| womb-memory | unmeasured / blocked — missing owner text case; no evaluated checkpoint or eligibility manifest. |

Disposition is 0/20 scored and 20/20 unmeasured/blocked. This is not a zero score or floor result.

## Remaining unblock list

1. Owner chooses whether A5 will measure battery fractions (contract/runner design change) or maintain a distinct text-likelihood probe suite.
2. Under the chosen path, owner supplies the actual executable instrument observations or literal held-out text cases and acceptance criteria, per organ. Text cases cannot be claimed as battery fractions.
3. An authorized process produces and identifies an evaluated F0 checkpoint; do not substitute the untrained seed.
4. An authoritative positive tier-eligibility manifest must bind the exact checkpoint, tokenizer, and suite bytes.
5. After all inputs validate, run dry-run; run scoring only after clean validation. Obtain the separately named independent evaluator's replay and authorized A5 gate review/signature. Keep A6 gated pending A5.

## Completion log

This file is the completion receipt for the owner-case derivation pass. The A5 contract, runner, skeleton bundle, prior S17/S30 receipts, sealed suite, certificate, checkpoint, and gate state were not rewritten. No project-wide tests or dry-run were run because this was an evidence decision and branch (b) expressly disallows using the zero-case skeleton as input.

Local commit: `503b78d9160de28c6d6b09e2bf9c235ede56f30c`. Authenticated GitHub MCP publication succeeded on `stream/2026-12-08-s3-a5-runner`: branch-name lookup found expected head `977a3498464577f245bbf6536201a0713dd35cea`; MCP created commit `1a9649a2e7e09a80e0313d5b13d03bf419ceba0f`, and `update_ref` accepted the expected-head guard. Fetching all three published files by branch ref matched the uploaded blob SHAs: this receipt `ddc6c5ab60d531f8113da6a3a27598b3e582bd24`, acceptance map `4f771b044a5beb321fae2ac5731ad7c268bac7c1`, and finish-out progress `b7bbbd47d4fac2fe6c047c32b9930056493f72b9`.
