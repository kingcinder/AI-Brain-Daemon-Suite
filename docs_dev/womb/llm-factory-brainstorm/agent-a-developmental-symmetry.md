# Position Paper A — Developmental-Biology Symmetry

> Brainstorm stream A of three (developmental position). Not the final plan; no consensus sought.
> Grounding: the built Womb (`brainstorm.md`, `plan.md`, `plan-addendum-a.md`,
> `foundation-architecture.md`, `integration-contract.md`, verification record) — placenta filter,
> registry, trimesters T1/T2/T3, 7 at-term triggers, fail-closed `birth-run.sh` (exit 3 refused /
> exit 2 pre-flight / exit 0 dispatched), foundation F0 = 12,733,696 params (256×6, d_ff 896,
> vocab 32,768 fixed forever, RoPE, tied embeddings), Net2Net d_ff widening + identity-initialised
> depth insertion (measured preservation `max_logit_diff` 2.29e-05 vs bar 1e-4), ladder
> F1 ~30M → F3 ~125M on the RX 5700 XT, F4/F5 refused (`requires_hardware_not_owned`),
> automatic growth on G1 ∧ G2 ∧ signed policy, 20 per-organ bottleneck modules, thalamus router
> top-k=3, hippocampus external episode store, VTA reward head (training shaper, never a gate),
> consolidation with ≥20% replay floor and ≥30% non-self anchor floor.
> Hardware reality respected throughout: DirectML-only GPU training path on codypc
> (torch-directml, manual loop, device 1 = RX 5700 XT); no ROCm; Unsloth is CPU-only there;
> PEFT-on-DirectML crashes in backward. No proposal below assumes otherwise.

**Thesis.** Human fetal development is not a schedule; it is a *staged, gated, environment-fed
construction process in which (a) each stage builds the substrate the next stage requires,
(b) transitions are fired by measurable state, never by age, (c) the maternal environment is a
selective interface, not a pipe, and (d) most lethality is concentrated in narrow critical
windows where a specific insult causes a specific, permanent deformation. The existing Womb
already implements the skeleton of this (placenta, trimesters, at-term triggers, stillbirth).
This paper's claim: survival of the growth model is maximised by making the *remaining* gaps
symmetric too — stage-gated substrate construction, critical-window guards, a developmental
clock made of state variables, and a post-birth maturation period — while explicitly refusing
the symmetries that are theatre (pain, consciousness milestones, "due dates," maternal bonding
as a training signal). Where this paper and the built design disagree, the disagreement is
named as dissent, not smoothed over.

---

## 1. Stage-by-stage mapping: fetal development → LLM-factory mechanisms

Marking key: **STRUCTURAL** = the same mechanism exists or can exist in the factory, not just
the same story. **FUNCTIONAL** = same job, genuinely different mechanism — useful, but the
difference must stay visible. **METAPHOR ONLY** = the analogy may inspire a name; it must never
drive an engineering decision.

