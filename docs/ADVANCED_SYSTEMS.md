# Advanced systems — a guide to the most distinctive mechanisms

[Documentation home](README.md) · [Architecture](ARCHITECTURE.md) · [Organ atlas](ORGAN_ATLAS.md)

The most compelling features of the suite emerge at the boundaries between organs. This guide follows those boundaries from durable experience to model development, and identifies the code readers can inspect.

## Womb — the developmental subsystem

A candidate capability's lifecycle can be represented as data, evidence and controlled transitions. The Womb is the suite's implementation of that idea: a registry with deliberately separate formation, growth and term-readiness stages. It treats model or capability development as a process whose corpus, contracts, criteria, resource allocations, test evidence and lineage are explicit objects.

### Formation, growth and readiness

```mermaid
flowchart LR
    C["Contract and scope"] --> T1["T1 · formation / baseline"]
    T1 --> T2["T2 · corpus growth / internal trials"]
    T2 --> T3["T3 · freeze / readiness"]
    T3 --> B["Gated training or birth"]
    B --> E["Sealed evaluation"]
    E --> N["Certified artifact / shadow nurture"]
    E --> R["Recorded disposition"]
    N --> G["Independent weaning decision"]
    N --> L["Lineage evidence"]
    R --> L
```

The formation stage records the intended duty, sources, corpus-tier targets, numerical readiness and disposition criteria, maximum term and resource envelope. Growth admits versioned exemplars and updates readiness measurements. Term watch binds a frozen corpus and verifies readiness against the declared evidence. The Womb's conservation equation is:

```
admitted = born + reabsorbed + regestating + archived + still_in_gestation
```

A ledger entry accounts for each transition. Contracts, state, corpus manifests, readiness records, barrier tests, training dispatch, sealed evaluation and disposition belong to distinct implementation components.

| Read this | Function |
|---|---|
| [`gestation.py`](../skills/womb-memory/scripts/gestation.py), [`gestation-sweep.py`](../skills/womb-memory/scripts/gestation-sweep.py) | Contract-driven development and scheduled state transitions |
| [`placenta-filter.py`](../skills/womb-memory/scripts/placenta-filter.py) | Candidate-data admission with source, tier, identity, and provenance |
| [`barrier-probe.py`](../skills/womb-memory/scripts/barrier-probe.py) | Adversarial testing of corpus admission |
| [`readiness-check.py`](../skills/womb-memory/scripts/readiness-check.py), [`midwife-read.py`](../skills/womb-memory/scripts/midwife-read.py) | Numerical readiness and independently reviewable evidence |
| [`birth-run.sh`](../skills/womb-memory/scripts/birth-run.sh), [`sealed-eval-run.sh`](../skills/womb-memory/scripts/sealed-eval-run.sh), [`certify.py`](../skills/womb-memory/scripts/certify.py) | Gated training dispatch, evaluation, and certificates |
| [`womb_blocks.py`](../skills/womb-memory/scripts/womb_blocks.py), [`womb_stability.py`](../skills/womb-memory/scripts/womb_stability.py) | Bounded training and stability qualification |
| [Womb contract](../skills/womb-memory/SKILL.md) | Full operational terms, seven readiness criteria, allowed transitions and required checks |

The placenta is more than a filter: it preserves the origin and validation tier of admitted material, distinguishes human-attested evidence from AI-adjudicated candidates, and accounts for barrier outcomes. Readiness includes a frozen corpus, documented threshold evidence, a clean barrier, trial outcomes, a healthy resource envelope, a midwife read and the required approval. Post-birth custody is a separate transition, with the shadow/nurture state distinct from live duty.

### Foundation architecture built for growth

The Womb's foundation implementation includes a small seed language model and growth operators. A fixed 32,768-token vocabulary and RoPE position encoding preserve the alphabet as architecture expands. A repeated, pre-normalized decoder structure makes depth and width growth explicit. Expansion tooling and numerical equivalence checks expose the idea of preserving a parent's computation at the growth boundary, then evaluating the newly trained child.

Explore the [foundation model](../skills/womb-memory/foundation/model.py), [configuration schema](../skills/womb-memory/foundation/config-schema.json), [parameter validation](../skills/womb-memory/foundation/validate_config.py), [expansion](../skills/womb-memory/scripts/expand.py) and [preservation verifier](../skills/womb-memory/scripts/verify-preservation.py).

