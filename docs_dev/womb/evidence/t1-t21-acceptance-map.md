# T1–T21 Acceptance Map

Checkout: AI-Brain-Daemon-Suite main, tip `4c861558252643ff19df964666bb4c9bc44bbce0`; hosted CI run 47610872013 passed on this tip. Runtime code tip `b78c6b6672d6939c5d4ff2c40df961a167fd1b68` passed hosted CI run 47607256252 and Verification Gate 47607477356. Fresh live evidence is timestamped per receipt. Specification: docs_dev/womb/llm-factory-plan.md §12. Existing test names indicate coverage to inspect, not proof that every acceptance clause passed.

| Task | Acceptance | Owner files and tests | Current evidence | Missing proof |
| --- | --- | --- | --- | --- |
| T1 | Registry pin, consumer agreement, divergent-value refusal | womb_bars.py; test_womb_bars.py | Live registry v2 hash 12d2cb86… agrees across readers in the 2026-12-06 audit. | A6 freeze, then fresh gate/sweep/heartbeat identity agreement. |
| T2 | Lot manifests, intake refusal, exact recount | womb_lots.py; test_womb_lots.py | Read-only live D3 audit recounted both admitted lots MATCH: 41,584 rows, all candidate-tier, 39,391 unique passages. | Retroactive, direct-intake, and consolidation refusal receipts. |
| T3 | S1 fixture correctness, expiry, suspension, real attempt | womb_stability.py; test_womb_stability_identity.py | Historical fixtures only; no fresh device fingerprint receipt in this pass. | Fresh S1 identity and fingerprint on the intended host. |
| T4 | Bounded trainer, interrupted run, resume | womb_blocks.py; block/resume tests | No full bounded block or interruption receipt. | Complete block, kill/resume, and artifact/read-back acceptance on the pinned stack. |
| T5 | Patrol aspects and negative controls | round/patrol code; test_womb_round.py | Current live conservation is balanced; this is not a patrol receipt. | Weakened per-aspect fixtures and live HEARTBEAT consequence evidence. |
| T6 | DSV recomputation and stage restrictions | womb_development.py; test_womb_development.py; test_womb_modules.py | One live gestation; zero births and lineages. No fresh DSV recomputation receipt. | Recompute from current records and prove invalid transitions refuse. |
| T7 | Jam/stale refusal and verified restore | womb_environment.py; womb_viability.py | No current jam, stale-data, or restore evidence. | Refusal/clear, then hash-verified restore/export drill. |
| T8 | Head/duty separation and two-evaluation probation | womb_probation.py; test_womb_growth.py | Zero live lineages. | Live probation pass, regression, and reversion act. |
| T9 | Counselor screens and refusal blocks admission | womb_admission.py; test_womb_governance.py | Existing candidate-tier admission remains; audit negative control refused quarantined-source data. | Fresh independent report and replayed refusal at the real admission boundary. |
| T10 | Chain, replicas, divergence refusal | womb_ledger.py; test_womb_reconcile.py | Fresh 04:37:47Z read-only reconciliation: 405 live records/head e6c12ba4…; both 349-record replicas at 3aedac67… were rejected. Earlier disposable-copy control accepted matching copies and refused a valid one-entry divergence. | Verify direct Oracle VPS provenance, obtain authorized synchronization, and run back-to-back three-source reconciliation plus divergence control. |
| T11 | Fresh stranger inventory and audit | womb_audit.py; test_womb_reconcile.py | Fresh 04:37:47Z ledger/reconciliation read; registry v2 agrees, but both configured replicas are stale. Full inventory, conservation, and negative controls were not rerun in this follow-up. | Repeat full inventory/conservation/negative controls after direct Oracle provenance and authorized replica sync. |
| T12 | Ordered S2–S4 ladder | womb_stability.py; stability tests | No qualified-device receipt. | Fresh ordered S1–S4 on the qualified stack. |
| T13 | H1–H13 computation and negative controls | gestation-sweep.py; test_womb_round.py | New fixtures exercise the healthy all-bars case and isolate failure of each H1–H13 metric; focused suite 21/21 and full Womb suite 264 passed, 6 skipped. Read-only deployed calculator found zero live lineages and computed zero metrics; growth policy validation also fails. Relevant live source hashes match `b78c6b6`. | Obtain authorized lineage/policy inputs, then recompute all metrics from live state and verify negative-control consequences. Do not synthesize a lineage or gate signature. Receipts: `t13-health-bar-fixtures-2026-12-06.json`, `t13-live-recompute-2026-12-06-0504.json`. |
| T14 | Defect propagation, clearing, duty refusal | womb_defects.py; test_womb_defectfix.py | No current descendant propagation or clear receipt. | Prove propagation, clear, and duty refusal with current descendants. |
| T15 | Starvation period and reset | gestation-sweep.py; test_womb_gestation.py | No live starvation/reset receipt. | Exercise escalation and reset against policy using verified current manifests. |
| T16 | Signed degraded mode and invalidated-rung re-pass | mode/stability scripts | No signed live mode act or qualifying device record. | Signed act, invalidate prior rung, and pass the full requalification ladder. |
| T17 | Quarantine conservation in sweep and heartbeat | womb_conservation.py; test_womb_round.py | Live conservation balances with one gestation; audit negative controls pass. | Prove omission negatives independently in sweep and heartbeat. |
| T18 | Paired contact, challenge, atomic settlement | womb_contact.py; test_womb_contact.py | Contact/twin/experience fixtures passed 16/16 on 2026-12-05. | Full bidirectional §1.4 group 1 live replay. |
| T19 | Parent tensors and inherited circuit | foundation config/wiring tests | Fixture suite result is included in the 16/16 T18–T21 run. | Child differential, restore, and train/growth parity evidence. |
| T20 | Twin start and addressed private/shared intake | test_womb_twins.py | Fixture suite result is included in the 16/16 T18–T21 run. | §1.4 groups 2/5 interruption, retry, receipts, and mixed outcomes. |
| T21 | Twin exposure/recall and succession | experience/twin tests | Fixture suite result is included in the 16/16 T18–T21 run; no live lineage exists. | §1.4 groups 4/5 and eligible live lineage evidence. |

