# Signal reliability coverage and acceptance gates

Snapshot of the canonical explicit route table (blob 855d01382621e76fefefd87da69459510cc3c056). This inventory describes test coverage, not evidence of cognition or live deployment.

- 39 explicit routes, 12 unique recipient handlers.
- All 39 explicit routes have recipient-owned checks. A cooldown skip is a separate outcome.
- A confirmed state write does not prove downstream use.

| Receiving handler | Routes | Current evidence |
|---|---:|---|
| `acc-error-memory/scripts/log-error.sh` | 1 | State-write check |
| `amygdala-memory/scripts/update-state.sh` | 9 | State-write check |
| `anterior-cingulate-memory/scripts/flag-attention.sh` | 1 | State-write check |
| `basal-ganglia-memory/reinforce-habit.sh` | 1 | State-write check |
| `hippocampus-memory/scripts/note-salience.sh` | 1 | State-write check |
| `insula-memory/scripts/update-state.sh` | 8 | State-write check |
| `prefrontal-cortex-memory/scripts/note-uncertainty.sh` | 1 | State-write check |
| `thalamus-memory/scripts/gate.sh` | 1 | State-write check |
| `thalamus-memory/scripts/note-memory-well-health.sh` | 1 | State-write check |
| `verification-memory/scripts/run-module-tests.sh` | 5 | State-write check |
| `vta-memory/scripts/decay-drive.sh` | 4 | State-write check |
| `vta-memory/scripts/log-reward.sh` | 6 | State-write check |

Run `python3 docs_dev/signal-flow-audit/route_inventory.py --check` to compare the current table and receipt configuration with [the inventory](route-inventory.json). The 39 routes resolve to 12 handler files. The registry contains 77 flows spanning more than this one dispatch table. File presence does not establish executability or downstream use.

## Acceptance and recovery

ACC checks the locked attention list for additions and existing flags. Thalamus checks the requested focus. Error logging confirms the updated counter. Basal Ganglia checks the suppression ID and strength. Verification confirms a positive test count and the matching module, or separately reports an existing cooldown. An empty plan is unconfirmed. No blind replay of a claimed or ambiguous operation. Review evidence and reconcile in an isolated workspace first. Preserve host stop controls, permissions, validation gates and immutable records.

## Measurement

Use a disposable workspace and inert fixture handlers. Compare baseline vs. receipt registration and claim bookkeeping at fixed load, recording elapsed time, bytes and counts. Report duplicate claims, interruptions, missing handlers, and stale receipts separately. Do not extrapolate these microbenchmarks to live harness throughput. Live validation requires an operator-controlled environment with independent resource limits and no production credentials.

## Related workstreams

- Role-neutral naming: preserve historical evidence, signatures, policy semantics and approval paths. A terminology change is not authorization to remove an independent safety gate. Test compatibility before changing runtime identifiers.
- Memory Well health observations now have a receiver-owned receipt. Live acceptance remains separate.
- Womb/Loin: validate existing evidence and isolation independently; transport mapping is not evidence of functional equivalence. Retain all existing birth and resource gates; no launch or training is authorized by this audit.
