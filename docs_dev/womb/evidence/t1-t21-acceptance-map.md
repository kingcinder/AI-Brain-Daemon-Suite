# T1–T21 Acceptance Map

Checkout: AI-Brain-Daemon-Suite main, checked at 769ae6dfec4f3c932509eed780b61572c20cbf99 on 2026-12-05. Specification: docs_dev/womb/llm-factory-plan.md §12. Existing test names indicate coverage to inspect, not proof that every acceptance clause passed.

| Task | Acceptance | Existing code or tests | Open proof |
| --- | --- | --- | --- |
| T1 | Registry pin, consumer agreement, divergent-value refusal | womb_bars.py; test_womb_bars.py | Recompute current gate, sweep, heartbeat identities after freeze |
| T2 | Lot manifests, intake refusal, exact recount | womb_lots.py; test_womb_lots.py | Recheck retroactive lots and direct/consolidation refusal |
| T3 | S1 fixture correctness, expiry, suspension, real attempt | womb_stability.py; test_womb_stability_identity.py | Fresh fingerprint S1 record |
| T4 | Bounded trainer, interrupted run, resume | womb_blocks.py; test_womb_blocks.py | Full block and interrupted-run acceptance receipts |
| T5 | Patrol aspects and negative controls | round/patrol code; test_womb_round.py | Per-aspect weakened fixtures and HEARTBEAT consequences |
| T6 | DSV recomputation and stage restrictions | womb_development.py; test_womb_development.py; test_womb_modules.py | Current-record recomputation and invalid-transition receipts |
| T7 | Jam/stale refusal and verified restore | womb_environment.py; womb_viability.py | Refusal/clear and hash-verified restore/export drill |
| T8 | Head/duty separation and two-evaluation probation | womb_probation.py; test_womb_growth.py | Live lineage pass and regression/reversion act |
| T9 | Counselor screens and refusal blocks admission | womb_admission.py; test_womb_governance.py | Fresh independent report and gate refusal replay |
| T10 | Chain, replicas, divergence refusal | womb_ledger.py; test_womb_reconcile.py | Direct VPS proof and current three-source divergence test |
| T11 | Fresh stranger inventory and audit | womb_audit.py; test_womb_reconcile.py | Repeat after VPS provenance and sync |
| T12 | Ordered S2–S4 ladder | womb_stability.py | Fresh S1–S4 on qualified stack |
| T13 | H1–H13 computation and negative controls | gestation-sweep.py; test_womb_round.py | Per-metric recompute and failing-bar fixtures |
| T14 | Defect propagation, clearing, duty refusal | womb_defects.py; test_womb_defectfix.py | Current descendant propagation/clear receipts |
| T15 | Starvation period and reset | gestation-sweep.py; test_womb_gestation.py | Live escalation/reset against policy |
| T16 | Signed degraded mode and invalidated-rung re-pass | mode/stability scripts | Signed live act and requalification receipt |
| T17 | Quarantine conservation in sweep and heartbeat | womb_conservation.py; test_womb_round.py | Omission negatives in both consumers |
| T18 | Paired contact, challenge, atomic settlement | womb_contact.py; test_womb_contact.py | Full bidirectional §1.4 group 1 replay |
| T19 | Parent tensors and inherited circuit | foundation config/wiring tests | Child differential, restore, train/growth parity |
| T20 | Twin start and addressed private/shared intake | test_womb_twins.py | §1.4 groups 2/5 interruption, retry, receipts, mixed outcomes |
| T21 | Twin exposure/recall and succession | experience/twin tests | §1.4 groups 4/5 and eligible live lineage evidence |

## Critical-path blockers

A5 has no approved sealed per-organ scoring instruments in the build. The public batch runner checks flow behavior and activation structure only. The supplied 20-organ file contains package inventories, not scores. No evaluated F0 checkpoint was found. A6 and qualified GPU work remain gated.

E1 content reconciliation passed against two Juno-local mirrors, but Oracle VPS provenance remains unverified because the reported vps.py route was not discoverable. Fixture coverage for T18–T21 does not replace live acceptance receipts.
## New fixture result — 2026-12-05

The current fixture Python environment ran test_womb_contact.py, test_womb_twins.py, and test_womb_experience.py with a fresh isolated pytest base directory. Result: 16 passed in 3.24 seconds. This validates the named fixture suites only. It does not close the live §1.4 contact, twin founding, or succession acceptance rows above.

## Current A5 and E1 check — 2026-12-05

The Dec 5 production tokenizer supersedes the Dec 4 draft's missing-tokenizer statement. An independent replay matched the exact BPE trainer hash and both admitted row-file hashes, loaded the retained byte-level BPE through womb_alphabet, verified the 32,768-entry vocabulary and pad id, refused a modified tokenizer, and recomputed runtime coverage for all 41,584 input texts. Tokenizer SHA-256: 848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3. Receipt: a5-tokenizer-independent-verification-2026-12-05.json.

The A5 certificate validator now requires 64-character hexadecimal checkpoint and per-organ evidence hashes, nonblank suite versions, and a measurement object for every supplied organ key. The focused A5 tests passed 6/6. This rejects malformed certificates; no held-out score was generated.

The guard is on main at 89aad5d but is not deployed to Juno. The live code hashes above are bounded to the earlier audit commit recorded in the E1 receipt; retain the read-only Juno identity until an authorized deployment path is supplied.

A5 remains open: there is still no evaluated F0 checkpoint or approved sealed per-organ held-out scoring suite with acceptance rules. The 20-organ measurement inventory and structural probes are not scores. A6 and GPU qualification remain gated.

E1 remains open: a fresh read-only audit found the live ledger at 358 records (head b27d2cfb…) while both configured Juno-local mirrors remain at 349 (head 3aedac67…). The versioned_remote files are byte-identical to root files in private repo kingcinder/womb-ledger main at e8f5adf. Conservation and both negative controls passed; reconciliation correctly refused both stale copies. A scratch copy of the current 358-record snapshot accepted matching replicas and refused a valid one-entry divergence. Direct Oracle VPS provenance remains unverified because the approved vps.py invocation is unavailable in the current Juno runtime. See e1-live-audit-2026-12-05.json.

## Current C8 check — 2026-12-05

The deployed brain-daemon.sh --check passed as the read-only Juno identity with explicit WORKSPACE, SKILLS_DIR, and system PATH. OpenClaw resolved at /home/hatch/.local/bin/openclaw. This closes C8's live environment check only; C2–C7 member and lineage drills remain open. Receipt: c8-live-daemon-check-2026-12-05.json.
