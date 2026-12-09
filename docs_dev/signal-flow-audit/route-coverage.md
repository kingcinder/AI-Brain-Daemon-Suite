# Signal reliability coverage and acceptance gates

Snapshot of the canonical explicit route table (blob 216aa22b30cddae75ef6d0b287b434c3bd7a4489). This inventory describes test coverage, not evidence of cognition or live deployment.

- 38 explicit routes, 11 unique recipient handlers.
- 2 handlers with application-receipt code; 36 routes remain handler-exit-only.
- A successful script exit is not an application acknowledgement. A persisted value is not proof that later reasoning used it.

| Receiving handler | Routes | Current evidence |
|---|---:|---|
| `vta-memory/scripts/log-reward.sh` | 6 | Handler exit only |
| `vta-memory/scripts/decay-drive.sh` | 4 | Handler exit only |
| `amygdala-memory/scripts/update-state.sh` | 9 | Handler exit only |
| `insula-memory/scripts/update-state.sh` | 8 | Handler exit only |
| `basal-ganglia-memory/reinforce-habit.sh` | 1 | Handler exit only |
| `thalamus-memory/scripts/gate.sh` | 1 | Handler exit only |
| `anterior-cingulate-memory/scripts/flag-attention.sh` | 1 | Handler exit only |
| `hippocampus-memory/scripts/note-salience.sh` | 1 | State-write receipt pilot |
| `prefrontal-cortex-memory/scripts/note-uncertainty.sh` | 1 | State-write receipt pilot |
| `verification-memory/scripts/run-module-tests.sh` | 5 | Handler exit only |
| `acc-error-memory/scripts/log-error.sh` | 1 | Handler exit only |

## Acceptance and recovery

For each uncovered handler, establish state ownership, shared locking, durable write boundaries, explicit no-op outcomes and failure semantics before asserting application coverage. In particular, ACC flag-attention currently writes the conflict-state file without a shared lock; adding a receipt after that write alone would not resolve concurrent updates. No blind replay of a claimed or ambiguous operation. Review evidence and reconcile in an isolated workspace first. Preserve host stop controls, permissions, validation gates and immutable records.

## Measurement

Use a disposable workspace and inert fixture handlers. Compare baseline vs. receipt registration and claim bookkeeping at fixed load, recording elapsed time, bytes and counts. Report duplicate claims, interruptions, missing handlers, and stale receipts separately. Do not extrapolate these microbenchmarks to live harness throughput. Live validation requires an operator-controlled environment with independent resource limits and no production credentials.

## Related workstreams

- Role-neutral naming: preserve historical evidence, signatures, policy semantics and approval paths. A terminology change is not authorization to remove an independent safety gate. Test compatibility before changing runtime identifiers.
- Memory Well: integration blocked on locating its actual source and interface; no replacement organ invented.
- Womb/Loin: validate existing evidence and isolation independently; transport mapping is not evidence of functional equivalence. Retain all existing birth and resource gates; no launch or training is authorized by this audit.