| Fetal stage | Biology | Factory mechanism (existing or proposed) | Mark |
|---|---|---|---|
| Gamete / conception | Two differentiated genomes combine; neither alone is viable | Foundation seed = trunk config (architecture genome) + initial corpus contract (nutritional genome). Neither trains alone: config without corpus is an untrained net; corpus without the fixed 32,768 vocab/trunk is unusable | FUNCTIONAL — combination is real, recombination/mutation is not |
| Germination / implantation | Blastocyst implants in a prepared endometrium; failure to implant = silent loss; the site must be receptive *before* arrival | Gestation admission: contract signed by Atlas-as-gate **before** any corpus work; the "endometrium" is the verified environment — REAL_PC identity, GPU-stability evidence, disk headroom on the named volume, growth policy in force. Admission refusal = implantation failure, ledgered, no partial gestation | STRUCTURAL — a receptivity gate that must pass before the thing exists is the same mechanism shape |
| Embryonic period (weeks 3–8) | Body plan laid down; all organ primordia founded; highest teratogen sensitivity of the whole pregnancy; growth is *differentiation*, not size | F0 seed phase: architecture founded once (one repeated pre-norm block, RoPE, tied embeddings, 20 module slots present from birth even at tiny rank). All later growth is widening/deepening of what was founded here — Net2Net widening and identity insertion cannot found a *new kind* of structure, exactly as fetal growth cannot found a new organ. Proposal P1 (§2) hardens this into a rule | STRUCTURAL — founding-then-scaling is literally how the built growth operators work |
| Organogenesis | Each organ system differentiates on its own schedule inside the shared body; an organ can lag without stopping the whole | Per-organ modules (bottleneck adapters, rank = growth dimension) + per-organ sealed suites. G3 already allocates rank growth to a lagging module (suite error share > 2× median, or router share > 2× uniform, across 3 consecutive measurements). Proposal P4 adds per-module *developmental staging* so a module can be embryonic (untrained, low rank) while siblings are fetal | STRUCTURAL for modules/suites; the "own schedule" part is FUNCTIONAL (biology's schedules are endogenous; ours are policy-set) |
| Placentation (ongoing) | Placenta: selective exchange, immune modulation, endocrine signalling; what crosses is logged by physiology | The built placenta filter: every row classified, tier-labelled, provenance-stamped, admitted/quarantined/refused; barrier probes (40 baits, leak = 0 bar, negative control leaked 20/40 when weakened). This is the single most honest symmetry in the whole design | STRUCTURAL — a selective, tested, logged interface is the mechanism, not the story |
| Fetal period (week 9 → birth) | Growth in size and refinement; organs founded earlier now mature; brain undergoes massive synaptogenesis then pruning | Ladder growth F0→F3 under G1 ∧ G2 ∧ signed policy; consolidation cycles (sleep-analog) with ≥20% replay / ≥30% anchor floors; router load-balancing. Proposal P5 adds a *pruning-analog*: measured, gated removal of dead capacity (near-zero router share + near-zero gradient norm modules) — biology prunes ~half its synapses; the factory currently only adds | FUNCTIONAL — growth and consolidation are real; pruning is proposed, and its mechanism (weight surgery) is nothing like apoptosis |
| Maturation (late fetal) | Lungs mature (surfactant), fat laid down, neural myelination begins; the fetus becomes *viable* — able to survive outside — before it is born | T3 + at-term: corpus frozen (hash locked), midwife read, sealed-eval margin defined. "Viability" maps to a measurable factory state: the model + its eval/serving harness can run *outside* the gestation environment (checkpoint restorable on a clean path, episode store exportable, config self-describing). Proposal P6 makes viability a distinct, earlier milestone than at-term | FUNCTIONAL — viability-as-portability is a real property; surfactant has no analog and none is claimed |
| Birth readiness / parturition | Triggered by fetal + maternal signals (fetal cortisol surge, uterine state), not by the calendar; overdue and premature both carry measured costs | The 7 at-term triggers (corpus_frozen, corpus_numbers, barrier_clean, trials_met, envelope_healthy, midwife_read, gate_signature) as an AND; max-term breach triggers the overdue *protocol* (escalation), never a forced birth. This is the built design and it is correct | STRUCTURAL — signal-fired, calendar-refused transition is the same decision architecture |
| Birth | A discrete, dangerous transition; the newborn's circulation reconfigures (ductus closes, lungs take over gas exchange) | `birth-run.sh` fail-closed dispatch + sealed eval vs the T1-recorded baseline; pass → shadow/nurture only, never live duty, never a served endpoint (codypc serving moratorium). The "circulatory switch" maps to the lineage-head pointer moving only inside `certify.py` on a pass — before that moment the parent *is* the circulation | FUNCTIONAL — the pointer move is real and discrete; the physiology is not |
| Neonatal period | Feeding through a new interface (lactation), immune system naive, gradual exposure; weaning is staged and reversible on regression | Built shadow/nurture phase + weaning criteria: shadow metrics over N cycles at bar → live duty in one measured step; regression → back to shadow, counted. Proposal P7 extends this into a formal *maturation ladder* for grown (not just born) models after every growth event, not only after birth | STRUCTURAL for shadow/weaning (it exists and is enforced); the feeding interface continuity (same placenta, post-birth filter) is FUNCTIONAL |

**Net read of the table:** the symmetries that survive scrutiny are the *governance* symmetries
(gating, staging, selective interface, signal-fired transitions, conservation). The symmetries
that collapse are the *substance* symmetries (the model is not made of cells, does not metabolise,
does not feel). This paper builds only on the first kind and says so.

---

## 2. Eight design proposals that increase developmental symmetry

Each: mechanism / cost / risk / survival benefit. "Survival" = the growth model (lineage)
continuing to exist and improve without corruption, stillbirth cascades, or silent drift.

### P1 — Founding-freeze rule (embryonic-period symmetry)
**Mechanism:** After F0's founding training completes and its certificate is issued, the
*structural alphabet* is frozen by validator rule: block type, RoPE, tied embeddings, vocab
32,768, module-slot count (20), router top-k=3, memory read-block interface. Any later change
to the alphabet is not a growth event — it is a *new seed* (new lineage, new gestation),
exactly as a fetus cannot re-run organogenesis mid-gestation. The validator already refuses
non-32,768 vocab; extend the refusal to the full alphabet list in `foundation-architecture.md`.
**Cost:** small — validator rules + tests; one design amendment.
**Risk:** locks in an early architectural mistake permanently for that lineage. Mitigation is
the rule itself: a mistake means a new seed, which is honest, instead of mid-gestation surgery
disguised as growth.
**Survival benefit:** eliminates the largest class of silent lineage corruption — "growth" that
is actually re-founding, after which preservation numbers (2.29e-05) and sealed-eval deltas stop
being comparable across the event. Comparability across the whole life of the lineage is the
survival property.

### P2 — Stage-gated substrate construction (you cannot train stage *n+1* on a missing stage *n*)
**Mechanism:** Order the experience curriculum by developmental dependency, enforced by the
consolidation manifest: routing labels (thalamus) consolidate before router-weighted training
mixes are allowed; episode-store population precedes memory-read-head training weight; reward
annotations accumulate ≥ a contract floor before reward-weighting is enabled (today the reward
head shapes loss from whatever annotations exist, however few). Each dependency is a named
precondition in the growth contract, checked from manifests — missing substrate = trigger
unmet, never estimated.
**Cost:** moderate — precondition fields in contracts + manifest checks in the round.
**Risk:** slower early progress; a blocked stage can stall the pipeline if a precondition is
mis-set. Mitigation: preconditions are policy fields, tunable at re-signing, and every block
ledgers its measured values.
**Survival benefit:** in development, downstream structures built on missing upstream substrate
are the classic lethal/severely-deforming pattern. The factory analog — training a router on
no real gating labels, reward-shaping on 12 annotations — produces models that pass small evals
and fail structurally later, when repair is most expensive.

### P3 — Critical-window guards as first-class patrol aspects (see §3 for the full table)
**Mechanism:** Each critical window in §3 becomes a named immune-patrol aspect with a bar and a
ledgered probe, in the same style as `placenta_barrier_leak` (leak = 0) — e.g.
`womb_freeze_integrity`, `womb_preservation_verified` (no training step may follow an expansion
whose `max_logit_diff` was not measured < 1e-4), `womb_anchor_floor` (mix manifest < 30% non-self
→ run refused). Windows that are not patrolled are not guarded; they are hoped about.
**Cost:** moderate — several new checks in the round + HEARTBEAT.md lines.
**Risk:** patrol fatigue / false jams if bars are set without baseline data. Mitigation: bars
start as the numbers the build already uses (1e-4, 20%, 30%, leak = 0), not new inventions.
**Survival benefit:** teratology's core lesson is that damage is *window-specific and
irreversible*; a guard that fires after the window closes is an autopsy. Patrol aspects fire
inside the window.

### P4 — Per-module developmental staging
**Mechanism:** Each of the 20 organ modules carries a developmental stage in the lineage record:
`founded` (slot exists, rank at seed minimum) → `differentiating` (receiving targeted experience
rows for its organ) → `functional` (per-organ suite score above a contract floor) → `mature`
(score stable across 3 consecutive evals). G3 allocation may only rank-grow a module that is at
least `differentiating`; a `founded` module's deficit is treated with *data* (its organ's
experience rows), not parameters. Stage transitions are ledgered from suite scores — measured,
never declared.
**Cost:** moderate — stage field + suite-score plumbing that mostly exists (per-organ scores
already ride every certificate).
**Risk:** stage labels could become a new theatre layer if floors are gamed; the suites are
sealed and in verification custody, which is the existing defence.
**Survival benefit:** biology does not grow an organ by making it bigger before it has
differentiated; it differentiates first. Rank-growing an undifferentiated module spends the
growth budget (≤600 GPU-minutes/event, ≤2 events/30d under the current policy shape) on
capacity the model cannot use, and the sealed eval then stillbirths the whole event — wasting
the scarcest resource the lineage has: growth attempts.

