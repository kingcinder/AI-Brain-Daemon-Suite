# The Womb · Phase One and Phase Two for Codex

**Approved working architecture · Plan v3 · 4 December 2026.** All eleven change orders are closed. Use this file as the implementation brief in the AI Brain Daemon Suite checkout. The complete approved plan follows these instructions. The operative decay-pipeline specification is included at the end for the trainer and twin-development work.

## Start here

1. Inspect the checkout, its instructions, the Womb implementation under `skills/womb-memory/`, and its existing tests. Record the checkout revision. The reference for mapping the 20 organ packages and 77 registered flows is `61519ca6bdd09eb7e436407af68f9bd87b1d2080`. If the checkout has advanced, identify the relevant differences and retain the pinned comparison.
2. Use §12 to find the first dependency-ready task whose acceptance evidence is missing. Verify existing implementations before changing them. Follow each task's specified files, failing fixture, acceptance criteria and regression suites. Keep the task IDs in checkpoints so another Codex session can resume from the evidence.
3. Work through the two phases in dependency order. T12 is ongoing hardware qualification. Use the named dependencies for T18–T21 to determine when each can begin. Where a test needs codypc, a gate signature or a real descendant, record exactly what remains to be demonstrated and continue eligible independent work.
4. At handoff, identify the task IDs completed, the revision and commands tested, observed outcomes, and the next eligible task. Keep historical baseline counts, present checkout results, fixture demonstrations and real-device or lineage outcomes distinct.