## Finish-out cross-reference — separate A1–G3 gates

| Gate group | Disposition | Evidence or remaining dependency |
| --- | --- | --- |
| A1–A4, C1, D1–D2, G1–G2 | Recorded closed; reverify if affected. | Prior receipts and reconciliation history; not interchangeable with T1–T21. |
| A5–A6 | Open. | Production tokenizer is now bound to the trainer. Current admitted input encodes to 9,128,680 tokens, all `unreviewed_candidate`; eligible G1 volume is not established. Per-organ held-out instruments/rules, evaluated F0, scores, independent verification, gate signature, and freeze are absent. |
| B1–B5 | Open. | CPU operator trace exists; S1–S4, exact-device envelope, and adapter verdict remain absent. |
| C2–C8 | C8 check passes only with the service-style PATH; runtime service remains unverified; C2–C7 live drills open. | Fresh 04:54 check passes all 30 rows with deployed WORKSPACE/SKILLS_DIR and service-style PATH; default system PATH fails `openclaw` lookup. No daemon PID found. Receipt: `c8-live-daemon-check-2026-12-06-0454.json`. |
| D3–D5 | Open. | D3 admission verified read-only: 41,584 rows / 39,391 unique passages, all `unreviewed_candidate`; no resolved tier is asserted. Independent resolved-tier replacement, live starvation/reset, and recall/re-screening remain missing. |
| E1–E2 | Open. | Fresh audit: live 399/head b98c924b…, both configured replicas and private repo 349/head 3aedac67…. Scratch negative control passes; direct Oracle VPS read is denied to the approved hub identity, and the `vps.py` reader is absent. |
| E3–E5, F1–F5 | Reserved or gated. | Signed mode act and owner decisions are not authorized by current evidence; founding/succession depends on all prebirth gates. |
| G3 | Closed for evidence-index acceptance; overall finish-out remains incomplete. | This map records every T1–T21 and A1–G3 disposition; the superseding checkpoint names each reserved decision and open owner dependency. |

## Critical-path blockers

A5 lacks exact F0 organ floors, sealed per-organ scoring instruments, and suite definitions in the build and supplied D3 package. Plan §11 provides generic H5 criteria only: each organ must clear its rung floor without regression beyond policy tolerance; it says F0 floors should be low and honest but gives no values. The public batch runner checks flow behavior and activation structure only. The 20-organ inventory contains package file lists; all 20 draft certificate score and suite-version fields are empty. The two admitted lots encode to 9,128,680 tokens, all `unreviewed_candidate`; no eligible G1 volume is established against 100,000,000. No evaluated F0 checkpoint was found. Receipts: `a5-input-availability-and-route-2026-12-06.json` and `a5-training-input-inventory-2026-12-06.json`. A6 and qualified GPU work remain gated.

E1 has not passed: the 04:37Z read-only reconciliation found 405 live records/head `e6c12ba4…`; configured replicas and private repo main `e8f5adf…` remain at 349/head `3aedac67…`. The scratch divergence refusal passes. Direct Oracle access was denied on both SSH routes; `vps.py` is absent from accessible Juno paths. Receipt: `e1-live-audit-2026-12-06-0437.json`. Fixture coverage for T18–T21 does not replace live acceptance receipts.
## New fixture result — 2026-12-05

The current fixture Python environment ran test_womb_contact.py, test_womb_twins.py, and test_womb_experience.py with a fresh isolated pytest base directory. Result: 16 passed in 3.24 seconds. This validates the named fixture suites only. It does not close the live §1.4 contact, twin founding, or succession acceptance rows above.

## Prior A5 and E1 check — 2026-12-05

The Dec 5 production tokenizer supersedes the Dec 4 draft's missing-tokenizer statement. An independent replay matched the exact BPE trainer hash and both admitted row-file hashes, loaded the retained byte-level BPE through womb_alphabet, verified the 32,768-entry vocabulary and pad id, refused a modified tokenizer, and recomputed runtime coverage for all 41,584 input texts. Tokenizer SHA-256: 848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3. Receipt: a5-tokenizer-independent-verification-2026-12-05.json.

