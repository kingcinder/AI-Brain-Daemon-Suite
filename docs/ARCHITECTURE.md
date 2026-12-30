# Architecture — the cognitive runtime

[Documentation home](README.md) · [Organ atlas](ORGAN_ATLAS.md) · [Advanced systems](ADVANCED_SYSTEMS.md)

The AI Brain Daemon Suite decomposes an agent's continuing experience into independently persistent, testable functions. The organs are a functional architecture: the software names reflect the roles of biological systems while the implementation uses explicit program state, measured variables, messages and contracts.

## 1. Execution and coordination

The documented running deployment uses two supervised top-level processes:

| Component | Responsibilities |
|---|---|
| [Brain daemon](../brain-daemon.sh) | A 33-row job table in Pacific wall-clock time, direct activity passes, pressure-sensitive dispatch, concurrency controls, bounded execution, and a path/minute validation mode. |
| [Helm keeper](../bin/helm-keeper) | Maintains ask/result transport, merges delivered results into the two documented result directories, and reports queue depth and deadletter health. |
| [Helm shim](../bin/openclaw) | Adapter for agent-facing operations used by the daemon and organ scripts. |
| [Service definitions](../systemd/) | Supervision for the daemon, keeper, live dashboard, and dashboard tunnel in the documented host layout. |
| [Python engine](../deep-brain-kernel.py) | An additional asynchronous scheduler and pressure-supervisor implementation, including direct/spawn job patterns and optional GPU telemetry. |

In the published Bash job table, each minute slot is unique across job definitions. Heartbeat runs at minutes 7 and 37; neuromodulatory updates at 6, 21, 36 and 51; hypothalamus, claustrum and Womb passes at 17, 27 and 29 respectively; Memory Well capture-health monitor at 11 and 41; and the Subconscious snapshot at 1, 15, 31 and 47. Periodic encoding, decay, executive cycles, verification and self-modification work occupy their own slots. The source table and [schedule reference](../BRAIN_DAEMON_SCHEDULE.md) are the operational authorities.

Each instance owns a workspace. The documented deployment keeps one accountable daemon and keeper over its live state. Pressure stalls and concurrent-work limits help the system allocate processing capacity without treating every signal as an inference request.

## 2. Event ingress and attention

```mermaid
sequenceDiagram
    participant Agent as Agent / recording source
    participant Wire as Envelope ingress
    participant Bus as Shared signal bus
    participant Thal as Thalamus
    participant Organ as Target organ
    participant State as Persistent state
    Agent->>Wire: Recorded conversation / event
    Wire->>Bus: Registered envelope
    Bus->>Thal: Pending signal
    Thal->>Thal: Score, route, lease
    Thal->>Organ: Amplify, pass or attenuate
    Organ->>State: Update named state / ledger
    Organ-->>Bus: Feedback signal
    Thal-->>State: Dispatch receipt / checkpoint
```

The [gate implementation](../core/gate/) couples an explicit flow registry to envelope ingress, routing leases and conservation receipts. The [registry](../core/gate/flows.json) declares 80 flows and 39 internal-store entries in the December 19 source snapshot. It supplies a vocabulary for who produces, routes and consumes each registered signal. A conversation wire and transcript bridge allow recorded interaction to enter the same architectural fabric that organ-generated events use.

The [thalamus](../skills/thalamus-memory/) uses goal relevance, novelty, urgency and executive headroom, with circadian gain, to evaluate which signals receive full routing or attenuation, and which enter suppression/retry processing. Its state includes global neuromodulatory and workspace-broadcast machinery. The cognitive system therefore has an attention layer rather than broadcasting every event to every consumer.

## 3. State: experience, evidence and interpretation

Persistent storage is organized by responsibility:

| State family | Representative files or storage |
|---|---|
| Experience and episodic learning | `memory/hippocampus-core.json`, `memory/hippocampus-events.jsonl`, `memory/semantic-state.json` |
| Evidence custody | `memory-well/ledger.jsonl`, `memory-well/gaps.jsonl`, derived `memory-well/index.sqlite` |
| Affective, conflict and learning variables | `memory/emotional-state.json`, `memory/reward-state.json`, `memory/conflict-state.json`, `memory/acc-state.json`, `memory/habit-state.json` |
| Executive and integrative state | `memory/pfc-state.json`, `memory/executive-load.json`, `memory/cortical.json`, `memory/neuromod-state.json` |
| Transport and provenance | `memory/brain-signals.jsonl`, dispatch receipts, gate leases, provenance events |
| Developmental evidence | Womb contracts, corpus versions, ledger, readiness and lineage artifacts |
| Observation | Dashboard fragments, helm health, immune stations and the Subconscious snapshot |