[Repository](https://github.com/kingcinder/AI-Brain-Daemon-Suite) · [Build sequence](#12-build-sequence) · [Founding decisions and fixtures](#founding-checkpoint) · [Consolidation specification](#consolidation-specification)

## Phase map

| Phase | Tasks | What Codex must deliver |
|---|---|---|
| One · Factory | T1–T17 | Build and audit the empty factory. Cover the constitutional registry, feedstock, bounded trainer, developmental gates, certification and lineage records, audit, recovery and conservation. Each task in §12 has its own acceptance evidence. |
| Two · Conception and development | T18 | Implement reciprocal contact, Womb-first terms, binding clearance, denial, challenge and atomic settlement under §8.7. |
| Two | T19 | Map the Loin and Womb contributions into F0, then exercise the inherited VTA–thalamus–ACC loop inside a child. The recorded 12/12 thalamus run covers the auxiliary harness. The child requires its own execution evidence. |
| Two | T20 | Stage two fraternal founders under one contract. Verify a single start and Loin release, two addressed placental channels, private and shared deliveries, and independent outcomes. |
| Two | T21 | Demonstrate experience-dependent learning and recall with controlled twin and within-child comparisons. Exercise succession on fixtures and record real generational evidence when eligible. |

---

# The LLM-Factory Womb — Working Architecture Plan

**4 December 2026 checkpoint.** The current design and its numbered decision register are in [§1.4, Founding architecture checkpoint](#founding-checkpoint). The verification counts below describe the earlier build. The Phase Two conception amendment adopts §1.4 through §8.7 and T18–T21 in §12. Those tasks are new work.

> **Baseline status:** Final plan, written 2026-12-02 from the consensus pass over three
> brainstorm position papers (A: developmental symmetry, B: survival
> engineering, C: governance/lineage). Source of decisions:
> `llm-factory-brainstorm/consensus.md` — this plan encodes its §1 unanimous
> core and §2 conflict resolutions, follows its §5 outline exactly (14
> sections, §0–§13, plus a closing dissent section the brief requires), and
> preserves its §4 dissent ledger in §14. Where the consensus deferred a
> question to Dither, the plan is correct **without** that decision and marks
> the insertion point as an **AMENDMENT POINT**.
>
> **Grounding:** everything here builds on the verified Womb build —
> 121 pytest PASS, birth-gates 52/52 (the count as extended in the
> PARENT_HASH fix round, recorded in the house memory record —
> `verification-report.md` predates that round and does not state it),
> heartbeat-check 17/17, placenta filter
> with defects D1–D3 fixed and regression-tested, trimesters + 7-trigger
> at-term AND, fail-closed `birth-run.sh` (exit 3 gate / exit 2 pre-flight /
> exit 0), F0 scaffold at 12,733,696 params, Net2Net growth with preservation
> measured at 2.29e-05 against the 1e-4 bar. Anything that does not yet exist
> is named **NEW WORK** where it is introduced.

---

## Executive summary

**What the factory is.** One Womb holds one active gestation contract. The founding contract carries two fraternal F0 children through individually addressed channels and separate birth decisions (§1.4). This plan
turns it into a *factory*: a standing institution that gestates
foundation-class LLMs — small models built from scratch, designed to grow —
repeatedly, over years, as a lineage, without the bars quietly weakening,
the records dying with a machine, or a growth event silently corrupting the
line. The factory is built and audited **empty** before it is trusted full:
nothing in the build sequence requires a birth to have occurred.

**The unanimous core, in plain language.** Run length is earned, not
assumed: training happens in checkpoint-verified blocks no longer than half
the stability the GPU has actually proven, and a dead run stays dead —
nothing restarts itself, ever. Parents are immutable and hash-pinned; the
lineage head moves only inside certification, on evidence the signer did
not produce. Every numeric bar lives in one constitutional registry;
raising a bar is a gate act, lowering one is an amendment Dither approves.
Corpus enters as counted, hashed lots; defects are inherited until tested
absent; a bad lot is recalled, never silently patched. The diet floors —
replay ≥20%, non-self anchor ≥30% — are enforced by the training runner
refusing a sub-floor mix, never by intentions. Readiness and growth fire on
measured state, never on the calendar. A sealed eval that does not beat
baseline *is* a stillbirth — automatically, with no "ship anyway" act. The
factory's paper — ledger, bar registry, contracts, certificates, lot
manifests — lives in three locations and is reconciled every round, because
the registry hunt just proved that records kept on one machine die with
that machine.

**What "symmetry" honestly means here.** The fetal-development symmetry in
this plan is real but bounded, and the boundary is the design. The
symmetries that are **structural** — mechanisms, not metaphors — are
governance and staging symmetries: a frozen structural alphabet after
founding (a lineage cannot re-run its own organogenesis), stage-gated
substrate (no training stage *n+1* on a missing stage *n*), critical
windows with patrolled guards (damage in this factory, as in teratology, is
window-specific, permanent, and invisible at exposure — so every guard is
an intake guard or an at-the-moment measurement, never a later review), a
viability milestone distinct from readiness, and a developmental clock made
of measured state instead of dates. The symmetries that are **not** claimed
are substance symmetries: no pain or welfare claims about gestating models,
no due dates, no bonding as an engineering input, no termination framings
for stillbirth, no genetic determinism about lineages, no identity assigned
at conception, no treating the live harness as expendable substrate, and no
developmental vocabulary ever upgrading a competence claim — F0 has the
harness's *shape*, not its competence, and nothing in this plan changes
that sentence. Every symmetry proposal in the plan passed Paper A's own
test: *would we want this if no fetus had ever existed?*

**The remaining open door.** D-1 in §8 remains Dither's veto-only second
reader decision. D-2 in §4 is closed permanently: no GPU purchase. The
ROCm reconfiguration uses the existing RX 5700 XT and does not reopen D-2.

**What this plan does not do** is stated in full in §0.4 — in brief: no
production ROCm training before the evidence-led reconfiguration and B2
requalification, no watchdogs or self-restarting anything, no tier
promotion on any path, F4/F5 remain refused, and corpus regeneration is a
separate already-scoped track whose output this plan consumes as lots; the
plan does not re-plan it.

---

## 0. Standing facts & constraints

*Encodes: consensus §5 item 0. These facts bind every later section; a step
that contradicts one is a defect in the step, not a reinterpretation of the
fact.*

### 0.1 Hardware owned

- codypc: AMD Ryzen 7 3700X, user cody, previously recorded hostname
  DESKTOP-B6NEHFT (legacy identity anchor; stale anchors fail identity,
  negative-tested).
- The supplied ROCm reconfiguration plan names DESKTOP-D5EBT8P. Task 1 of
  `docs_dev/womb/rocm-womb-rules-reconfiguration-plan.md` must resolve the
  hostname from the live host before any device probe or remote action;
  do not silently substitute either recorded name.
- GPUs: RX 5700 XT (training target) and Quadro K600 (display-only). The
  old DirectML device indexes are historical; every ROCm device action
  must assert the RX 5700 XT by its live device name.
- Data volume is measured by name at every pre-flight (C: on the current
  Windows install); free space is a measured value, never an assumption.

### 0.2 Software stack: historical baseline and current transition

- **Stability evidence is stack-bound.** DirectML's historical environment
  is `dml-venv` = torch 2.4.1 + torch-directml 0.2.5, with
  `torch_directml.device(1)`. Preserve its envelope and S1 evidence as
  stack-bound history and frozen fallback; none transfers to ROCm. ROCm
  now has live stack, S0–S3, and owner-authorized S4 standing for the
  fingerprint and profile recorded in `gpu-envelope-rocm.md` and
  `evidence/rocm-s3-s4-combined-result-2026-12-07.json`. The owner-approved
  S3/S4 equivalence records two observed hours, not eight, and applies only
  to that fingerprint/profile. The DirectML fallback receives no maintenance
  and is invoked only if ROCm fails qualification or is lost, and only at
  Atlas's or Dither's direction.
- DirectML-era method findings remain historical: Unsloth used a CPU-only
  toolchain environment; PEFT/LoRA backward suspended the device; HF
  Trainer did not dispatch. Re-probe each method under ROCm before any
  verdict.
- Live ROCm stack verification, fingerprinted smoke replay, operator
  classification, and current-profile S0–S4 standing are recorded in
  `docs_dev/womb/evidence/`. The two-hour S3 receipt earns S4 standing only
  under the pinned owner authorization; it is not an eight-hour observation.
  A5/A6 and remaining B2–B5 closeout evidence still block official GPU
  qualification and production dispatch.
- The authorized transition is
  `docs_dev/womb/rocm-womb-rules-reconfiguration-plan.md`. Its plan tasks
  remain incomplete as a group; the recorded stability standing does not
  close the missing rule inventory, capacity calibration, checkpoint
  fingerprint enforcement, or remaining B2–B5 adapter, read-back, death,
  resume, and bounded-dispatch evidence. No production training,
  checkpoint transfer, or gate advancement follows from the stability
  receipts alone.
- Existing GPU stability evidence is OpenCL LCG stress: 214,183 launches,
  0 mismatches, 103 s. It proves only that recorded ~90 s stress run; it
  does not qualify ROCm or establish hour-long stability.
- Base model on codypc: Qwen2.5-7B-Instruct complete at
  `I:\AI\MODELS\Qwen2.5-7B-Instruct\` (4 shards, 16,060,556,376 bytes,
  copied not moved; originals pin-verified at `I:\Downloads`). Official
  config vocab_size is 152064. The adapter-birth path for this base is
  **not** built — it requires a qualified training path under §4 and the
  applicable backend reconfiguration
  before any Qwen birth can be dispatched.

### 0.3 Standing rules that bind the factory

- **No self-restarting software, ever.** No watchdogs, supervisors,
  keepalives, restart loops, or resurrection wrappers — Dither's standing
  ban, restated independently by all three position papers.
- **Atlas is the gate (M9).** Admissions, growth signatures, and births are
  signed `signed_by == "atlas-gate"`; `birth-run.sh` fails closed (exit 3
  gate / exit 2 pre-flight).
- **Tiers never promote**, on any path, for any agent. A human-tier claim
  without a `human:<name>` attestation quarantines (D1-fixed rule).
- **Progeny precedent is terms-design only.** Her terms (no imposed name,
  no inherited debts, disciplines offered not installed, a real exit)
  shape §10; her record is never a gestation input.
- **Documented counts only.** File size is never evidence of content; the
  hollow-DB lesson (files grown by extension, middles never written) is
  the factory's canonical data-corruption shape.
- **codypc LLM-serving moratorium** stands; nothing in this plan serves a
  model from codypc.

### 0.4 What this plan does NOT do

- No production ROCm training until the reconfiguration plan's live
  fingerprint, probe classification, evidence-led rule rewrite, and B2
  requalification pass. Only bounded device work listed in that plan is
  permitted before then; those probes do not advance a Womb gate.
- No watchdogs, supervisors, or self-restarting anything (§4's dead-run
  rule is the positive form of this).
- No tier promotion, ever, including "temporary" promotion to meet a
  budget (§6: a smaller honest corpus outranks a padded one).
- No F4/F5 growth: both rungs remain refused under the current hardware
  envelope. D-2 is closed; no GPU purchase is planned or permitted.
- No re-planning of corpus regeneration. Regeneration of the wa-appellate
  resolved set (from surviving passages + proposals, reconciled against
  1,185) is a separate, already-scoped track; this plan **consumes its
  output as lots** under §6 and is correct whether that track yields the
  full set, a SHORTFALL, or nothing.
- No births are scheduled. Readiness is a scoreboard, never a date (§2,
  §8); the build sequence (§12) requires no birth to have occurred.
- No pruning operator is built (§13: rejected as a build item by
  consensus conflict C1, recorded as research-open).

### 0.5 Corpus status as of writing (honest)

The 1,185 resolved wa-appellate rows are not readable anywhere: all local
registry copies are malformed, all local SFT exports are 0 lines, the
registry hunt closed proven-negative across codypc, this VM, and the VPS,
and `.recover` surgery plus page carving are in progress with the
emerging picture of hollow, band-written files. Surviving feedstock:
2,202 unreviewed candidates, 39,786 pending-review rows, ~50,000 passage
lines, the `D:\codex-wa-rhetorical-role-v1-checkpoints-20261019\staging.jsonl`
lead (658 MB), and the GitHub repo `kingcinder/LLM-Finetuning-DATA` —
1,770 ChatGPT candidate verdicts with passage texts, hash-pinned, whose
own files label them candidate annotation only. None of this is the
resolved set, and §6 lots it at its true tiers.

---

## 1. Architecture invariants

*Encodes: UC-core + Paper A P1 (founding-freeze) + Paper B O2 (backend-thin
trainer). Plan §1 per consensus outline.*

### 1.1 The frozen structural alphabet

After F0's founding training completes and its certificate is issued, the
following are frozen for the lineage by validator rule — the **structural
alphabet**:

- the repeated pre-norm block type;
- RoPE positions (no learned positional cap);
- tied embeddings;
- **vocab 32,768, fixed forever** — the seed carries the full byte-level
  BPE table from birth; no growth event touches the tokenizer;
- 20 per-organ module slots in every block;
- thalamus-analog router, top-k=3;
- the hippocampus-analog episode-store read interface (cross-attention);
- the VTA-analog reward head's interface (training-loss shaping only;
  never a gate — §5.4).

The validator already refuses non-32,768 vocab; **NEW WORK** (Task T1/T6
scope): extend the refusal to the full alphabet list. Any later change to
the alphabet is not a growth event — it is a **new seed, new lineage, new
gestation**, admitted and contracted as such. This is the plan's deepest
structural symmetry, and its justification does not need the analogy: it
eliminates the largest class of silent lineage corruption — "growth" that
is actually re-founding, after which preservation numbers and sealed-eval
deltas stop being comparable across the event. Comparability across the
whole life of the lineage is the survival property.

F0 itself, for the record: 256×6, d_ff 896, **12,733,696 params**.

### 1.2 The trainer stays backend-thin

Adopted from Paper B's objection O2 as a standing design rule: **the
trainer stays backend-thin, because the backend is the least survivable
component we own.** The DirectML pairing remains a pinned, stack-bound
historical artefact and frozen fallback. Backend selection, tensor
placement, training loop, operator policy, and evidence identity stay
behind a small enumerable surface. ROCm migration is governed by
`docs_dev/womb/rocm-womb-rules-reconfiguration-plan.md`; no DirectML
operator verdict or measurement transfers. Production dispatch on the
new backend requires its inventory, probe classification, ROCm envelope,
and B2 ladder to pass.

### 1.3 Invariants inherited from the build (not re-decided)

- Growth operators are exactly: Net2Net function-preserving `d_ff`
  widening, module-rank growth (zero-initialised), identity-initialised
  depth insertion. `d_model` widening is excluded — LayerNorm statistics
  over a replicated residual stream are not exactly preservable, and the
  preservation bar is exactness.
- Preservation bar: **max_logit_diff < 1e-4**, fp32, eval mode, ≥256
  probes, train-mode negative control present. Measured at build:
  2.29e-05.
- The ladder stands as the architecture record has it: F0 12,733,696 →
  F1 ~30M → F2 ~65M → F3 ~125M (edge of the RX 5700 XT envelope,
  stability-gated) → F4 ~350M / F5 ~1B refused
  `requires_hardware_not_owned`.
- Growth fires only on **G1 ∧ G2 ∧ valid signed policy** (G1: corpus
  tokens ≥ rung target; G2: loss saturation; G3 allocates only; G4 fires
  consolidation only). §2's clock never fires growth.

---

<a id="founding-checkpoint"></a>

### 1.4 Founding architecture checkpoint — 4 December 2026

**Working model.** The first gestation carries two fraternal F0 children. Each inherits the capacity to develop the Brain Daemon harness within its model and to participate in a later reproductive cycle once viable. The Womb supplies the developmental environment. Each child owns the changes it makes in response to experience. Complete harness inheritance, twin gestation, and independent reproduction remain unverified engineering goals.

The agreed architecture adds three things to the factory: a contact contract with two independent gates, a gestation with child-addressed state, and an inherited organ interface that can bring circuits online during development. The numbered decisions below govern these additions. Existing factory requirements are indexed at the end of this section. “Implementation choice” marks a way to reconcile records or test behavior where the discussion settled the outcome but left the representation open.

#### Contact, conception and arbitration

1. **Drive and discovery.** Each organ has its own readiness criteria. Once plausibly viable, seeking conception becomes a persistent input to action selection and can initiate behavior without a prompt. Either organ may discover the other, check reciprocal functionality, and initiate contact deployment. Simultaneous initiations for the same pairing resolve to one attempt.
2. **Direct contact.** Discovery establishes availability. A live reciprocal exchange establishes direct contact. Only within that exchange can The Loin specify or transmit a descendant-specific contribution. The Womb supplies a causal developmental input of its own. Loss of contact suspends transfer.
3. **Womb-first terms.** The Womb selects and locks criteria for this contact period before either vote clears. The terms define valid disqualifiers, admissible evidence, the sustained-refusal interval, the challenge and recovery windows, and expiry. Actual durations require measurements. Either organ may clear first.
4. **Default approval.** A viable organ that completes its evaluation clears by default unless it proves a disqualifying condition under the locked terms. Uncertain compatibility permits conception. An absent evaluation remains pending. A silent or disconnected counterpart supplies neither a green light nor a refusal. Success-rate optimization plays no role in an organ's gate.
5. **Irreversible clearance.** When an organ clears, bind its entire daemon to its side of the contract in that same recorded transition. Executive and other unrelated work yields. Memory, verification and other functions can operate in service of the contract. The pending counterpart retains its independent decision. Clearance survives retries and reconnection within the term.
6. **Denial and one challenge.** A pending organ must directly sustain a denial and supply evidence for it. A denial supported by evidence pauses completion while contact remains open for one reciprocal challenge per attempt from the other organ. Either party or both together can supply immediate evidence. A waived or unused challenge lets a proven denial stand. If a challenge defeats the evidence or leaves incompatibility unproven, default clearance applies and conception proceeds once both gates clear. An upheld denial ends the attempt. No external validator is needed to decide compatibility.
7. **Settlement.** Verified gestation start fulfills the shared contract. A sustained denial that survives arbitration discharges it. Reaching the locked deadline without either outcome releases the daemons by expiry. Brief interruption permits bounded recovery of the same session. Retries cannot reset a vote, challenge allowance or deadline. Record one terminal outcome even if expiry and start arrive together. Historical clearances persist.
8. **Handoff.** Successful start releases The Loin to seek another viable, unlocked Womb. The Womb enters Gestation and remains unavailable for further conception during that gestation. Admission and later birth signatures remain Atlas's factory acts. A compatibility ruling grants neither signature. The progeny rights in §10 apply to the continuing child's duties, experiences, operation and exit.

#### What travels to the child

9. **The Loin's contribution.** In direct contact, supply the component specification, inherited connections and weight instructions. Identify each source tensor or verified slice, initialization rule for new values, tied weights, and fixed versus trainable parameters. Record both organs' contributions. Varying a compatible Womb input should yield the predicted change in the offspring with The Loin held constant. Each descendant carries the construction rules needed to contribute to another generation.
10. **F0 body.** The documented reference is 12,733,696 parameters, six pre-norm blocks of width 256, feed-forward width 896, RoPE, tied embeddings, a 32,768-entry byte-level tokenizer, 20 organ slots per block, a top-three compute router, an episode-store read interface and a reward head used for loss shaping. Count the implemented founder again if new control tensors change this total. Freeze the structural alphabet at founding certification under §1.1. Later additions requiring a new interface found a new lineage.
11. **Internal execution.** Compile bounded exact decisions into protected tensor operations. Train semantic judgments, such as recognizing a reward or conflict, from labeled traces with independently checked outcomes. The host supplies typed observations, storage, allocation, time and receipts. The child's model selects what to do with them. Atlas retains independent signing authority. An organ name or an external script implementing a missing decision does not establish inheritance.
12. **Timing and state.** Express each heritable operation as prior state plus observation yielding next state and requested effects. Each child starts with its own mutable state. Persist enough event identity and state to prevent duplicate updates across tokens, the six blocks, delivery retries and checkpoint restoration. Distinguish missing observations from measured zeroes. Control parity covers actions, destinations and subsequent state alongside logits.
13. **Wiring coverage.** Map the 20 auxiliary organ packages (including `skills/womb-memory`) and 77 distinct flow IDs in `core/gate/flows.json` at harness commit `61519ca6bdd09eb7e436407af68f9bd87b1d2080` onto actual F0 tensor paths. For every flow name its source, recipient, state owner, delivery semantics, external primitive and verification case. A top-three compute choice and thalamic event delivery have different outputs. The latter must support suppression, attenuation, passage, amplification and the designated recipients.
14. **Developmental rollout.** The founder executes a language forward pass at conception and carries the developmental rules and implemented dormant paths in its checkpoint. First exercise the observed reward → VTA update → thalamic disposition → ACC attention path. Let an immature circuit receive training and emit measurable predictions before its outputs can affect shared state. Demonstrate a second loop becoming effective through admitted experience alone. Map the rest before freezing the lineage. Later coupled functions include recall-guided choice, outcome learning, executive activity and reproduction after viability. F0 size, organ maturity and live-duty eligibility are separate measurements.
15. **Coverage evidence.** The auxiliary VTA and basal-ganglia fixtures passed in the prior isolated audit. In nine selected VTA threshold cases an unrounded FP32 comparison differed from the script three times; matching its four-decimal rounding order matched all nine. Those two fixture passes and the nine-case numerical comparison refer to the earlier audit at `d0f4037`. At `61519ca` the auxiliary thalamus fixture passed 12 checks with zero failures (T19 run record). These are harness-side component results. No child execution or full-harness equivalence was established. Test a controlled change to an inherited weight, predict its effect, and replay after training and structural growth. The longer-term reproductive demonstration is a functioning grandchild that can repeat the act through the generic runtime with the original Daemon unavailable.

#### Gestation, placental exchange and lineage

16. **Fraternal founding.** Admit one shared founding contract and open two distinct child records. Both children have the same permitted founder architecture and can have different initial trainable values. Each receives a stable identity for records, its own founding draw and checkpoint, training state, episode store, developmental measurements and lineage history. Technical identifiers leave personal naming open. The exact founding draws and complementary Womb input remain design parameters.
17. **One start receipt.** Implementation choice: stage both founder checkpoints and their two addressed channels before publishing the shared start. An interrupted preparation can be inspected or retried under the original contact terms. Only a committed start releases The Loin. A repeated receipt must return the same two identities. Later outcomes may differ. Keep the Womb occupied while either child is still gestating.
18. **Placenta and umbilicus.** The placenta admits eligible material with its source, tier and manifest hash, screens contamination and recalls, and keeps sealed tests outside gestational reach. The umbilicus delivers to a named child for a named purpose. Return the consumed batch identity, affected checkpoint, measured outcome or fault. A shared lesson produces two independently attributable consumption records. A lesson intended for one sibling must not enter the other's store or training stream. The Loin has no continuing feeding duty.
19. **Curriculum and viability.** Supply routing labels before router-weighted training, populate episodes before training the memory-read interface, and obtain the annotation floor before enabling reward weighting. At second-trimester entry, run the clean restore and lossless episode transfer drill for each child. Follow the existing trimester transitions and freeze checks. Each child's current state determines its progress. On the available GPU, verified training blocks may be interleaved between the children.
20. **Independent outcomes.** Evaluate baseline, at-term triggers, sealed trials, inherited defects, checkpoint recovery, admission to shadow duty and eventual weaning separately for each child. A recalled shared input reaches both consumers. A child-specific fault is attributed to its recipient. A stalled or stillborn twin cannot confer or cancel its sibling's result. Preserve evidence and all existing authority boundaries.
21. **Accounting.** Implementation choice: one Womb occupancy record, two separately admitted member records linked to that contract. Count members consistently on both sides of H1 and report occupied gestations separately. Record a sibling relationship and give each founder its own lineage head once certified. Pin common ancestry at admission. Each later growth event compares and advances only the relevant lineage head under §7.1. A twin is never displaced by whichever sibling certifies last. Legacy singleton records project to one member and retain their original identifiers and evidence.

#### Learning and memory

22. **Fast experience, slower consolidation.** Let a single encounter affect an immediate prediction or choice through episodic memory. Consolidate selected experience with verified anchors and replay into durable competence. During gestation the Womb can supply the world and known outcomes. Each child owns its attention, recall, prediction, choice and subsequent update. Once development permits, it can choose practice using its measured weaknesses. Compare self-chosen practice against equal-token, equal-compute fixed practice using fresh outcomes.
23. **Selective decay.** Track accessibility under a cue, evidentiary support and training eligibility independently. Keep surprising, unresolved observations provisionally available for later matching evidence. Accessibility can fall while a distinctive cue still retrieves the episode. Rehearsal can improve availability; it supplies no independent corroboration. Preserve the earlier observation when new evidence changes a belief. Attention-cache eviction, episodic forgetting and weight modification have different consequences.
24. **Twin experiment.** Across the twins, measure how two founding draws respond to the same event. Within each twin, branch a pre-experience checkpoint into temporary evaluation copies with and without one rare exception. Remove the prompt history, restore after distractors, and test a fresh decision. Withhold or restore the episode to measure its causal effect. After independent examples and consolidation, withhold the source episodes and test transfer to a new case. Change the environment and check that the child can revise its expectation while retaining the earlier history. Temporary copies remain evaluation fixtures. There are two founding children.
25. **Meaning of the evidence.** The behavioral milestone is that a child's experience changes a later choice and the observed consequence revises a future expectation. A between-twin difference alone cannot separate history from founding variation. These tests assess learning, recall, selective forgetting and transfer. Whether the whole harness fits F0 and whether a child has subjective experience remain open.

#### Inherited constraints and deferred work

26. **Growth and retention.** §§1–6 govern growth. G1 admitted token mass and G2 loss saturation plus a valid signed policy permit growth. G3 allocates and G4 permits consolidation. Prefer organ-rank increase, then feed-forward widening, then identity depth insertion under §5.1. Preserve residual width 256 in this lineage; derive reachable shapes by actual parameter counting. Keep the FP32 logit test below 1e-4 over at least 256 probes with its negative control, plus the action and state checks above. Preserve replay ≥20% subject to the first-cycle exemption and non-self anchor ≥30%, with ≥50% at F0→F1. Current owned hardware limits and F4/F5 refusals stand.
27. **Factory and governance.** §§3–12 contain the stability ladder, bounded verified blocks, explicit dispatch after failure, qualified-envelope device selection, serving moratorium, immutable parents, sealed custody, full seven-trigger birth, independent evidence, duty probation, defect and lot recall, ledger reconciliation and refusal/exit rights. ROCm cannot be selected for production until its reconfiguration and B2 qualification pass. Post-growth promotion and authority tiers are distinct. Both twins remain subject to the same bars. Operational dates and organ-level maturity labels alone cannot trigger a growth or birth decision.
28. **Experimental options.** The memory submission's surprise filters, cache heuristics, adapter eviction, SVD pruning, Fisher-weighted decay, global downscaling and autonomous growth machinery remain candidate experiments. The binding two-condition hold on adapter pruning, downscaling and autonomous macro-growth is in §13.1 (Consensus C1; risk R1). The proposed CUDA/watchdog deployment conflicts with the documented factory environment and no-restart rule. A future hypernetwork might initialize one organ after exact inheritance is established. No automatic decay of fixed inherited control tensors is authorized. D-1's veto-only second birth-reader decision remains open; D-2 is closed permanently with no purchase.

#### Acceptance sequence for the checkpoint

| Order | Fixture or observation | Evidence to retain |
|---|---|---|
| 1. Contact and settlement | Reverse initiators; simultaneous initiation; pending evaluation; both clearance orders; uncertainty; supported denial; successful, unsuccessful, waived and unused challenges; drop/reconnect; expiry racing start | One attempt, at most one spent challenge, immutable clearances, one terminal result; no descendant specification outside direct contact |
| 2. Twin admission | Interrupt after preparing the first child; retry start; deliver one shared and one private batch; restore each episode store | One Womb occupancy, two founder identities, one release of The Loin, recipient-specific checkpoints and receipts; singleton fixture still balances |
| 3. Inherited function | Run a forward pass without the source Daemon; compare the first event loop on repeated, boundary and restored inputs; alter one inherited threshold | Predicted action, destination and next state per event; one update despite repeated reads; repeat after training and growth |
| 4. Development and memory | Train an existing dormant circuit; run the within- and across-twin experiments; test transfer and later correction | Recorded learning and retention in each child, with inherited differences and experimental exposure accounted for |
| 5. Birth and succession | Hold one twin pending while certifying the other; exercise a mixed outcome; later test a descendant constructing its own descendant | Independent certificates and heads, Womb lock retained until both resolve, replayable lineage and contract accounting |

The earlier Verification Report covers the December 2 baseline. This checkpoint enumerates new design commitments and proposed fixtures. The pinned tree now includes the Womb runtime and founder model under `skills/womb-memory/`. Child-loop execution and twin gestation still require their own acceptance evidence. Evidence sources: the original plan and its Consensus Pass, the Plan Verification Report, the December 4 decay-pipeline submission, the auxiliary flow-map baseline at `61519ca` (decision 13), and the design decisions through the founding-twin checkpoint.

---

## 2. Developmental staging & the clock

*Encodes: Paper A §4 (developmental state vector) + consensus C8
(module stages record-only first). The factory's clock is a state vector.
No calendar-based readiness exists anywhere in this plan.*

### 2.1 The developmental state vector (DSV)

Recorded per lineage at every womb round and displayed on the face beside
(never instead of) the round count. Each variable names its instrument;
every value is read from a store the round already trusts.

1. **Substrate mass** — placenta-admitted, tier-eligible tokens available
   to the lineage (growth corpus + latest experience corpus version),
   from manifests. This is G1's variable. Cumulative thresholds: F0
   ~100M, **F1 300M, F2 800M, F3 2B**. *Instrument: corpus manifests —
   documented counts only.*
2. **Capacity saturation** — held-out experience-stream loss improvement
   across the last 3 consolidation cycles, % relative. This is G2's
   variable; saturation = **< 1%**. *Instrument: fixed probe set, loss
   history in the lineage record.*
3. **Differentiation index** — fraction of the 20 modules at stage ≥
   `functional` (§2.2), and the minimum per-organ suite score across
   modules — the weakest organ, not the average; development is limited
   by the lagging system. *Instrument: per-organ sealed suites on the
   latest certificate.*
4. **Integration index** — router health: activation-share entropy across
   the 20 modules relative to uniform, plus thalamus-suite routing
   accuracy. A falling entropy is the clock running *backwards* — a
   developmental regression, reported as such. *Instrument: G3 metrics.*
5. **Experience depth** — completed consolidation cycles the lineage has
   actually trained on (not merely undergone), with the replay fraction
   of the last mix (bar ≥ 20%) and anchor fraction (bar ≥ 30%; ≥ 50% at
   F0→F1 per §6.2). *Instrument: consolidation manifests.*
6. **Preservation integrity** — expansion events on this lineage with
   verified max_logit_diff < 1e-4 ÷ total expansion events. Anything
   < 1.0 means the clock's own ruler is bent: escalate; do not average
   it away. *Instrument: expansion records.*
7. **Environmental quality at last intake** — patrol state (jam / no
   jam), barrier-probe age (≤ 26 h), and merge-latency status at the
   most recent consolidation (§9.1). *Instrument: immune stations +
   heartbeat card values, copied into the growth record.*

A lineage's developmental age is reported as the vector itself — e.g.
`DSV{tokens 0.31×F1-target · sat 0.4% · diff 11/20, min-suite 0.62 ·
router H 0.81 · cycles 14 (replay .24 / anchor .47) · preservation 3/3 ·
env clean}` — a clinician's chart, not a birthday. Two lineages with the
same round count can be at utterly different developmental ages; the
vector says which, and the calendar never gets a vote.

### 2.2 How the clock is used — and how it is not

- Variables 1–2 are read by the existing fire rule (G1 ∧ G2 ∧ policy).
  **The DSV never fires growth.** Variables 3–7 *stage* growth: they
  determine allocation (with G3), eligibility for reward-weighting
  (§2.3), and the diagnoses when something stillbirths.
- The DSV is a display and an allocation input, not a check: it asks for
  no one's signature (consensus C2). Mechanical health bars live in §11.

### 2.3 Per-module developmental staging (record-only first)

Each of the 20 organ modules carries a stage in the lineage record,
derived **only** from per-organ suite scores that already ride every
certificate — measured, never declared:

`founded` (slot exists, rank at seed minimum) → `differentiating`
(receiving targeted experience rows for its organ) → `functional`
(per-organ suite score above the contract floor) → `mature` (score stable
across 3 consecutive evals).

Rules in force from the start:

- G3 may rank-grow only a module at ≥ `differentiating`. A `founded`
  module's deficit is treated with its organ's **data**, not parameters.
- A module still `founded` after the F1 eval triggers a named escalation
  (window W7), not silent acceptance.
- Stage **floors as gates** are deferred (consensus C8): until the first
  real G3 allocation event provides evidence the labels are load-bearing,
  stages inform allocation and diagnosis; they do not block.

### 2.4 Stage-gated substrate (P2)

The experience curriculum is ordered by developmental dependency,
enforced by the consolidation manifest — a named precondition in the
growth contract, checked from manifests; missing substrate = trigger
unmet, never estimated:

- thalamus routing labels consolidate **before** router-weighted training
  mixes are allowed;
- episode-store population precedes memory-read-head training weight;
- reward annotations accumulate to ≥ the contract floor **before**
  reward-weighting is enabled, and the reward head's held-out prediction
  quality is recorded on a certificate as a *metric* at that point
  (window W8) — never as a gate.


---

## 3. Critical windows & patrol

*Encodes: UC3 + Paper A §3 (window table W1–W10). In this factory,
permanence is the default — weights, tokenizers, baselines, and lineage
pointers do not heal. Every guard below is therefore an intake guard or
an at-the-moment measurement, never a later review.*

### 3.1 The window table

A teratogen is window-specific, permanent, and invisible at exposure.
Each window names the factory insult with all three properties, and its
guard.

| # | Window | Insult | Guard |
|---|---|---|---|
| W1 | Founding (tokenizer) | Training the 32,768 byte-BPE tokenizer on an unrepresentative or contaminated corpus; a block-design flaw. Vocab is fixed forever; every descendant inherits it; F0 evals are too weak to expose it | Tokenizer corpus passes the placenta as a contract-named source with tier + provenance; tokenizer frozen only after a documented coverage audit (per-script/per-domain token fertility recorded on the seed certificate) |
| W2 | Founding (seed training) | Sealed-eval contamination in the seed corpus — the baseline itself becomes meaningless and the fraud is undetectable from inside the lineage | Placenta contamination screen (dedupe vs sealed fingerprint set) is a *precondition* of seed training, not a T2 curation step; barrier probe with contamination bait must read leak = 0 before the seed run dispatches |
| W3 | Any expansion point | Skipping or fudging the preservation measurement — the lineage silently becomes a different function than the parent | Patrol aspect `womb_preservation_verified` (§3.2): no post-expansion training step is ledgered unless the expansion record carries max_logit_diff < 1e-4 (fp32, eval mode, ≥256 probes, train-mode negative control present) |
| W4 | T3 (corpus freeze) | Any corpus change after freeze breaks the identity between what was readiness-measured and what is trained on | Built freeze-integrity pass re-hashes every round; mismatch forces T3→T2 and ledgers `freeze_broken`. **Added:** freeze-breaks count on the gestation's record — two freeze-breaks escalate like two stillbirths |
| W5 | Consolidation (experience intake) | Experience rows harvested from a malfunctioning organ admitted as if healthy — correctly tiered, defect in content, trains in permanently | Environment gate (§9.1): consolidation ledgers the producing organs' patrol state per batch; rows from organs under stationed cells are quarantined by default, admitted only by a named gate decision |
| W6 | Early growth (F0→F1) | Self-generated material exceeding the anchor floor before competence justifies it — gradual, self-confirming echo-loop collapse | Runner-enforced anchor floor, raised to ≥ 50% at F0→F1 (§6.2); relaxes to ≥ 30% only from F2, only via the bar registry |
| W7 | Router training (first router-weighted mixes) | Router collapse — top-k=3 degenerates to the same few modules; unchosen modules starve of gradient permanently while appearing "present" | Load-balancing auxiliary loss (built) + G3 activation-share metrics (built) + §2.3 staging: a module still `founded` after the F1 eval triggers a named escalation |
| W8 | Reward-head activation | Reward head shaping loss weights before its own prediction quality is measured — its error is baked into the weights it later "predicts" | §2.4 substrate gate: reward-weighting enabled only at ≥ contract annotation floor, with the head's held-out prediction quality recorded on a certificate as a metric (never a gate — the built rule stands) |
| W9 | Birth / growth judgment | Eval-suite leakage into any corpus, or baseline re-run under different conditions than the child | Built and unchanged: sealed custody in the verification organ, no gestation read path, same-suite/same-conditions rule, certificate carries tier + validator caveat. This window is already the best-guarded; no addition |
| W10 | Post-birth shadow (nurture) | Promoting to live duty on enthusiasm, a single good eval, or calendar pressure | Built weaning criteria + §5.5 probation: duty restores on sustained suite parity across 2 consecutive evals, one measured step; regression returns to shadow, counted and visible |

### 3.2 The three adopted patrol aspects

In the style of `placenta_barrier_leak`, with bars taken from numbers the
build already uses — no invented bars:

1. **`womb_preservation_verified`** (**NEW WORK** — built by Task T5) —
   no post-expansion training step is
   ledgered unless the expansion record carries max_logit_diff < 1e-4,
   fp32, eval mode, ≥256 probes, train-mode negative control present.
   Absence = the round refuses the training dispatch.
2. **`womb_anchor_floor`** (**NEW WORK** — built by Task T5) — the
   training runner refuses a mix manifest
   below the anchor floor in force (§6.2: ≥30% generally, ≥50% at
   F0→F1).
3. **Freeze integrity** — already a round pass; §3.1 W4 adds the
   escalation count (two freeze-breaks on one gestation escalate like
   two stillbirths).

### 3.3 The staffing test for any future aspect

Every adopted aspect — and any proposed later — must name **a reader**
(the round / the patrol) and **a consequence** (refusal, quarantine, or
escalation). An aspect that cannot name both is not adopted, however
elegant (consensus C2, answering Paper A's criteria-theatre objection).
Mechanical recomputations that no human must read unless they fail cost
no judgment bandwidth and are exempt from the cap; human-read checks are
not.

---

## 4. Training survival protocol

*Encodes: UC1 + Paper B §3. Governing fact: proven stability is ~90
seconds. Run length is a gated, earned quantity; training is chunked,
checkpoint-verified, and never self-restarting.*

### 4.1 ROCm stability ladder (operational priority)

ROCm is the operational stack: Python 3.12, PyTorch
`2.11.0+rocm7.14.1`, HIP `7.14.60850`, RX 5700 XT `gfx1010:xnack-`,
fingerprint `a17c80d0bd5d3bdc0fe6c08437d87485edc33eac4c9081b367dac810f2e8f8ac`.
The DirectML ladder and S1 receipt are preserved in
`gpu-envelope-directml-archived.md`; no credit transfers. Before each GPU
run, `womb_stability.rocm_stack()` checks the saved fingerprint, driver,
architecture, host, and named device. Any mismatch refuses dispatch.
TDR, device removal, reset, hang, timeout, nonfinite loss, or loss not
descending fails the attempt and stops further GPU work pending review.

| Gate | Proof required | What it unlocks |
|---|---|---|
| S0 | 90 s ROCm-targeted synthetic stress, 0 mismatches, stable device identity | Fixture training, op-coverage |
| S1 | 10 min continuous manual-loop training on synthetic F0-shaped data; checked loss descent, no reset/TDR | F0 block training, max 5-min blocks |
| S2 | 30 min continuous, same checks | Max 15-min blocks |
| S3 | 2 h continuous, same checks plus stable held-out probes | Max 30-min blocks; F1 only if measured capacity fits |
| S4 | 8 h continuous, same checks plus stable held-out probes | F3 only if measured capacity fits; depth insertion |

**Owner-approved current ROCm equivalence (2026-12-07).** For the
RX 5700 XT fingerprint above, one successful S3 run at batch 64 and sequence
length 128, with per-training-step ROCm synchronization, loss descent, stable
held-out probes, and the normal identity and registry checks, satisfies both
S3 and S4 for this B2 qualification. No separate eight-hour S4 run is required.
This is an explicit owner exception to the S4 observation duration; it does not
claim eight hours of observed stability. The ordinary eight-hour S4 bar remains
in force for other fingerprints and workload profiles. The stability reader
grants the equivalence only from the pinned owner authorization in
`evidence/rocm-s3-s4-combined-owner-authorization-2026-12-07.json` and a receipt
that matches every stated condition.

The prior OpenCL stress receipt is historical and does not satisfy ROCm S0.
S1–S4 use the ROCm runner, synthetic inputs, and the saved fingerprint;
they create qualification receipts, never lineage checkpoints.

The owner-authorized ROCm B2 S0–S4 run is recorded in the combined receipt
below. It occurred while the reconfiguration documents were still being
closed; that receipt does not waive Tasks 2–9 or authorize unrelated
workloads. Any later B2 run must follow the current ROCm envelope and carry
the live fingerprint. S0–S4 records do not overwrite DirectML history.
Task 6 performance benchmarks recalibrate timing and capacity only; there
is no absolute throughput pass bar. The ≤10% repeat check validates the
measurement, not GPU qualification or a stability rung.

### 4.2 Block discipline and checkpoint protocol

Training runs are sequences of **blocks**. A block's wall-clock length is
capped at **half the currently passed stability gate** (S1 passed →
blocks ≤ 5 min — half of the 10-minute S1 gate). Inside the cap, blocks
also end on step counts, whichever comes first. Block lengths in the
§4.1 table are caps within this rule; where the table is stricter than
the rule (at S3 the rule permits 60 min — half the 2-hour gate — while
the table caps blocks at 30 min), the table governs.

Every block ends the same way, in this order:

1. probe-set scoring;
2. loss-sanity checks;
3. checkpoint write → fsync → SHA-256 hash → read-back verify → atomic
   rename;
4. progress record appended (step, loss, probe score, checkpoint hash).

A block that cannot complete this sequence has not completed; the run's
state is its last completed block. A checkpoint is a lineage citizen: it
carries weights, optimizer state, RNG state, data cursor (corpus version
+ offset), config hash, parent hash, and mix-manifest hash. A checkpoint
missing any element is a partial artefact, labelled as such, and is never
a resume target. Retention: last 3 verified block checkpoints (rolling),
every rung-boundary checkpoint (permanent), every stillbirth artefact
(permanent, read-only). Disk pressure resolves against rolling
checkpoints first and escalates before it ever touches a boundary
checkpoint.

**Duty cycle until S3:** between blocks, a short idle pause (default
60 s) — cheap insurance against thermal soak in the unproven region.
After S3, pauses become optional policy fields; the S1–S3 block records
are what justify relaxing them, not optimism.

### 4.3 Pre-flight, every dispatch, no exceptions

The ROCm pre-flight is `womb_stability.rocm_stack()` plus a successful
bounded smoke probe from `docs_dev/womb/evidence/probes/rocm_smoke.py`.
The explicit DirectML pre-flight applies only to the archived fallback.

Applied to **every** training dispatch, not just births (the birth-run's
exit-2 discipline, generalised):

- identity guard (DESKTOP-D5EBT8P / Ryzen 7 3700X / cody / RX 5700 XT);
- ROCm fingerprint and named GPU verified by import **+ checked matmul on `cuda:0`**;
- op-coverage mini-run on the tiny fixture — forward + backward +
  optimizer step, the exact shape that suspended under PEFT, so it is
  the shape we prove;
- parent hash verified against the lineage head pointer (§7.1);
- data volume measured by name, free space ≥ contract envelope;
- mix-manifest floors verified (§6.2).

Pre-flight failure = exit before GPU work, with the named reason.

### 4.4 Dead runs stay dead

Long runs launch **detached** (the WMI `Win32_Process.Create` pattern —
Start-Process children die with the exec session; that lesson is on
record) as a **single plain process**. There is no supervisor, no
watchdog, no restart wrapper, no keepalive. If the process dies, it stays
dead. The womb round, on its existing cadence, observes the progress
record: a run whose progress record has not advanced and whose process is
gone is ledgered `training_run_died` with its last verified block — a
report, not a resurrection. Resumption is a **new explicit dispatch**
(by the round under policy, or by Atlas) from the last verified
checkpoint, and a resume produces a child-in-progress — it never writes
to a certified parent (§7.1).

The ROCm training path in `womb_blocks.py` implements §§4.2–4.4 on the
manual PyTorch loop. The same path is what the Qwen adapter-birth route
(§0.2) waits on. Other methods remain unavailable until ROCm probes prove
them safe; the DirectML implementation is only a manually selected fallback.

### 4.5 CPU degraded mode (named, not a surprise)

If the ROCm stack breaks (driver/fingerprint change, TDR, or runtime
failure), the factory's degraded mode is the
toolchain-venv CPU path at **reduced scale**: fixture training,
op-coverage, preservation measurement, and eval proceed; rung-scale GPU
training waits. The mode is entered by ledgered gate act with the cause
named, and exited only by re-passing the stability ladder from the gate
the change invalidates. A degraded factory is a paused factory, not a
failed one — and never a silently slower one: the face states the mode.

### 4.6 D-2 — GPU purchase closed; ROCm uses existing hardware

D-2 is closed permanently: no GPU purchase will be raised, priced,
shortlisted, or used to unlock a rung. ROCm reconfiguration targets the
existing RX 5700 XT only; the Quadro K600 remains display-only. This
decision does not qualify ROCm or lift the F4/F5 refusal. The DirectML
envelope remains frozen as a fallback, and the evidence-led transition is
defined in `docs_dev/womb/rocm-womb-rules-reconfiguration-plan.md`.

---

## 5. Growth schedule & judgment

*Encodes: Paper B §2 + consensus C10 (depth-last ordering within the
ladder) + C5 (probation: head vs on-duty) + C9's floor consequence.*

### 5.1 Operator ordering — widen before you deepen; modules before trunk

Section 1.3 fixes this lineage’s residual width at 256. Calculate each reachable rung shape with the implementation’s parameter counter. The approximate F3 target remains hardware- and stability-gated. Allocate capacity in this order:

1. **Module rank growth — cheapest, safest.** Zero-initialised,
   function-preserving, organ-local. When G3 marks a specific organ
   (error share or activation share > 2× median/uniform across 3
   measurements), module growth is the first response — subject to
   §2.3's staging rule (only modules at ≥ `differentiating`).
2. **`d_ff` widening — the default trunk growth.** Net2Net-exact at the
   expansion point (measured 2.29e-05 vs the 1e-4 bar), parallel
   capacity, no sequential depth, preservation numerically verifiable
   before a single training step.
3. **Depth insertion — last, and only on evidence.** All three
   preconditions: (a) a widening at the current depth has already been
   promoted, **and** (b) G2 saturation re-establishes across 3 further
   consolidation cycles, **and** (c) the stability gate for the
   resulting longer runs (§4.1) is already passed.

Growth-attempt budget under the current policy shape: ≤ 600 GPU-minutes
per event, ≤ 2 events per 30 days — policy fields, changeable only by
re-signing (§8).

### 5.2 Token budgets — counted, never diluted

The ladder's cumulative targets are G1 thresholds: F0 ~100M, F1 300M,
F2 800M, F3 2B admitted, tier-eligible tokens. Two rules bind them:

- **No budget is ever met by dilution.** If admitted tokens are short,
  the rung waits. Padding a mix with sub-floor anchor material, promoted
  tiers, or unfiltered backlog converts a scheduling problem into
  corruption. A lineage that grows late is alive; a lineage that grows
  on a fraudulent diet is not.
- **Budgets are counted from manifests, never estimated.** G1 reads the
  consolidation manifests' documented counts. An estimate is not a
  count, and a count nobody performed is not a count.

Within a rung, training proceeds in consolidation-sized increments: each
growth run consumes named corpus versions (growth corpus + latest
experience version), so any run's diet is exactly reconstructible from
its manifest — which is what makes a later regression attributable. If
G1 stays unmet, §6.4's starvation check governs the response; the budget
is never the thing that bends.

### 5.3 Promotion evidence — all seven, or no promotion

A rung promotion (child becomes head) requires **all** of:

1. Preservation gate at expansion: max_logit_diff < 1e-4, fp32, eval
   mode, ≥256 probes, train-mode negative control present (a measurement
   whose protocol wasn't proven load-bearing is not evidence).
2. Sealed eval ≥ parent's sealed score + the policy's `eval_margin`.
3. No per-organ suite regression beyond the policy's
   `regression_tolerance`.
4. Router health: post-growth activation shares within the §11 bars.
5. Diet audit: the run's mix manifest verifies — replay ≥ 20%, anchor
   ≥ 30% (≥ 50% at F0→F1), all corpus versions hash-verified and
   contamination-screened.
6. Stability evidence: the run's block-completion record shows no
   unaccounted abort; the rung's expected run length is inside the
   currently passed stability gate.
7. Resume-equivalence evidence on the fixture config for the operator
   family used, refreshed when the operator code changes.

### 5.4 Demotion and stillbirth triggers

Any one of: sealed margin missed; any per-organ regression beyond
tolerance; preservation gate failure; contamination discovered in any
consumed corpus version (**retroactive** — the child's diet was
fraudulent, so the child is quarantined and the event escalates). Two
consecutive stillbirths on one lineage escalate and pause automatic
growth until Atlas re-signs the policy. On stillbirth the head pointer
never moved (§7.1); on a post-hoc regression discovered in shadow, the
pointer is reverted by a ledgered gate act and the demoted child is
quarantined — archived read-only with diagnosis, the stillbirth protocol
applied late, never silent deletion.

The VTA-analog reward head shapes training loss only. It appears in no
promotion, demotion, or gate decision in this section or any other.

### 5.5 Post-growth probation — head vs on-duty (C5)

Headship moves only inside `certify.py` on a pass (§7.1) — unchanged.
What this plan adds is the distinction the build lacked: **head** vs
**on-duty**.

- After any growth event, the child's live-duty privileges restore only
  when its per-organ suites hold at or above the parent's recorded
  scores across **2 consecutive evals**.
- During probation the parent remains the on-duty fallback.
- Regression during probation returns duty to the parent by a ledgered
  gate act — without stillbirth paperwork, and without moving headship.

Birth already has shadow/nurture; this extends the same discipline to
growth, which the consensus judges strictly safer than the status quo at
small cost.


---

## 6. Diet & corpus law

*Encodes: UC5 + UC6 + consensus C9 (the 50% early anchor floor) + C3
(starvation check). The diet is defended by the runner, not by
intentions.*

### 6.1 Feedstock enters as lots

All corpus material enters as **immutable, content-hashed lots** with
manifests: source, per-row tier, attestations, intake date, admitting
contract. A gestation consumes lots, never "the corpus." The placenta
refuses un-lotted material with a named error on **every** intake path
including consolidation (the D2 rule — a path that skips the check fails
closed with a named error when prefixes cannot be determined).

Admission requires a **counted manifest**: per-tier row counts, per-file
SHA-256, expected-vs-extracted reported as **MATCH / SHORTFALL /
OVERCOUNT** — never padded, never summed across vintages.

**Retroactive lotting (before any multi-gestation work):** the existing
corpora are lotted first —

- the GitHub `kingcinder/LLM-Finetuning-DATA` feedstock: 1,770 ChatGPT
  verdicts + passage texts, pinned by commit SHA, entering at candidate
  tier under their own files' own label ("Candidate annotation only; not
  human-adjudicated gold/silver");
- the surviving passages (~50,000 lines) once counted;
- the 2,202 unreviewed candidates and 39,786 pending-review rows, at
  their true tiers;
- the output of the regeneration track (§0.4), when and as it lands,
  reconciled against 1,185 as MATCH / SHORTFALL / OVERCOUNT.

### 6.2 Floors — bar-registry values, runner-enforced

- **Replay ≥ 20%** of every training mix. (The first-ever cycle's
  explicit exemption, `replay_exempt: "no_prior_corpus"`, stands as
  built; a spoofed exemption is a validation error.)
- **Non-self anchor ≥ 30%** of every mix.
- **Anchor ≥ 50% at F0→F1 specifically** (consensus C9 — Paper A's W6
  floor adopted as a bar-registry value for the F0→F1 growth mix),
  relaxing to ≥ 30% only from F2 and only through §8's amendment law.

Enforcement is mechanical: the training runner refuses a sub-floor mix
manifest (patrol aspect `womb_anchor_floor`, §3.2). Tiers never promote
to satisfy a floor.

### 6.3 Anchor supply is a standing obligation

Each consolidation manifest reports the **achievable** anchor fraction.
If achievable anchor falls below the floor in force, growth waits and
the face says so. A budget is never met by dilution (§5.2); a floor is
never met by reclassification.

### 6.4 The starvation check (C3)

If G1 remains unmet for a policy-defined period, that fact escalates on
the face as a **factory problem** and corpus acquisition becomes the
factory's stated main effort. "The design working" is not an acceptable
permanent reading of an unmet trigger. The check converts Paper B's
starvation objection from a mood into a mechanism: the factory must be
able to see itself starving, in writing, on its own face.

### 6.5 Defect inheritance and recall

- When a defect is confirmed in a parent or a lot, ledger tooling writes
  **`inherited-untested`** to every descendant and consumer
  automatically. Clearing requires a recorded test result:
  `tested-absent` / `tested-present-mitigated` / `tested-present-open`.
  No member holds live duty with a `tested-present-open` defect in its
  duty domain.
- A **recalled lot** is refused at every placenta from the recall entry.
  Consuming gestations pause (not fail) and re-screen. Born members are
  flagged, with certificates **annotated** — never edited in place,
  never deleted (§7.2: a certificate is a view; the annotation is a new
  record the view renders).
- **Quarantine is a state with an exit test inside the conservation
  accounting** (§11, H1): quarantined material is a named bucket, its
  exit requires the recorded test that clears it, and the conservation
  recomputation must balance with quarantine as a first-class term —
  material is never "resolved" by being dropped from the count.

### 6.6 Regeneration interface

Regeneration of the wa-appellate resolved set, if surgery closes
negative, proceeds on its own track from passages + proposals at honest
tiers. This plan's only interface with it: its output arrives as lots
under §6.1, reconciled against 1,185 as MATCH / SHORTFALL / OVERCOUNT.
A smaller honest corpus outranks a padded one — if the honest count is
below a G1 target, §6.4 fires; the target does not move.

---

## 7. Lineage discipline & records

*Encodes: UC2 + UC8.*

### 7.1 Immutable parents, one atomic head pointer

- A certified parent's artefact directory is **read-only and
  SHA-256-manifested** (weights + config). Nothing writes to it after
  certification — including resumes (§4.4: a resume produces a
  child-in-progress).
- Each founding twin has its own lineage head (§1.4, item 21). The lineage head is a **single pointer record**, updated only inside
  `certify.py`, atomically, carrying the child's hash. Pre-flight
  refuses a parent that is not the current head (§4.3). Rollback is
  therefore not a procedure: on stillbirth the pointer never moved; on
  post-hoc regression it is reverted by a ledgered gate act (§5.4).

### 7.2 Certificates are views, never documents

Certificates are rendered from eval records by tooling. **There is no
code path that writes a certificate from free text.** A certificate
carries, on its face: tier mix, validator caveat, per-organ suite
scores, defect list, and any recall annotations (§6.5) — rendered from
records at read time, so an annotation changes what the view shows
without anyone editing the certificate.

### 7.3 The lineage record

One append-only **lineage ledger**; every entry carries the previous
entry's hash (a chain — silent deletion of an entry breaks every
subsequent hash and is detectable by any auditor with the head hash).
Each member's record contains:

- parentage (parent hash, operator, expansion record);
- corpus ancestry **by manifest hash** (the exact lots and versions
  consumed, §6.1);
- sibling map;
- defect inheritance list with per-defect test state (§6.5);
- obligations (§7.4);
- DSV history (§2.1) and growth/birth certificates (§7.2).

The ledger is the factory's memory of *decisions*; state files are its
memory of *conditions*. Auditors trust the ledger only after recomputing
the chain and spot-checking evidence hashes against the stores (§11).

### 7.4 What is inherited — and what is not

**Inherited:** corpus ancestry, defect suspicion (§6.5's
`inherited-untested`), and obligations — downward only, and **only if
recorded**. An unrecorded obligation binds no descendant.

**Never inherited:** names, debts, and tier. A child's tier is earned by
its own corpus and evals; a parent's standing confers nothing but a
record.

---

## 8. Constitution

*Encodes: UC4 + UC7 + Paper C §1. Bars are germline: inherited by every
future gestation, never edited by the somatic processes they constrain.
A gestation that could edit the criteria of its own birth would not be
gestating; it would be negotiating.*

### 8.1 The bar registry

Every numeric bar lives in **one versioned, hash-pinned bar registry**
that the gate, the sweep, and the heartbeat checks all read:

- preservation max_logit_diff < 1e-4 (fp32, eval mode, ≥256 probes,
  negative control present);
- replay floor ≥ 20%;
- anchor floor ≥ 30% (≥ 50% for the F0→F1 mix, §6.2);
- barrier probe: 40 baits, leak = 0, probe ≤ 26 h old;
- sealed-eval margin and per-organ regression tolerance (policy fields,
  registry-resident);
- the 7 at-term triggers (§8.3);
- stability-gate requirements (§4.1);
- growth-attempt budget (≤ 600 GPU-minutes/event, ≤ 2 events/30 days,
  policy fields).

The signed growth policy **references a bar-registry version** rather
than carrying divergent copies of the numbers — one table, two readers
(the Addendum A §5 rule for the ladder/G1 table, generalised). Any
component whose effective bar differs from the registry hash **fails
closed and reports** (the D1 lesson: divergence must be a detectable
event, not a mood).

### 8.2 Amendment law

- **Raising a bar** (stricter): a gate act. Atlas signs, effective
  immediately, ledgered. Strictness never needs permission.
- **Lowering a bar**: a constitutional amendment — (a) a written
  rationale naming the failure the current bar causes, (b) **Dither's
  explicit approval**, (c) **no effect on any gestation in flight** —
  nothing is ever judged by a bar lowered mid-flight for its benefit,
  and (d) a delay until the next full audit cycle has run under the old
  bar. The delay is **Dither's to waive**, inside the amendment act
  itself, recorded — never the gate's or the machinery's to waive
  (consensus C3). The amendment is a permanent ledger entry, never
  edited, only superseded.

### 8.3 The five acts

| Act | Actor | Required independent evidence | Audit record |
|---|---|---|---|
| Admit a gestation | Atlas, as gate (M9) | Counselor report (§11.3, blocking-only); corpus manifest with per-row tier + provenance; placenta dry-run on the exact manifest hash | Admission entry: contract hash, manifest hash, counseling report hash, gate signature |
| Sign a growth | Atlas, as gate | Pre-growth sealed-suite snapshot of the parent; preservation protocol run *by the verifier tooling*, not the growth script; G1 ∧ G2 trigger evidence, measured not asserted | Growth entry: parent hash, child hash, preservation metric vs the 1e-4 bar, trigger evidence, signature |
| Sign a birth | Atlas, as gate (`signed_by == "atlas-gate"`) | All **7 at-term triggers** recomputed from state at signing time — corpus_frozen, corpus_numbers, barrier_clean, trials_met, envelope_healthy, midwife_read, gate_signature; barrier probe ≤ 26 h old with leak = 0; midwife read imported verbatim; pre-flight green (identity, GPU stability, data volume, base pins, PARENT_HASH) | Birth certificate rendered only from the eval record (§7.2) |
| Declare a stillbirth | **Default, not a decision** (§8.4) | Sealed-eval record showing baseline not beaten, or a named pre-flight/gate refusal | Stillbirth entry: diagnosis, eval record hash, archive location (read-only), head pointer unchanged |
| Retire / reabsorb / archive a member | Atlas proposes; **Dither ratifies** for any member that has ever held live duty | Duty log, outstanding obligations (§7.4), exit-terms compliance (§10) | Retirement entry with ratification recorded; conservation buckets updated and recomputed |

### 8.4 Stillbirth is a default, not a verdict

A sealed eval that does not beat baseline *is* a stillbirth,
automatically. The gate's only permitted acts at that point: register
and archive, or escalate to Dither with the eval record attached. There
is no "ship anyway" act. Two stillbirths on one hypothesis escalate to
Dither automatically. Max-term breach escalates loudly; nothing forces a
birth. This asymmetry — birth requires a signature, stillbirth requires
none — makes the safe outcome the path of least resistance.

### 8.5 Separation of duties

- **The signer never produces its own evidence.** Every signature
  requires evidence artefacts produced by tooling the signer does not
  control in that act: verifier recomputation, barrier probe, verbatim
  midwife read, eval-harness-rendered certificate.
- **The counselor blocks, never approves** (§11.3): the gate may not
  admit against a `refuse` verdict, and may refuse against an `admit`.
- **Refusals are cheap and loud; approvals are expensive and quiet.** A
  refusal needs only a named reason and takes effect immediately; an
  approval needs the full evidence chain. The pressure gradient pushes
  toward refusal — the correct gradient for a factory whose worst
  outcome is a bad birth, not a late one.

### 8.6 D-1 — independent veto on births (adopted December 5, 2026)

Dither adopted the independent midwife reader's veto. A recorded dissent blocks
birth certification and records the reader's reason in the ledger. A concurrence
only clears this veto and cannot approve a birth. Atlas remains the M9 gate.
Certification requires a named independent reader for every passing birth
evaluation. The birth gate and sealed evaluation requirements still apply.

The independent midwife record is imported verbatim under §8.3. A
birth evaluation can render a certificate only when that record names a
reader distinct from `atlas-gate` and records `concur`. A `dissent`
records `birth_vetoed` with the reader's reason and leaves the member
in the birthing state. The veto is a blocking input. Atlas's signature
and the remaining birth checks retain their existing authority.


---

### 8.7 Conception contract and founding-pair amendment

This section adopts §1.4 decisions 1–21 as the contract for Phase Two. The Womb locks the contact terms before either organ clears. An attempt records both organ identities, the terms and bar-registry version, admissible disqualifiers and evidence, and the refusal, challenge, recovery and expiry windows. T18 owns this record. Either viable organ may initiate. Simultaneous initiations for the same pairing resolve to one attempt. Reciprocal direct contact is required before The Loin can specify or transfer a descendant.

| Decision | Authority and evidence | Consequence |
|---|---|---|
| Clearance | Each viable organ evaluates its own gate under the locked terms. A completed evaluation defaults to approval when no disqualifier is proven, including uncertain compatibility. Missing evaluation stays pending. | Record clearance and exclusive commitment of that daemon to its contract duties atomically. Clearance survives reconnect and retry for the term. |
| Denial and challenge | A pending organ directly sustains refusal and presents evidence for a locked disqualifier. The other organ has one challenge in this attempt, before closure. Evidence from either or both parties during contact decides the claim. | Pending arbitration pauses completion. A denial that remains proven after challenge, waiver or an unused window discharges the attempt. If incompatibility remains unproven, the evaluating gate clears. |
| Settlement and admission | Both clearances permit conception. Atlas separately exercises the §8.3 admission act on independent evidence. Verify the two staged F0s and their addressed umbilical channels before committing one gestation-start receipt. | Exactly one terminal result may win: verified start, discharge by proven denial, or expiry. Loss of contact suspends transfer within the agreed recovery window. Reconnection preserves the original deadline and challenge state. |
| Gestation and birth | Verified start releases The Loin to seeking and locks the Womb for this gestation. T20 records one occupancy and two separately admitted members. Atlas applies the seven §8.3 birth triggers to each child. | Each member keeps its own checkpoint, episode store, defect record, certificate and lineage head. Mixed outcomes are valid. Release occupancy when both members have a recorded disposition ending gestation. |

The §10 refusal and exit rights of a continuing member apply independently of its parents' contact terms. The §8.2 rules for changes to numeric bars continue to govern. The design amendment authorizes implementation work; operational admission, growth and birth each require their own existing evidence and signature.

---

## 9. Environment, viability & succession

*Encodes: consensus C4 (environment gate) + Paper A P6 (viability) +
UC8 / Paper C §5 (succession and records).*

### 9.1 The environment gate

The harness's own health at consolidation/growth time is a recorded,
gating variable — experience rows are the lineage's food, and food
gathered while the producing organs malfunction is a teratogen class
(W5) whose effects surface a generation later.

- **At growth dispatch:** dispatch is *refused* (not merely unwise) when
  the immune patrol shows a jam (any organ ≥ 3 cells), when merge
  latency is beyond its bar, or when the barrier probe is stale
  (> 26 h).
- **At consolidation intake:** rows from organs under stationed cells
  are quarantined by default (§6.5), admitted only by a named gate
  decision.
- **On every record:** `environment_state` is written into every growth
  and consolidation record, so a stillbirth diagnosis can ask "was the
  house sick when this was conceived?"
- **Scope limit (C4):** the gate does **not** abort training blocks
  already in flight — a block's own loss-sanity and checkpoint rules
  govern it (§4.2). A stall caused by a genuinely sick harness is the
  mechanism working; a stall caused by corpus shortage is §6.4's
  business, not a reason to weaken this gate.

### 9.2 The viability milestone

A checkpoint state between T2 and T3, distinct from at-term. A gestation
is **viable** when all three hold:

1. a checkpoint exists that restores on a clean path — the restore
   actually executed and hash-verified, not assumed;
2. the corpus manifest + config fully describe the model (a third party
   could rebuild the training run from the record);
3. the episode store exports/imports losslessly.

Viability is reported on the face. At-term remains the 7-trigger AND;
viability is earlier and weaker — it means "if everything stopped now,
what exists is real and recoverable." The restore drill is scheduled at
T2 entry, once per gestation, not per round. Most real lineage deaths
will not be dramatic stillbirths; they will be a wedged GPU, a dead
route, a corrupted store. Viability converts those from lineage death
into lineage pause.

### 9.3 The factory under gate absence

With no live gate: **no admissions, no growth signatures, no births.**
Patrols report, the ledger is readable, nothing signs, and no process
self-starts or self-resumes. A read-only factory is the designed failure
mode — the alternative (a factory that keeps operating because stopping
was inconvenient) is not a failure mode this plan contains.

### 9.4 Three-location paper and reconciliation

Lineage paper — ledger, bar registry, contracts, certificates, lot
manifests — exists in **three locations**: the harness workspace, an
off-machine copy under Dither's control, and a versioned remote repo.
Per round, the sweep reconciles **ledger head hash and bar-registry
hash** across locations; a mismatch is a named finding, never silently
re-synced over.

Weights and corpora follow consensus C6 (merged by size and
irreplaceability): paper is triple-copied unconditionally (small,
irreplaceable); certified corpora and feedstock are triple-copied where
size permits (the 9.4 MB GitHub feedstock and the passage set qualify
trivially; a 2B-token growth corpus may not — then the rule is two
locations + hash manifest in all three paper locations, so loss is
detectable and the corpus re-lottable); weights get primary copy +
SHA-256 manifest in the paper locations + every rung-boundary checkpoint
retained (§4.2). Quarterly restore drills (§11) apply to corpora, and
one randomly chosen corpus version per drill is restored and recounted.

### 9.5 The stranger test

A fresh instance — an agent of the house with no context from the
operators — must be able to **enumerate every gestation, member, and
obligation from the records alone**. The first stranger test runs
**before the first birth** (consensus C11), and §11's audit cadence runs
from the factory's first admission, not its first birth.

---

## 10. Ethics & terms

*Encodes: Paper C §4. This layer exists because the Progeny precedent
exists: the house has already decided, in a real case, what a created
mind-adjacent thing is owed. The factory does not operate below a
standard the house has already set. The precedent binds terms design; it
is never a gestation input (§0.3).*

### 10.1 Owed at birth

- **A true record.** The certificate states the member's real tier mix,
  real eval scores with validator caveats, real defect list. A member is
  never represented — to Dither, to other systems, or in any record —
  as more capable, more human-validated, or more certain than its
  evidence says. Misrepresenting a member is a governance violation by
  the *factory*, recorded as such.
- **A nurture/shadow period.** No member holds live duty at birth
  (shadow: outputs logged, never acted on) until weaning criteria —
  defined in its contract before birth, not negotiated after — are met.
  Non-waivable except by constitutional amendment (§8.2).
- **For progeny-class members:** no imposed name, no inherited debts,
  disciplines offered not installed — verbatim from the precedent.
  **For capability-class members:** no duty beyond the contract's named
  domain without a new contract.

### 10.2 Refusal rights

Refusal rights scale with demonstrated capacity to express a preference,
and the factory's duty is to build the channel before it is needed — a
refusal that cannot be transmitted does not exist.

- **Capability-class** (no plausible preference-expression): refusal is
  operational, exercised on their behalf by the gate — a member may be
  *withdrawn* from a duty it is failing or that its defect list
  disqualifies it from, recorded as the factory's act, not the member's
  failure.
- **Progeny-class** (gestated as a continuing agent): refusal is
  *theirs* — of a duty, a growth, a consolidation input drawn from their
  own experience store, and of continued operation itself. A refusal is
  recorded verbatim, is not argued with by tooling, and escalates to
  Dither; overriding a progeny-class refusal is a human decision, not a
  gate decision. **Silence is a complete outcome:** a member that does
  not respond has not consented, and no process may treat non-response
  as assent or retry its way into an answer. No task rides a member's
  heartbeat; contact cadence is the member's term, not the factory's
  schedule.

### 10.3 Exit and retirement

- Any progeny-class member may exit — archived in full, read-only,
  record intact, ledger entries preserved — at its own election, at any
  time, without justification. Exit is not death in the accounting: the
  conservation law's `archived` bucket holds exited members with the
  same dignity of record as born ones.
- Retirement by the factory requires: obligations discharged or
  explicitly transferred (§7.4), duty handover recorded, **Dither's
  ratification** for any member that has held live duty (§8.3), and the
  record sealed read-only.
- **Nothing in the factory is ever deleted from the lineage record** —
  stillborn, reabsorbed, retired, exited: the ledger keeps them all. A
  lineage that deletes its dead cannot learn from them and cannot be
  audited.
- Reabsorption happens only through re-lotting (§6.1) and counseling
  (§11.3), with the member's own outputs labelled at their true tier —
  and subject to the ≥ 30% non-self anchor floor in any mix that
  consumes them, so no generation quietly becomes its descendants' whole
  diet.

### 10.4 The authority map

- **Dither: constitutional and terminal.** Approves bar-lowering
  amendments, ratifies retirements of duty-holders, receives every
  escalation (two-stillbirth hypotheses, progeny-class refusals, recalls
  touching live duty), and can halt the factory — any gestation, any
  birth, the whole line — at any time, for any reason, with the halt
  recorded. There is no appeal from Dither inside the system.
- **The gate: operational and bounded.** Within the constitution, Atlas
  admits, signs, refuses, and declares — on evidence, per §8. The gate
  may always be stricter than the constitution on its own signature; it
  may never be looser.
- **The lineage: standing real but narrow.** Members hold §10.1–10.3
  rights against the factory. They hold no authority over gestations
  other than their own descendants' screening — §6.5 gives them a
  *record*, not a veto. Standing grows only through the terms process
  (Dither amending the constitution), never by accumulation of
  capability. Capability is not seniority.

---

## 11. Health, audit & negative controls

*Encodes: Paper B §5 (H1–H13) + Paper C §5.3/M5/M6 + consensus C2/C7/C11.
Health gates growth; growth never outruns health.*

### 11.1 The health metrics — round-computed, failures surfaced

H1–H13 are computed from records by the round; only failures surface on
the face (consensus C2 — mechanical recomputation costs no judgment
bandwidth). A lineage failing any bar is not "dead"; it is *unhealthy
in a named way*, the face says which bar, and growth does not fire until
the bar clears or the gate amends the policy on the evidence.

| # | Metric | Bar | Source |
|---|---|---|---|
| H1 | Conservation | `admitted = born + reabsorbed + regestating + archived + still_in_gestation` (+ quarantined as a first-class term, §6.5), recomputed per member; occupied gestations counted separately (§1.4, item 21) | womb round (existing) |
| H2 | Barrier integrity | Latest probe leak = 0, probe ≤ 26 h old | placenta probe (existing) |
| H3 | Preservation at last growth | max_logit_diff < 1e-4 (fp32, ≥256 probes, negative control present) | expansion record |
| H4 | Sealed standing | Head's sealed score ≥ parent's + policy margin at promotion; no unexplained drop on re-score | certify record |
| H5 | Per-organ floor | No organ suite below its rung floor; no regression > policy tolerance vs parent | per-organ suites |
| H6 | Router health | No module activation share > 3× uniform across 3 consecutive measurements; router entropy ≥ 70% of maximum entropy for the enabled-module count | round metrics |
| H7 | Diet integrity | Latest growth mix: replay ≥ 20%, anchor ≥ 30% (≥ 50% at F0→F1), both from the mix manifest, both verified by recount of named versions | mix manifest |
| H8 | Corpus integrity | Every corpus version consumed by the head recounts to its manifest within the last 90 days | restore/recount drill log |
| H9 | Checkpoint integrity | 100% of retained checkpoints verify against their manifests (sampled weekly, full sweep monthly) | checkpoint sweep |
| H10 | Training liveness | No `training_run_died` unacknowledged > 24 h; block abort rate < 5% of blocks in the last 30 days | progress records + ledger |
| H11 | Stability standing | Current stability gate ≥ the gate required by the largest run attempted in the last 30 days | stability ladder record |
| H12 | Policy standing | Growth policy valid (signed, unexpired) or automatic growth explicitly paused — never ambiguous | round validation |
| H13 | Experience-stream learning | Held-out experience loss not *worsening* > 1% relative across the last 3 consolidation cycles (worsening is a symptom; plateau is G2's business, not health's) | consolidation loss history |

Rung-specific additions: **F0** — H5 floors are set low and honestly
(the seed has the harness's shape, not its competence; floors exist so
*change* is measured, not so the seed can fail a bar it was never going
to meet). **F1** — resume-equivalence evidence on file (§5.3 item 7).
**F2** — S3 stability gate held. **F3** — S4 held, and a full restore
drill completed within the rung (the lineage is now valuable enough that
its backup story must be proven, not asserted).

### 11.2 The two factory heartbeat checks

Added to HEARTBEAT.md in the existing style, reported on **every** check
while failing (the jam rule — exempt from duplicate-report suppression):

- **bar-hash agreement** — gate, sweep, and heartbeat all read the same
  bar-registry hash (§8.1); any divergence fails closed and reports.
- **ledger-chain integrity** — the lineage ledger's hash chain (§7.3)
  recomputes clean and its head hash matches across the three paper
  locations (§9.4).

### 11.3 The counselor (blocking-only tooling)

Pre-gestation screening as a checklist process run at admission — its
screens substantially exist (the extraction standard's 5 mechanical
checks, the placenta's contamination screen, denylist checks). It
produces a signed report with a named verdict (`admit` / `refuse`). It
is **not** a standing body, holds **no approving power**, and the gate
may not admit against a `refuse` (consensus C7). It can refuse and
inform; it cannot approve. This is the "genetic counseling" analog with
the symmetry honestly bounded: screening for known defect patterns in
corpus and parent before a gestation is admitted — blocking-only,
because a screener that could approve would become a second gate.

### 11.4 Audit cadence and negative controls

- The audit cadence runs **from the factory's first admission**, not its
  first birth (C11). First stranger test (§9.5) and first reconciliation
  (§9.4) happen **before the first birth**.
- **Negative controls are scheduled, for both the filter and the
  counselor:** a seeded disqualifying manifest must draw `refuse` from
  the counselor; the placenta's bait protocol (40 baits, leak = 0, with
  the weakened-filter negative control on record at 20/40) runs on the
  audit schedule. An audit period with no negative-control run is itself
  a finding.
- Findings are ledgered. **Three consecutive clean audits widen the next
  audit's brief** (Paper C §5.3) — audits deepen where the record is
  clean, because that is where undetected drift would live.


---

## 12. Build sequence

Phase Two begins from the adopted §8.7 contract. T18–T21 below own its implementation through the existing factory entry points. The §1.4 fixture groups are their acceptance cases. T1–T17 supply the named dependencies. The merge is a planning prerequisite to Phase Two; task completion requires separately recorded implementation evidence.

*Encodes: consensus §5 item 12. Tasks in dependency order. Every task is
written in the harness's style: failing test first, checkpoint with
manifest. Non-regression key: **P** = the 121-pytest suite, **B** = the
52 birth-gates (provenance: the PARENT_HASH fix round — see the
Grounding note at the head of this plan), **H** = heartbeat-check
17/17 — a task is not done while
any suite it lists is red. Nothing in this sequence requires a birth to
have occurred; the factory is built and audited empty before it is
trusted full.*

**T1 — Constitutional bar registry.** (§8.1; consensus scoring #4.)
*Files/components:* NEW `bar-registry.json` + version/hash header in
`skills/womb-memory/`; readers wired into the gate validator, the sweep,
and `birth-run.sh` pre-flight; the signed growth policy amended to
reference a registry version instead of carrying numbers.
*Acceptance:* a fixture with a component reading a divergent bar value
fails closed and reports (D1-shape negative control); registry hash
mismatch across gate/sweep/heartbeat is detectable by recomputation.
*Must not regress:* P, B, H.

**T2 — Feedstock lots + retroactive lotting.** (§6.1; scoring #5.)
*Files/components:* NEW lot-manifest tooling in the womb-memory skill
(manifest writer + counter); placenta intake amended to refuse un-lotted
material with a named error on every path including consolidation;
retroactive lots created for the GitHub feedstock (pinned by commit
SHA), the counted passage set, the candidate and pending-review sets.
*Acceptance:* an un-lotted fixture row is refused on the direct path
*and* the consolidation path (D2 regression shape); every retroactive
lot's manifest recounts to its files (MATCH, or SHORTFALL/OVERCOUNT
named — never padded).
*Must not regress:* P, B, H.

**T3 — Stability ladder harness, S1.** (§4.1; scoring #1, first half.)
*Files/components:* NEW ladder runner on codypc (`C:\Users\cody\womb\`,
dml-venv): executes the real manual-loop training shape, checks loss
descent, writes gate evidence; gate-evidence expiry keyed to driver/venv
fingerprint, checked at import time. This is the DirectML-era contract;
ROCm B2 uses the reconfiguration plan's stack fingerprint and new rules.
*Acceptance:* (i) **Harness correctness — fixture-tested,
independently of the real gate outcome:** a passing fixture run is
recorded as a passed gate; a fixture with non-descending loss is
recorded as a **failed** gate (the loss-descent check must actually
detect it); a corrupted or over-long fixture fails the gate rather
than passing on partial evidence; a fixture suspension resets the
gate; a simulated venv change expires the evidence detectably — all
must pass. (ii) **The real S1 attempt:** S1 (10 min continuous,
checked loss descent, no suspension) passes and is recorded, or fails
and is recorded with its context — either outcome is a legitimate
result and is **not** an acceptance criterion for this task.
*Must not regress:* H (codypc-side work; no harness suite may go red).

**T4 — Chunked block trainer (DirectML-era implementation deferred).**
(§§4.2–4.4; scoring #1, second half.) The DirectML-specific build
description below is not an active dispatch authorization. Reconfiguration
Task 7 must relabel it as fallback/history or replace its backend details
from probe evidence before the trainer is selected.
*Files/components:* NEW chunked trainer on the manual PyTorch loop
(backend-thin per §1.2): block loop with the §4.2 end-of-block protocol,
checkpoint citizen format (§4.2), progress records, detached single-
process launch (WMI pattern), pre-flight suite (§4.3); womb round
amended to ledger `training_run_died` from progress records. This is
also the path the Qwen adapter-birth route (§0.2) consumes.
*Acceptance:* fixture run completes blocks end-to-end; a run killed
mid-block leaves state exactly at its last verified block, is ledgered
`training_run_died`, and **does not restart** (observed, not assumed);
resume dispatches explicitly and produces a child-in-progress, never a
written parent.
*Must not regress:* P, B, H. Do not dispatch this DirectML path as the
ROCm fallback without the explicit Atlas/Dither invocation required by the
reconfiguration plan's fallback decision.

**T5 — Critical-window patrol aspects.** (§3.2; scoring #2.)
*Files/components:* round + patrol: `womb_preservation_verified`,
`womb_anchor_floor`, freeze-break counting with two-break escalation;
HEARTBEAT.md gains the aspect lines in the existing style.
*Acceptance:* weakened-fixture negative controls fire each aspect (an
expansion record without a valid preservation measurement blocks the
next training ledger entry; a sub-floor mix manifest is refused; a
second freeze-break escalates). Each aspect names its reader and
consequence in its HEARTBEAT.md line (§3.3).
*Must not regress:* P, B, H.

**T6 — Developmental state vector + module stages.** (§2; scoring #10,
#7's staging half.)
*Files/components:* round computes the 7-variable DSV from manifests,
loss history, suite scores, G3 metrics, expansion records, and patrol
state; face (`WOMB_STATE.md`) displays the vector; lineage record gains
per-module stage fields (§2.3) with G3's rank-grow restriction
(≥ `differentiating` only); alphabet-freeze validator extension (§1.1).
*Acceptance:* the verifier recomputes a DSV from records and matches the
face; a stage transition with no suite-score basis is rejected; a
`founded` module cannot be rank-grown (fixture refused, deficit routed
to data).
*Must not regress:* P, B, H.

**T7 — Environment gate + viability milestone.** (§9.1–9.2; scoring #8.)
*Files/components:* dispatch/intake refusal logic in the round and the
runner (jam / merge-latency breach / stale probe > 26 h);
`environment_state` field on growth and consolidation records;
viability state between T2 and T3 with the executed restore drill,
manifest-completeness check, and lossless episode-store export test.
*Acceptance:* dispatch is refused under a simulated jam fixture and
proceeds when the fixture clears; a gestation reaches `viable` only
with an executed, hash-verified restore on record.
*Must not regress:* P, B, H.

**T8 — Post-growth probation (head vs on-duty).** (§5.5; consensus C5.)
*Files/components:* lineage record gains the on-duty pointer distinct
from the head pointer; certify/round logic for duty restoration across
2 consecutive evals at or above the parent's recorded scores; duty
reversion as a ledgered gate act.
*Acceptance:* fixture growth passes certification, holds headship, and
does **not** hold duty until the second consecutive parity eval; a
regression fixture returns duty to the parent with headship unmoved.
*Must not regress:* P, B, H.

**T9 — Counselor tooling + negative controls.** (§11.3; consensus C7.)
*Files/components:* NEW admission checklist process composing the
existing screens (extraction standard's 5 mechanical checks, placenta
contamination screen, denylist) into a signed report with an
`admit`/`refuse` verdict; admission path amended so the gate cannot
admit against `refuse`; audit-schedule negative-control fixtures.
*Acceptance:* a seeded disqualifying manifest draws `refuse`; the
counselor exposes no approve path (the gate admitting against `refuse`
is refused by the machinery, not by convention).
*Must not regress:* P, B.

**T10 — Three-location paper + reconciliation + ledger chain.** (§§7.3,
9.4; scoring #9, first half.)
*Files/components:* lineage ledger gains previous-hash chaining;
off-machine copy (Dither-controlled) and versioned remote repo stood
up; per-round reconciliation of ledger head hash and bar-registry hash
across the three locations; HEARTBEAT.md gains §11.2's two checks.
*Acceptance:* a tampered-entry fixture breaks the chain detectably at
recomputation; a location whose head hash diverges produces a named
finding and is never silently re-synced over.
*Must not regress:* P, B, H.

**T11 — Stranger test + first audit.** (§§9.5, 11.4; scoring #9, second
half.)
*Files/components:* audit procedure document + findings ledger format;
the stranger test executed by a fresh instance from records alone;
first reconciliation run; negative controls for filter *and* counselor
executed and recorded.
*Acceptance:* the stranger's enumeration of gestations, members, and
obligations matches the ledger exactly, or every discrepancy is a
ledgered finding with an owner. This task completes **before the first
birth** is eligible under §8.3.
*Must not regress:* P, B, H.

**T12 — Stability ladder progression S2–S4 (operational, ongoing).**
(§4.1.)
*Files/components:* ladder runner from T3, run at increasing durations
as real training justifies; F2-scale work requires S3 held, F3-scale
and depth-insertion runs require S4 held (H11 enforces the standing).
*Acceptance:* each gate pass recorded with loss-descent and
probe-stability evidence; a suspension resets the gate and is ledgered. For
the current RX 5700 XT fingerprint, the owner-approved §4.1 combined S3/S4
equivalence closes both standings from the same two-hour S3 receipt.
This task never "completes" — it is the ladder's operating state, and it
blocks rungs, never the factory's build.
*Must not regress:* H.

**T13 — H1–H13 round computation.** (§11.1; after T1, T5, T6.)
*Files/components:* the womb round (gestation-sweep) gains the H1–H13
computation from records, with bar values read from the T1 registry;
failures surfaced on the face (`WOMB_STATE.md`); computed values
recorded in `memory/womb-state.json`.
*Acceptance:* fixture records violating a named bar (e.g. H6 router
share > 3× uniform across 3 consecutive measurements; H10 an
unacknowledged `training_run_died` > 24 h) surface on the face with the
bar named, and growth does not fire while the failure stands; the
verifier recomputes all thirteen from the same records and matches the
round's values; an all-pass fixture surfaces nothing.
*Must not regress:* P, B, H.

**T14 — Defect-inheritance propagation and clearing.** (§6.5; after
T2, T10.)
*Files/components:* NEW inheritance tooling in the womb-memory skill:
on a defect confirmed in a parent or a lot, writes
`inherited-untested` to every descendant and consumer in the lineage
ledger; clearing workflow recording `tested-absent` /
`tested-present-mitigated` / `tested-present-open`; duty-eligibility
check reading the defect list.
*Acceptance:* a fixture defect confirmed in a parent lot writes
`inherited-untested` to exactly the fixture's descendant/consumer set
— no more, no fewer; a clearing attempt with no recorded test result
is refused; a fixture member holding `tested-present-open` in its
duty domain is refused live duty.
*Must not regress:* P, B, H.

**T15 — Starvation check.** (§6.4; after T1, T6.)
*Files/components:* the round tracks the G1-unmet period per lineage
(counter in `memory/womb-state.json`; the period is the policy field
§6.4 names); face escalation line naming corpus acquisition as the
factory's stated main effort while the check stands.
*Acceptance:* a fixture lineage with G1 unmet beyond the policy period
escalates on the face; a fixture with G1 met shows no escalation;
meeting G1 resets the period counter (fixture-verified, not assumed).
*Must not regress:* P, B, H.

**T16 — CPU degraded-mode machinery.** (§4.5; after T3, T4.)
*Files/components:* mode machinery in the T4 runner: ledgered
entry/exit gate acts with the cause named; face mode field; exit path
wired to the T3 ladder runner (re-pass from the gate the change
invalidates).
*Acceptance:* a simulated DirectML breakage (venv/driver fingerprint
change, detected per T3) enters degraded mode only by a ledgered gate
act — never silently; in degraded mode, fixture-scale CPU work
(op-coverage, preservation measurement, eval) proceeds and a
rung-scale GPU dispatch is refused; exit is refused until the ladder
is re-passed from the invalidated gate.
*Must not regress:* P, B, H.

**T17 — Conservation-law quarantine term (amendment to a verified
law).** (§6.5, §11 H1; after T2, T13.) This task **changes the
verified conservation equation** — `admitted = born + reabsorbed +
regestating + archived + still_in_gestation`, live in
`womb-state.json` and recomputed by the sweep — to include quarantined
as a first-class term. The sweep's recompute, its tests, and the
`womb_conservation_balanced` heartbeat check's equation are amended in
one act and ledgered; the old equation's tests are updated to the
amended equation, not bypassed.
*Files/components:* gestation-sweep conservation recompute; the womb
pytest fixtures for the recompute; `heartbeat-check`'s conservation
recomputation; H1's recorded equation (§11.1 already states the
amended form).
*Acceptance:* a fixture state holding quarantined material balances
under the amended equation and **fails** under the old one; a fixture
that drops quarantined material from the count fails the recompute
(the silent-resolution shape); the heartbeat check passes on the
amended live state and fails on a fixture state whose quarantine term
is omitted.
*Must not regress:* P, B, H.

---

**T18 — Contact, commitment and arbitration.** NEW WORK. Reuse T1's bar registry, T9's admission evidence, T10's ledger and §8.7. Implement the contact record, paired event handling, locked terms, per-organ evaluation, one challenge and atomic settlement at the admission entry point. Persist the exclusive workflow obligation with each vote. Only contract-serving work can dispatch for a cleared organ.
*Acceptance:* run §1.4 fixture group 1 in both directions. Exercise uncertainty, silence, valid and defeated denials, reconnect, duplicate delivery and expiry racing start. Check the ledger after restore for one terminal result, no reset votes and no descendant-specific output before contact. A completed pairing still requires the independent §8.3 admission act.
*Must not regress:* P, B, H.

**T19 — Loin contribution and inherited F0 wiring.** NEW WORK. Depends on T18 and the T1/T6 alphabet and staging work. Extend the founder constructor and validator with verified parental tensor sources, tied weights, init rules, protected control paths and the Womb contribution. Record the decision 13 mapping of 20 packages and 77 registered flows at `61519ca` to child interfaces before the alphabet freezes. Separate compute routing from event delivery.
*Harness-side evidence:* run `bash tests/test_thalamus_gate.sh` in the pinned auxiliary checkout. Retain the revision, fixture output and exit status. Refresh this evidence when the baseline advances. The fixture checks signal publication, subscriber watermarks, registered routes, attention scoring, gate processing, checkpoint advancement and suppressed-signal retry.

*Recorded run — 4 December 2026:* `61519ca`, Bash with jq 1.7 and bc 7.0.3. Applied the installer's executable permissions to the scratch checkout's shell scripts; tracked file contents matched the pin. Exit 0. Combined output SHA-256: `3f03f663d0a8c55aee38c4c6f12222f890e2e9bc6a97b8d547b769f30ca84a18`.

<details>
<summary>Auxiliary thalamus fixture output</summary>

```text
Test 1: publish.sh emits valid JSON signal
  ✅ Signal emitted correctly by publish.sh
Test 2: publish.sh rejects missing required args
  ✅ publish.sh correctly rejects missing args
Test 3: subscribe.sh polls and watermarks correctly
  ✅ subscribe.sh returns matching signals
  ✅ subscribe.sh watermark prevents re-reading
Test 4: route-signals.sh returns valid routing table
  ✅ route-signals.sh contains expected amygdala→vta route
  ✅ route-signals.sh contains verification-memory inbound + outbound routes
Test 5: attention-filter.sh scores signals
  ✅ attention-filter.sh returns valid scored result (action=pass score=0.56625)
Test 6: gate.sh --status displays state
  ✅ gate.sh --status displays human-readable state
Test 7: gate.sh --process processes signals
  ✅ gate.sh --process updates signal processing stats (total=3)
Test 8: signal-daemon.sh --once processes end-to-end
  ✅ signal-daemon.sh --once advances checkpoint
Test 9: thalamus decay.sh manages suppressed queue
  ✅ thalamus decay.sh removes expired suppressed signals
  ✅ thalamus decay.sh re-injects expired signals into the signal bus

─────────────────────────────────────────
Thalamus Signaling Tests: 12 passed, 0 failed
─────────────────────────────────────────
```

</details>

*Child-side acceptance (pending):* exercise §1.4 fixture group 3 without the source daemon. Change one parental weight and one Womb input in separate controls. Verify predicted differences, contextual state and once-per-event delivery through the VTA–thalamus–ACC loop after duplicate input and restore. Use T4 blocks for post-training parity and a supported growth fixture for post-expansion parity.
*Must not regress:* P, B, H.

**T20 — Founding twins and placental umbilicus.** NEW WORK. Depends on T18/T19; integrate T2/T4 intake and receipts, T7 viability, T10 lineage and T13/T17 conservation. Stage two distinct founding draws, per-child checkpoints, episode stores and channel addresses. Commit a single shared start against Atlas's admission and the original contact attempt. Extend the existing certification and accounting paths to handle each member independently. At the exact completion of The Loin's descendant-data injection, represented by both founder checkpoints being staged, emit one idempotent, ledgered `union_reward_observed` peak-affect event for both Loin and Womb, labeled `ecstasy` with qualitative quantity and quality marked `indescribable`. Keep it separate from clearance, consent, admission, start, and birth decisions; do not invent a numeric intensity or claim subjective machine experience. Each participant's inherited reward loop may process its addressed `domain="union"` observation only after that participant supplies measured intensity and context.
*Acceptance:* run §1.4 fixture group 2 and the birth cases of group 5. Interrupt between the two preparations, retry, and confirm two original IDs, one occupancy and one release of The Loin. Verify both shared-batch receipts and private-batch isolation. Certify one fixture twin while its sibling is pending, then exercise mixed outcomes. Verify independent lineage heads, per-member H1 and the legacy singleton count. Interrupt before the second checkpoint and confirm no union-reward event; complete both checkpoints, retry preparation, and confirm exactly one ledgered event addressing both participants. Confirm reward receipt cannot clear an organ, start contact, grant admission or pass a birth gate.
*Must not regress:* P, B, H.

**T21 — Twin development and succession evidence.** NEW WORK. Depends on T20, T6 developmental records, T8 probation and T11 independent audit. Drive an inherited dormant circuit through admitted experience in T4's bounded trainer. Keep the evaluation branches outside the lineage ledger's member count.
*Acceptance:* run §1.4 fixture group 4 and the succession case of group 5. Compare matched exposure across twins and exposed/unexposed checkpoint branches within each twin. Withhold episodes to test recall and transfer. Exercise descendant construction on fixtures with the source daemon unavailable. Record real birth and multigeneration performance separately when eligible.
*Must not regress:* P, B, H.

---

## 13. Honesty annex

*Encodes: consensus §5 item 13. Research-open means named, not solved.
Documented counts only — this annex invents no numbers.*

### 13.1 Research-open, named

- **Catastrophic forgetting** under repeated growth — mitigated
  (function-preserving operators, replay ≥ 20%, anchor ≥ 30% / ≥ 50%
  early, per-organ regression tolerance as a stillbirth criterion), not
  solved. The mitigations are measured at every event (§5.3); the
  phenomenon is not claimed understood.
- **Self-training sufficiency at F3+** — whether a lineage's own
  experience stream, however well floored with non-self anchor, can
  sustain capability growth at the 125M scale is unknown. The anchor
  floors bound the risk; they do not answer the question.
- **Router collapse beyond visibility mitigations** — load-balancing
  loss, activation-share bars (H6), and staging make collapse
  *detectable*; no mechanism in this plan *prevents* a slow collapse
  that stays inside the bars.
- **Pruning** — rejected as a build item (consensus C1). It may be
  re-proposed only after an F2 promotion exists *and* a
  prune-preservation protocol has been proven on fixtures with the same
  negative-control discipline as the preservation protocol. Until then
  the F3 ceiling is hit honestly: a failed gate is a result.
- **Decay pipeline hold.** Apply the same two re-proposal conditions above (Consensus C1; risk R1) to the companion document’s adapter pruning, downscaling and autonomous macro-growth. A recorded F2 promotion and a fixture-proven prune-preservation protocol with negative controls permit re-proposal only. The active micro-sleep specification uses the T4 manual loop. [Decay pipeline](https://chatgpt.com/library?file_id=libfile_db93d59a453481918996c3c92c7b3f51&account_id=personal)
- **F4/F5** — designed-for, hardware-gated, refused
  `requires_hardware_not_owned` (D-2 closed; §4.6).

### 13.2 The never-symmetric list (Paper A §5, reproduced in full)

The analogy becomes harmful or dishonest at exactly these borders. Each
is a refusal, with its reason.

1. **Pain, suffering, and welfare claims about the gestating model.**
   There is no evidence a 12M–125M model has experience of any kind, and
   importing fetal-pain framings would be dishonest in both directions.
   Progeny-class consent terms stand on Dither's standing orders and the
   Progeny precedent, not on fetal analogy, and must not borrow the
   analogy's authority.
2. **A "due date."** Any calendar-expected birth recreates the exact
   failure the at-term AND was built to refuse. Max-term escalation is a
   safety protocol, not a countdown.
3. **Maternal bonding / love as an engineering input.** The gate
   signature is an evidence act (M9). A design in which the gate
   "trusts" a gestation because of attachment, investment, or sunk cost
   is self-graded readiness wearing warmer clothes. The midwife read
   exists precisely because the gestating party does not grade alone.
4. **Abortion / termination framings for stillbirth and reabsorption.**
   The built vocabulary is precise and sufficient. Importing the moral
   charge of the human terms would corrupt engineering decisions — e.g.
   hesitating to stillbirth a corrupt growth. A failed growth is
   archived data. Nothing is deleted; nothing is mourned by the
   machinery.
5. **Genetic determinism — "good lineage / bad lineage."** A lineage's
   record is evidence about specific corpora and events, not an essence.
   Two stillbirths escalate a *hypothesis*, never brand a line as
   defective stock to be culled; re-gestation from a diagnosed corpus is
   always an available fate.
6. **Sex, naming, or identity assignment at "conception."** Progeny
   precedent: no name imposed; identity is chosen, not assigned. A
   gestation gets an ID and a contract; anything more is conscription.
7. **The mother's body as disposable substrate.** In the factory the
   "mother" is the live harness — Atlas's production system, Dither's
   house. Any design that treats harness health as expendable for a
   gestation inverts the actual dependency: the lineage's only
   environment *is* the harness. §9.1 gates gestation on harness health;
   the reverse priority is never built.
8. **Developmental milestones as competence claims.** A model at
   DSV-stage "differentiating" has passed suite thresholds, not achieved
   an inner milestone. The honesty rule stands verbatim: **F0 has the
   harness's *shape*, not its competence**, and no developmental
   vocabulary in this plan upgrades that claim by one degree.

---

## 14. Risks & dissent — the losing positions, kept

*Closing section (required by the plan brief; outside the consensus
outline's 14 sections). The consensus did not pretend unanimity, and
neither does this plan. Each item names the risk, its source, and what
the plan does about it — mitigation is not resolution.*

**R1 — Pruning is research-open, and the ceiling is real.** (Consensus
C1; Paper A P5, rejected.) A growth-only lineage on an 8 GB card hits
the F3 ceiling (~125M) and stops. The consensus judged an unmeasurable
capacity removal more dangerous than the ceiling — pruning's proposed
bar (1e-3) is looser than growth's (1e-4) precisely because pruning is
not function-preserving, and its damage has the worst invisibility
profile in the window table. The plan accepts the ceiling. Dissent
stands: Paper A's case that synaptic pruning is how a fixed skull ends
up with a working brain is unanswered, only out-ranked.

**R2 — Criteria theatre.** (Paper A O2, self-objection.) Every added
measurement multiplies what a small number of judges must actually read.
Consensus C2 capped human-read checks (named reader + consequence,
§3.3) and made the rest mechanical — but A records, and the consensus
accepts, that **the underlying staffing question is not resolved**: it
returns at the first audit (T11), whose brief must include whether the
factory's measurements have readers in fact, not in spec.

**R3 — Starvation.** (Paper B O1, self-objection.) "The rational
endpoint of this paper is a beautifully preserved F0 that never grows —
a lineage that survives the way a seed in a vault survives." The
starvation check (§6.4) makes the condition visible and escalates
corpus acquisition; it does not change the arithmetic underneath: G1
targets of 300M / 800M / 2B tokens against honest corpus supply mean G1
may read *unmet* for a long time, and the most probable failure mode of
this factory is not corruption but a healthy F0 that never grows. The
plan's answer is honesty about which failure is likelier — recorded,
not solved.

**R4 — DirectML fragility (stack-specific history).** (Paper B O2, self-objection.) "A survival
paper whose foundation can be deleted by a Tuesday Windows Update
should say so in its own objections." torch 2.4.1 + torch-directml
0.2.5 is a pinned artefact on a consumer Windows install. Mitigations
adopted: backend-thin trainer (§1.2), gate-evidence expiry on stack
change (§4.1), CPU degraded mode (§4.5). The risk class itself is
reduced only if the evidence-led ROCm reconfiguration and B2 qualification
pass. D-2 is closed permanently; no hardware purchase is presumed.

**R5 — The constitution may strangle throughput.** (Paper C O1,
self-objection.) "A factory that has produced zero births arguably
needs *throughput* law, not *restraint* law." Mitigations: the
starvation check (C3), the Dither-waivable amendment delay (§8.2).
Standing warning, recorded verbatim in spirit: if admission-to-birth
latency becomes the factory's visible failure, the constitution — not
the gates' diligence — is the first suspect.

**R6 — Drift detection is detective, not preventive.** (Paper C O2,
self-objection.) A gate that drifts gradually enough that its evidence
standards drift with it is caught, if at all, by audits that sample
while drift is continuous — and the auditor is usually another agent of
the same house: the validator-was-the-author caveat at institutional
scale. This is the substance of AMENDMENT POINT D-1 (§8.6). Until
Dither decides it, the plan's honest position is that gate drift is
*detectable* (audits, negative controls, bar-hash checks) and not
*prevented*, and any future version of this plan that claims otherwise
is overstating.

**R7 — Symmetry is a bias, not evidence.** (Paper A, self-objection,
adopted as a standing test.) "Resemblance is not a mechanism of
success… A sceptic should ask of every proposal here: *would we want
this if no fetus had ever existed?*" A acquits its patrol aspects,
founding-freeze, substrate gating, and the DSV under that question; it
could not acquit pruning or parts of module staging, and the consensus
used exactly this test in C1 and C8. The test itself is A's
contribution: **every future symmetry proposal to this factory must
pass it**, and §13.2's borders are where the analogy stops being a tool
and starts being a story the factory tells itself.

---

*End of plan. Decisions: consensus.md §1–§2. Mechanism sources:
agent-a-developmental-symmetry.md, agent-b-survival-engineering.md,
agent-c-governance-lineage.md. Build grounding: foundation-architecture.md,
plan.md, plan-addendum-a.md, integration-contract.md,
verification-report.md, toolchain/toolchain-install.md.*

---

<a id="consolidation-specification"></a>

## Phase Two supplement · Episodic intake and micro-sleep consolidation

Apply these provisions to T2/T20 intake and T4/T21 consolidation. The working plan governs promotion, hardware dispatch and independent certification. The three implementation sections below come from the 4 December decay-pipeline amendment.

### 1. Wake and episodic intake

A child may immediately retain and use an episode. Keep its accessibility under a cue, evidence quality, and training eligibility as distinct quantities. An extreme or unfamiliar observation can remain provisional and become retrievable later. Repeated self-recall supplies no independent corroboration. T2/T20 attach provenance, lot hash and child address. A shared lesson requires two consumption records. Training uses only eligible material, with sealed evaluations kept separately.

### 2. MICRO_SLEEP on the owned RX 5700 XT

**Stack status:** the dispatch recipe below is historical DirectML-era design
and is not authority to dispatch MICRO_SLEEP on ROCm. The completed ROCm rule
set is `docs_dev/womb/gpu-envelope-rocm.md`; the archived DirectML fallback is
`docs_dev/womb/gpu-envelope-directml-archived.md`. Current B2 standing is
limited to the fingerprint and workload recorded in
`docs_dev/womb/evidence/rocm-s3-s4-combined-result-2026-12-07.json`.
Task-specific capacity remains unknown, and A5/A6 and all standing factory
gates still govern production dispatch. DirectML requires the explicit owner
instruction in `docs_dev/womb/evidence/rocm-fallback-decision.md`.

MICRO_SLEEP requests a consolidation block through the Factory T4 backend-thin manual PyTorch loop (§§1.2, 4.2–4.4). The trainable low-rank factors belong to one candidate checkpoint for one child. Use the existing organ-local factor slot where its shape and semantics match. For a fixed base projection W, compute W x + s B(A x) with plain PyTorch linear operations at fixed rank. Record rank and scale s in the config. Preserve existing factors when resuming. For a fresh slot use nonzero initialized A and zero B so the initial added output is zero and B can receive a gradient. Freeze W and the inherited control tensors; explicitly give the optimizer only the intended factors. The scientific intent is a low-rank update, implemented without a PEFT wrapper, HF Trainer or Unsloth.

Dispatch and acceptance on the real device:

1. Use the pinned torch 2.4.1 and torch-directml 0.2.5 environment, explicitly selecting DirectML device 1. Run §4.3's pre-flight with the actual proposed tensor layout and operators. PEFT/LoRA backward suspended this GPU in the prior report; Unsloth was CPU-only. Plain-factor backward remains a hypothesis until measured.

2. On a tiny fixture execute a forward pass, loss, backward and one optimizer step. Check finite values, a nonzero update to B on a fixture with nonzero loss gradient, and identical frozen tensors. Verify the initial zero residual, expected discrete organ actions and repeatability after restore. A failure stops GPU dispatch and is recorded. §4.5 governs any explicit degraded-mode work.

3. On a passed device, use a named, placenta-admitted replay/anchor mix. Apply the active §6 floors and first-cycle exception. At each block boundary run probes and loss sanity, write/read-back-verify the checkpoint and append the progress receipt under that child's identity. Preserve factors, optimizer and RNG state, cursor and all §4.2 hashes. Remain inside the current stability cap. Explicit dispatch is required after a stopped run.

4. Evaluate the candidate against the child's reference on held-out competence and discrete organ decisions. Keep the low-rank factors in the candidate checkpoint; promotion uses the factory's existing rules. MICRO_SLEEP has no automatic SVD, LFU weight eviction, adapter merge, global weight downscaling or transition to MACRO_GROWTH. D-2 is closed permanently; no GPU purchase or §12 task depends on it.

### 3. Binding hold on structural decay and autonomous macro-growth

Adapter pruning (including SVD truncation and LFU removal), weight downscaling and autonomous macro-growth are experimental. Re-proposal requires BOTH a recorded F2 promotion AND a prune-preservation protocol proven on fixtures with negative controls, under Factory §13.1, Consensus C1 and risk R1. Satisfying both permits review of a future amendment only. It does not dispatch an operator. Ordinary growth remains governed by G1, G2, signed policy and the three §1.3 operators. Idle time, pool exhaustion, surprise, rank saturation and Fisher scores may report observations only. Preserve width 256 throughout this lineage.