The A5 certificate validator now requires 64-character hexadecimal checkpoint and per-organ evidence hashes, nonblank suite versions, and a measurement object for every supplied organ key. The focused A5 tests passed 6/6. This rejects malformed certificates; no held-out score was generated. The newly supplied sealed suite has 10,214 unlabeled dev/test passages and a mean-token log-likelihood scorer; it does not supply per-organ measurements.

The guard is on main at 89aad5d but is not deployed to Juno. The live code hashes above are bounded to the earlier audit commit recorded in the E1 receipt; retain the read-only Juno identity until an authorized deployment path is supplied.

A5 remains open: no evaluated F0 checkpoint or sealed per-organ held-out suites exist. Plan §11 defines generic H5 logic, but exact F0 floors and per-organ suite/pass criteria are absent. The 20-organ measurement inventory and structural probes are not scores. A6 and GPU qualification remain gated.

At the 2026-12-06T00:01:23Z audit, E1 was open: the live ledger had 375 records (head 0dfcc76a…) while both configured Juno-local mirrors had 349 (head 3aedac67…). The versioned_remote files still match root files in private repo kingcinder/womb-ledger main at e8f5adf. Conservation and both negative controls passed; reconciliation correctly refuses both stale copies. A scratch copy of the earlier 358-record snapshot accepted matching replicas and refused a valid one-entry divergence. Direct Oracle VPS provenance remains unverified because the approved vps.py invocation cannot read its root-only host-key path as Juno. See e1-live-audit-2026-12-06.json.

## Current birth-gate regression rerun — 2026-12-06

The declared Womb birth-gate suite was rerun on DESKTOP-D5EBT8P using Git for Windows Bash, a temporary `python3` executable-name shim to the installed Python 3.12.10, and the existing CPU torch 2.15.0 fixture environment. Result: 54/54 assertions passed. Receipt: `evidence/womb-birth-gate-local-rerun-2026-12-06.json`. This resolves the observed birth-gate failure for this reproduction; it does not substitute for a current Ubuntu Actions run.

The full local `scripts/ci-gate.sh` passed on Windows under MSYS2 against code contents published as `9b056b6`: all five steps passed, including 58/58 skill tests, 49/49 manifest-declared tests, and ShellCheck. The receipt records native Python path resolution and clean test-server shutdown. The [Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/47596982424) passed 58 skill tests, 49 manifest-declared tests, manifest and daemon-job validation, and ShellCheck on the same commit; weekly deep verification was skipped by schedule. The [phase-harness CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/runs/47596972860) passed syntax, skill tests, provenance, and Phase 1–7 on that commit. CI had been disabled for inactivity; it is now enabled. Receipts: `windows-local-ci-gate-2026-12-06.json`, `hosted-verification-gate-9b056b6-2026-12-06.json`, and `hosted-phase-harness-ci-9b056b6-2026-12-06.json`. Both hosted workflows run on Ubuntu; Windows proof is the separate local MSYS2 run.

## Current live D3 and E1 checks — 2026-12-06

The new no-write receipt `d3-live-admission-audit-2026-12-06.json` verifies one D3 gestation and admission event, balanced conservation, two exact lot recounts, 41,584 rows over 39,391 unique passages, all `unreviewed_candidate`, and no excluded lots. The checker is `d3-live-admission-audit.py`; it writes nothing. The supplied D3 verification pack had pre-quarantine expected counts and hashes, so its current constants were not used as-is. The result proves admission integrity only, not independent adjudication or recovery of the lost resolved set.

The 2026-12-06T04:37:47Z E1 read found 405 records/head `e6c12ba4…`; both configured replicas remain at 349/head `3aedac67…`; registry v2 agrees. Oracle reads via `hub-vps` and `juno-direct` were denied. No synchronization or permission change was attempted. This follow-up did not rerun full inventory, conservation, or negative controls. The regeneration spec also explicitly leaves D3's regenerated-tier label ambiguous; no policy or label was inferred. Receipts: `e1-live-audit-2026-12-06-0437.json`, `e1-live-audit-2026-12-06-0416.json`, `e1-real-snapshot-divergence-control-2026-12-06.json`, and `a5-input-availability-and-route-2026-12-06.json`.

## Current C8 check — 2026-12-06

At 04:54:57Z, uid 1000 ran `/home/hatch/.juno-brain/workspace/brain-daemon.sh --check` with deployed WORKSPACE/SKILLS_DIR. The 30 job rows passed under service-style PATH, which includes `/home/hatch/.local/bin`; the same check failed under default system PATH with `openclaw not found`. A process search at 04:54:35Z found no daemon PID. Juno cannot read the root daemon's process environment, so live service status and actual PATH remain unverified. C2–C7 drills also remain open. Receipt: `c8-live-daemon-check-2026-12-06-0454.json`.
