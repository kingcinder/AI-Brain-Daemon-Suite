# The Biometronic Harness build checkpoint

December 4, 2026. Scope follows T1–T21 in the attached Womb Codex. This checkpoint records which parts run in the supplied tree and which require further evidence.

## Baseline

The supplied Windows directory is an archive without Git metadata. Before edits, all 844 tracked file contents matched auxiliary commit `61519ca6bdd09eb7e436407af68f9bd87b1d2080`, with line endings and executable bits ignored. No production workspace, external mirror, or deployed service was changed. Supporting files and fixtures live under `skills/womb-memory/`.

## Task status

| Task | Implemented and exercised | Outstanding |
| --- | --- | --- |
| T1 | Versioned bar registry, hash pin, growth-policy reference, readiness and preflight readers, and a standalone heartbeat recomputation. Divergence negative control exercised. | Install and verify the live heartbeat reader. |
| T2 | Immutable lot writer and recount, membership and recall checks, direct and consolidation refusal tests, four staged feedstock lots. | Public feedstock has a measured shortfall. Staged material requires a real admitting contract before use. |
| T3 | Checked stability ladder, corrupt and non-descending evidence refusal, driver/venv fingerprint invalidation, real S1 attempts. | Current standing is unqualified after a subsequent device suspension. |
| T4 | Bounded manual loop, read-back-verified checkpoints, explicit resume, killed-process detection, CPU low-rank factor fixture, and Windows detached launcher. | Test production dispatch and retention on the real stack. DirectML low-rank backward suspended the RX 5700 XT. The Qwen-adapter path remains pending. |
| T5 | Preservation measurement and train-mode control, anchor/replay checks, freeze-break escalation in the round. | Run the live patrol readers. |
| T6 | Seven-field developmental vector, scored module stages, G3 allocation restriction, and alphabet comparison. | Supply certified per-organ lineage measurements and finish the full founding alphabet map. |
| T7 | Growth environment gate, consolidation quarantine for producing organs under patrol, executed restore drill and episode export/import fixture. | Import the live merge-latency bar and run a member’s real restore drill. |
| T8 | Separate head and on-duty pointers, two-evaluation parity and gate-controlled reversion; exercised in fixtures. | Verify duty assignment in the live harness. |
| T9 | Counselor refuses disqualified feedstock. Separate gate admission replays the screens and binds the evidence hashes. | Real independent admission ceremony. |
| T10 | Hash-chained ledger, tamper detection, three-location reconciliation and divergence refusal. | Establish and verify independent off-machine and versioned remote copies. |
| T11 | Fresh-process empty-factory audit fixture with placenta and counselor negative controls. | Independent audit against live paper and a signed approval before first birth. |
| T12 | Ladder code supports S2–S4 after prerequisite gates hold. | Further real qualification. |
| T13 | H1–H13 round computation and health-based growth refusal. The router and unacknowledged-death controls fail the intended bars. | Verify producers supply all live metrics and audit records. |
| T14 | Defect projection to recorded consumers and descendants, test-bound clearing, and duty refusal. | Exercise a real recall through certificate rendering and re-screening. |
| T15 | Policy-defined starvation period, escalation and reset on meeting G1. | Collect verified token manifests and observe a real lineage round. |
| T16 | Gate-signed CPU degraded-mode latch and requirement to re-pass the invalidated gate before return. | No live mode act was performed. |
| T17 | Quarantine-aware accounting, explicit exit-test requirement, heartbeat recomputation and omission control. | Connect the external heartbeat reader. |
| T18 | Reciprocal fixture contact, Womb-first terms, binding clearance, arbitration, expiry and atomic start with separate admission. | Integrate with the running Womb and Loin workflow dispatchers and verify live reciprocal contact. |
| T19 | Verified parental tensor sources and distinct Womb draws. Prototype child VTA–thalamus–ACC loop exercised through a duplicate, restore, and supported widening. Pinned inventory contains all 20 organ packages and 77 flows. | Four flows have partial child fixture coverage. Map and verify the other 73 flows, extend parity testing, and freeze the alphabet only after the mapping is verified. |
| T20 | Interrupted preparation, stable sibling addresses, one start receipt and Loin release, independent shared and private receipts, mixed fixture certification and member accounting. | No live founding pair. Real start depends on the completed T19 alphabet and independent gate evidence. |
| T21 | Controlled recall and withholding, outcome revision, equal-budget low-rank consolidation across two fixture founders, and construction from a descendant checkpoint. | Complete dormant-circuit development and genuine multigeneration evidence. |

