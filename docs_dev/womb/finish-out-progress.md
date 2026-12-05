# Biometronic Harness finish-out progress

December 4, 2026. Baseline `61519ca6bdd09eb7e436407af68f9bd87b1d2080` and [Factory Plan v3](llm-factory-plan.md). The [earlier build checkpoint](biometronic-harness-checkpoint.md) retains the original T1–T21 implementation and hardware findings. This is an interim record.

| Item | Result and evidence |
| --- | --- |
| A1, A2 | All 77 registered flows have a [child flow map](../../skills/womb-memory/foundation/child-flow-map.json) with owners, destinations, state actions, delivery modes, external primitives, and verification cases. The [wiring inventory](evidence/child-wiring-inventory.json) tracks every flow. Coverage exercises child transport and state transitions. |
| A3 | Child fixtures verified action, destination, next state, duplicate delivery, delayed release where applicable, and checkpoint restore. The [wiring tests](../../skills/womb-memory/tests/test_womb_wiring.py) name the per-flow cases. |
| A4 | All-flow parity passed after a two-step bounded T4 CPU fixture and separately after supported widening. The [parity record](evidence/child-flow-phase-a-fixture.json) pins the two checkpoints. |
| A5 | A full-size structural probe observed finite activation for all 20 organ slots in each of six blocks. Certified per-organ lineage measurements and the certified tokenizer pin remain open. The [structural result](evidence/child-flow-phase-a-fixture.json) and [tokenizer fixture](evidence/tokenizer-verification-fixture.json) cover local checks. |
| A6 | The version 2 canonical registry hash is `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Freeze remains pending A5. The [founding preflight refused eligibility](evidence/founding-gate-refusal.json). |
| B1 | The [CPU operator probe](evidence/low-rank-operator-trace-cpu.json) traced 865 operators through a successful low-rank manual step. The exact device 1 op and shape that suspended DirectML remain open. The earlier PEFT crash and subsequent qualification reset remain in the [hardware checkpoint](biometronic-harness-checkpoint.md). |
| B2, B3 | S1 must be earned from zero under v2. S2–S4 follow in order. The earlier measured S1 under v1 and later reset are retained in the [historical evidence](evidence/stability-2026-12-04/). |
| B4 | The hardware adapter verdict requires B1 and real evidence from the manual loop or a formal closure. |
| B5 | Bounded real dispatch, checkpoint read-back, killed-process detection, and explicit resume remain due on the qualified host. |
| C1–C3 | Live heartbeat recomputation, external conservation, and the live patrol round remain open. The configured Juno SSH connection refused the banner exchange during the reported route 1 tunnel flap. |
| C4–C6 | Live merge latency and clean member restore, two-evaluation on-duty parity, H1–H13 producer evidence, and the router and unacknowledged-death controls remain open. |
| C7 | Live reciprocal Womb and Loin dispatch stays open. Fixture contact is recorded in the earlier checkpoint. |
| C8 | Installed hash-verified jq 1.7.1 in the Windows user tool directory and put it on User PATH. Guarded the UID lookup and Linux-only `libc` load in the job-table checker. Windows CI passed steps 1 and 2 and found failures in step 3. The live `brain-daemon.sh --check` still requires the deployed OpenClaw transport shim. See local verification below. |
| D1 | Staged lots require an independent counselor and separate gate admission, with hashes recorded. |
| D2 | The [public recount](evidence/public-candidate-recount.json) records 1,540 matching verdicts out of 1,770, with a 230-record shortfall. Candidate status was retained. |
| D3 | Pending Dither’s explicit regeneration order. |
| D4, D5 | Verified token manifests and real G1 starvation escalation/reset, plus a live recall through certificate rendering and re-screening, remain open. |
| E1 | Establish the off-machine and versioned remote ledger copies, then record three-location reconciliation and divergence refusal. |
| E2, E3 | Independent audit on live paper and the gate-signed degraded-mode act with requalification remain due. |
| E4, E5 | Dither’s D-1 and D-2 decisions and independent signed approval remain due before birth. |
| F1–F5 | Live founding, gestation, birth, sealed evaluation, and succession were blocked at founding eligibility by the [A6 refusal](evidence/founding-gate-refusal.json). This attempt reached founding preflight. The per-child birth gate has only fixture evidence. |
| G1 | [Factory Plan v3](llm-factory-plan.md) installed byte for byte. [December 2 plan preserved](llm-factory-plan.bak-2026-12-02.md). |
| G2 | The [three-way merge rehearsal](evidence/upstream-merge-rehearsal.json) passed in a temporary index. Upstream `main` read back at the pinned baseline during rehearsal. The operator took over reconciliation and publication while the route 1 tunnel was flapping. |
| G3 | The final superseding checkpoint is pending completion of the live checklist. |

## Local verification

The fixture suite measures the local build. The live acceptance conditions in the finish-out list remain in force.

| Check | Result |
| --- | --- |
| Focused Python wiring, bounded blocks, and twins | 90 passed. |
| Manifest-registered Python Womb fixture entry point | 233 passed with an isolated pytest directory. |
| Full Python Womb suite | 236 passed, 2 failed. The two archived spike tests require `/home/hatch/.juno-brain/workspace/transcripts/corpus/juno-conversation.jsonl`. |
| Shell birth gate fixtures | 52 passed, 0 failed. |
| Womb manifest-driven verifier | 3 passed, 0 failed with a 600-second per-entry allowance and temporary Windows shell shims. It ran the scaffold, birth-gate assertions, and 233 Python fixtures. |
| Windows daemon job table (`deep-brain-kernel.py --check`) | Passed using the CI setting for the live Juno shim. |
| Windows CI replay | Steps 1 and 2 passed. Step 3 failed in action selection (Windows refused rename over an existing file) and the autonomy report (no provenance event was written). Stopped the Windows replay when the backfill test stalled. |
| Initial Windows manifest-driven sweep | 8 passed and 58 failed with a 25-second per-test limit. Twenty failures came from stale Womb test paths that have since been corrected. Other failures and timeouts remain in the Windows sweep. |
| Hosted verification workflow | Parsed YAML and checked fixture shell syntax. CI has pinned Python/CPU test dependencies and the same Juno-check variable as the local job-table check. Hosted execution remains unverified. |
| Live scheduler table (`brain-daemon.sh --check`) | All targets passed. Exit 1 for missing OpenClaw. |
| Phase 1–3 harnesses on Windows | Each reached the 120-second bound. Lock reacquisition failed in phase 1, and phase 2 reported missing `flock`. Linux rerun remains due. |
| Three-way merge dry run | Passed at the pinned baseline. |

The verified ZIP contains `skills/womb-memory` and `docs_dev/womb`. It is stored beside the build directories. The repository-root kernel change and the hosted workflow change are separate from the archive.