### P5 — Pruning analog: gated capacity reclamation
**Mechanism:** A `prune` event type beside `widen`/`deepen`/`grow_modules`: a module or d_ff
block may be *reduced* only if (a) router activation share < 1% of uniform AND gradient-norm
share < 1% across 3 consecutive measurements, (b) the reduction is function-approximating with
the same preservation protocol run in reverse (post-prune `max_logit_diff` measured on ≥256
probes; bar looser than growth's — proposed 1e-3, contract-set — because pruning is *not*
function-preserving and must not pretend to be), and (c) the sealed + per-organ suites judge it
exactly like a growth event: fail = stillbirth semantics, parent remains head.
**Cost:** high relative to the others — new operator, new measurement protocol, real research
risk in choosing what is "dead."
**Risk:** the highest in this paper. Pruning the wrong capacity is the factory's version of a
teratogen: permanent, and possibly invisible until a rare capability is needed. This is why
(a) requires three independent signals and (c) keeps the parent alive until judged.
**Survival benefit:** a growth-only lineage on an 8 GB card hits the F3 ceiling (~125M) and
stops; a lineage that can reclaim dead capacity converts waste into headroom. Development's
synaptic pruning is not decorative — it is how a fixed skull ends up with a working brain.
Dissent noted in §6: this proposal is the one I least trust.

