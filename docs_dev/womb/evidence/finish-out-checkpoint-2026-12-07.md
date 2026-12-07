# Finish-out checkpoint — December 7 continuation

Originally recorded 2026-12-07 12:38 UTC against `main` at `abaefaae`; this append is verified against `main` at `71594bf` after the ROCm run ended at 12:58Z. It updates E1/E2, C8, fixtures, and current-fingerprint S3/S4 standing. It does not replace historical receipts or close any gate by inference.

## Closed in this continuation

- **E1 — replica synchronization and provenance.** Read the live 576-record chained ledger as Juno, verified both prior 468-record replicas were exact prefixes, then published the exact validated source bytes to the Oracle VPS, the private `kingcinder/womb-ledger` remote, and the two Juno-local reconciler mirrors. The Oracle copy is at `/home/ubuntu/womb-ledger`; the private remote is at commit `e0ac49827f19fb537d7b44825ba8ac6b5ba80ef8`. Live, VPS, remote commit blob, and both configured mirrors have ledger SHA-256 `bba060508e1180cc0533b46217c23c8edbd27115c58d3be865311fec1f1801a4` (576 records) and registry SHA-256 `2881c11af476f725a4036a2084d154929a040a76c260ad04110c7db70bc7a4de`.
- **E2 — fresh audit.** Immediately after synchronization, `womb_ledger.py` reconciliation returned `ok: true` with no findings; `womb_audit.py` returned `ok: true` with no findings. State/ledger inventories agree, conservation is balanced, 40 barrier probes leaked zero, and the counselor quarantine negative control passed. Full receipt: [E1 live sync and E2 audit](e1-live-sync-2026-12-07.json).
- **G3 — evidence index refreshed.** This checkpoint and the dated E1/E2 receipt supersede the stale December 6 E1 divergence entry and record the remaining gates by dependency below. Overall finish-out is not complete.
- **C8 — default system PATH and service-context checks pass.** `/usr/local/bin/openclaw` already pointed to the root-owned shim, but Juno lacked traversal on `/home/hatch/.juno-brain/bin` and read/execute on its target. Restored exactly `u:juno:--x` on that directory and `u:juno:r-x` on the shim. As Juno, default `command -v openclaw` resolves `/usr/local/bin/openclaw`, version prints, and `brain-daemon.sh --check` passes 30/30 with the deployed workspace. The actual `aibrain.service` environment also passes 30/30. Receipt: [C8 default PATH and service check](c8-live-default-path-2026-12-07.json). The separate SSH-default invocation still uses `/home/juno/.juno-brain/workspace`; provide deployed WORKSPACE/SKILLS_DIR when checking the deployed tree.
- **T16 fixture correction; T18–T21 fixture rerun.** One current fixture incorrectly supplied only an S1 result while production correctly required the ordered S0+S1 ladder after S1 invalidation. The fixture now constructs both registry-calibrated passes. The three CPU-only contact/twin/experience suites pass 16/16 on current main. Receipt: [T18–T21 fixture rerun](t18-t21-fixture-rerun-2026-12-07.json). Live T16 and T18–T21 remain open.
- **T4 bounded-block fixture acceptance.** CPU-only `test_womb_blocks.py` passes 4/4. The kill/resume integration test confirms the sweep ledgers `training_run_died` with the last verified block, leaves the run stopped until explicit resume, and reproduces uninterrupted fixture weights after resume. The adjacent ladder fixture now establishes S0 before S1 and preserves S0 after S1 reset. Receipt: [T4 bounded-block fixture](t4-bounded-block-fixture-2026-12-07.json). Live/ROCm dispatch and pinned-stack read-back remain open; A5/A6 and B2 remain gates.
- **ROCm S3/S4 standing — closed for the authorized profile.** On the RX 5700 XT, S3 passed 7,200.234 seconds at batch 64 × sequence 128: 29,192 steps, loss 210.4604→0.0329, and 479 finite held-out probes with no probe above its initial value. Per-step GPU synchronization was active; Windows recorded zero WATCHDOG events during the run. The current reader returns `held: S4` from this receipt under the pinned owner authorization. Result: [combined S3/S4 receipt and standing](rocm-s3-s4-combined-result-2026-12-07.json). This records two observed hours, not eight; the owner decision explicitly waives a separate eight-hour run for this exact fingerprint/profile.