## Recorded results

- Public candidate source commit `4fae872b2b5c41729541bf1a65da34ffe3a338d5`. Matched 1,540 eligible verdicts to train passages against an expected 1,770. The recount records invalid and unmatched source records.
- Local vintages recounted to 50,000 source passages, 2,202 unreviewed proposals, and 39,786 pending-review records. Staged only the 39,786 train-split passages. Kept 10,214 dev and test passages out. The staged vintages are separate and their counts cannot be added as unique examples.
- DirectML device 1 on the RX 5700 XT completed 11,608 F0 SGD steps over 600.031 seconds. Loss moved from 207.16229 to 0.06711. A separate low-rank fixture suspended the GPU. The S1 reset follows the recorded pass. The run records retain the version 1 bars used at measurement time. The current version 2 registry adds health thresholds.
- The clean empty-factory audit used three local fixture directories. The placenta refused all 40 baits and the counselor refused the seeded disqualifying manifest. It provides fixture acceptance evidence for the tooling.
- The auxiliary thalamus result in the supplied spec is historical. The child wiring inventory and CPU evidence are separate from that result.
- Matched-exposure fixture gave holdout logit margins of 7.09728 exposed and 0.87966 control for twin 1, and −6.25713 exposed and −6.90448 control for twin 2. Twin 2 retained the control-token preference despite its improved margin. Both evaluated with episodes withheld. The 32-step branches an experiment ran for each treatment remained outside lineage member accounting.

## Regression commands

| Command | Observed result |
| --- | --- |
| `python -m pytest skills/womb-memory/tests -q` | 152 passed, 2 failed. The two historical spike tests require `/home/hatch/.atlas-brain/workspace/transcripts/corpus/atlas-conversation.jsonl`, which is unavailable on this host. |
| `bash skills/womb-memory/tests/test_womb_birth_gates.sh` | 52 passed, 0 failed. Git Bash used temporary Windows shims for Python and the fake codypc route. |
| `bash core/schema/validate-manifest.sh --all` | Exit 0. |
| `bash brain-daemon.sh --check` | Womb target and schedule validated. Exit 1 because OpenClaw was absent. A malformed earlier invocation entered the loop in a temporary workspace and was stopped. No scratch scheduler process remained after the rerun. |
| `bash scripts/ci-gate.sh` | Exit 2 because `jq` was absent. Broader phase harnesses and the live heartbeat were unverified. |
| `python -m compileall -q skills/womb-memory` and baseline diff whitespace check | Passed. |


## Evidence and entry points

- `skills/womb-memory/scripts/womb_blocks.py` supports bounded fixture, signed reduced CPU, and gated DirectML runs. The hardware record currently precludes DirectML dispatch.
- `skills/womb-memory/scripts/womb_bars.py --state`, `womb_conservation.py --state`, and `womb_ledger.py --ledger --off-machine --versioned-remote` are standalone heartbeat checks.
- `skills/womb-memory/scripts/womb_audit.py --memory --locations --findings-owner` reads paper and state and runs the two negative controls.
- `docs_dev/womb/evidence/` contains measured stability records, the empty-factory fixture audit, the pinned child-wiring inventory, and the measured twin consolidation fixture. The workspace’s `feedstock-staging/` folder contains lot manifests, rows, and recounts.

The next implementation task is the remaining T19 child-flow map and execution coverage. Operational DirectML work requires resolving the low-rank suspension and earning current stability evidence again. Production certification also requires independent live paper and gate evidence.

