# Core — the runtime foundation

[Repository home](../README.md) · [Architecture](../docs/ARCHITECTURE.md) · [Technical analysis](../docs/TECHNICAL_ANALYSIS.md)

The foundation provides common runtime semantics for cooperating organ skills: routing, scheduling, state persistence, executive coordination, verification, and bounded change.

| Area | Responsibility |
|---|---|
| [gate](gate/) and [signaling](signaling/) | Envelope ingress, flow declarations, signal transport, leases and receipts |
| [runtime](runtime/), [spawn](spawn/), [agent-loop](agent-loop/) | Runtime contract, persistent state abstractions, reasoning provider and worker invocation |
| [executive](executive/), [executive-load](executive-load/), [utility](utility/) | Goal cycles, arbitration, workload variables and measurable utility |
| [self-mod](self-mod/) | Eligible proposal lifecycle, isolated evaluation, deployment, monitoring and rollback |
| [locks](locks/), [concurrency](concurrency/), [schema](schema/) | Writer coordination, resource controls and declared contracts |
| [snapshot](snapshot/), [provenance](provenance/), [sandbox](sandbox/) | Recovery, accountable evidence and isolated evaluation |
| [dashboard](dashboard/), [transcripts](transcripts/), [skill-init](skill-init/) | Integrated state observation, recorded conversation transport and package initialization |

See [the immutable-core contract](self-mod/IMMUTABLE.md) and [Project rules](../AGENTS.md) before modifying core behavior.