The model architecture also declares organ-module adapter slots, a top-k routing interface, a configurable memory read head and a reward head. These are explicit structural counterparts to roles in the external cognitive harness. [Foundation architecture](../docs_dev/womb/foundation-architecture.md) explains the design; [the foundation fixtures](../skills/womb-memory/tests/test_womb_foundation_config.py) and [module fixtures](../skills/womb-memory/tests/test_womb_modules.py) provide executable points of inspection.

### The Loin contribution, founder construction and sibling channels

The broader developmental design distinguishes a **Loin contribution** (parental component, tensor and wiring specifications) from the **Womb contribution** (independent developmental initialization conditions). Rather than treating inheritance as copying a model without attribution, the founder constructor accepts a content-verified source tensor specification, permitted initialization rules, explicit trainable/frozen status and a Womb seed/gain. It validates source checkpoint hashes, tensor shape and dtype, and protected control buffers.

The current 23-organ roster counts Womb as the organ; the Loin terminology belongs to the Womb's associated staged development design and founder machinery. In [`womb_contact.py`](../skills/womb-memory/scripts/womb_contact.py) and [`womb_founder.py`](../skills/womb-memory/scripts/womb_founder.py), reciprocal contact and founder inputs are first-class recorded objects. The [inherited control](../skills/womb-memory/foundation/inherited_control.py), [flow map](../skills/womb-memory/foundation/child-flow-map.json), and [inherited flow implementation](../skills/womb-memory/foundation/inherited_flows.py) describe internalized signal/control structure.

The sibling implementation in [`womb_twins.py`](../skills/womb-memory/scripts/womb_twins.py) stages distinct founders, indexed recipient channels and separately attributable consumption/disposition records. It pairs with [episode storage](../skills/womb-memory/scripts/womb_episodes.py) and [development reports](../skills/womb-memory/scripts/womb_development.py). The design makes shared developmental material, recipient-specific material, model identity, and outcome accounting separately traceable.

For the full conceptual treatment, read [The Womb Phase One and Two Codex](../docs_dev/womb/The-Womb-Phase-One-and-Two-Codex-REVISED-2026-12-08.md).

## Memory — evidence and interpreted recall

### Memory Well: an evidentiary retrieval surface

[Memory Well](../skills/memory-well/SKILL.md) preserves exact recorded exchanges in an append-only ledger supported by a derived SQLite search index, registered gaps, speaker attribution, citation validation, integrity verification and forward capture-health records. A retrieval result can represent its provenance, whether it is verbatim or transcript-grade, and the evidence underlying the citation.

Its distinct value is not simply searching text; it is representing the basis for the answer. The ledger, index, verification path and coverage monitor play different roles. The source tree includes a `well` command family under [`skills/memory-well/bin/`](../skills/memory-well/bin/).

### Hippocampus: the active experience layer

The [Hippocampus](../skills/hippocampus-memory/SKILL.md) scores and encodes episodes, maintains importance, supports decay and replay/consolidation, extracts longer-term patterns and reflection, and synchronizes core memories for context. Its interpreted state can evolve with experience while evidence custody remains a different function.

### Mnemonic Membrane: recalled experience as bounded feedback

The [Mnemonic Membrane](../skills/mnemonic-membrane/SKILL.md) provides opt-in interpreted-memory interfaces with attenuated, per-organ gains. It uses bounded recall envelopes and receipt-backed, explicitly classified cycles to support relevant responses in the memory, emotional, reward, habit, executive, social, calibration, attention and binding systems.

The [recall implementation](../skills/mnemonic-membrane/scripts/membrane.py) distinguishes recall from firsthand experience. The [cycle coordinator](../skills/mnemonic-membrane/scripts/recall_cycle.py) creates a durable claim with organ receipts, enabling review of completed or interrupted actions. The [reconsolidation writer](../skills/mnemonic-membrane/scripts/reconsolidate.py) can preserve an interpreted memory's prior text and hash as a versioned record. Selective evidence review checks the interpreted identity and verified linked evidence while keeping the evidence archive separate. The explicit opt-in contract and review steps are part of how these interfaces are used.

## Signal processing — attention rather than indiscriminate broadcast