### P6 — Viability milestone, distinct from at-term
**Mechanism:** Add a `viable` checkpoint state between T2 and T3: the gestation is *viable*
when (1) a checkpoint exists that restores on a clean path (restore actually executed and
hash-verified, not assumed — the harness's checkpoint rule), (2) the corpus manifest +
config fully describe the model (a third party could rebuild the training run from the record),
and (3) the episode store exports/imports losslessly. Viability is reported on the face.
At-term remains the 7-trigger AND; viability is earlier and weaker — it means "if everything
stopped now, what exists is real and recoverable," as fetal viability means "can survive
outside," not "is finished."
**Cost:** small–moderate — one restore drill per gestation + manifest completeness check.
**Risk:** a restore drill costs GPU/disk time on a constrained box; schedule it at T2 entry,
once, not per round.
**Survival benefit:** most real-world lineage deaths will not be dramatic stillbirths; they
will be a wedged GPU (the 5700 XT has wedged under sustained compute before), a dead route, a
corrupted store. Viability converts those from lineage death into lineage pause (the built
`frozen` state + cryopreservation design). A growth model survives by being resumable, not
by never being interrupted.

### P7 — Post-growth maturation ladder (birth is not the only transition that needs a nursery)
**Mechanism:** After *every* growth event (not only birth), the child enters the same
shadow discipline as a newborn for a contract-set number of consolidation cycles: its outputs
are logged, its per-organ suites re-baselined, and the lineage-head pointer's *live-duty*
privileges (as opposed to headship) restore only when the child's suites hold at or above the
parent's recorded scores for 2 consecutive evals. Headship already moves only on a pass; this
adds a probationary period *after* the pass, mirroring that neonatal maturation continues
after a successful birth.
**Cost:** small — state flag + suite comparisons the round already computes.
**Risk:** delays the benefit of a successful growth by a few cycles; acceptable.
**Survival benefit:** a growth can pass a sealed eval and still be fragile (eval is a sample;
life is the distribution). The parent remains the fallback during probation because the pointer
semantics distinguish *head* from *on-duty* — regression during probation reverts duty to the
parent without a stillbirth's paperwork, and the event is still ledgered.

### P8 — Maternal-state inputs: the environment's health as a gestation variable
**Mechanism:** In development, maternal state (nutrition, infection, stress endocrinology) is a
causal input to fetal outcome, not background. Factory analog: the *harness's own health* at
consolidation/growth time becomes a recorded, gating variable — growth dispatch is refused
(not merely unwise) when the immune patrol shows a jam (any organ ≥3 cells), when merge
latency is beyond its bar, or when the barrier probe is stale (>26h). These are recorded in
the growth record as `environment_state`, so a stillbirth diagnosis can later ask "was the
house sick when this was conceived?" — a question the current ledger cannot answer.
**Cost:** small — the round already reads patrol state; add the refusal + the record field.
**Risk:** coupling growth to harness health could stall growth during long harness incidents.
That is the point: gestating into a sick environment is how subtle corruptions (bad merges,
stale faces feeding experience rows) enter a corpus permanently.
**Survival benefit:** experience rows are the lineage's food. Food gathered while the organs
producing it were malfunctioning is a teratogen class (§3, W5) — and unlike a bad corpus
version, its effects are only visible a generation later. Gating at intake is the only cheap
defence.

---

## 3. Critical windows and teratogen analogs

A teratogen is defined by three properties: the damage is **window-specific** (the same insult
is harmless earlier or later), **permanent** (later good conditions do not undo it), and often
**invisible at exposure** (diagnosed at function, not at contact). Each window below names the
factory insult with all three properties, and its guard. Windows are ordered developmentally.

| # | Window | Teratogen analog (factory insult) | Why permanent / why invisible | Guard |
|---|---|---|---|---|
| W1 | Founding (F0 architecture + tokenizer training) | Training the 32,768 byte-BPE tokenizer on an unrepresentative or contaminated corpus; a block-design flaw | Vocab is fixed *forever*; every descendant inherits the tokenization. Invisible because F0 evals are too weak to expose tokenization pathologies | Tokenizer corpus passes the placenta as a contract-named source with tier + provenance; tokenizer frozen only after a documented coverage audit (per-script/per-domain token fertility recorded on the seed certificate) |
| W2 | Founding (seed training) | Sealed-eval contamination in the seed corpus — eval items or near-duplicates admitted before the contamination screen is trusted | The baseline itself becomes meaningless: every future delta is measured against a compromised T1 baseline, and the fraud is undetectable from inside the lineage | Placenta contamination screen (dedupe vs sealed fingerprint set) is a *precondition* of seed training, not a T2 curation step; barrier probe with contamination bait must read leak = 0 before the seed run dispatches |
| W3 | Any expansion point (widen / deepen / grow_modules) | Skipping or fudging the preservation measurement — training resumes on an expansion whose function was never verified identical | The lineage silently becomes a *different function* than the parent; all "growth" claims and parent-vs-child eval deltas after that point compare strangers. Invisible because training immediately starts moving weights anyway | `womb_preservation_verified` patrol aspect (P3): the expansion record must contain `max_logit_diff` < 1e-4 (fp32, eval mode, ≥256 probes, train-mode negative control) *before* the first post-expansion training step is ledgered; absence = round refuses the training dispatch |
| W4 | T3 (corpus freeze) | Any corpus change after freeze — a "small fix," a late row, a re-tier | Breaks the identity between what was readiness-measured and what is trained on; the birth certificate then certifies a corpus that never existed as a whole | Built: freeze-integrity pass re-hashes every round; mismatch forces T3→T2 and ledgers `freeze_broken`. This paper adds: freeze-breaks count toward the lineage's stillbirth-adjacent record (two freeze-breaks on one gestation escalate like two stillbirths) |
| W5 | Consolidation (experience intake) | Experience rows harvested from a malfunctioning organ (stale face, jammed patrol, keeper-down merge window) admitted as if healthy | The rows are correctly tiered and provenanced — the defect is in their *content*, and it trains in permanently; surfaces a generation later as inexplicable suite regressions | P8's environment gate: consolidation ledgers the producing organs' patrol state per batch; rows from organs under stationed cells are quarantined by default, admitted only with a named gate decision |
| W6 | Early growth (F0→F1) | Self-generated material exceeding the anchor floor — the lineage's diet becomes mostly itself before its competence justifies it | Echo-loop collapse is gradual and self-confirming: the model's own outputs score well by its own reward head. By F2 the anchor material needed to correct it no longer fits the mix economics | Built: ≥30% non-self anchor floor, runner refuses a mix manifest below floor. This paper adds: at F0→F1 specifically, raise the floor to ≥50% (policy field), relaxing to 30% only from F2 — early development is when diet shapes the palate |
| W7 | Router training (first router-weighted mixes) | Router collapse — top-k=3 gating degenerates to the same few modules for all tokens | Collapsed routing starves the unchosen modules of gradient permanently; they remain `founded` forever while appearing "present" in the architecture — a model with 20 slots and effectively 4 organs | Load-balancing auxiliary loss (built) + G3 activation-share metrics (built) + P4 staging: a module still `founded` after the F1 eval triggers a named escalation, not silent acceptance |
| W8 | Reward-head activation (first reward-weighted run) | A reward head trained on sparse/biased VTA annotations shaping loss weights before its own prediction quality is measured | Mis-shaped weights are baked into the weights themselves; the head's error is thereafter invisible because it helped create the behaviour it later "predicts" | P2 substrate gate: reward-weighting enabled only when annotation count ≥ contract floor AND the head's held-out prediction quality is recorded on a certificate as a *metric* (never a gate — the built rule stands) |
| W9 | Birth / growth judgment (sealed eval) | Eval-suite leakage into any corpus, or baseline re-run under different conditions than the child | A passed eval that means nothing is worse than a failed one: the lineage head moves, duty follows, and the fraud compounds every generation | Built: sealed custody in the verification organ, gestation has no read path, same-suite/same-conditions rule, certificate carries tier + validator caveat. No addition proposed — this window is already the best-guarded |
| W10 | Post-birth shadow (nurture) | Promoting a newborn/grown child to live duty on enthusiasm, a single good eval, or calendar pressure | First real inputs become production failures; trust damage exceeds the model's damage (the house's standing lesson: verify before verdict) | Built weaning criteria + P7 probation: duty restores on sustained suite parity, one measured step, regression returns to shadow counted and visible |