## Current live state and freshness

The live state has one admitted gestation, zero births, zero lineages, 107 rounds, and 107 barrier probes with zero leaks. The last scheduled round, `round_20261207T122929Z`, predates this replica sync and still contains the old divergence note. Its current status also says the gestation is overdue (52 rounds versus `max_term_rounds` 30), escalated, and never forced to birth. No live round was triggered by this audit. The next scheduled round should refresh its recorded paper-reconciliation result. The E1/E2 evidence is a valid point-in-time snapshot; sync and reconcile back-to-back after later appends.

## Remaining work — blockers and owners

### A5/A6 and the S3/S4 boundary

- A5 still needs an evaluated checkpoint and measured, versioned held-out scores/evidence for all 20 organ suites, plus independent review and the gate signature. The last recorded eligible-token count is 0 of 100,000,000; candidate-tier rows do not satisfy that input. No scores or birth authorization were created here.
- The owner-approved two-hour run **passed and closes S3/S4 standing** only for fingerprint `a17c80d0…` at batch 64 × sequence 128 with per-step sync. It does not close A5/A6 or the remaining B2 adapter, checkpoint read-back, killed-process, resume, and bounded live-dispatch evidence.
- A5/A6 and official GPU qualification remain gated on the actual evaluated checkpoint, eligible data, scored organs, independent review, and gate signature. The independent artifact audit found no tokenizer/seed artifact, held-out suite bundle, or evaluated checkpoint in this checkout; no scores or birth authorization were invented.

### C2–C7 live drills

- C2 member quarantine exit cannot be evidenced until a real member enters quarantine; corpus-row quarantine is not a substitute.
- C3 needs live member preservation/checkpoint, logits, anchor/replay, patrol, and freeze-break consequence receipts.
- C4 needs the signed latency bar plus member checkpoint and episode restore/export evidence.
- C5 needs a real lineage and its two-evaluation head/on-duty probation, regression, and reversion evidence.
- C6 needs current lineage inputs for H1–H13 metrics, router/unacknowledged-death negative controls, and their live consequences.
- C7 is blocked because the deployed workspace has no live Loin counterpart/endpoint for reciprocal dispatch.

These are blocked by the current one-gestation, zero-lineage state and the missing signed/peer endpoint inputs. Fixture results in the acceptance map do not close the live drills.

### D3–D5 and T18–T21

- D3 remains `unreviewed_candidate`. Promotion requires independent adjudication of new lots and its gate receipts; the lost resolved set is not reconstructed by the current admitted lots.
- D4 needs eligible verified token manifests and a live G1 lineage to exercise starvation escalation/reset. D5 needs a live recallable member, certificate, descendant, and re-screening path.
- T18 needs the live paired contact/challenge/atomic settlement replay. T19 needs child differential, restore, and train/growth parity. T20 needs twin-start and addressed private/shared intake, retry/interruption receipts, and mixed outcomes. T21 needs twin exposure/recall and succession evidence.
- All four remain open: their fixtures passed 16/16 in the historical receipt, but no live lineage, child pair, or succession target exists now.

### F1–F5 and reserved acts

Founding, gestation, birth, sealed evaluation, and succession remain blocked by A5/A6, upstream live gates, and the owner's reserved birth decision. E3's signed degraded-mode act and E4/E5 owner decisions remain reserved/gated. No act, promotion, freeze, birth, or production GPU dispatch was performed in this continuation.

## Verification boundary

The ledger/C8 work used read-only live inspection plus authorized replica publication and the previously approved two-entry ACL repair. The only code-tree change in those actions was the mode fixture; it did not alter the live source ledger, registry, or gate decisions. The CPU fixture run had CUDA/HIP visibility disabled. A separate synthetic ROCm qualification did use the GPU for the full two-hour S3 run described above. No Womb round was triggered, and no birth/mode gate or production training dispatch was exercised. The acceptance map is updated at [T1–T21 acceptance map](t1-t21-acceptance-map.md); older detailed code/fixture receipts remain there.

## Current-host artifact and live-state recheck — 2026-12-07

