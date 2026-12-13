---
name: mnemonic-membrane
description: Bidirectional interpreted memory interface with attenuated recall and selective dream evidence review.
---

# Mnemonic Membrane

Interpreted experience is the active memory layer; the Hippocampus index is its initial backing store. The existing Memory Well verbatim ledger is retained separately as an evidence archive. Ordinary recall never reads that archive. Exact historical evidence requests remain available through the existing audited well CLI; no original records are deleted.

Enable the experimental interface only with an authorized local `.mnemonic-membrane-enabled` marker in WORKSPACE. The existing Hippocampus consolidation pass invokes the planner once when enabled. It compares interpreted text against an initial interpreted baseline, ranks positive drift, and selects at most ceil(5% of the previously observed population). New memories establish their baseline; no change means no selection. This is a textual drift proxy, not calibrated semantic drift. Small sets round upward. The plan is local private state and contains interpreted baselines; never upload it. No verbatim is copied into it.

Use `python3 skills/mnemonic-membrane/scripts/membrane.py --workspace "$WORKSPACE" recall ID --salience 0.8 --relevance 0.7 --arousal 0.4 --repetitions 2` to obtain an interpreted recall envelope. Gains vary per organ and are bounded 0.05–0.35 of an equivalent original response. These are experimental defaults, not measured biological quantities. Consumers must apply the gains to the original response, keep origin=recall, and never count recall as new firsthand experience. All eleven planned organs have explicit recall entrypoints. An explicit classified request can drive a full or selective fixture cycle. Calibration and live acceptance remain outstanding.

During an authorized dream review, run the same command with `surface ID --archive ABSOLUTE_WELL_ROOT` for a selected memory only. This checks the current interpretation hash, plan freshness, ledger verification, full hash, linkage, sensitivity and verbatim fidelity. It emits evidence only to the local reviewer, never to the shared signal bus or scheduler logs. No automatic correction is made; human/agent semantic review and a versioned reconsolidation writer are still required. Missing references remain unresolved. A selected interpretation may drift without being wrong.

No scheduler is added. Do not enable live until acceptance and organ consumer wiring are complete. The old exact-quote acceptance battery is separate from the new interpreted-memory evaluation.

### First two organ consumers

Call the existing organ scripts with `--recall ID LABEL --intensity 1 --salience 0.8 --relevance 0.7 --arousal 0.4`. Amygdala scales every dimension delta; VTA applies muted tonic drive without updating firsthand reward counts or expected rewards. Both keep separate recall receipts and don't publish ordinary event signals. Each memory has a 15-minute per-organ cooldown and the rolling one-hour gain budget is 0.35 per organ, provisional anti-amplification limits. The recall-only lock does not yet coordinate with every pre-existing state writer; full concurrent-runtime validation remains necessary. The caller supplies labels/context; there is no automatic interpretation classifier yet.

### Rehearsal and importance

Basal Ganglia: `reinforce-habit.sh --recall MEMORY_ID reinforce:habit:HABIT_ID --intensity 1 --salience .8 --relevance .7 --arousal .4` (also weaken, procedure, suppression). This adjusts an existing item by the attenuated 12% headroom rule, without recording an execution or changing last-fired timestamps. Hippocampus: `load-core.sh --recall MEMORY_ID reinforce --intensity 1 --salience .8 --relevance .7 --arousal .4` (or weaken). It uses a provisional 10% headroom rule scaled by recall gain; it does not rewrite text or increment timesReinforced. Both inherit the recall-only budget and cooldown; concurrency with legacy writers remains a deployment gate. These entrypoints require a caller to associate a recalled memory with the target and direction; no automatic semantic classifier yet.

### Conflict, executive, and interoceptive recall

ACC uses `flag-attention.sh --recall MEMORY_ID conflict --intensity 1 --salience .8 --relevance .7 --arousal .4`. PFC uses `note-uncertainty.sh --recall MEMORY_ID uncertainty:OPTION_ID` with the same numeric arguments. Separate local receipts decay linearly over one hour and feed existing PFC arbitration: recalled conflict modestly favors dreaming, recalled uncertainty only dampens the named option. They never create firsthand conflicts, flags, or vetoes. Insula uses `update-state.sh --recall MEMORY_ID discord` (or another existing signal label), with the same arguments, and scales channel deltas without modifying prediction priors or signal counts. These are provisional bounded policies, not semantic classifiers.

### Remaining recall consumers