The [thalamus](../skills/thalamus-memory/SKILL.md) is the central attentional routing organ. It combines signal relevance, novelty, urgency, executive headroom and circadian gain into an arbitration score. The described policy defines four response bands: amplification, passage, attenuation and suppression/retry. [Gate envelopes](../core/gate/envelope.py), [leases](../core/gate/lease.sh) and the [flow registry](../core/gate/flows.json) supply typed transport and accountable dispatch.

The system includes global neuromodulation and cortico-thalamic feedback. It also makes route conservation visible: glymphatic clearance can reconcile producers, consumers, queue age, orphan stores and lease expiry against registered paths.

## Metacognition — learning how to notice and correct

The architecture separates uncertainty during a decision from a confirmed error after the decision. The anterior-cingulate and ACC-error organs represent those two timings independently, while the [calibration script](../core/self-mod/acc-calibration.sh) connects predictive signals and recorded outcomes.

The Insula's [process-stream processor](../skills/insula-memory/scripts/process-stream.py) takes explicitly provided work and deliberation records and computes derived markers, loop and completion-claim features. It compares claim tallies with work records; its derived output is designed to expose salient patterns, not duplicate raw work text. The [Field scorer](../skills/insula-memory/scripts/field-score.py) projects these signals into six labelled proxy dimensions with source counts for inspection.

The [Subconscious](../skills/subconscious/SKILL.md) converts recorded thoughts and decisions, observable organ state, affect, signal and gate records into a rolling twelve-entry dashboard surface. The [Turn Boundary](../skills/turn-boundary/PROTOCOL.md) package provides a deliberate start-of-turn context packet and checks completed recorded turns. These are explicit, durable integration surfaces, with inspectable inputs and outputs.

## Verification — bounded self-improvement

The [self-modification system](../core/self-mod/README.md) implements a proposed-change lifecycle rather than treating every suggestion as code ready for execution:

```mermaid
flowchart LR
  P["Proposal"] --> R["Rank candidates"]
  R --> C["Manifest / immutable paths / target checks"]
  C --> S["Isolated application"]
  S --> T["Declared tests and measurements"]
  T --> U["Utility and thresholds"]
  U --> D["Gated deployment"]
  D --> M["Post-deploy monitor"]
  M --> L["Provenance and learning"]
  M --> B["Rollback when required"]
  B --> L
```

The [utility formula](../core/utility/utility-weights.json) is
`U = 0.40 × task success − 0.15 × resource cost − 0.25 × error rate − 0.20 × regression penalty`.
The [threshold registry](../core/self-mod/thresholds.json) defines task success, latency, resource growth, any regression, a 50-tick monitoring window, and review-frequency calibration. The code supports explicit proposal ranking and stores provenance and snapshot/rollback artifacts. [Verification Memory](../skills/verification-memory/SKILL.md) discovers declared tests and connects the same verification fabric to scheduled checks and proposal evaluation.

This is why the manifest is an architectural primitive: a module's capability identity, state, dependencies, side effects and executable checks participate in its lifecycle.

## Homeostasis — repair through normal organ function

The immune organ defines a patrol, station accumulation, fix queue, jam state and measured dashboard fragments. Patrol compares reported facets with the corresponding station thresholds; a bounded repair path invokes the organ's normal activity pass. That preserves the same state semantics used during ordinary operation. The jam signal feeds workload deferral and appears visibly alongside the pulse.

The hypothalamus supplies set-point regulation, the claustrum integrates coherence observations, and the glymphatic organ compares stores and routes for clearance. Together they give the runtime systemic maintenance functions distinct from conversational reasoning.

Start with [Immune System](../skills/immune-system-memory/SKILL.md), [Hypothalamus](../skills/hypothalamus-memory/SKILL.md), [Claustrum](../skills/claustrum-memory/SKILL.md) and [Glymphatic](../skills/glymphatic-memory/SKILL.md).

## Operator observability

The live dashboard aggregates organ-generated fragments into a single view of the runtime's measured state. The [dashboard server](../scripts/dashboard-server.py) uses a loopback service with authenticated read endpoints and a token-gated regeneration operation; supervision definitions ship with the repository. Its Subconscious endpoint provides a read-only snapshot of recorded turn history, health, affect and other measured activity.

This design makes the harness suitable for deeper investigation through source, state, receipts and tests, not just its neuroscience-inspired terminology.

Continue with [Technical analysis](TECHNICAL_ANALYSIS.md) for the architecture-wide engineering interpretation.
