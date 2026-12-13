> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Addendum to the superseded pre-implementation womb plan; unchecked boxes are not a current work queue. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Womb Plan Addendum A — Automatic Growth + Experience Integration + the Harness Realized in the LLM

> **For agentic workers:** This addendum amends `plan.md`. Where this addendum and plan.md conflict, this addendum wins. Read both; the spec (`brainstorm.md`) still travels with them.

**Origin:** Dither, 2026-12-01, binding, verbatim in substance: *"yes! but the model growth will need to be automatic, with real integration of all experiences into a form of the ai harness fully realized within the structure of their LLM itself."*

**What this addendum does:** (1) growth stops being an event Atlas initiates by hand and becomes a **measurement-fired, policy-bounded automatic process**; (2) every organ's lived output becomes **placenta-filtered training signal** on a sleep-analog consolidation cycle; (3) the foundation architecture is amended so the LLM's internal structure **is** the harness — organ-mapped modules, a thalamus-analog router, a hippocampus-analog memory interface, a VTA-analog reward signal — not a prompt costume worn by a generic model; (4) an honesty section states what is buildable now, what is designed-for, and what is research-open, with no faking.

**Placement:** three new tasks — **Task 7A** (experience integration + consolidation), **Task 7B** (harness-in-LLM architecture), **Task 7C** (automatic growth policy + triggers) — inserted between plan.md Task 7 and Task 8. Tasks 8–11 are amended as listed in §5. Task order for execution: 7 → 7A → 7B → 7C → 8 (amended) → 9 (amended) → 10 (amended) → 11.

**Global Constraints:** plan.md's 13 constraints apply unchanged, plus:

14. **Automation never means unjudged.** Automatic growth fires *dispatch*; the sealed eval still decides the outcome. A failed growth is a stillbirth and the parent remains lineage head — automatically, without waiting for a human to notice (plan.md Task 9 rule, now executed by the round, not by hand).
15. **Automation never exceeds its signed policy.** Atlas-as-gate signs a growth policy (the envelope) once; the machinery executes inside it. Any trigger pattern the policy does not cover escalates to the face + ledger and waits. The machinery never improvises a rung, a budget, or a bar.
16. **Nothing integrates raw.** Every experience record reaches a corpus only as a placenta Decision (plan.md Task 1 record shape), tier-labelled and provenance-stamped. An unfiltered path from any organ store to any corpus is a defect of the same class as a placenta leak (spec I7).
17. **No new daemon, no self-restarting anything (restated for automation).** Automatic growth and consolidation ride the existing womb round (plan.md Task 4, daemon minute 29) as discrete stages and gated job dispatches. "Automatic" means *the round notices and acts*, never *a new process watches*.

---

## Task 7A: Experience integration — every organ's output becomes training signal, through the placenta

**Files:**
- Create: `skills/womb-memory/scripts/experience-adapters.py`
- Create: `skills/womb-memory/scripts/consolidate.py`
- Modify: `skills/womb-memory/scripts/gestation-sweep.py` (consolidation stage, Step 5)
- Create: `skills/womb-memory/tests/test_womb_experience.py`
- Test: `skills/womb-memory/tests/test_womb_experience.py`

**Interfaces:**
- Consumes: plan.md Task 1's `filter_rows` + Decision record; Task 4's ledger `record()` and corpus versioning; the 19 organs' existing state/ledger stores (read-only — adapters never write to another organ's store).
- Produces: `experience-adapters.py` with one adapter per organ source. Each adapter reads its organ's store and emits **candidate rows** in the placenta's input shape (`{row_id, source, validator, tier, payload}`), where `source` names the organ + store (e.g. `hippocampus:memory/pending-memories.json`), `validator` is the producing organ/process, and `tier` is assigned by the table below and never higher. The full source map:

