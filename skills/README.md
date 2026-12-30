# Organ packages

[Repository home](../README.md) · [Complete organ atlas](../docs/ORGAN_ATLAS.md)

The 23 organ packages represent separately maintained cognitive functions. Each carries its own capability manifest, state interfaces and declared verification paths. A package's SKILL.md is the operational contract; the organ atlas is the descriptive guide.

| Function | Packages |
|---|---|
| Experience and memory | [Hippocampus](hippocampus-memory/) · [Memory Well](memory-well/) · [Mnemonic Membrane](mnemonic-membrane/) · [Social Memory](social-memory/) |
| Learning and behavior | [Amygdala](amygdala-memory/) · [VTA](vta-memory/) · [Basal Ganglia](basal-ganglia-memory/) · [Cerebellum](cerebellum-memory/) |
| Attention and executive control | [Thalamus](thalamus-memory/) · [PFC](prefrontal-cortex-memory/) · [Anterior Cingulate](anterior-cingulate-memory/) · [ACC Error](acc-error-memory/) · [Insula](insula-memory/) · [Executive Function](executive-function/) |
| Systemic regulation | [Heartbeat](heartbeat-memory/) · [Hypothalamus](hypothalamus-memory/) · [Claustrum](claustrum-memory/) · [Glymphatic](glymphatic-memory/) · [Immune System](immune-system-memory/) · [Subconscious](subconscious/) |
| Verification and developmental systems | [Verification Memory](verification-memory/) · [Self-Mod Runner](self-mod-runner/) · [Womb](womb-memory/) |

The separate [Turn Boundary](turn-boundary/) package provides explicit turn-level integration with its own protocol and tests.

Read [Architecture](../docs/ARCHITECTURE.md) to understand the common event and state mechanisms before inspecting individual packages.
