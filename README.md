<div align="center">

# AI Brain Daemon Suite

**An enduring, biologically inspired cognitive runtime for AI agents.**

*Experience becomes memory. Memory informs decisions. Decisions become measurable feedback. Feedback drives improvement.*

[![CI](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/workflows/ci.yml/badge.svg)](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/workflows/ci.yml)
[![Verification Gate](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/workflows/verification.yml/badge.svg)](https://github.com/kingcinder/AI-Brain-Daemon-Suite/actions/workflows/verification.yml)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

**23 cooperating organs · 33 scheduled jobs · 80 registered signal flows · 25 capability manifests**

[Explore the architecture](docs/ARCHITECTURE.md) · [Advanced features](docs/ADVANCED_SYSTEMS.md) · [Organ atlas](docs/ORGAN_ATLAS.md) · [Get started](docs/GETTING_STARTED.md) · [Technical analysis](docs/TECHNICAL_ANALYSIS.md)

</div>

## The idea

Most interactions with an AI model are bounded by a context window. What would an agent's architecture look like if its experiences, evolving goals, decisions, relationships and calibration were persistent systems in their own right?

The AI Brain Daemon Suite explores that question as executable software. Originally developed for the agent Atlas, it organizes cognition-inspired functions into specialized cooperating organ skills, a clocked daemon, an event and attention-routing layer, an agent-facing question-and-answer bridge, observable state, and evidence-gated self-improvement.

The biological language describes the architecture's functional roles and design inspiration. At its core are inspectable Bash and Python programs, explicit state formats, repeatable tests and durable evidence. The suite treats the language model as a participant in a larger system: deterministic work, scheduling, data custody, checks and state updates have their own runtime components.

## Why explore this project?

| What makes it interesting | The engineering underneath |
|---|---|
| **Memory with two kinds of truth** | The Hippocampus maintains interpreted, evolving experience; the Memory Well retains exact evidence with provenance and citations. The Mnemonic Membrane explores bounded recall and explicitly reviewed reconsolidation across organs. |
| **A functioning signal architecture** | Schematized envelopes, a registered flow graph, thalamic attention arbitration, durable dispatch receipts, feedback, and a shared neuromodulatory state. |
| **Controlled self-improvement** | Ranked proposals, immutable-core protection, sandbox execution, manifest-driven regression evaluation, utility scoring, health monitoring, snapshotting and rollback. |
| **A developmental model factory** | The Womb stages training and growth contracts, corpus filtering, readiness measurements, sealed evaluations and lineage evidence. It includes foundation-model construction and expansion tooling, alongside controlled founder and sibling fixtures. |
| **Operational homeostasis** | A heartbeat, load-sensitive scheduling, coherence binding, regulation, clearance and an immune patrol that drives the relevant organ's repair pass. |
| **A window into recorded activity** | A dashboard assembled from individual organ fragments, health and affect dimensions, recorded decisions, signal history, proposals, and a rolling twelve-entry Subconscious view. |

> Read [Advanced systems](docs/ADVANCED_SYSTEMS.md) for the deeper engineering and concrete entrypoints behind each feature.

## Architecture at a glance

```mermaid
flowchart TD
    U["Agent / recorded interaction"] --> E["Envelope ingress · conversation wire"]
    E --> B["Shared signal bus"]
    B --> T["Thalamus · attention / routing"]
    T --> O["Memory, learning and regulatory organs"]
    O --> B
    O --> S["Persistent state / ledgers"]
    S --> P["PFC · executive arbitration"]
    P --> U
    D["Brain daemon · scheduled passes"] --> O
    O --> H["Helm ask queue"]
    H --> A["Agent reasoning provider"]
    A --> K["Keeper · result merge"]
    K --> O
    S --> V["Dashboard / Subconscious"]
    S --> L["Verification · improvement pipeline"]
    L --> S
```

The [architecture guide](docs/ARCHITECTURE.md) follows the full lifecycle from recorded experience to state changes and feedback. The [technical analysis](docs/TECHNICAL_ANALYSIS.md) explains the module boundaries, contracts, choice of deterministic software and where to inspect the implementation.

## 23 organs, one coordinated system

Each organ is a distinct skill package with a machine-readable capability manifest. Explore its role, state interfaces, tests and source entrypoints in the [complete organ atlas](docs/ORGAN_ATLAS.md).

| Functional family | Organ skills |
|---|---|
| Experience and memory | Hippocampus · Memory Well · Mnemonic Membrane · Social Memory |
| Learning and behavior | Amygdala · VTA · Basal Ganglia · Cerebellum |
| Attention and metacognition | Thalamus · Prefrontal Cortex · Anterior Cingulate · ACC Error Memory · Insula · Executive Function |
| Regulation and observability | Heartbeat · Hypothalamus · Claustrum · Glymphatic · Immune System · Subconscious |
| Verification and development | Verification Memory · Self-Mod Runner · Womb |

The tree contains 24 skill directories: these 23 organs and the separate **Turn Boundary** integration package. Two foundation manifests in `core/` bring the declared module manifest count to 25.

## A closer look

### The Womb: developing new capabilities under evidence custody

The Womb is a staged-development subsystem for candidate capabilities, self-modification lineages, and foundation/progeny model construction. It represents a developmental process as a contract with pre-registered readiness criteria, a versioned and screened corpus, resource envelopes, independently reviewable evidence and explicit transition receipts.

Its foundation tooling includes a small seed architecture designed to grow through function-preserving widening and depth insertion, fixed vocabulary and rotary position encoding, modular adapter slots, an external-memory interface and a reward head. Founder construction includes content-addressed parental tensor inputs and a distinct Womb initialization contribution. The project also implements addressed sibling delivery and independent lineage records.

Start with [Womb and developmental systems](docs/ADVANCED_SYSTEMS.md#womb--the-developmental-subsystem), then inspect [its skill contract](skills/womb-memory/SKILL.md), [foundation model implementation](skills/womb-memory/foundation/model.py), and [Phase One and Two design](docs_dev/womb/The-Womb-Phase-One-and-Two-Codex-REVISED-2026-12-08.md).

### Memory that preserves evidence and permits interpretation

The Memory Well pairs an append-only evidence ledger and derived SQLite retrieval index with gap registration, fidelity-aware citations and integrity checks. The Hippocampus maintains a separate experience-based memory representation. The opt-in Mnemonic Membrane implements attenuated recall envelopes, explicit organ responses, receipt-backed recall cycles, and versioned reconsolidation. This makes evidence custody and interpretation different engineering responsibilities rather than one mutable history.

See [Memory architecture](docs/ADVANCED_SYSTEMS.md#memory--evidence-and-interpreted-recall).

### Improvement as a measurable engineering process

A proposal is not a deployment. The pipeline evaluates eligible changes in an isolated copy, compares utility and measured metrics, runs declared tests, verifies integrity and applies rollback thresholds. After deployment, a monitor records health over a defined window. Immutable infrastructure and the provenance ledger provide a stable foundation throughout.

See [the self-modification implementation](core/self-mod/README.md), [the immutable-core contract](core/self-mod/IMMUTABLE.md), and [verification architecture](docs/ADVANCED_SYSTEMS.md#verification--bounded-self-improvement).

## Start reading or running

The public source is organized for inspection before deployment. The documented systemd deployment uses the Bash scheduler and Helm keeper; the Python engine is also included as a separate implementation.

```bash
git clone https://github.com/kingcinder/AI-Brain-Daemon-Suite.git
cd AI-Brain-Daemon-Suite

# Inspect the exact checkout and validate its declared contracts.
git rev-parse HEAD
bash core/schema/validate-manifest.sh --all
WORKSPACE="$PWD" bash brain-daemon.sh --check
```

Read [Getting started](docs/GETTING_STARTED.md) before supplying a state workspace, agent transport or systemd configuration. For an ordered deployment rebuild, see [Recovery](RECOVERY.md); dependencies and version pins are documented in [Dependencies](DEPENDENCIES.md).

## Documentation map

| I want to… | Start here |
|---|---|
| Understand the project in depth | [Architecture](docs/ARCHITECTURE.md) · [Technical analysis](docs/TECHNICAL_ANALYSIS.md) |
| Explore its most distinctive systems | [Advanced systems](docs/ADVANCED_SYSTEMS.md) |
| Find an organ and its code | [Organ atlas](docs/ORGAN_ATLAS.md) |
| See the product direction | [Vision](VISION.md) · [Roadmap](ROADMAP.md) |
| Inspect the shipped runtime | [Current state](CURRENT_STATE.md) · [Daemon schedule](BRAIN_DAEMON_SCHEDULE.md) |
| Set up, supervise or recover a deployment | [Getting started](docs/GETTING_STARTED.md) · [Dependencies](DEPENDENCIES.md) · [Recovery](RECOVERY.md) · [Setup commands](SETUP_COMMANDS.md) |
| Study the design origins | [Neuroscience mapping](NEUROSCIENCE_MAPPING.md) · [Hippocampus core](HIPPOCAMPUS_CORE.md) · [Runtime contract](core/runtime/RUNTIME_CONTRACT.md) |
| Understand build and integration history | [Audit](AUDIT.md) · [Bugfix history](BUGFIX_HISTORY.md) · [Substrate survey](REFACTOR_SURVEY.md) · [Hermes compatibility](HERMES_COMPATIBILITY.md) |
| Explore verification and engineering practice | [Verification report](docs/verification/VERIFICATION_REPORT.md) · [CI](.github/workflows/ci.yml) · [Verification workflow](.github/workflows/verification.yml) · [Project rules](AGENTS.md) · [Security](SECURITY.md) |

[Browse the complete documentation directory →](docs/README.md)

## Repository at a glance

| Location | Responsibility |
|---|---|
| [`skills/`](skills/) | Specialized organs, their capability manifests, scripts, state readers and tests |
| [`core/`](core/) | Signal transport, gate, executive cycle, runtime contracts, self-modification, provenance, locks, schema, snapshots and providers |
| [`brain-daemon.sh`](brain-daemon.sh) | Scheduled direct-pass daemon |
| [`deep-brain-kernel.py`](deep-brain-kernel.py) | Python scheduling and pressure-control engine |
| [`bin/`](bin/) | Helm, keeper, telemetry, health checks and record tools |
| [`scripts/`](scripts/) | Dashboard service, verification, backup, recovery and freeze tooling |
| [`systemd/`](systemd/) | Service supervision definitions |
| [`tests/`](tests/) | Phase regression harnesses and cross-organ verification |
| [`docs/`](docs/) · [`docs_dev/`](docs_dev/) | Reader guides, design records, runbooks and engineering evidence |

## Engineering evidence

The repository pairs its architecture with an explicit verification system: capability-manifest checks, Bash and Python syntax validation, core runtime tests, phase harnesses, organ tests, scheduled verification, and the same declared-test sweep used in proposal evaluation. See the [workflow definitions](.github/workflows/) and [verification evidence index](docs/verification/VERIFICATION_REPORT.md).

The architecture inventory and counts on this page describe the public source snapshot dated December 19, 2026 (`e9dbaa2`); the operational records in [Current state](CURRENT_STATE.md) are dated snapshots of the documented deployment.

---

**The AI Brain Daemon Suite is an exploration of enduring agent architecture through persistent, inspectable and measurable software.**

[License](LICENSE) · [Security](SECURITY.md) · [Vision](VISION.md)
