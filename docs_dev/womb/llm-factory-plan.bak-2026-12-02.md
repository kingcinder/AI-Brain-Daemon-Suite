> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Stale backup despite '**Status:** Final plan' in-body; current plan is `docs_dev/womb/llm-factory-plan.md` (1,777 lines). Retained as evidence only. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# The LLM-Factory Womb — Final Plan

> **Status:** Final plan, written 2026-12-02 from the consensus pass over three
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

**What the factory is.** The existing Womb organ gestates one thing at a
time under contract, through a placenta filter, to a gated birth. This plan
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

**The two open doors.** Two decisions belong to Dither and are marked as
amendment points (D-1 in §8, D-2 in §4): a hardware purchase that would
retire the DirectML fragility and unlock F4/F5, and a veto-only second
reader on births. The plan is fully executable if neither is ever decided.

**What this plan does not do** is stated in full in §0.4 — in brief: no
ROCm, no watchdogs or self-restarting anything, no tier promotion on any
path, F4/F5 refused until hardware exists, and corpus regeneration is a
separate already-scoped track whose output this plan consumes as lots; the
plan does not re-plan it.

---

## 0. Standing facts & constraints

*Encodes: consensus §5 item 0. These facts bind every later section; a step
that contradicts one is a defect in the step, not a reinterpretation of the
fact.*

### 0.1 Hardware owned

- codypc: AMD Ryzen 7 3700X, user cody, hostname DESKTOP-B6NEHFT (the
  identity evidence set for every remote action; stale anchors fail
  identity, negative-tested).
- GPUs: RX 5700 XT (the training card; DirectML device 1) and Quadro K600
  (display; DirectML device 0 — a run that lands on device 0 is a failed
  pre-flight, not a slow run).
- Data volume is measured by name at every pre-flight (C: on the current
  Windows install); free space is a measured value, never an assumption.

### 0.2 Software stack, as verified

- **DirectML manual PyTorch loop is the only working GPU training path:**
  `dml-venv` = torch 2.4.1 + torch-directml 0.2.5, a strict pairing (DML
  DLL-fails on torch 2.14). Device selection is explicit:
  `torch_directml.device(1)`.