Social Memory: `log-interaction.sh --recall MEMORY_ID trust_up:RELATIONSHIP_ID` (trust_down, affinity_up, affinity_down) changes the selected measure modestly without changing contact timestamps, interaction counts, beliefs or social prediction error. Cerebellum: `log-execution.sh --recall MEMORY_ID ready:SKILL_ID` (or caution) updates a separate rehearsalReadiness field, visible in the existing calibration JSON, never empirical precision, smoothness, repetitions or prediction error. Both use their established state locks. Thalamus: `attention-filter.sh --recall MEMORY_ID attention` records a decaying recall-only attention weight returned by the recall envelope, not a novel external signal. Claustrum: `note-recall.sh MEMORY_ID coherence` (or discord) stages a decaying signed recall-coherence contribution, visible in the next binding pass without generating fresh incoherence or ACC events. All commands require the existing numeric recall arguments. These interfaces require explicit opt-in.

Basal Ganglia action selection can break a greedy tie when the marker exists and every tied option supplies an explicit `skill_id` linked to a calibrated skill. Only rehearsal from the past hour counts. The tie favors the largest difference between rehearsal readiness and measured precision. A skill without recent rehearsal contributes zero. Missing or invalid calibration preserves the original choice. Exploration, adjusted scores and the no-go threshold stay unchanged. Callers that omit skill links retain their existing behavior.

### Coordinated recall and versioned reconsolidation

`recall_cycle.py --workspace "$WORKSPACE"` accepts a JSON request on stdin with cycle_id, memory_id, interpretation_hash (SHA-256 of current interpreted text), salience, relevance, arousal, and responses keyed by organ (label and intensity). Relevant organs run in a deterministic order through existing recall entrypoints; omitted organs are not relevant. This is an explicit classified input, not automatic semantic classification. A durable cycle claim and per-organ receipts prevent automatic replay after a crash; an interrupted/partial cycle requires reconciliation, never silent rollback or retry. The receipt contains metadata, not memory text. A completed cycle is not proof of real-world experience.

`reconsolidate.py --workspace "$WORKSPACE"` accepts a JSON request on stdin with memory_id, expected_hash, content, and reason, after a substantive interpretation review during consolidation. It atomically updates the active interpreted version and preserves the previous one in interpretationHistory. It does not access or change the evidence archive, or increase firsthand counts. Prior citations must be semantically revalidated. The command is an explicit writer, not automatic inference, and does not independently attest that a dream occurred. Existing non-Membrane index writers must be migrated to the shared lock before live enablement; the versioned writer uses POSIX flock. The 5% evidence audit remains separate from ordinary reconsolidation.

### Read-only cycle review

Run `python3 scripts/recall_cycle.py --workspace "$WORKSPACE" --status CYCLE_ID` from this skill directory. Exit 0 identifies a complete receipt. Exit 2 covers missing, incomplete or invalid receipts. The command returns cycle and organ statuses without reading memory content or dispatching work. A dispatch in progress is uncertain. Reconcile the cycle ID with the organ's retained response record before drawing conclusions. An expired record does not prove that no effect occurred. Do not replay an uncertain effect.

If evidence does not support a proposed correction, keep the existing interpretation unchanged and record the review outcome separately. Reversion uses a new version and must retain the previous interpretation and its replacement hash.

### Read-only recall proposals

The default recall command is unchanged. In an authorized fixture with both .mnemonic-membrane-enabled and .mnemonic-proposals-enabled regular files, add `--propose CYCLE_ID` to the recall command to request a data-only proposal instead of the interpretation. Remove the proposals marker to disable suggestions. This option never starts a cycle, writes a receipt, invokes a provider or receives live conversation logs.

The literal-v1 rules accept up to three complete, unquoted clauses in at most 512 characters from one interpreted memory. They cover explicit emotion, conflict, uncertainty about a known option, skill readiness and trust direction. Unrecognized clauses, repeated organs, stale versions, missing target state and unsupported evidence cause abstention. Other organs require explicit classified input. A separate reviewer must decide whether any suggestion is justified. Do not pipe output directly to a writer.

The frozen 19-case synthetic set at 14f3e68 yielded eight exact suggestions, eleven abstentions and no incorrect emissions. Explicit controls covered all nine positives. Literal matching missed one paraphrased emotion. Precision was 8/8, positive coverage 8/9 and negative emissions 0/10. These are development fixtures designed by the implementer. They do not establish independent quality or benefit over the explicit control. No automatic classifier, provider integration, or rollout is enabled.