- **A5 W1 now verified on the host.** The earlier repository-only availability check did not search `C:\Users\cody\Documents\The Biometronic Harness\feedstock-staging`. That private staging tree contains the Dec 5 tokenizer (`848196f8…`, 934,105 bytes) and the untrained offline prequalification seed (`4df8d0db…`). The verifier was run from a scratch copy against current-main `womb_alphabet.py` and the supplied BPE trainer. It passed with tokenizer 0.23.3, vocabulary 32,768, pad id 0, hash-tamper refusal, finite CPU loss, and runtime coverage over all 41,584 texts. No staging or repo input was modified. Receipt: [current-host A5 inputs and W1 replay](a5-current-host-input-recheck-2026-12-07.json).
- **A5 still cannot train or certify.** The 20 records in the supplied `lineage-measurements.json` inventory package files and flows; they do not contain scores, suite versions, or F0 floors. The certificate draft has 20 null scores and suite versions. Current-main lot recount validates the bytes, but all 41,584 admitted rows are candidate-tier and contribute 0 eligible tokens toward the 100M target. No neural F0 training or GPU work ran. Reserve the requested 20 GB host RAM for a future eligible run.
- **Supply manifest has two stale entries.** All 36 declared files exist; 34 hashes match. `contract-final.json` and `manifests-final.json` differ from the manifest's expected sizes and hashes. The actual contract hash matches the live admission record. Preserve this distinction in future package replay; do not silently rewrite the supplied manifest.
- **Fresh Juno audit remains green.** At 13:25:47Z, uid 1000 read the same 576-record ledger, head `10aa07f0…`, SHA-256 `bba06050…`. Immediate replica reconciliation and independent `womb_audit.py` returned `ok`, zero findings, balanced conservation, 40/40 barrier probes with zero leaks, and a passing counselor negative control. The state remains one admitted gestation, zero births, zero lineages. No state or ledger write occurred. The earlier 13:04Z check directly confirmed the Oracle VPS and private-remote hashes.

## Recheck against current main — 2026-12-07 13:05Z

The current checkout is `c0bc6b49d1fda323ac2e717f7bb7a1f52aeb9726`. No additional sync or live write was needed:

- **E1/E2** still pass. The live ledger remains 576 records at head `10aa07f0…`, SHA-256 `bba06050…`; the Oracle VPS hash matches, and `kingcinder/womb-ledger` main remains `e0ac498`. Fresh Juno reconciliation and stranger audit both return `ok: true`, no findings. The daemon has not appended since the 12:36Z snapshot.
- **C8** still passes after the two-entry ACL fix. On Juno's default system PATH, `command -v openclaw` resolves `/usr/local/bin/openclaw`, version is `openclaw helm-shim 1.0`, and the deployed job check passes 30/30. `aibrain.service` is active, and the exact service environment passes 30/30.

- **T16 and T18–T21 fixtures** pass 16/16 on current main with CUDA/HIP visibility disabled. Receipt: [current-main fixture rerun](t18-t21-fixture-rerun-2026-12-07.json). Live T16/T18–T21 remain open for signed mode and lineage-dependent acceptance evidence.

## T2 local staging-source recheck — 2026-12-07 13:37Z

The current-main `womb_lots.recount_lot` audit verified all 8 lot directories discovered under the enumerated codypc staging roots: 7 matched their manifests; one expected shortfall has 1,540 rows against 1,770. The inventory found 39,786 unique `payload.passage_id` values and 28 overlapping lot pairs with zero text-hash conflicts. All found rows remain candidate-tier; eligible F0 tokens remain zero. Receipt: [T2 staging-lot inventory](d3-staged-lot-source-inventory-2026-12-07.json). This closes local staging recount and overlap coverage only; it does not prove those roots include every historical, pinned, pending-review, or external source, does not adjudicate tiers, and does not erase the shortfall.

The three local WA source files were then replayed read-only. Source fingerprints and transformations reproduce their staged row bytes exactly: passages (50,000 total; 39,786 train), proposals (2,202), and pending review (39,786). The pinned public repository `kingcinder/LLM-Finetuning-DATA@4fae872b2b5c41729541bf1a65da34ffe3a338d5` also replays through current `womb_import_feedstock.extract()` to its staged row bytes exactly: 1,540 rows against 1,770 expected, with the malformed/missing-text inputs recorded. T2 is closed for these four enumerated source families and their staged lots. No tier changed; eligible F0 tokens remain zero. The result does not prove unenumerated historical/external sources are absent or clear the recorded shortfall. Receipt: [T2 source replay](t2-source-replay-2026-12-07.json).