- Unsloth (toolchain-venv, torch 2.14.1+cpu) is CPU-only on this box — it
  does not recognise DirectML and hard-fails with CPU fallback off.
  PEFT/LoRA on DirectML crashes deterministically in backward ("GPU device
  instance has been suspended"). HF Trainer ignores DirectML.
- **ROCm is banned** by Dither's standing order. It is not installed; a
  partial HIP SDK download was deleted and its absence verified.
- GPU stability is proven at ~90 s full occupancy only: OpenCL LCG stress,
  214,183 launches, 0 mismatches, 103 s. That is a *stability proof at
  90 s*, not evidence about hour-long training. §4 exists because of this
  sentence.
- Base model on codypc: Qwen2.5-7B-Instruct complete at
  `I:\AI\MODELS\Qwen2.5-7B-Instruct\` (4 shards, 16,060,556,376 bytes,
  copied not moved; originals pin-verified at `I:\Downloads`). Official
  config vocab_size is 152064. The adapter-birth path for this base is
  **not** built — it requires the DirectML training path of §4/Task T4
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

- No ROCm, on any path, under any rung.
- No watchdogs, supervisors, or self-restarting anything (§4's dead-run
  rule is the positive form of this).
- No tier promotion, ever, including "temporary" promotion to meet a
  budget (§6: a smaller honest corpus outranks a padded one).
- No F4/F5 growth: both rungs are refused `requires_hardware_not_owned`
  until hardware exists (see AMENDMENT POINT D-2, §4.6).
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
component we own.** The frozen torch 2.4.1 + torch-directml 0.2.5 pairing
is a pinned artefact that a routine platform change could break. All
training code therefore isolates DirectML behind the smallest possible
surface (device selection, tensor placement, the manual loop), so a
backend swap — CPU fallback (§4.5) or a future purchased backend
(AMENDMENT POINT D-2) — touches one module, not the factory. Acceptance:
the §4 runner's backend surface is enumerable in one file, and the
op-coverage pre-flight (§4.3) runs unchanged against any backend.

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

### 4.1 The stability ladder

Gates are passed **in order**, on the real stack (dml-venv, device 1
explicitly), each pass recorded with the same standing as the 90 s proof.
A device suspension at any gate **resets that gate** and is ledgered with
its context. Gate evidence **expires** on any driver/venv change — expiry
must be detectable at import time (Task T3).

| Gate | Proof required | What it unlocks |
|---|---|---|
| S0 (held) | 90 s full-occupancy OpenCL stress, 0 mismatches (on record: 214,183 launches) | Fixture training, op-coverage pre-flights |
| S1 | 10 min continuous manual-loop training on the real model class, checked loss descent, no suspension | F0 block training with 5-min blocks |
| S2 | 30 min continuous, same checks | 15-min blocks |
| S3 | 2 h continuous, same checks + block-boundary probe scores stable | 30-min blocks; F1-scale runs |
| S4 | 8 h continuous (one overnight), same checks | F3-scale runs; depth-insertion runs |

**NEW WORK:** the ladder harness itself (Task T3) — S0 exists as the
one-off `gpu_stress.py` proof; S1–S4 require a gate runner that executes
the real manual-loop training shape, checks loss descent and probe
stability, and writes gate evidence the round can read.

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

Applied to **every** training dispatch, not just births (the birth-run's
exit-2 discipline, generalised):

- identity guard (DESKTOP-B6NEHFT / Ryzen 7 3700X / cody / GPU pair);
- venv pairing verified by import **+ checked matmul on device 1**;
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

**NEW WORK:** the DirectML training path inside the factory runner
(Task T4) — the chunked block trainer implementing §§4.2–4.4 on the
manual PyTorch loop. The same path is what the Qwen adapter-birth route
(§0.2) waits on; Unsloth and PEFT are not on any path in this plan.

### 4.5 CPU degraded mode (named, not a surprise)

If the DirectML stack breaks (driver/venv change invalidating gate
evidence, DLL failure), the factory's degraded mode is the
toolchain-venv CPU path at **reduced scale**: fixture training,
op-coverage, preservation measurement, and eval proceed; rung-scale GPU
training waits. The mode is entered by ledgered gate act with the cause
named, and exited only by re-passing the stability ladder from the gate
the change invalidates. A degraded factory is a paused factory, not a
failed one — and never a silently slower one: the face states the mode.

### 4.6 AMENDMENT POINT D-2 — hardware purchase (deferred to Dither)

> An NVIDIA card (or a ROCm-supported AMD card — note ROCm itself remains
> banned as a *software* order unless Dither separately lifts it) would
> retire the frozen-DirectML risk class (§14) and make F4/F5-class growth
> a plan step instead of a refusal. **This is a purchase decision, not a
> plan step.** The plan is correct without it: DirectML protocol, F3
> ceiling, F4/F5 refused. If hardware arrives, it is absorbed by
> amendment: new backend behind §1.2's thin surface, stability ladder
> re-passed from S0 on the new stack, F4/F5 refusal lifted by bar-registry
> amendment (§8) with the new envelope recorded. **No task in §12 depends
> on this decision.**

---

## 5. Growth schedule & judgment

*Encodes: Paper B §2 + consensus C10 (depth-last ordering within the
ladder) + C5 (probation: head vs on-duty) + C9's floor consequence.*

### 5.1 Operator ordering — widen before you deepen; modules before trunk

Operator risk is not symmetric. Allocation order, within the ladder's
rung shapes (which stand as the architecture record has them — F3 =
768×24, reached by depth, remains the envelope's edge):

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
- The lineage head is a **single pointer record**, updated only inside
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

### 8.6 AMENDMENT POINT D-1 — veto-only second reader on births (deferred to Dither)

> Paper C's deepest unresolved hole is gate drift (§14), and its
> proposed close is a midwife-class second reader with **veto-only**
> power on births: it can block, it can never approve — the counselor
> pattern extended to births. The midwife *read* already exists as an
> at-term trigger (§8.3); giving it teeth amends the M9 settlement of
> one accountable gate, and that is Dither's to make, not this plan's.
> **The plan is correct without it:** births proceed under §8.3–§8.5 as
> written. If Dither adopts it, insertion is local: add the veto as a
> blocking input to the birth act (a `veto` on record prevents
> `certify.py` from rendering a birth certificate until the gate answers
> it in the ledger), with the veto-holder named in the bar-registry
> version that adopts it. No other section changes. **No task in §12
> depends on this decision.**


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
| H1 | Conservation | `admitted = born + reabsorbed + regestating + archived + still_in_gestation` (+ quarantined as a first-class term, §6.5), recomputed, balanced | womb round (existing) |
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
fingerprint, checked at import time.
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

**T4 — DirectML block trainer in the factory runner.** (§§4.2–4.4;
scoring #1, second half.) **NEW WORK — the largest single build item.**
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
*Must not regress:* P, B, H.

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
probe-stability evidence; a suspension resets the gate and is ledgered.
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
- **F4/F5** — designed-for, hardware-gated, refused
  `requires_hardware_not_owned` (AMENDMENT POINT D-2, §4.6).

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

**R4 — DirectML fragility.** (Paper B O2, self-objection.) "A survival
paper whose foundation can be deleted by a Tuesday Windows Update
should say so in its own objections." torch 2.4.1 + torch-directml
0.2.5 is a pinned artefact on a consumer Windows install. Mitigations
adopted: backend-thin trainer (§1.2), gate-evidence expiry on stack
change (§4.1), CPU degraded mode (§4.5). The risk class itself is
retired only by AMENDMENT POINT D-2 — Dither's purchase decision, which
this plan does not presume.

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