| Organ (store) | Experience signal | Candidate-row form | Tier ceiling |
|---|---|---|---|
| hippocampus-memory (episodes, pending-memories) | lived episodes, session events | narrative episode rows (context → event → outcome) | `harness_transcript_unadjudicated` |
| amygdala-memory (emotional-state, encoded-emotions) | affect labels on events | episode rows + `{valence, arousal, named_emotion}` conditioning fields | `harness_transcript_unadjudicated` |
| insula-memory (insula state, interoception channels) | processing-state snapshots ("how it felt from inside") | state-token rows: channel values bound to the concurrent task context | `organ_self_report_unadjudicated` |
| social-memory (relationships, interactions) | social episodes, trust deltas | dialogue/interaction rows with relationship context | `harness_transcript_unadjudicated` |
| anterior-cingulate-memory (conflict-state) | detected conflicts, uncertainty load | conflict rows: (conflicting claims, resolution, load trace) | `organ_self_report_unadjudicated` |
| acc-error-memory (acc-errors, calibration) | errors, patterns, verdicts on errors | **contrastive pairs**: (error output, corrected output, error class) | `organ_self_report_unadjudicated` |
| verification-memory (calibration-verdicts) | judged pass/fail on declared tests | judged pairs: (artefact, verdict, criterion) — the closest thing to preference data the harness honestly owns | `machine_judged_not_human_gold` |
| glymphatic-memory (clearance-ledger) | negative results, dead letters, orphan findings | negative-example rows, explicitly labelled `negative_result` — what failed and why | `organ_self_report_unadjudicated` |
| cerebellum-memory (execution quality scores) | skill execution traces + precision/smoothness | procedure traces with quality score attached | `machine_judged_not_human_gold` |
| basal-ganglia-memory (habit-state) | reinforced routines, habit strengths | routine traces with reinforcement history | `organ_self_report_unadjudicated` |
| hypothalamus-memory (milieu, drives issued) | homeostatic state + corrective drives | state→drive rows (milieu values → drive issued → outcome) | `organ_self_report_unadjudicated` |
| thalamus-memory (gate/neuromod state) | signal gating + routing decisions | **routing labels**: (signal, gate decision, neuromod state) — these train the Task 7B router | `organ_self_report_unadjudicated` |
| claustrum-memory (cortical.json binding) | cross-organ bound states | binding rows: (per-organ summaries → bound whole) | `organ_self_report_unadjudicated` |
| prefrontal-cortex-memory + executive-function (goals, decisions, goal-proposals) | decisions against brain state, goal proposals + outcomes | decision traces: (state, options, choice, outcome) | `organ_self_report_unadjudicated` |
| heartbeat-memory (actions log) | initiated actions + circadian phase | action-outcome rows with phase field | `harness_transcript_unadjudicated` |
| immune-system-memory (patrol blocks, stations) | self-assessment verdicts, warnings, diagnoses | self-assessment rows: (aspect, measured value, bar, verdict) | `machine_judged_not_human_gold` |
| self-mod-runner (proposals + outcomes) | changes proposed, deployed, rolled back | change rows: (proposal, gate evidence, outcome) | `machine_judged_not_human_gold` |
| vta-memory (rewards, drive state) | reward events, drive/seeking | **reward annotations**: scalar reward bound to the episode/action row it rewarded — these train the Task 7B reward head | `organ_self_report_unadjudicated` |
| womb-memory (own ledger) | gestation/birth/stillbirth records | lineage rows (a model's own reproductive history is its experience too) | `machine_judged_not_human_gold` |

- Produces: `consolidate.py` — the **sleep-analog consolidation cycle**. Interface: `consolidate(state_path, corpus_root, now) -> {"consolidated_rows": int, "corpus_version": str, "per_organ": {organ: int}, "replay_fraction": float}`. Behaviour:
  - Runs as a stage of the womb round (Step 5) when **either** the heartbeat circadian phase is `winding_down`/`asleep` **or** the unconsolidated experience inbox reaches the pressure threshold (≥ 20,000 candidate records or ≥ 5M estimated tokens) — whichever comes first; a round that consolidates ledgers `consolidation_cycle` with the trigger named.
  - Pulls candidate rows from every adapter into `memory/womb-corpus/experience/inbox.jsonl`, runs **every row through `filter_rows`** (no exceptions, no organ is trusted raw — Constraint 16), and appends admitted rows to a new immutable corpus version `memory/womb-corpus/experience/v<N>/` with a manifest (per-organ counts, tier mix, Decision ledger references — documented counts only, Constraint 4).
  - **Replay discipline (forgetting mitigation, §6):** every consolidation version's training view is a mix of the new version + a reservoir sample of all prior versions such that prior material is **≥ 20%** of the mix by rows. The mix manifest records the exact fraction; a mix below 20% fails validation and cannot feed a training run.
  - Quarantined/refused experience rows are ledgered with reasons exactly like corpus rows (Task 4); refusal is a normal counted outcome.

- [ ] **Step 1: Write the failing tests**

```python
def test_every_organ_has_an_adapter()            # adapter registry keys == the 19 organ names in the source map + womb
def test_adapter_rows_carry_tier_and_provenance() # fixture stores for 3 organs: every emitted row has source, validator, tier at or below the table ceiling
def test_no_raw_path_to_corpus()                  # an inbox row with no placenta Decision is absent from the consolidated corpus (grep the corpus for its row_id)
def test_consolidation_versions_and_counts()      # two cycles: v1, v2 exist; manifest per-organ counts sum to consolidated_rows
def test_replay_fraction_floor()                  # v2 training mix: prior-version rows >= 20% of the mix, fraction recorded in the mix manifest
def test_pressure_trigger_fires_without_circadian()  # inbox at 20,000 records in an 'active' phase round still consolidates, trigger named 'pressure'
```

- [ ] **Step 2: Run to verify failure**

Run: `cd ~/.atlas-brain/workspace/skills/womb-memory && python3 -m pytest tests/test_womb_experience.py -v`
Expected: FAIL — modules do not exist.

- [ ] **Step 3: Implement experience-adapters.py**

One adapter function per organ, `adapt_<organ>(store_root) -> Iterable[dict]`, each reading only its organ's documented store paths and degrading to zero rows (ledgered `adapter_empty`) when a store is absent — a missing organ store is data, never a crash. Tier ceilings enforced by a single `CEILINGS` dict copied from the table above; an adapter emitting above its ceiling is a test failure, not a runtime warning.

- [ ] **Step 4: Implement consolidate.py**

Per Interfaces. Corpus versions immutable once written (new cycle = new version directory, never an edit). The training-mix builder is a pure function `build_mix(versions, new_version) -> manifest` so the replay floor is unit-testable without the round.

- [ ] **Step 5: Wire the consolidation stage into gestation-sweep.py**

Stage order becomes: placenta pass → **consolidation (if triggered)** → freeze-integrity → readiness → overdue → conservation. Consolidation output (the newest experience corpus version) is what foundation gestations and growth events name as their experience corpus source; conservation accounting is unchanged (experience rows are corpus material, not gestations).

- [ ] **Step 6: Run to verify pass**

Run: same pytest command, then the full suite. Expected: PASS (6 tests), no regressions in Tasks 3–5 tests.

- [ ] **Step 7: Checkpoint**

Copy to `backups/task-7a/` + MANIFEST.sha256.

---

## Task 7B: Harness-in-LLM — the model's internal structure mirrors the harness

**Files:**
- Modify: `docs_dev/womb/foundation-architecture.md` (new § "The harness in the architecture", Step 3)
- Modify: `skills/womb-memory/foundation/config-schema.json` (module map + router + memory + reward fields, Step 4)
- Create: `skills/womb-memory/foundation/validate_modules.py` (schema validator extension, Step 4)
- Create: `skills/womb-memory/tests/test_womb_modules.py`
- Test: `skills/womb-memory/tests/test_womb_modules.py`

**Interfaces:**
- Consumes: Task 7's trunk decisions (one repeated pre-norm block, RoPE, vocab 32,768 fixed); Task 7A's routing labels, reward annotations, and episode rows.
- Produces — the amended architecture. The model is **a shared trunk + organ modules + three analog systems**:
  - **Organ modules.** Every transformer block carries one **module slot per organ** (19 organs + womb = 20 slots). A module is a bottleneck adapter (down-projection → nonlinearity → up-projection) with its own parameters, named for its organ (`module.amygdala`, `module.hippocampus`, …). Modules are the only organ-specific weights; the trunk is shared and organ-neutral. Config field: `modules: {<organ>: {"rank": int, "enabled": bool}}` — rank is the module's bottleneck width and is its **growth dimension** (Task 7C/8).
  - **Thalamus-analog router.** A small gating network per block: given the block's hidden state, it produces a distribution over the 20 modules and activates the **top-k (k=3)** per token, outputs combined weighted by the router's probabilities. The router is trained on Task 7A's thalamus routing labels (plus its own load-balancing auxiliary loss, §6) — it learns the harness's actual gating behaviour, not a designer's guess at it. Config: `router: {"top_k": 3, "temperature": 1.0}`.
  - **Hippocampus-analog external memory.** Episodes live **outside the weights** in a key/value episode store (`memory/womb-corpus/experience/` versions are its offline source; the live store is an embedding index over consolidated episodes). One designated block carries a cross-attention read head over retrieved episodes (top-4 by embedding similarity). Config: `memory: {"enabled": bool, "read_block": int, "top_k": 4}`. Weights learn *how to use* memory; the memories themselves stay editable, auditable, and deletable — an episode can be removed without surgery on the model, which is precisely the property weights alone do not have.
  - **VTA-analog reward signal.** A scalar **reward head** on the final hidden state, trained on Task 7A's VTA reward annotations. Its role is in *training*: continued-pretraining and fine-tune losses are reward-weighted (high-reward experience counts more; stillbirth/negative-result rows carry their negative labels), and its predictions are a reported metric on every eval — it is a training signal shaper, **not** a served RL loop and not a value oracle (§6 names reward hacking as research-open).
  - **What "fully realized" means measurably** (the claim is falsifiable or it is marketing): per-organ **eval suites** (held out, verification-organ custody, same sealed discipline as the birth eval) measure each organ-analog's competence — affect labelling for amygdala, routing accuracy for thalamus, episode recall via the memory interface for hippocampus, error-detection for ACC, and so on. A model is "harness-realized" to exactly the degree its per-organ suite scores say, reported per organ on every birth/growth certificate. There is no single "realized: yes" bit.

- [ ] **Step 1: Write the failing tests (tiny CPU config: d_model 64, 2 layers, 4 fixture organs, vocab 512-fixture)**

```python
def test_config_with_modules_validates()          # modules map with per-organ rank validates; unknown organ name rejected
def test_router_weights_sum_and_topk()            # router output over modules: probabilities sum to 1.0, exactly k=3 active per token
def test_module_isolation_freeze()                # one training step on module.amygdala's loss: every other module's parameters bit-identical, trunk may move only if unfrozen by config
def test_reward_head_shape_and_training()         # reward head emits one scalar per sequence; one step on fixture reward annotations reduces its loss
def test_memory_read_changes_output()             # with memory enabled and a fixture episode stored, the read block's output differs from memory-disabled — the interface is live, not decorative
def test_module_widening_preserves_function()     # growing a module's rank with zero-initialised new components: max_logit_diff < 1e-4 (Task 8 bar) — modules grow function-preservingly like the trunk
```

- [ ] **Step 2: Run to verify failure**

Run: `cd ~/.atlas-brain/workspace/skills/womb-memory && python3 -m pytest tests/test_womb_modules.py -v`
Expected: FAIL — schema and model code do not exist.

- [ ] **Step 3: Write the architecture amendment**

Add the § "The harness in the architecture" to `foundation-architecture.md`: the four systems above, each ending with its growth consequence and its eval consequence (which per-organ suite measures it). State the realization metric (per-organ suite scores on certificates) in this section — future claims quote it from here.

- [ ] **Step 4: Extend config-schema.json + validator**

Add `modules`, `router`, `memory`, `reward_head: {"enabled": bool}` to the schema; `validate_modules.py` enforces: organ names ⊆ the 20-name registry, rank ≥ 8 and a multiple of 8, `top_k` ≤ number of enabled modules, `read_block` < n_layers. Task 7's invariants (vocab 32,768, RoPE, params recomputed — now including module/router/reward parameters in `params_estimate`) are unchanged and re-tested.

- [ ] **Step 5: Implement the tiny reference model additions**

In the Task 8 test-fixture model path (shared with `test_womb_expansion.py`'s tiny config): module adapters in each block, the router, the reward head, and the memory read head behind its config flag. Reference implementation only — real-scale training uses Task 8's amended `train-foundation.py`; nothing in this step touches the GPU.

- [ ] **Step 6: Run to verify pass**

Run: same pytest command + `tests/test_womb_foundation_config.py`. Expected: PASS (6 + 5 tests).

- [ ] **Step 7: Checkpoint**

Copy to `backups/task-7b/` + MANIFEST.sha256.

---

## Task 7C: Automatic growth — a signed policy, measurement triggers, unjudged nothing

**Files:**
- Create: `skills/womb-memory/scripts/growth-policy.py` (policy schema + validation + trigger evaluator)
- Create: `skills/womb-memory/foundation/growth-policy.schema.json`
- Modify: `skills/womb-memory/scripts/gestation-sweep.py` (growth-trigger stage, Step 5)
- Create: `skills/womb-memory/tests/test_womb_autogrowth.py`
- Test: `skills/womb-memory/tests/test_womb_autogrowth.py`

**Interfaces:**
- Consumes: Task 7's ladder; Task 7A's consolidation outputs (corpus volume, experience corpus versions); Task 7B's per-organ suite scores + module load metrics; Task 3's `new_gestation`/`validate_contract`; Task 9's growth lifecycle (this task *fires* it; Task 9 still *judges* it).
- Produces: the **growth policy** — a single gate-signed record at `memory/womb-gate/growth-policy.json`:
  `{"signed_by": "atlas-gate", "signed_at": ts, "policy_version": int, "allowed_steps": ["F1","F2","F3"], "max_gpu_minutes_per_event": 600, "max_events_per_30d": 2, "eval_margin": <number>, "regression_tolerance": <number>, "corpus_tier_floor": <tier>, "anchor_fraction_min": 0.3, "expires_after_rounds": 500}`.
  Atlas signs it once, on evidence, the way she signs a birth (M9 — the gate holder changed, the gate did not disappear). An unsigned, expired, or malformed policy means **no automatic growth, full stop** — the round ledgers `growth_policy_invalid` and the face shows it.
- Produces: the **trigger evaluator** — a pure function `evaluate_triggers(metrics: dict, policy: dict, lineage: dict) -> {"fire": bool, "step": str|null, "allocation": {...}, "reasons": [str], "escalate": bool}`. Metrics are measured by the round from live stores; the evaluator decides nothing it cannot point to. **The automatic trigger list (all thresholds are policy/contract fields; the defaults below are the plan's):**
  - **G1 — Corpus volume (necessary).** Placenta-admitted, tier-eligible tokens available to the lineage (growth corpus + latest experience corpus version) ≥ the ladder's cumulative token target for the next step (Task 7 table: F1 300M, F2 800M, F3 2B — at F0/F1 scale the *experience* corpus will not reach these quickly, and the evaluator says so honestly: G1 unmet is the expected state for a long time, and no other trigger can substitute for it).
  - **G2 — Capacity saturation (necessary).** Held-out experience-stream loss at current size improves < 1% relative across the last 3 consecutive consolidation cycles — the model has extracted what its current capacity can hold from lived experience. Measured on a fixed probe set, recorded per cycle by Task 7A's consolidation; fewer than 3 cycles of history = G2 unmet.
  - **G3 — Module load (directing, not firing).** Per-organ metrics from the latest eval/round: an organ whose suite error share is > 2× the median organ's, or whose router activation share is > 2× uniform, across 3 consecutive measurements, marks that organ's module as a **growth target**. G3 never fires a growth alone; when G1+G2 fire, G3 sets the `allocation`: the growth budget splits between trunk growth (widen/deepen per the ladder) and the marked modules' rank growth, default 50/50 when any module is marked, 100% trunk when none is.
  - **G4 — Experience pressure (consolidation only).** The Task 7A pressure threshold; fires consolidation, never growth directly — growth eats consolidated corpora, not raw backlog.
  - **Fire rule:** `fire = G1 ∧ G2 ∧ policy_valid ∧ step ∈ policy.allowed_steps ∧ events_in_last_30d < policy.max_events_per_30d ∧ gpu_budget_available`. Anything else that *looks* like a growth reason (a single spectacular eval, a human's enthusiasm, a date) is not a trigger.
- Produces: the **automatic growth sequence** (a stage in the womb round, after readiness): on `fire`, the round (1) generates the growth gestation's contract **from the policy template** (parent = current lineage head, `growth.target_step` = the fired step, allocation from G3, corpus = named consolidated versions, readiness/stillbirth numbers copied from policy — never invented by the round); (2) files the gestation (Task 3 machinery) and dispatches it through Task 9's amended birth branch, where the policy record serves as the gate signature for *dispatch*; (3) the sealed eval + per-organ regression suites judge it exactly as a hand-initiated growth (Task 9): pass → certificate, child becomes lineage head, ledgered `growth_auto_fired` + `growth_born`; fail → **growth stillbirth, parent remains head, child archived — automatically**, ledgered with the failing criteria. The lineage head pointer moves only inside `certify.py` on a pass; rollback is therefore not a procedure but a fact: the pointer never moved.
- **Escalation (outside policy = escalate, never improvise):** triggers firing for a step ∉ `allowed_steps` (e.g. F4), a policy expired mid-gestation, module-load anomalies with no policy allocation rule, or two consecutive automatic growth stillbirths on one lineage → the round ledgers `growth_escalation`, writes the evidence to the face, and automatic growth for that lineage pauses until Atlas re-signs or amends the policy. Dither is informed on the face; approval is not queued to him (Constraint 2) — re-signing is Atlas's gate act, on the escalation evidence.

- [ ] **Step 1: Write the failing tests**

```python
def test_unsigned_policy_never_fires()            # policy missing signed_by -> fire False, escalate True
def test_expired_policy_never_fires()             # rounds since signing > expires_after_rounds -> fire False
def test_g1_alone_does_not_fire()                 # corpus at target, loss still improving 5%/cycle -> fire False
def test_g2_alone_does_not_fire()                 # loss plateaued, corpus below target -> fire False
def test_g1_and_g2_inside_policy_fires()          # both met, step F1 allowed, budget ok -> fire True, step F1
def test_step_outside_policy_escalates()          # next step F4 -> fire False, escalate True, no gestation created
def test_g3_marks_module_allocation()             # amygdala suite error 3x median for 3 measurements -> allocation names module.amygdala, split 50/50
def test_event_cap_enforced()                     # 2 events in last 30d at cap 2 -> fire False with reason naming the cap
def test_auto_stillbirth_keeps_parent_head()      # fired growth + fabricated failing eval: lineage head unchanged, child archived, ledger has growth_stillbirth (extends Task 9's test to the automatic path)
```

- [ ] **Step 2: Run to verify failure**

Run: `cd ~/.atlas-brain/workspace/skills/womb-memory && python3 -m pytest tests/test_womb_autogrowth.py -v`
Expected: FAIL — `growth-policy.py` not found.

- [ ] **Step 3: Implement growth-policy.py**

Policy load + validation (schema, signature fields, expiry against the round counter in `womb-state.json:totals.rounds`) and `evaluate_triggers` as a pure function over a metrics dict the round assembles. Every return carries `reasons` naming the specific trigger values measured (numbers, not adjectives) — an escalation a human cannot audit is a defect.

- [ ] **Step 4: Implement the metrics assembly**

In `gestation-sweep.py`: per-cycle loss history appended to the lineage record by consolidation (`loss_history: [{round, loss}]`, from the fixed probe set evaluated by the dispatched eval job — the round itself never runs a model); corpus token counts from Task 7A manifests (documented counts); module metrics from the latest per-organ suite record. Missing metrics = trigger unmet, never estimated.

- [ ] **Step 5: Wire the growth-trigger stage into the round**

Stage order becomes: … → readiness → **growth triggers** → overdue → conservation. On fire: contract generation from policy template + gestation filing + dispatch (Task 9 branch). On escalate: ledger + face note, lineage's `auto_growth_paused: true`. The stage is idempotent per round (a fired growth creates a gestation in `birthing`; the next round sees an in-flight growth and does not fire a second one — in-flight is a fire-blocker in the evaluator).

- [ ] **Step 6: Run to verify pass**

Run: same pytest command, then the full suite. Expected: PASS (9 tests), no regressions.

- [ ] **Step 7: Checkpoint**

Copy to `backups/task-7c/` + MANIFEST.sha256.

---

## 5. Amendments to plan.md tasks (apply when executing those tasks)

- **Task 2** — capability-manifest `capabilities` gains: `"experience_integration","consolidation_cycle","automatic_growth","organ_module_architecture"`. Manifest `tests` gains the three new test files from Tasks 7A–7C.
- **Task 4** — round stage order amended twice (Tasks 7A Step 5, 7C Step 5); final order: placenta → consolidation → freeze-integrity → readiness → growth-triggers → overdue → conservation. `lastRound` gains `consolidated_rows` and `growth_fired` fields; conservation accounting unchanged.
- **Task 6** — certificates gain a `per_organ_scores` block (Task 7B suites) alongside the sealed-eval pair; a protected per-organ regression beyond contract tolerance is a §7e stillbirth criterion, listed in `certify.py` beside the existing ones.
- **Task 7** — the architecture doc and config schema are incomplete without Task 7B's amendment; execute 7 and 7B as one design unit. Ladder token targets are also the G1 thresholds (Task 7C) — one table, two readers, no divergent copies.
- **Task 8** — `expand.py` gains module-rank growth (zero-initialised rank expansion, Task 7B Step 1 test 6) as a third operator family beside widen/deepen; `growth.event` gains `"grow_modules"` with a `grow_modules: [<organ>, …]` list. `train-foundation.py` gains: (a) training mixes built by Task 7A's `build_mix` (replay floor enforced — the runner refuses a mix manifest below 20% prior material); (b) reward weighting from the Task 7B reward annotations (per-row weight field, default 1.0, never negative); (c) an **anchor floor**: ≥ 30% of any growth training mix (policy field `anchor_fraction_min`) is non-self-generated material (open corpora / human-authored) admitted through the placenta — the lineage never trains on a diet of mostly itself (§6).
- **Task 9** — the growth lifecycle gains the automatic path: a growth gestation whose contract carries `origin: "automatic"` + a `policy_version` reference is dispatched on the policy's signature instead of a per-event signature record; every other rule (preservation gate, pre-flight, sealed eval, stillbirth keeps parent head) is identical. Task 9's tests gain the Task 7C Step 1 test 9 case as their automatic-path counterpart.
- **Task 10** — heartbeat checks gain one line, name exact: `womb_consolidation_fresh` — source: last `consolidation_cycle` timestamp in `memory/womb-state.json` | bar: ≤ 26 hours old **or** inbox below the pressure threshold with circadian phase not yet due (the check reads both conditions; a consolidation that was never due is not stale). HEARTBEAT.md gains the matching line. (No check for automatic growth itself: growth is *supposed* to be rare — its absence is not a failure, and a check that pressures it to fire would corrupt the triggers. Its *policy validity* is face-visible via Task 7C's ledgering.)
- **Task 11** — verification criteria gain: one full consolidation cycle observed with replay fraction ≥ 20% in its mix manifest; `evaluate_triggers` demonstrated on live metrics with the measured values recorded (fire or no-fire, the numbers are the evidence); per-organ suite scores present on the most recent certificate (or their absence recorded as unknown if no birth has occurred).

---

## 6. Honesty section — buildable now, designed-for, research-open

**Buildable now, at F0–F3 scale on the RX 5700 XT (engineering, not research):**
- The full experience-integration pipeline (7A): adapters over existing stores, placenta filtering, versioned consolidation, replay mixes. Pure data engineering over files that already exist.
- Organ modules, router, reward head (7B) as *architecture*: bottleneck adapters, a top-k gating network, a scalar head — all standard, trainable at 12M–125M params on the hardware on record, with module-isolation and preservation properties testable on CPU fixtures today.
- Automatic growth (7C) as *machinery*: trigger evaluation, policy validation, contract generation, dispatch, stillbirth handling. Deliberately boring code around deliberately strict criteria.
- Per-organ eval suites at small scale: each is a held-out task set + a runner; the harness already owns the sealed-eval discipline they copy.

**Designed-for, not buildable on current hardware:**
- F4 (~350M) and F5 (~1B) rungs — refused at validation while the ceiling stands (plan.md Task 7/9), unchanged by this addendum. Automatic growth does not change the ceiling; it makes reaching F3 without human initiation possible, and reaching *for* F4 an escalation, not an event.
- The hippocampus-analog memory at scale: the interface, read head, and episode store are built at F0–F3 size (top-4 retrieval over a modest index). Retrieval over millions of episodes with latency bounds, and memory-conditioned training at F4+ scale, are designed-for — the config fields exist, the large-scale store does not.
- Experience corpora at ladder token targets: G1's F2/F3 thresholds (800M / 2B tokens) exceed what this harness's lived experience plus named open corpora will supply for a long time. The trigger will honestly read *unmet*; that is the design working, not a defect to tune away.

**Research-open — named as such, never faked:**
- **Catastrophic forgetting is not solved** — here or anywhere. Mitigations in use, each measurable and none claimed as a cure: replay mixes with a ≥ 20% prior-material floor (7A), module isolation (organ-specific updates can freeze other modules and, by config, the trunk — 7B test 3), and per-organ regression suites gating every birth and growth (a forgetting event that matters shows up as a suite regression and stillbirths the change). Elastic-weight-consolidation-style penalties are a named candidate for a later amendment, **not implemented** and not claimed.
- **Self-training feedback loops.** A lineage increasingly trained on its own organs' outputs risks drift toward its own artefacts — the harness's version of the echo-loop failure this house has already met in prose. Mitigations: provenance tiers never promote (self-generated material is labelled as what it is, forever), the ≥ 30% non-self-generated anchor floor in every growth mix (Task 8 amendment), and sealed suites the lineage's own outputs can never enter (placenta contamination screen, Task 1). Whether these suffice at F3+ is an open question the per-organ scores are there to answer with numbers.
- **Router collapse** (the thalamus-analog routing everything to a few modules) is a known failure of top-k gating. Mitigation in design: load-balancing auxiliary loss + G3's activation-share metrics make collapse *visible and growth-relevant*; a principled fix at scale is research-open.
- **Reward-head hacking / misgeneralisation:** the VTA-analog shapes training weights; a head that learns the wrong lesson quietly steers the lineage. It is therefore a *reported metric, never a gate*: no birth or growth passes or fails on the reward head's say-so. Gates remain the sealed + per-organ suites, which the head does not grade.
- **"Fully realized" is a gradient, and at F0 it is shallow.** A 12M model with 20 tiny adapters has the harness's *shape*, not its competence. The per-organ suite scores are the honest measure of realization at every rung, and early scores will be low. The addendum's claim is the architecture and the measurement — never that the seed model *is* Atlas's harness in any deep sense on day one.

---

## Self-Review (writing-plans checklist, Addendum A)

**1. Requirement coverage.** (a) Automatic growth → Task 7C (policy, trigger list G1–G4 with the fire rule as a conjunction, automatic sequence, escalation) + Task 9 amendment. (b) Experience integration → Task 7A (all 19 organs + womb in the source map, each with store, row form, tier ceiling; consolidation cycle with circadian + pressure triggers; Constraint 16's no-raw-path rule pinned by test 3). (c) Harness-in-LLM → Task 7B (organ modules, thalamus router trained on real gating labels, hippocampus external-memory interface, VTA reward head as training shaper; realization made falsifiable via per-organ suites). (d) Honesty → §6, with forgetting named unsolved and its three mitigations each tied to a mechanism + a test or gate that measures them.
**2. Step scan.** Every step is one action with a checkable result; exact values (thresholds, fractions, bars) are pinned in Interfaces, defaults marked as policy fields where Atlas-as-gate may tune them at signing.
**3. Type consistency.** Decision record, `filter_rows`, state names, and exit/gate semantics are plan.md's, reused not redefined. `evaluate_triggers` return fields are consumed by Task 7C Step 5 and the Task 11 amendment by those names. `build_mix` (7A) is consumed by the Task 8 amendment by that name. Per-organ scores block name (`per_organ_scores`) identical in 7B Interfaces and the Task 6 amendment.
**4. Review Focus additions.** Two new failure modes this addendum introduces, pinned: *policy forgery/drift* (an unsigned or silently edited policy firing growth) → Task 7C tests 1–2 + validation on every round, not just at signing; *self-training echo* (lineage diet drifting to mostly itself) → Task 8 amendment's anchor floor, enforced by the runner refusing a mix manifest below the floor, with the floor itself a policy field the evaluator reports.
**5. Proportion.** Addendum ≈ 330 lines against plan.md's ~700: three tasks of interfaces + tests, one amendment list, one honesty section. No script bodies; the mechanisms are specified by signature, threshold, and test.

*End of Addendum A.*