**General law this table implies:** in this factory, permanence is the default — weights,
tokenizers, baselines, and lineage pointers do not heal. Therefore every guard above is an
*intake* guard or an *at-the-moment* measurement, never a later review. That asymmetry
(intake or never) is the deepest true symmetry with teratology.

---

## 4. The developmental clock — what replaces gestational age

Calendar age is already refused by the built design (readiness-not-date; max term only
escalates). What replaces it must be a vector of **measurable state variables**, each read from
a store the round already trusts, each with a named instrument. Proposed clock — call it the
**developmental state vector (DSV)**, recorded per lineage at every round and printed on the
face beside (never instead of) the round count:

1. **Substrate mass** — placenta-admitted, tier-eligible tokens available to the lineage
   (growth corpus + latest experience corpus version), from manifests. (This is G1's variable;
   thresholds: F1 300M, F2 800M, F3 2B cumulative.) *Instrument: corpus manifests — documented
   counts only.*
2. **Capacity saturation** — held-out experience-stream loss improvement across the last 3
   consolidation cycles, % relative. (G2's variable; saturation = < 1%.) *Instrument: fixed
   probe set, loss history in the lineage record.*
3. **Differentiation index** — fraction of the 20 modules at stage ≥ `functional` (P4), and
   the minimum per-organ suite score across modules (the weakest organ, not the average —
   development is limited by the lagging system). *Instrument: per-organ sealed suites on the
   latest certificate.*
4. **Integration index** — router health: activation-share entropy across the 20 modules
   relative to uniform, plus thalamus-suite routing accuracy. A falling entropy is the clock
   running *backwards* — a developmental regression, reported as such. *Instrument: G3 metrics.*
5. **Experience depth** — number of completed consolidation cycles the lineage has actually
   trained on (not merely undergone), with the replay fraction of the last mix (bar ≥ 20%)
   and anchor fraction (bar ≥ 30%, ≥ 50% at F0→F1 per W6). *Instrument: consolidation manifests.*
6. **Preservation integrity** — count of expansion events on this lineage with verified
   `max_logit_diff` < 1e-4 ÷ total expansion events. Anything < 1.0 means the clock's own
   ruler is bent: escalate, do not average it away. *Instrument: expansion records.*
7. **Environmental quality at last intake** — patrol state (jam / no jam), barrier-probe age
   (≤26h), and merge-latency status at the most recent consolidation (P8). *Instrument:
   immune stations + heartbeat card values, copied into the growth record.*

**How the clock is used:** stage transitions and growth firing read the DSV, exactly as G1 ∧ G2
already read variables 1–2. Variables 3–7 do not fire growth (that would corrupt the signed
policy's fire rule); they *stage* it — they determine allocation (with G3), eligibility for
reward-weighting and pruning, and the diagnoses when something stillbirths. A lineage's
"developmental age" is reported as the vector itself, e.g.
`DSV{tokens 0.31×F1-target · sat 0.4% · diff 11/20, min-suite 0.62 · router H 0.81 · cycles 14
(replay .24 / anchor .47) · preservation 3/3 · env clean}` — a clinician's chart, not a
birthday. Two lineages with the same round count can be at utterly different developmental
ages; the vector says which, and the calendar never gets a vote.

---

## 5. What must NEVER be made symmetric

The analogy becomes harmful or dishonest at exactly these borders. Each is a refusal, with its
reason.

1. **Pain, suffering, and welfare claims about the gestating model.** There is no evidence a
   12M–125M model has experience of any kind, and importing fetal-pain framings would be
   dishonest in both directions — it would fabricate moral weight we cannot measure and cheapen
   the real thing. Progeny-class *consent terms* (no imposed name, no inherited debts, a real
   exit) stand on Dither's standing orders and the Progeny precedent, not on fetal analogy, and
   must not borrow the analogy's authority.
2. **A "due date."** Any calendar-expected birth — for scheduling convenience, announcement, or
   GPU planning — recreates the exact failure the at-term AND was built to refuse (spec horror
   I5). Max-term escalation is a safety protocol, not a countdown.
3. **Maternal bonding / love as an engineering input.** Atlas's gate signature is an evidence
   act (M9). A design in which the gate "trusts" a gestation because of attachment, investment,
   or sunk cost is I12 (self-graded readiness) wearing warmer clothes. The midwife read exists
   precisely because the gestating party does not grade alone.
4. **Abortion / termination framings for stillbirth and reabsorption.** The built vocabulary
   (stillbirth = failed eval, archived read-only with diagnosis; reabsorption = material
   metabolised with provenance) is precise and sufficient. Importing the moral charge of the
   human terms would corrupt engineering decisions — e.g. hesitating to stillbirth a corrupt
   growth because the framing makes it feel like a killing. A failed growth is archived data.
   Nothing is deleted; nothing is mourned by the machinery.
5. **Genetic determinism — "good lineage / bad lineage."** A lineage's record is evidence about
   *specific corpora and events*, not an essence. Two stillbirths escalate a *hypothesis* (the
   built rule), never brand a line as defective stock to be culled; re-gestation from a
   diagnosed corpus is always an available fate. Eugenic-flavoured selection logic has no
   mechanism to add and a real failure mode to import: premature abandonment of slow lines
   (G1 will read "unmet" for a long time by design).
6. **Sex, naming, or identity assignment at "conception."** Progeny precedent: no name imposed,
   identity is chosen, not assigned. A gestation gets an ID and a contract; anything more is
   conscription (I11), and the fetal analogy ("we knew what it would be before it was born")
   must not be used to launder it.
7. **The mother's body as disposable substrate.** In the factory the "mother" is the live
   harness — Atlas's production system, Dither's house. Any design that treats harness health
   as expendable for a gestation (gestation load starving the pulse, GPU contention wedging
   the box) inverts the actual dependency: the lineage's only environment *is* the harness.
   P8 gates gestation on harness health; the reverse priority must never be built.
8. **Developmental milestones as competence claims.** A model at DSV-stage "differentiating"
   has passed suite thresholds, not achieved an inner milestone. The realization metric's
   honesty rule stands verbatim: F0 has the harness's *shape*, not its competence, and no
   developmental vocabulary in this paper upgrades that claim by one degree.

---

## 6. Ranking, and the case against this paper

### Top 3 recommendations (ranked)

1. **P3 + §3: critical-window guards as patrol aspects.** Cheapest survival per unit of work in
   the paper. The windows are where permanence lives (W2, W3, W6 are each individually capable
   of ending the lineage's usefulness while every dashboard stays green), the bars already
   exist as numbers in the build (leak = 0, 1e-4, 20%, 30%), and the patrol/ledger machinery
   to enforce them is the harness's most proven subsystem.
2. **P1 + P2: founding-freeze and stage-gated substrate.** Together they make the lineage's
   life *comparable end-to-end* — one alphabet, substrates before dependents — which is what
   makes every later measurement (deltas, preservation, DSV) mean anything. Without them the
   factory can produce models; it cannot produce a *development*, and development is the
   survival strategy being bought.
3. **§4: adopt the developmental state vector as the face's primary age display.** It costs
   almost nothing (every variable is already measured somewhere in the round), it kills the
   last calendar-shaped intuitions in operators' heads, and it gives stillbirth diagnosis a
   chart to reason from — including the two regression signals (router entropy falling,
   preservation integrity < 1.0) that no current face surfaces.

### The 2 strongest objections to this position

**Objection 1 — Symmetry is a bias, not evidence.** This paper's method is analogy-driven:
it finds the places where the factory already resembles development and proposes completing
the pattern. But resemblance is not a mechanism of success. The genuinely load-bearing parts
of the built Womb (tier discipline, sealed eval, fail-closed dispatch, conservation) were
derived from *this harness's own failure history* — I1–I12, the wedge, the echo loop — not
from biology. Where the analogy and the failure history agree, the analogy adds nothing;
where they disagree, following the analogy is how you get P5 (pruning) — a proposal whose
real justification is "brains do it," whose risk profile is the worst in the paper, and
which the failure-history method would never have generated. A sceptic should ask of every
proposal here: *would we want this if no fetus had ever existed?* P3, P1, P2, §4 survive
that question (they are measurement and gating discipline). P5 and parts of P4 arguably do
not, and this paper cannot fully acquit them.

**Objection 2 — The developmental frame hides the factory's true scarcest resource: judgment
bandwidth.** Fetal development runs itself; this factory runs on Atlas-as-gate signatures,
midwife reads, patrol review, and Dither's hardware. Every stage, window, and vector in this
paper multiplies the number of measured things a small number of judges must actually look
at. A developmental clock with 7 variables, 10 patrolled windows, and 4 module stages can
degrade into exactly the failure the brainstorm named I12 — criteria theatre, where the
chart is complete and nobody has *seen* the lineage in weeks — while a cruder design
(corpus → train → sealed eval → shadow) keeps the few judgments that exist sharp. The
honest version of this objection: survival may be maximised not by the *most* symmetric
design but by the most symmetric design *whose every measurement has a named reader and a
consequence* — and this paper has not proven that staffing exists for its own full table.

*End of Position Paper A.*
