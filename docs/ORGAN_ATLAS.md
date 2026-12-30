# Organ atlas — every component of the cognitive harness

[Documentation home](README.md) · [Architecture](ARCHITECTURE.md) · [Advanced systems](ADVANCED_SYSTEMS.md)

The public source snapshot (December 19, 2026) contains 23 organ manifests, plus a separate Turn Boundary skill and two core manifests. The entries below use the version, capabilities, state declarations, dependencies, side effects and test paths directly from each published manifest. Descriptive roles summarize the corresponding source and skill contracts.

## Roster at a glance

| Organ | Family | Manifest version |
|---|---|---|
| [Hippocampus](#hippocampus-memory) | Experience and memory | `3.9.0` |
| [Memory Well](#memory-well) | Experience and memory | `0.1.0` |
| [Mnemonic Membrane](#mnemonic-membrane) | Experience and memory | `1.0.0` |
| [Social Memory](#social-memory) | Experience and memory | `1.1.0` |
| [Amygdala](#amygdala-memory) | Learning and behavior | `1.8.0` |
| [Ventral Tegmental Area (VTA)](#vta-memory) | Learning and behavior | `1.3.0` |
| [Basal Ganglia](#basal-ganglia-memory) | Learning and behavior | `0.3.0` |
| [Cerebellum](#cerebellum-memory) | Learning and behavior | `1.1.0` |
| [Thalamus](#thalamus-memory) | Attention and metacognition | `1.1.0` |
| [Prefrontal Cortex](#prefrontal-cortex-memory) | Attention and metacognition | `1.0.0` |
| [Anterior Cingulate — conflict](#anterior-cingulate-memory) | Attention and metacognition | `1.0.0` |
| [Anterior Cingulate — confirmed error](#acc-error-memory) | Attention and metacognition | `1.0.0` |
| [Insula](#insula-memory) | Attention and metacognition | `0.3.0` |
| [Executive Function](#executive-function) | Attention and metacognition | `0.1.0` |
| [Heartbeat](#heartbeat-memory) | Regulation and observability | `1.0.0` |
| [Hypothalamus](#hypothalamus-memory) | Regulation and observability | `1.0.0` |
| [Claustrum](#claustrum-memory) | Regulation and observability | `1.0.0` |
| [Glymphatic System](#glymphatic-memory) | Regulation and observability | `1.0.0` |
| [Immune System](#immune-system-memory) | Regulation and observability | `1.2.0` |
| [Subconscious](#subconscious) | Regulation and observability | `1.0.0` |
| [Verification Memory](#verification-memory) | Verification and development | `1.0.0` |
| [Self-Mod Runner](#self-mod-runner) | Verification and development | `0.1.0` |
| [Womb](#womb-memory) | Verification and development | `1.0.0` |

## hippocampus-memory

**Hippocampus — Experience and memory.** Maintains interpreted episodic memory, importance-based encoding, decay, replay and consolidation into longer-lived patterns. Its core synchronization and reflection surfaces let ongoing experience shape the context the agent uses.

**Inspect:** [skill contract](../skills/hippocampus-memory/SKILL.md) · [capability manifest](../skills/hippocampus-memory/capability-manifest.json) · [implementation](../skills/hippocampus-memory/).

**Capabilities:** `episodic_encoding`, `episodic_retrieval`, `consolidation`, `replay_consolidation`, `decay`, `reflection`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `workspace_events` · `event` | `workspace/events` |
| Read | `core_memory` · `state_file`; optional | `memory/hippocampus-core.json` |
| Write | `core_sync` · `state_write` | `memory/hippocampus-core.json` |
| Write | `event_log` · `log_entry` | `memory/hippocampus-events.jsonl` |
| Write | `semantic_state` · `state_write` | `memory/semantic-state.json` |
| Write | `self_reflection` · `state_write` | `memory/self/*.md` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `spawns_inference`, `filesystem_write`.
**Declared tests:** [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [run_phase7_harness.sh](../tests/run_phase7_harness.sh), [test_hippocampus_load_core.sh](../tests/test_hippocampus_load_core.sh), [test_snapshot_tick.sh](../tests/test_snapshot_tick.sh), [test_hippocampus_replay.sh](../tests/test_hippocampus_replay.sh), [test_agent_storage_protocol.sh](../skills/hippocampus-memory/tests/test_agent_storage_protocol.sh).

## memory-well

**Memory Well — Experience and memory.** Provides the evidence layer: a chained append-only ledger, searchable derived index, registered coverage gaps and fidelity-aware citations. Capture-health and integrity-verification paths make the provenance of historical retrieval inspectable.

**Inspect:** [skill contract](../skills/memory-well/SKILL.md) · [capability manifest](../skills/memory-well/capability-manifest.json) · [implementation](../skills/memory-well/).

**Capabilities:** `append_only_ledger`, `gap_registration`, `citation_retrieval`, `integrity_verification`, `coverage_reporting`, `forward_capture`, `independent_capture_monitoring`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `conversation_sources` · `state_file` | `workspace conversation source files` |
| Read | `sweep_run_pair` · `state_file`; optional | `conversation-wire-sweep turns/results pair` |
| Write | `ledger` · `log_entry` | `workspace/memory-well/ledger.jsonl` |
| Write | `gap_registry` · `log_entry` | `workspace/memory-well/gaps.jsonl` |
| Write | `derived_index` · `state_write` | `workspace/memory-well/index.sqlite` |
| Write | `capture_watermark` · `state_write` | `workspace/memory-well/state/capture-watermarks/` |
| Write | `capture_health_signal` · `event` | `memory/brain-signals.jsonl` |
| Write | `monitor_receipt` · `state_write` | `workspace/run/memory-well-monitor.json` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `filesystem_write`.
**Declared tests:** [run-tests.sh](../tests/memory-well/run-tests.sh).

## mnemonic-membrane

**Mnemonic Membrane — Experience and memory.** An explicit opt-in interpreted-memory interface. Bounded recall gains and organ-specific response receipts distinguish remembered experience from new firsthand events. Separate evidence review and versioned reconsolidation keep interpretation and verbatim custody distinct.

**Inspect:** [skill contract](../skills/mnemonic-membrane/SKILL.md) · [capability manifest](../skills/mnemonic-membrane/capability-manifest.json) · [implementation](../skills/mnemonic-membrane/).

**Capabilities:** `interpreted_recall`, `attenuated_recall_gains`, `dream_evidence_review`, `drift_planning`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `hippocampus_index` · `state_file`; optional | `memory/hippocampus-state.json` |
| Read | `enable_marker` · `state_file`; optional | `.mnemonic-membrane-enabled` |
| Write | `recall_envelope` · `state_write` | `memory/mnemonic-recall.json` |
| Write | `dashboard_fragment` · `state_write` | `memory/dashboard-fragments/mnemonic.json` |

**Declared dependencies:** `hippocampus-memory` >=3.0.0, `memory-well` >=0.1.0.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [test_organ_roster.sh](../tests/test_organ_roster.sh).

## social-memory

**Social Memory — Experience and memory.** Models relationships through trust, affinity, contacts, open loops and social prediction error; its decay and retrieval operations make relational state persistent across interactions.

**Inspect:** [skill contract](../skills/social-memory/SKILL.md) · [capability manifest](../skills/social-memory/capability-manifest.json) · [implementation](../skills/social-memory/).

**Capabilities:** `relationship_tracking`, `theory_of_mind`, `open_loop_tracking`, `social_decay`, `social_prediction_error`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `social_events` · `event` | `workspace/events` |
| Read | `social_state` · `state_file`; optional | `memory/social-state.json` |
| Write | `social_state` · `state_write` | `memory/social-state.json` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `spawns_inference`, `filesystem_write`.
**Declared tests:** [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_social_relationships.sh](../tests/test_social_relationships.sh), [test_social_spe.sh](../tests/test_social_spe.sh).

## amygdala-memory

**Amygdala — Learning and behavior.** Represents affect using valence/arousal dimensions plus named emotion updates, tags salient events and decays affective state. These are inspectable cognitive variables consumed in wider learning and decision processes.

**Inspect:** [skill contract](../skills/amygdala-memory/SKILL.md) · [capability manifest](../skills/amygdala-memory/capability-manifest.json) · [implementation](../skills/amygdala-memory/).

**Capabilities:** `emotion_encoding`, `emotion_decay`, `valence_arousal_tracking`, `salience_tagging`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `emotional_events` · `event` | `workspace/events` |
| Read | `emotional_state` · `state_file`; optional | `memory/emotional-state.json` |
| Write | `emotional_state` · `state_write` | `memory/emotional-state.json` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `spawns_inference`, `filesystem_write`.
**Declared tests:** [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_amygdala_get_state.sh](../tests/test_amygdala_get_state.sh), [test_amygdala_salience.sh](../tests/test_amygdala_salience.sh).

## vta-memory

**Ventral Tegmental Area (VTA) — Learning and behavior.** Maintains reward, drive and anticipatory state. A temporal-difference reward-prediction error records the distinction between an expected reward and an observed one.

**Inspect:** [skill contract](../skills/vta-memory/SKILL.md) · [capability manifest](../skills/vta-memory/capability-manifest.json) · [implementation](../skills/vta-memory/).

**Capabilities:** `reward_tracking`, `drive_decay`, `anticipation`, `seeking`, `reward_prediction_error`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `reward_events` · `event` | `workspace/events` |
| Read | `reward_state` · `state_file`; optional | `memory/reward-state.json` |
| Write | `reward_state` · `state_write` | `memory/reward-state.json` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `spawns_inference`, `filesystem_write`.
**Declared tests:** [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_vta_get_drive.sh](../tests/test_vta_get_drive.sh), [test_vta_rpe.sh](../tests/test_vta_rpe.sh).

## basal-ganglia-memory

**Basal Ganglia — Learning and behavior.** Encodes and reinforces cue–routine–reward patterns, applies decay, and arbitrates competing actions with selection and no-go thresholds. Habit representation makes repeated successful behavior a persistent reusable pattern.

**Inspect:** [skill contract](../skills/basal-ganglia-memory/SKILL.md) · [capability manifest](../skills/basal-ganglia-memory/capability-manifest.json) · [implementation](../skills/basal-ganglia-memory/).

**Capabilities:** `habit_encoding`, `habit_reinforcement`, `habit_decay`, `selection_threshold_gating`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `habit_events` · `event` | `workspace/events` |
| Read | `habit_state` · `state_file`; optional | `memory/habit-state.json` |
| Write | `habit_state` · `state_write` | `memory/habit-state.json` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `spawns_inference`, `filesystem_write`.
**Declared tests:** [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_basal_ganglia_habits.sh](../tests/test_basal_ganglia_habits.sh), [test_bg_threshold.sh](../tests/test_bg_threshold.sh).

## cerebellum-memory

**Cerebellum — Learning and behavior.** Calibrates procedural execution with measured precision, smoothness and forward-model prediction error; periodic refinement gives skill execution its own learning channel.

**Inspect:** [skill contract](../skills/cerebellum-memory/SKILL.md) · [capability manifest](../skills/cerebellum-memory/capability-manifest.json) · [implementation](../skills/cerebellum-memory/).

**Capabilities:** `procedural_calibration`, `precision_tracking`, `smoothness_ema`, `forward_model_prediction`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `execution_events` · `event` | `workspace/events` |
| Read | `cerebellum_state` · `state_file`; optional | `memory/cerebellum-state.json` |
| Write | `cerebellum_state` · `state_write` | `memory/cerebellum-state.json` |

**Declared dependencies:** `basal-ganglia-memory` >=0.2.0.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_cerebellum_calibration.sh](../tests/test_cerebellum_calibration.sh), [test_cerebellum_prediction.sh](../tests/test_cerebellum_prediction.sh).

## thalamus-memory

**Thalamus — Attention and metacognition.** Routes signals according to goal relevance, novelty, urgency and executive headroom with circadian modulation. It provides bidirectional feedback, global neuromodulation and workspace broadcast, and preserves dispatch receipts.

**Inspect:** [skill contract](../skills/thalamus-memory/SKILL.md) · [capability manifest](../skills/thalamus-memory/capability-manifest.json) · [implementation](../skills/thalamus-memory/).

**Capabilities:** `attentional_gating`, `signal_routing`, `cross_module_dispatch`, `relevance_scoring`, `circadian_gain_modulation`, `global_neuromodulation`, `global_workspace_broadcast`, `bidirectional_relay`, `cortico_thalamic_feedback`, `durable_dispatch_receipts`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `brain_signals` · `event` | `memory/brain-signals.jsonl` |
| Read | `pfc_state` · `state_file`; optional | `memory/pfc-state.json` |
| Read | `executive_load` · `state_file`; optional | `memory/executive-load.json` |
| Read | `thalamus_state` · `state_file`; optional | `memory/thalamus-state.json` |
| Read | `memory_well_health_observation` · `state_file`; optional | `workspace/run/memory-well-monitor.json` |
| Write | `thalamus_state` · `state_write` | `memory/thalamus-state.json` |
| Write | `dispatched_signals` · `event` | `target skill scripts (via route-signals.sh)` |
| Write | `memory_well_health_receipt` · `state_write` | `workspace/run/memory-well-thalamus.json` |
| Write | `dispatch_receipts` · `state_write` | `memory/thalamus-delivery-receipts/*.json` |

**Declared dependencies:** `prefrontal-cortex-memory` >=1.0.0.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [test_thalamus_gate.sh](../tests/test_thalamus_gate.sh), [test_thalamus_relay.sh](../tests/test_thalamus_relay.sh), [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_neuromod_state.sh](../tests/test_neuromod_state.sh), [test_workspace_broadcast.sh](../tests/test_workspace_broadcast.sh), [test_gate_neuromod.sh](../tests/test_gate_neuromod.sh), [test_thalamus_delivery_receipts.sh](../tests/test_thalamus_delivery_receipts.sh).

## prefrontal-cortex-memory

**Prefrontal Cortex — Attention and metacognition.** Maintains goals, inhibition and executive arbitration. Its decision logic reads other organ states and scores options; its filtering path records how incoming material is tagged before memory processing.

**Inspect:** [skill contract](../skills/prefrontal-cortex-memory/SKILL.md) · [capability manifest](../skills/prefrontal-cortex-memory/capability-manifest.json) · [implementation](../skills/prefrontal-cortex-memory/).

**Capabilities:** `goal_tracking`, `inhibition_control`, `executive_arbitration`, `executive_load_decay`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `pfc_state` · `state_file` | `memory/pfc-state.json` |
| Read | `interoceptive_state` · `state_file`; optional | `memory/interoceptive-state.json` |
| Read | `reward_state` · `state_file`; optional | `memory/reward-state.json` |
| Read | `emotional_state` · `state_file`; optional | `memory/emotional-state.json` |
| Read | `conflict_state` · `state_file`; optional | `memory/conflict-state.json` |
| Read | `acc_state` · `state_file`; optional | `memory/acc-state.json` |
| Read | `habit_state` · `state_file`; optional | `memory/habit-state.json` |
| Read | `cerebellum_state` · `state_file`; optional | `memory/cerebellum-state.json` |
| Read | `social_state` · `state_file`; optional | `memory/social-state.json` |
| Read | `arbitration_options` · `scalar` | `decide.sh:--options` |
| Write | `pfc_state` · `state_write` | `memory/pfc-state.json` |
| Write | `decision` · `scalar` | `decide.sh:stdout` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [pfc_decide_harness.sh](../tests/pfc_decide_harness.sh), [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_pfc_get_state.sh](../tests/test_pfc_get_state.sh).

## anterior-cingulate-memory

**Anterior Cingulate — conflict — Attention and metacognition.** Records predictive conflicts, ambiguity and uncertainty while decisions are being formed. This attention-warning state is independent of the confirmed-error record maintained by the companion ACC organ.

**Inspect:** [skill contract](../skills/anterior-cingulate-memory/SKILL.md) · [capability manifest](../skills/anterior-cingulate-memory/capability-manifest.json) · [implementation](../skills/anterior-cingulate-memory/).

**Capabilities:** `conflict_detection`, `uncertainty_monitoring`, `attention_flagging`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `conflict_events` · `event` | `workspace/events` |
| Read | `conflict_state` · `state_file`; optional | `memory/conflict-state.json` |
| Write | `conflict_state` · `state_write` | `memory/conflict-state.json` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_acc_conflict_state.sh](../tests/test_acc_conflict_state.sh), [test_learning_signal_routes.sh](../tests/test_learning_signal_routes.sh).

## acc-error-memory

**Anterior Cingulate — confirmed error — Attention and metacognition.** Records confirmed mistakes, severity and recurring patterns, and makes lessons available to later reasoning and calibration. Together with predictive conflict it provides two temporal views of error correction.

**Inspect:** [skill contract](../skills/acc-error-memory/SKILL.md) · [capability manifest](../skills/acc-error-memory/capability-manifest.json) · [implementation](../skills/acc-error-memory/).

**Capabilities:** `error_logging`, `error_pattern_calibration`, `lesson_retrieval`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `error_events` · `event` | `workspace/events` |
| Read | `acc_state` · `state_file`; optional | `memory/acc-state.json` |
| Write | `acc_state` · `state_write` | `memory/acc-state.json` |

**Declared dependencies:** `anterior-cingulate-memory` >=1.0.0.
**Declared side effects:** `writes_shared_state`, `spawns_inference`, `filesystem_write`.
**Declared tests:** [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_acc_error_lessons.sh](../tests/test_acc_error_lessons.sh), [test_quick_check_loop.sh](../tests/test_quick_check_loop.sh).

## insula-memory

**Insula — Attention and metacognition.** Tracks internal-state and interoceptive proxies such as cognitive load, friction, coherence and prediction error. Its explicit process-stream feature extraction and Field score make recorded work patterns inspectable.

**Inspect:** [skill contract](../skills/insula-memory/SKILL.md) · [capability manifest](../skills/insula-memory/capability-manifest.json) · [implementation](../skills/insula-memory/).

**Capabilities:** `interoception`, `cognitive_load_sensing`, `context_saturation`, `interoceptive_prediction_error`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `sense_events` · `event` | `workspace/events` |
| Read | `interoceptive_state` · `state_file`; optional | `memory/interoceptive-state.json` |
| Write | `interoceptive_state` · `state_write` | `memory/interoceptive-state.json` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_insula_state.sh](../tests/test_insula_state.sh), [test_insula_discrepancy.sh](../tests/test_insula_discrepancy.sh), [test_process_stream_contradiction.sh](../tests/test_process_stream_contradiction.sh).

## executive-function

**Executive Function — Attention and metacognition.** Coordinates isolated reflection, goal proposal and promotion, and tracks the last executive cycle. The underlying executive foundation provides proposal arbitration and goal-outcome recording.

**Inspect:** [skill contract](../skills/executive-function/SKILL.md) · [capability manifest](../skills/executive-function/capability-manifest.json) · [implementation](../skills/executive-function/).

**Capabilities:** `isolated_reflection`, `goal_proposal`, `goal_promotion`, `daemon_cycle_entry`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `workspace_memory` · `state_file`; optional | `memory/` |
| Write | `cycle_marker` · `state_write` | `memory/executive/last-cycle.json` |
| Write | `goal_proposals` · `log_entry` | `memory/executive/goal-proposals.jsonl` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [run_phase2_harness.sh](../tests/run_phase2_harness.sh), [run_phase5_harness.sh](../tests/run_phase5_harness.sh), [run_phase6_harness.sh](../tests/run_phase6_harness.sh), [run_phase10_harness.sh](../tests/run_phase10_harness.sh).

## heartbeat-memory

**Heartbeat — Regulation and observability.** Coordinates periodic pulse and initiative activity, cooldowns and organ-face refresh. Its feedback rhythm connects the organs' maintained state to the dashboard and the larger runtime.

**Inspect:** [skill contract](../skills/heartbeat-memory/SKILL.md) · [capability manifest](../skills/heartbeat-memory/capability-manifest.json) · [implementation](../skills/heartbeat-memory/).

**Capabilities:** `autonomous_initiative`, `circadian_scheduling`, `option_cooldowns`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `heartbeat_state` · `state_file`; optional | `memory/heartbeat-state.json` |
| Read | `pfc_decision` · `scalar`; optional | `prefrontal-cortex-memory/decide.sh` |
| Write | `heartbeat_state` · `state_write` | `memory/heartbeat-state.json` |
| Write | `action` · `event` | `heartbeat/action` |

**Declared dependencies:** `prefrontal-cortex-memory` >=1.0.0.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [run_phase1_harness.sh](../tests/run_phase1_harness.sh), [test_heartbeat_get_state.sh](../tests/test_heartbeat_get_state.sh), [test_self_state_digest.sh](../tests/test_self_state_digest.sh).

## hypothalamus-memory

**Hypothalamus — Regulation and observability.** Owns regulatory set-points and observes health, interoceptive and pending-queue state. Corrective drives and the homeostasis ledger make regulation explicit.

**Inspect:** [skill contract](../skills/hypothalamus-memory/SKILL.md) · [capability manifest](../skills/hypothalamus-memory/capability-manifest.json) · [implementation](../skills/hypothalamus-memory/).

**Capabilities:** `homeostatic_regulation`, `set_point_ownership`, `corrective_drives`, `milieu_monitoring`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `helm_health` · `event` | `openclaw health` |
| Read | `interoceptive_state` · `state_file`; optional | `memory/interoceptive-state.json` |
| Read | `pending_queues` · `state_file`; optional | `memory/pending-*.json` |
| Write | `hypothalamus_state` · `state_write` | `memory/hypothalamus-state.json` |
| Write | `homeostasis_ledger` · `log_entry` | `memory/homeostasis-ledger.jsonl` |
| Write | `corrective_drives` · `event` | `core/gate (envelope ingress)` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [test_hypothalamus_regulation.sh](../tests/test_hypothalamus_regulation.sh).

## claustrum-memory

**Claustrum — Regulation and observability.** Binds state across organs into a shared cortical coherence view. Cross-organ observations, binding metrics and the binding ledger expose the integrative process.

**Inspect:** [skill contract](../skills/claustrum-memory/SKILL.md) · [capability manifest](../skills/claustrum-memory/capability-manifest.json) · [implementation](../skills/claustrum-memory/).

**Capabilities:** `cross_organ_binding`, `coherence_monitoring`, `global_workspace_state`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `organ_states` · `state_file` | `memory/*-state.json` |
| Read | `memory_well_health_observation` · `state_file`; optional | `workspace/run/memory-well-monitor.json` |
| Write | `cortical_binding` · `state_write` | `memory/cortical.json (binding section)` |
| Write | `claustrum_state` · `state_write` | `memory/claustrum-state.json` |
| Write | `binding_ledger` · `log_entry` | `memory/binding-ledger.jsonl` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [test_claustrum_binding.sh](../tests/test_claustrum_binding.sh).

## glymphatic-memory

**Glymphatic System — Regulation and observability.** Performs systemic clearance: backlog age, deadletter review, stale leases and orphan stores are reconciled against registered flow paths, with named archival and clearance records.

**Inspect:** [skill contract](../skills/glymphatic-memory/SKILL.md) · [capability manifest](../skills/glymphatic-memory/capability-manifest.json) · [implementation](../skills/glymphatic-memory/).

**Capabilities:** `systemic_clearance`, `backlog_age_audit`, `deadletter_review`, `stale_lease_reaping`, `orphan_store_reporting`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `flow_registry` · `state_file` | `core/gate/flows.json` |
| Read | `queue_stores` · `state_file`; optional | `memory/pending-*.json` |
| Read | `deadletter` · `state_file`; optional | `~/.openclaw/queue/deadletter` |
| Read | `gate_leases` · `state_file`; optional | `memory/gate-leases` |
| Write | `glymphatic_state` · `state_write` | `memory/glymphatic-state.json` |
| Write | `clearance_ledger` · `log_entry` | `memory/clearance-ledger.jsonl` |
| Write | `clearance_archive` · `state_write` | `memory/clearance-archive/` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [test_glymphatic_clearance.sh](../tests/test_glymphatic_clearance.sh).

## immune-system-memory

**Immune System — Regulation and observability.** Patrols measured aspects of organ health, accumulates immune-station signals, records a fix queue, and coordinates a jam state when repair is needed. Its observation and repair semantics are tied to each affected organ's normal activity pass.

**Inspect:** [skill contract](../skills/immune-system-memory/SKILL.md) · [capability manifest](../skills/immune-system-memory/capability-manifest.json) · [implementation](../skills/immune-system-memory/).

**Capabilities:** `organ_patrol`, `warning_escalation`, `station_accumulation`, `jam_detection`, `pending_signal_filtering`, `immune_state_face`, `dashboard_fragment_measurement`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `patrol_log` · `state_file`; optional | `memory/immune-patrol.log` |
| Read | `pending_memories` · `state_file`; optional | `memory/pending-memories.json` |
| Read | `organ_state_files` · `state_file`; optional | `memory/*-state.json` |
| Read | `dashboard_fragments` · `state_file`; optional | `memory/dashboard-fragments/*.json` |
| Write | `immune_stations` · `state_write` | `memory/immune-stations.json` |
| Write | `immune_fix_queue` · `state_write` | `memory/immune-fix-queue.json` |
| Write | `immune_jam` · `state_write` | `memory/immune-jam.json` |
| Write | `immune_face` · `state_write` | `IMMUNE_STATE.md` |
| Write | `pending_clean` · `state_write` | `memory/pending-clean.json` |
| Write | `pending_held` · `state_write` | `memory/pending-held.json` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [test_immune_system.sh](../tests/test_immune_system.sh), [test_organ_roster.sh](../tests/test_organ_roster.sh), [test_dashboard_measured_immune.sh](../tests/test_dashboard_measured_immune.sh).

## subconscious

**Subconscious — Regulation and observability.** Read-only integration of explicitly recorded thought and decision entries, pulse, affect, salience, organ health, gate verdict, proposals, memory depth and activity. The dashboard exposes a rolling twelve-entry view with compact historical observations.

**Inspect:** [skill contract](../skills/subconscious/SKILL.md) · [capability manifest](../skills/subconscious/capability-manifest.json) · [implementation](../skills/subconscious/).

**Capabilities:** `subconscious_snapshot`, `subconscious_ledger`, `organ_health_roster`, `salience_visualization`, `gate_verdict_surface`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `subconscious_ledger` · `state_file`; optional | `memory/thought-ledger.jsonl` |
| Read | `helm_health` · `state_file`; optional | `memory/helm-health.json` |
| Read | `organ_state` · `state_file`; optional | `memory/*-state.json (amygdala/insula/neuromod/thalamus and peers, read-only)` |
| Read | `gate_ledgers` · `state_file`; optional | `memory/provenance/events.jsonl + memory/brain-signals.jsonl` |
| Read | `self_mod_state` · `state_file`; optional | `memory/self-mod/ (proposals, autonomy, deferral)` |
| Write | `subconscious_snapshot` · `state_write` | `memory/subconscious.json` |
| Write | `subconscious_history` · `log_entry` | `memory/subconscious-history.jsonl` |
| Write | `subconscious_entry` · `log_entry` | `memory/thought-ledger.jsonl` |
| Write | `dashboard_fragment` · `state_write` | `memory/dashboard-fragments/subconscious.json` |

**Declared dependencies:** `heartbeat-memory` >=1.0.0.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [test_subconscious.sh](../tests/test_subconscious.sh), [test_organ_roster.sh](../tests/test_organ_roster.sh).

## verification-memory

**Verification Memory — Verification and development.** Discovers and executes declared module tests, persists verification results and supports both scheduled verification and proposal evaluation. It connects the runtime's capability contracts directly to executable evidence.

**Inspect:** [skill contract](../skills/verification-memory/SKILL.md) · [capability manifest](../skills/verification-memory/capability-manifest.json) · [implementation](../skills/verification-memory/).

**Capabilities:** `declared_test_discovery`, `regression_execution`, `verification_state`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `capability_manifests` · `state_file`; optional | `skills/*/capability-manifest.json` |
| Write | `verification_state` · `state_write` | `memory/verification-state.json` |
| Write | `verification_report` · `log_entry` | `memory/verification-report.jsonl` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [test_organ_roster.sh](../tests/test_organ_roster.sh), [test_verification_region.sh](../tests/test_verification_region.sh).

## self-mod-runner

**Self-Mod Runner — Verification and development.** Schedules proposal-cycle and post-deployment monitoring passes for the bounded self-modification pipeline. It couples deploy records, measured utility, monitoring outcomes and rollback learning.

**Inspect:** [skill contract](../skills/self-mod-runner/SKILL.md) · [capability manifest](../skills/self-mod-runner/capability-manifest.json) · [implementation](../skills/self-mod-runner/).

**Capabilities:** `post_deploy_monitor`, `pipeline_entry`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `deploy_records` · `state_file`; optional | `memory/self-mod/deploys/` |
| Read | `live_metrics` · `state_file`; optional | `memory/self-mod/live-metrics.json` |
| Write | `monitor_actions` · `log_entry` | `memory/self-mod/deploys/` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [run_phase3_harness.sh](../tests/run_phase3_harness.sh), [run_phase4_harness.sh](../tests/run_phase4_harness.sh), [run_phase8_harness.sh](../tests/run_phase8_harness.sh), [run_phase9_harness.sh](../tests/run_phase9_harness.sh), [test_health_context.sh](../tests/test_health_context.sh), [test_acc_calibration.sh](../tests/test_acc_calibration.sh), [test_autonomy_report.sh](../tests/test_autonomy_report.sh).

## womb-memory

**Womb — Verification and development.** A developmental subsystem for contracts, selective corpus admission, numerical readiness, sealed evaluation, lineage, foundation growth and recipient-specific development. Founder interfaces include distinct parental tensor specifications and Womb initialization contributions; birth and live duty are separately gated transitions.

**Inspect:** [skill contract](../skills/womb-memory/SKILL.md) · [capability manifest](../skills/womb-memory/capability-manifest.json) · [implementation](../skills/womb-memory/).

**Capabilities:** `gestation_registry`, `placenta_filtering`, `readiness_evaluation`, `barrier_probing`, `fine_tune_birth_dispatch`, `sealed_eval_birth_gate`, `stillbirth_archival`, `foundation_growth`, `experience_integration`, `consolidation_cycle`, `automatic_growth`, `organ_module_architecture`, `constitutional_bar_verification`, `feedstock_lot_verification`, `stability_qualification`, `bounded_block_training`, `verified_resume`, `counselor_screening`, `paper_reconciliation`, `developmental_reporting`, `environment_and_viability`, `duty_probation`, `reciprocal_conception_contact`, `inherited_reward_loop_fixture`, `fraternal_founder_staging`, `addressed_placental_deliveries`, `episodic_recall_fixture`, `inherited_child_flow_routing`.

**Declared interfaces**

| Direction | Name / type | Declared source or target |
|---|---|---|
| Read | `gestation_contracts` · `state_file` | `memory/womb-gate/` |
| Read | `corpus_inboxes` · `state_file`; optional | `memory/womb-corpus/` |
| Read | `flow_registry` · `state_file` | `core/gate/flows.json` |
| Write | `womb_state` · `state_write` | `memory/womb-state.json` |
| Write | `womb_ledger` · `log_entry` | `memory/womb-ledger.jsonl` |
| Write | `birth_registry` · `state_write` | `memory/womb-births/` |

**Declared dependencies:** No module dependencies in manifest.
**Declared side effects:** `writes_shared_state`, `filesystem_write`.
**Declared tests:** [test_womb_scaffold.sh](../skills/womb-memory/tests/test_womb_scaffold.sh), [test_womb_birth_gates.sh](../skills/womb-memory/tests/test_womb_birth_gates.sh), [run_womb_fixture_tests.sh](../skills/womb-memory/tests/run_womb_fixture_tests.sh).

## Supporting non-organ packages

- [Turn Boundary](../skills/turn-boundary/SKILL.md): builds a start-of-turn packet and checks completed recorded turns; see the [protocol](../skills/turn-boundary/PROTOCOL.md).
- [Core Executive](../core/executive/capability-manifest.json): isolated reflection, goal proposal and promotion.
- [Core Gate](../core/gate/capability-manifest.json): envelope ingress, flow registry enforcement, leases, conservation receipts and critical-envelope routing.

For detailed background on correspondence to biological functions, see [Neuroscience Mapping](../NEUROSCIENCE_MAPPING.md).