See the individual manifests for exact path contracts. The evidence ledger is distinct from mutable interpretation; the [Mnemonic Membrane](../skills/mnemonic-membrane/) adds opt-in, explicit recall and review mechanisms over the interpreted layer.

The [locking primitives](../core/locks/), [schema validation](../core/schema/), [snapshot tools](../core/snapshot/) and [provenance layer](../core/provenance/) give persistent state its engineering semantics. The [Runtime Contract](../core/runtime/RUNTIME_CONTRACT.md) formalizes a portability-oriented MemoryStore, Scheduler and Mind interface, together with suite-rooted assets and deterministic result persistence.

## 4. Decisions, learning and executive loops

The PFC, Basal Ganglia and executive cycle consume different views of the same workspace:

- [Prefrontal cortex](../skills/prefrontal-cortex-memory/) maintains goals and inhibition, scores candidate actions against maintained state and provides a prefrontal filter for incoming information.
- [Basal ganglia](../skills/basal-ganglia-memory/) represent reusable cue–routine–reward patterns, action arbitration and selection thresholds.
- [Executive function](../core/executive/) isolates reflection, proposes and promotes goals, and records goal outcomes.
- [VTA](../skills/vta-memory/) and [Cerebellum](../skills/cerebellum-memory/) carry reward-prediction and procedural forward-model feedback.
- [Anterior cingulate](../skills/anterior-cingulate-memory/) records predictive conflict and uncertainty; the [ACC error organ](../skills/acc-error-memory/) records confirmed errors and lessons. Their separate timescales support calibration of attention warnings against subsequent outcomes.
- [Insula](../skills/insula-memory/) measures interoceptive proxies such as cognitive load, friction and coherence; the process-stream processor can transform explicit work/deliberation records into derived features for feedback.

The system can coordinate inference where meaningful and keep conventional, reproducible operations in software.

## 5. Homeostasis and operational observability

The [heartbeat](../skills/heartbeat-memory/) coordinates pulse passes, the visible faces of organs and the dashboard. The [hypothalamus](../skills/hypothalamus-memory/) owns regulatory set-points, the [claustrum](../skills/claustrum-memory/) binds state across organs, and the [glymphatic](../skills/glymphatic-memory/) compares registered flow stores with queues, lease ages and archival obligations. The [immune system](../skills/immune-system-memory/) patrols reported organ facets, queues bounded repairs, and uses a jam state to coordinate workload deferral during accumulated organ problems.

The dashboard is assembled from individual fragments by the [shared dashboard builder](../core/dashboard/dashboard-builder.sh), served by [the dashboard server](../scripts/dashboard-server.py), and supervised through the corresponding service definitions. The [Subconscious](../skills/subconscious/) synthesizes read-only state into pulse, organ health, affect, salience, gate verdict, self-modification, memory and recorded-turn views. The rolling turn view represents explicit recorded deliberations and decisions.

## 6. Verification and developmental pathways

There are two complementary change paths:

1. [Self-modification](../core/self-mod/README.md) targets eligible peripheral modules, retaining an [immutable core](../core/self-mod/IMMUTABLE.md). It evaluates code in isolation, runs declared tests, computes utility, deploys under its gate contract, and monitors thresholds with rollback.
2. [Womb development](../skills/womb-memory/SKILL.md) treats capability or model development as staged gestation, with contract-bound source selection, provenance, readiness gates, preserved evaluation custody and a lineage ledger. Model-construction tooling lives in its `foundation/` directory.

Both treat a transition as an accountable event. Files, tests, measured outcomes and receipts connect the design to implementation.

## 7. Developer orientation

Begin at [the organ manifest schemas](../core/capability-registry.schema.json) and [validation script](../core/schema/validate-manifest.sh). Each of the 23 organ packages has a capability manifest describing its inputs, outputs, dependencies, side effects, tests and immutability. The gate and executive foundation provide two additional manifests.

For deployment, follow [Getting started](GETTING_STARTED.md); for the reasoning behind the suite's major design choices, continue to [Technical analysis](TECHNICAL_ANALYSIS.md).
