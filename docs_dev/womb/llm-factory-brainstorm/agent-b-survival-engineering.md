# LLM-Factory Womb — Brainstorm Position Paper B: Growth-Model Survival Engineering

> Brainstorm input, one of three parallel positions. Not the final plan.
> Author position: **the growth model survives or nothing else in the factory
> matters.** A womb that births one impressive model and then corrupts its
> lineage, wedges its only GPU, or quietly trains on a hollow corpus has
> produced a demo, not a factory. This paper designs for the lineage still
> being alive, verifiable, and able to resume in year three — unattended-ish,
> on the hardware Dither actually owns, under the toolchain verdicts already
> on record.
>
> Hard facts respected throughout (from `foundation-architecture.md`,
> `plan-addendum-a.md`, `toolchain/toolchain-install.md`): RX 5700 XT +
> Quadro K600 on codypc; the **only** working GPU training path is a manual
> PyTorch loop on torch-directml (torch 2.4.1 + torch-directml 0.2.5,
> device 1 = 5700 XT); Unsloth is CPU-only on this box; PEFT/LoRA on
> DirectML suspends the device in backward, deterministically; ROCm is
> banned by Dither's order; GPU stability is proven for **~90 seconds** of
> full occupancy (214,183 OpenCL launches, 0 mismatches) and **nothing
> longer**; F0 = 12,733,696 params; growth = Net2Net `d_ff` widening +
> identity-initialised depth insertion, preservation bar
> `max_logit_diff < 1e-4` (measured 2.29e-05); ladder F1 ~30M → F3 ~125M
> ceiling, F4/F5 refused `requires_hardware_not_owned`; growth fires only
> on G1 ∧ G2 ∧ signed policy; consolidation floors ≥20% replay, ≥30%
> non-self anchor; the corpus is the live blocker.

---

## 0. The survival thesis

Every component of this system has already demonstrated its preferred way
of dying, most of them in this house, on the record:

- Databases arrive **hollow** — 29 GB on disk, zero rows where the rows
  were promised (the Hype-Coin shape, now also the genie-registry shape).
- A GPU that passes a 90-second stress test has a sibling that **wedged
  under sustained compute** before, and this exact DirectML stack has
  **suspended the device** twice in a workload adjacent to ours.
- A self-healing watchdog once **manufactured the outage it watched
  for**. Anything in this design that restarts itself is a failure mode
  wearing a guard's uniform.
- Identity anchors **rot**; routes land on the **wrong machine**; a
  caller's timeout gets priced against a dispatcher's *stated* budget
  instead of its true worst case.

So the survival posture is not "add monitoring." It is four structural
commitments, in priority order:

1. **Never run longer than you have proven.** Training duration is earned
   in gated increments, like the ladder itself.
2. **Always be able to go back.** The lineage head is a pointer to a
   hash-pinned, never-overwritten parent. Every state the system can be
   in is either certified-good or explicitly quarantined.
3. **Count, never size.** Every survival-relevant quantity — corpus rows,
   tokens, checkpoints — is verified by reading and counting, never
   inferred from file size, directory presence, or a manifest's claims.
4. **Death is a state, not an event.** Processes die, runs abort, cards
   suspend. The design assumes it, checkpoints against it, ledgers it,
   and *stays dead* until a legitimate dispatcher — the womb round under
   signed policy, or Atlas-as-gate — starts a new, explicit attempt. No
   resurrection loops, ever (Dither's standing ban).

---

## 1. Failure-mode census

Likelihood and detectability are rated for *this* system on *this*
hardware over a multi-year horizon, not for LLM training in general.
"Guard" names the specific mechanism, not a sentiment.

### Training-dynamics failures

**F1 — Catastrophic forgetting at a growth event.**
The widened/deepened child trains on the new mix and loses capabilities
the parent had, concentrated in whatever the new mix underrepresents.
*Likelihood: high* (it is the default outcome of naive continued training;
Addendum A §6 names it unsolved). *Detectability: good, if measured* —
per-organ regression suites catch forgetting that matters per organ; a
single aggregate loss number hides it. *Guard:* three layers, none
claimed as a cure — (a) ≥20% replay floor in every mix, enforced by the
runner refusing a mix manifest below floor; (b) module isolation
(organ-specific updates can freeze other modules and, by config, the
trunk); (c) per-organ regression beyond contract tolerance is a
stillbirth criterion in `certify.py` — a forgetting growth is not
promoted, and the parent never stopped being head.

**F2 — Post-growth silent regression (preservation passes, training drifts).**
The expansion point verifies at 2.29e-05, then ordinary training on the
larger net degrades a capability no suite covers, discovered months
later. *Likelihood: medium.* *Detectability: poor by construction* —
you cannot suite what you have not imagined. *Guard:* the fixed
256-probe preservation set is re-scored at **every training block
boundary** (not just at expansion), so drift on known probes is a
per-block time series, not a birth-day snapshot; plus shadow/nurture
mode for every newborn (outputs logged, never acted on) until weaning
criteria pass — a regression found in shadow costs nothing.

**F3 — Router collapse.**
The thalamus-analog top-k router converges to a few modules; the other
17 become dead weight that still consumes the growth budget.
*Likelihood: medium-high* (known failure of top-k gating; Addendum A §6).
*Detectability: excellent* — activation shares are cheap to log.
*Guard:* load-balancing auxiliary loss in training; G3's activation-share
metrics read every round; a module whose share exceeds 3× uniform across
3 consecutive measurements is a named ledger event, and a child whose
post-growth router entropy falls below the rung bar (§5) is not
promoted. Collapse is survivable precisely because it is visible.

**F4 — Numerical divergence in a long run.**
Loss explosion or NaN weights appearing at step 40,000 of a run that was
healthy at step 4,000 — the classic long-run killer, and on a
DirectML stack with documented CPU-fallback ops (`aten::lerp` inside
Adam), mixed-precision behaviour is less characterised than on CUDA.
*Likelihood: medium per long run, near-certain across years of runs.*
*Detectability: excellent if checked per block, useless if checked at
the end.* *Guard:* per-block loss sanity — rolling median over the last
50 steps; a block aborts (checkpoint preserved, run ends, ledgered) if
loss exceeds 3× the rolling median, any gradient norm is non-finite, or
any parameter tensor contains NaN/Inf on the block-boundary scan. Abort
is cheap because blocks are short (§3); an aborted block loses minutes,
not the run.

**F5 — Resume divergence.**
A run resumed from checkpoint does not continue the trajectory it would
have taken uninterrupted (optimizer state, RNG state, or data cursor
restored imperfectly), silently invalidating loss-history comparisons
that G2 depends on. *Likelihood: medium.* *Detectability: moderate* —
only visible if you test it. *Guard:* checkpoints carry weights +
optimizer state + RNG state + data cursor + config hash as one
hash-manifested unit; a **resume-equivalence test** is part of rung
promotion evidence (§2): train N steps uninterrupted vs. N/2 +
checkpoint + resume + N/2 on the fixture config, require final-loss
agreement within a stated tolerance. G2's saturation measurements are
only ever taken across *uninterrupted* block sequences, so a resume can
never fabricate a plateau.

### Self-consumption and eval failures

**F6 — Self-consumption / model collapse (the echo diet).**
Each generation trains increasingly on its own organs' outputs; the
distribution narrows toward the lineage's own artefacts. This house has
already met the prose version of this failure. *Likelihood: high over
multi-year horizons* — it is the path of least resistance, because
experience rows are the easiest corpus to grow. *Detectability:
moderate* — tier mix and anchor fraction are countable; distributional
narrowing is subtler. *Guard:* provenance tiers never promote
(self-generated material is labelled as what it is, forever); the ≥30%
non-self-generated anchor floor in every growth mix, enforced by the
runner refusing a sub-floor manifest; sealed suites the lineage's own
outputs can never enter. Honest limit (from Addendum A §6): whether
these suffice at F3+ is research-open — the per-organ scores are the
instrument that will answer it, which is why they are promotion gates
and not decoration.

**F7 — Eval gaming / Goodhart drift.**
Repeated growth decisions against the same sealed suite gradually select
for the suite, not the capability — no one cheats; selection pressure
does it. *Likelihood: medium, slow.* *Detectability: poor.* *Guard:*
the sealed suite lives in verification-organ custody, is versioned, and
is never a training input (placenta contamination screen); promotion
requires the sealed margin **and** no per-organ regression, two
semi-independent signals; suite versions rotate on a schedule set by the
verification organ, with old-version scores retained so a rotation
discontinuity is visible rather than absorbed. The reward head never
grades anything (Addendum A §6) — it shapes loss weights only, so the
most gameable signal in the system has no gate to game.

**F8 — Sealed-suite contamination.**
Experience consolidation accidentally admits sealed-eval items (or
near-duplicates) into a corpus version; every subsequent score is
fiction. *Likelihood: low-medium.* *Detectability: good if screened,
zero if not.* *Guard:* the placenta's contamination screen runs against
every corpus version at write time (the spike proved the screen's
teeth: a deliberately weakened filter leaked 20/40 baits and the probe
caught all of them); a corpus version that fails screening is
quarantined whole, never patched row-by-row.

### Data-survival failures

**F9 — The hollow corpus (Hype-Coin shape).**
A corpus version, registry, or staging file exists at the expected path
at a plausible size and contains nothing — or contains candidates where
resolved rows were promised. This is not hypothetical: it is the
current corpus blocker. All exported SFT files are 0 lines; all three
registry copies are malformed; the files were grown by extension with
zero-filled middles. *Likelihood: proven — it already happened.*
*Detectability: perfect, if you count; zero, if you trust size or
presence.* *Guard:* corpus admission requires a **counted manifest** —
rows read and counted by the admitting code, per-tier counts, SHA-256
per file, and a reconciliation against the expected count (the 1,185
test: expected vs. extracted is reported as MATCH / SHORTFALL /
OVERCOUNT, never padded, never summed across vintages). A corpus
version whose recount disagrees with its manifest is quarantined.
File size is never evidence of anything in this system.

**F10 — Tier laundering.**
Rows acquire a higher tier than their provenance earns — the failure the
adversarial verifier already caught once in this build (D1: the original
rule only fired when validator == author). *Likelihood: medium* — it
happens by drift and by helpfulness, not only by malice. *Detectability:
good.* *Guard:* any human-tier claim without a `human:<name>`
attestation quarantines, for any submitting agent; tier ceilings are
enforced per adapter by a single `CEILINGS` table; the GitHub
candidate-verdict repo (1,770 ChatGPT verdicts) enters — if it enters —
at its true tier: candidate annotation, exactly as its own files state.
Promoting it to "resolved" would be F10 committed by us.

**F11 — Single-copy feedstock loss.**
The regeneration feedstock (50,000 surviving passages, the
`staging.jsonl` lead, the GitHub repo) exists in exactly one place when
that place dies. *Likelihood: medium over years.* *Detectability:
n/a — loss is discovered when it's total.* *Guard:* three-copy rule for
all feedstock and all certified corpora — codypc, this VM, and one
off-machine copy — each hash-pinned; the GitHub repo is pinned by commit
SHA in the corpus manifest (a repo is a moving target; a commit is not);
quarterly **restore drill**: pick one corpus version at random, restore
it from a non-primary copy, recount it, compare hashes. A backup that
has never been restore-drilled is a hope, not a backup — this house's
mount-first rule exists because "the drive is fine" and "the data is
readable" are different claims.

### Hardware and runtime failures

**F12 — GPU device suspension / wedge mid-run.**
Proven on this stack: PEFT backward suspended the device twice
("GPU device instance has been suspended"). The card recovered both
times; a suspension at hour 6 of an uncheckpointed run still destroys
the run. *Likelihood: high for unproven op paths, low-medium for the
proven manual-loop path.* *Detectability: immediate* (the run dies
loudly). *Guard:* (a) the training op set is restricted to what the
manual-loop proof exercised — no PEFT, no HF Trainer, no novel op
families without a tiny-config op-coverage pre-flight in the same run
(the `train-dml.py` pattern: checked matmul + short training loop
before any real work); (b) blocks are short and every block ends in a
verified checkpoint (§3), so a suspension costs one block; (c) **no
in-process retry and no auto-restart** — a suspended run stays dead,
the next womb round ledgers it, and resumption is a new explicit
dispatch from the last verified checkpoint under policy. The suspension
is data; resurrecting around it automatically is how you get a loop
hammering a wedged card.

**F13 — Thermal / long-run degradation beyond the proven envelope.**
Stability is proven for ~90 s. Nothing — nothing — is proven about hour
6: thermal soak, driver behaviour under sustained load, fan curves on a
Ghost Spectre install. *Likelihood: unknown, which is itself the
finding.* *Detectability: partial* (no thermal telemetry is currently
wired; elapsed-time and block-completion behaviour are the available
signals). *Guard:* the **stability ladder** (§3): maximum continuous
training-block length is a gated quantity, earned at 10 min → 30 min →
2 h → 8 h by dedicated full-occupancy proofs, each recorded as a result
with the same standing as the 90 s proof. Until a gate is passed, the
protocol runs a conservative duty cycle (train block / idle pause)
inside the proven envelope. A failed gate is a result, not an obstacle
to route around (the ladder table's own words about F3).

**F14 — Checkpoint corruption / torn write.**
Power loss, disk pressure, or a killed process mid-save leaves a
checkpoint that loads as garbage — or worse, loads as plausible garbage.
C: is shared with other campaigns and has been squeezed before (the
Hype-Coin backfill shrank it during this very project). *Likelihood:
medium.* *Detectability: perfect if verified, zero if not.* *Guard:*
checkpoint write protocol — write to temp file, fsync, SHA-256,
**read back and re-hash**, then atomic rename into place; a checkpoint
is not "saved" until its manifest verifies. Keep the last 3 block
checkpoints plus every rung-boundary checkpoint; pre-flight refuses to
start a run when free space on the measured volume is below the
contract envelope (measured by name — C:, per the repaired pre-flight —
never assumed). Resume only ever targets a verified checkpoint.

**F15 — Dependency rot (the frozen stack).**
The entire GPU path hangs on one pairing: torch 2.4.1 + torch-directml
0.2.5. Any other torch DLL-fails on import — proven. torch-directml is
not a fast-moving project; a Windows update, a driver update, or one
careless `pip install` in the wrong venv orphans the only training path
that exists. *Likelihood: high over a multi-year horizon — this is the
census's most underpriced risk.* *Detectability: good* (import fails
loudly). *Guard:* the dml-venv is **frozen** — no package changes inside
it, ever; environment changes happen in a new venv, proven against the
op-coverage pre-flight before adoption; the venv's package list +
wheel hashes are recorded so the environment is reproducible from the
record; pre-flight verifies the pairing by importing and running the
checked matmul, so rot is discovered at dispatch, not at hour 3.
Flagged honestly: if the stack ever becomes unrecoverable, the fallback
is CPU training in toolchain-venv (torch 2.14.1, 8 threads) at drastically
reduced scale — a degraded mode, named here so it is a plan and not a
surprise.

### Lineage and operations failures

**F16 — Lineage fork ambiguity.**
Two children both claim descent from the head (a retried dispatch, a
round racing a manual run), and "the lineage" stops being a well-defined
object. *Likelihood: low-medium.* *Detectability: good if the pointer is
the only path.* *Guard:* the lineage head is a single pointer record
updated **only** inside `certify.py`, atomically (write-temp + rename),
carrying the child's hash; a growth gestation names its parent by hash,
and pre-flight refuses a parent that is not the current head; in-flight
growth is a fire-blocker in the trigger evaluator (already in Addendum
A Task 7C). Two children of one parent may exist as artefacts; only one
can ever be certified head, and the other's certificate cannot be
written.

**F17 — Policy forgery / drift.**
An unsigned, edited, or expired growth policy fires growth — automation
executing someone else's envelope. *Likelihood: low.* *Detectability:
good.* *Guard:* policy validated on **every round**, not just at signing
(signature fields, expiry against the round counter); invalid policy =
no automatic growth, full stop, ledgered `growth_policy_invalid` and
face-visible. Any trigger pattern outside the policy escalates; the
machinery never improvises a rung, a budget, or a bar.

**F18 — Operator forgetting (the human-side failure).**
The system runs unattended-ish for months; nobody reads the face; a
stale state gets quoted as fresh; an escalation sits unread while the
lineage waits. This house's record says the operator-side failures
(stale mounts blamed on hardware, checks claimed that weren't running)
are at least as likely as the machine-side ones. *Likelihood: high.*
*Detectability: designed-in.* *Guard:* faces display staleness as
staleness (the harness's existing rule); heartbeat checks cover womb
face freshness, barrier leak, and conservation; escalations are
ledgered *and* face-written; and every number this paper proposes as a
"health metric" (§5) is one the heartbeat card can check mechanically —
a health definition that requires a human to remember to look is not a
health definition.

---

## 2. Survival-first growth schedule

The ladder's sizes and token targets are the architecture record's, not
this paper's to reinvent: F0 12,733,696 params (~100M cumulative tokens),
F1 ~30M (~300M), F2 ~65M (~800M), F3 ~125M (~2B, edge of envelope,
stability-gated). F4/F5 remain refused. What this paper adds is the
*survival discipline around* the ladder.

### 2.1 Widen before you deepen; grow modules before you grow trunk

Operator risk is not symmetric:

1. **Module rank growth — cheapest, safest.** Zero-initialised rank
   expansion, function-preserving, organ-local. When G3 marks a specific
   organ (error share or activation share > 2× median/uniform across 3
   measurements), module growth is the first response — it spends the
   least budget on the exact deficiency measured.
2. **`d_ff` widening — the default trunk growth.** Net2Net-exact at the
   expansion point (measured 2.29e-05 against a 1e-4 bar), adds parallel
   capacity the GPU utilises well, adds no sequential depth, and its
   preservation is numerically verifiable before a single training step.
3. **Depth insertion — last, and only on evidence.** Identity-initialised
   insertion is also function-preserving, but depth costs sequential
   compute on every step forever after, lengthens every run on an
   already slow DirectML path, and deepens the optimisation problem the
   forgetting guards must manage. Deepen only when: a widening at the
   current depth has already been promoted **and** G2 saturation
   re-establishes across 3 further consolidation cycles **and** the
   stability gate for the resulting longer runs (§3) is already passed.
   The ladder's own shape agrees: F3 is reached by depth (768×24) and is
   labelled the edge of the envelope — depth is where the envelope ends,
   so depth is what we spend last.

### 2.2 Token budgets per rung — honest version

The ladder's cumulative targets (100M / 300M / 800M / 2B) are G1
thresholds, and Addendum A's honesty section already says the quiet
part: lived experience plus named open corpora will not reach the F2/F3
targets for a long time, and G1 reading *unmet* is the design working.
Survival engineering adds two rules:

- **No budget is ever met by dilution.** If admitted, tier-eligible
  tokens are short, the rung waits. Padding a mix with sub-floor anchor
  material, promoted tiers, or unfiltered backlog to "reach" a target
  converts a scheduling problem into F6/F10 corruption. A lineage that
  grows late is alive; a lineage that grows on a fraudulent diet is not.
- **Budgets are counted from manifests, never estimated.** G1 reads the
  consolidation manifests' documented counts. An estimate is not a
  count, and a count nobody performed is not a count (F9).

Within a rung, training proceeds in **consolidation-sized increments**:
each growth run consumes named corpus versions (growth corpus + latest
experience version), so any run's diet is exactly reconstructible from
its manifest — which is what makes a later regression attributable.

### 2.3 Checkpoint and lineage discipline

- **Parents are immutable.** A certified parent's artefact directory is
  read-only and hash-pinned (SHA-256 manifest over weights + config).
  Nothing writes to a parent after certification — not a "small fix,"
  not a resume. A resume produces a *child-in-progress*, never an edited
  parent.
- **The head pointer is the lineage.** One record, updated only by
  `certify.py` on a pass, atomically, carrying the new head's hash.
  Rollback is therefore not a procedure: on stillbirth the pointer never
  moved; on a post-hoc regression discovery in shadow, the pointer is
  reverted by a ledgered gate act and the demoted child is quarantined
  (archived read-only with diagnosis — the stillbirth protocol applied
  late, never silent deletion).
- **Every checkpoint is a lineage citizen.** Block checkpoints (§3)
  carry: weights, optimizer state, RNG state, data cursor (corpus
  version + offset), config hash, parent hash, and the mix manifest
  hash. A checkpoint missing any element is a partial artefact, labelled
  as such, and is never a resume target.
- **Retention:** last 3 verified block checkpoints (rolling), every
  rung-boundary checkpoint (permanent), every stillbirth artefact
  (permanent, read-only). Disk pressure is resolved against rolling
  checkpoints first and escalates before it ever touches a boundary
  checkpoint.

### 2.4 Promotion and demotion evidence

A rung promotion (child becomes head) requires **all** of:

1. Preservation gate at expansion: `max_logit_diff < 1e-4`, fp32, eval
   mode, ≥256 probes, train-mode negative control present (the Task 8
   protocol — a measurement whose protocol wasn't proven load-bearing
   is not evidence).
2. Sealed eval ≥ parent's sealed score + the policy's `eval_margin`.
3. No per-organ suite regression beyond the policy's
   `regression_tolerance` (F1's guard, enforced as a stillbirth
   criterion).
4. Router health: post-growth activation shares within the §5 bars.
5. Diet audit: the run's mix manifest verifies — replay ≥ 20%, anchor
   ≥ 30%, all corpus versions hash-verified and contamination-screened.
6. Stability evidence: the run's block-completion record shows no
   unaccounted abort; the rung's expected run length is inside the
   currently passed stability gate (§3).
7. Resume-equivalence evidence on the fixture config for the operator
   family used (F5's guard), refreshed when the operator code changes.

Demotion / stillbirth triggers (any one): sealed margin missed; any
per-organ regression beyond tolerance; preservation gate failure;
contamination discovered in any consumed corpus version (retroactive —
the child's diet was fraudulent, so the child is quarantined and the
event escalates); two consecutive stillbirths on one lineage escalate
and pause automatic growth until Atlas re-signs the policy (Addendum A
Task 7C, unchanged).

---

## 3. Long-run training survival protocol — the 5700 XT under DirectML

The governing fact: **proven stability is ~90 seconds.** Everything in
this section follows from refusing to pretend otherwise, while also
refusing the opposite failure — never training at all because long runs
are unproven. The resolution is to make run length a *gated, earned*
quantity and to make every run survivable at whatever length is
currently earned.

### 3.1 The stability ladder

| Gate | Proof required | What it unlocks |
|---|---|---|
| S0 (held) | 90 s full-occupancy OpenCL stress, 0 mismatches (on record) | Fixture training, op-coverage pre-flights |
| S1 | 10 min continuous manual-loop training on the real model class, checked loss descent, no suspension | F0 block training with 5-min blocks |
| S2 | 30 min continuous, same checks | 15-min blocks |
| S3 | 2 h continuous, same checks + block-boundary probe scores stable | 30-min blocks; F1-scale runs |
| S4 | 8 h continuous (one overnight), same checks | F2/F3-scale runs; depth-insertion runs |

Rules: gates are passed in order, on the real stack (dml-venv, device 1
explicitly — device 0 is the K600 and a run that lands there is a failed
pre-flight, not a slow run); each pass is recorded with the same standing
as the 90 s proof; a device suspension at any gate **resets that gate**
and is ledgered with its context; gate evidence expires on any
driver/venv change (F15's guard makes expiry detectable at import time).

### 3.2 Chunked training as the normal form

- Training runs are sequences of **blocks**. A block's wall-clock length
  is capped at **half the currently passed stability gate** (the safety
  factor is the price of the unproven envelope: S1 passed → blocks ≤
  5 min). Inside the cap, blocks also end on step counts, whichever
  comes first.
- **Every block ends the same way:** probe-set scoring (F2's guard) →
  loss-sanity checks (F4's guard) → checkpoint write-verify-rename
  (F14's protocol) → progress record appended (step, loss, probe score,
  checkpoint hash). A block that cannot complete this sequence has not
  completed; the run's state is its last completed block.
- **Duty cycle until S3:** between blocks, a short idle pause (default
  60 s) — cheap insurance against thermal soak in the unproven region,
  costing little at block scale. After S3, pauses become optional policy
  fields; the data from S1–S3 block records (completion behaviour over
  time) is what justifies relaxing them, not optimism.
- **Detached, not supervised, never self-restarting.** Long runs launch
  detached (the WMI `Win32_Process.Create` pattern — Start-Process
  children die with the exec session; that lesson is on record) as a
  *single* plain process. There is no supervisor, no watchdog, no
  restart wrapper, no keepalive. If the process dies, it stays dead.
  The womb round, on its existing cadence, observes the progress record:
  a run whose progress record has not advanced and whose process is gone
  is ledgered `training_run_died` with its last verified block — a
  report, not a resurrection. Resumption is a new dispatch (by the round
  under policy, or by Atlas) from the last verified checkpoint. This is
  slower than a watchdog. It is also the only design consistent with
  this house's standing ban, and with the memory of what the last
  watchdog did.
- **Pre-flight, every dispatch, no exceptions:** identity guard
  (DESKTOP-B6NEHFT / Ryzen 7 3700X / cody / GPU pair); venv pairing
  verified by import + checked matmul on device 1; op-coverage
  mini-run on the tiny fixture (forward + backward + optimizer step —
  the exact shape that suspended under PEFT, so it is the shape we
  prove); parent hash verified against the head pointer; data volume
  measured by name with free space ≥ contract envelope; mix manifest
  floors verified. Pre-flight failure = exit before GPU work, with the
  named reason (the birth-run's exit-2 discipline, applied to every
  training dispatch, not just births).

### 3.3 What a dead run leaves behind

By construction: a chain of verified checkpoints, a progress record, a
mix manifest, and a ledger entry. Post-mortem is reading, not
archaeology. A run that dies at block 31 of 40 has produced 31 blocks of
*auditable* progress and a resume point — that is what "survivable"
means at the scale of a single run.

---

## 4. Data survival

The corpus is the lineage's genome: damage to it is heritable. The
current blocker is treated here as the design case, not an embarrassment.

- **Corpus versions are immutable and counted.** A version is a
  directory + manifest: per-file SHA-256, row counts *by tier* obtained
  by reading, source provenance per row batch, placenta Decision ledger
  references. New material = new version. Nothing edits a version.
- **Hash-pinned feedstock.** All feedstock is pinned before use: the
  surviving 50,000 passages; the `staging.jsonl` lead (658 MB — a lead,
  not a corpus, until counted and filtered); the GitHub
  `kingcinder/LLM-Finetuning-DATA` repo pinned by **commit SHA** — its
  1,770 ChatGPT verdicts with passage texts and per-batch input hashes
  are the most complete surviving copy of the proposals half of the
  regeneration path, and they enter at candidate tier, under their own
  files' own label ("Candidate annotation only; not human-adjudicated
  gold/silver"). Two batches (continuation parts 23–24) have requests
  but no responses — the manifest records the gap; gaps are data.
- **The regeneration path is the plan, not the fallback's fallback.**
  If surgery closes negative (the carve evidence so far — zero tier
  string in every carved range of all three registries — points that
  way), the resolved set is rebuilt from passages + proposals through
  the original adjudication discipline, with tier and caveat intact,
  reconciled against 1,185 as MATCH / SHORTFALL / OVERCOUNT. A
  regenerated set that reaches, say, 900 honestly-resolved rows is a
  corpus. A "recovered" set of 1,185 assembled by promoting candidates
  is F10 with extra steps.
- **Quarantine is permanent and named.** The denylist
  (`op:11253319 / op:2715357 / op:3150680`) travels with every corpus
  version's manifest. Quarantined material is excluded by the extraction
  standard mechanically, not by a note someone must remember.
- **Anchor supply is a standing obligation, not a per-run scramble.**
  The ≥30% non-self anchor floor means the factory needs a continuing,
  placenta-admitted supply of non-self material (open corpora,
  human-authored text) at a rate matched to experience-corpus growth.
  The consolidation manifest reports the *achievable* anchor fraction
  each cycle; if achievable anchor falls below the floor, growth waits
  (G1's spirit applied to diet composition) and the face says so. The
  alternative — quietly diluting the floor — is F6 arriving on schedule.
- **Three copies, restore-drilled** (F11's guard): codypc, VM,
  off-machine; quarterly drill restores and recounts one version from a
  non-primary copy.

---

## 5. "Alive and healthy" — metrics with numeric bars, per rung

A lineage is alive and healthy at a rung when **all** of the following
hold, each mechanically checkable from records (F18's guard). Bars are
defaults for Atlas-as-gate to tune at policy signing; the structure —
every bar exists and is checked — is the position.

| # | Metric | Bar | Source |
|---|---|---|---|
| H1 | Conservation | `admitted = born + reabsorbed + regestating + archived + still_in_gestation`, recomputed, balanced | womb round (existing) |
| H2 | Barrier integrity | Latest probe leak = 0, probe ≤ 26 h old | placenta probe (existing) |
| H3 | Preservation at last growth | `max_logit_diff < 1e-4` (fp32, ≥256 probes, negative control present) | expansion record |
| H4 | Sealed standing | Head's sealed score ≥ parent's + policy margin at promotion; no unexplained drop on re-score | certify record |
| H5 | Per-organ floor | No organ suite below its rung floor; no regression > policy tolerance vs. parent | per-organ suites |
| H6 | Router health | No module activation share > 3× uniform across 3 consecutive measurements; router entropy ≥ 70% of maximum entropy for the enabled-module count | round metrics |
| H7 | Diet integrity | Latest growth mix: replay ≥ 20%, anchor ≥ 30%, both from the mix manifest, both verified by recount of named versions | mix manifest |
| H8 | Corpus integrity | Every corpus version consumed by the head recounts to its manifest within the last 90 days | restore/recount drill log |
| H9 | Checkpoint integrity | 100% of retained checkpoints verify against their manifests (sampled weekly, full sweep monthly) | checkpoint sweep |
| H10 | Training liveness | No `training_run_died` unacknowledged > 24 h; block abort rate < 5% of blocks in the last 30 days | progress records + ledger |
| H11 | Stability standing | Current stability gate ≥ the gate required by the largest run attempted in the last 30 days | stability ladder record |
| H12 | Policy standing | Growth policy valid (signed, unexpired) or automatic growth explicitly paused — never ambiguous | round validation |
| H13 | Experience-stream learning | Held-out experience loss not *worsening* > 1% relative across the last 3 consolidation cycles (worsening is a symptom; plateau is G2's business, not health's) | consolidation loss history |

Rung-specific additions: **F0** — H5 floors are set low and honestly
(the seed has the harness's shape, not its competence; floors exist so
*change* is measured, not so the seed can fail a bar it was never going
to meet). **F1** — resume-equivalence evidence on file (F5). **F2** —
S3 stability gate held. **F3** — S4 held, and a full restore drill
completed within the rung (the lineage is now valuable enough that its
backup story must be proven, not asserted).

A lineage that fails any bar is not "dead" — it is *unhealthy in a named
way*, the face says which bar, and growth does not fire until the bar
clears or Atlas-as-gate amends the policy on the evidence. Health gates
growth; growth never outruns health.

---

## 6. Recommendations, ranked — and the case against this paper

### Top 3 recommendations

**R1 — Make run length a gated quantity: the stability ladder + chunked,
checkpoint-verified, watchdog-free training (§3).**
This is the recommendation everything else depends on. The system's most
probable near-term death is not a bad growth decision; it is a long run
on an unproven stack destroying work, wedging the only GPU, or — worst —
being wrapped in a self-restarting supervisor that converts a transient
suspension into a hammering loop. Short blocks inside a proven envelope,
a verified checkpoint at every block boundary, death-as-a-state with
explicit re-dispatch: this converts every hardware failure from a
catastrophe into a ledger entry and a resume point. *Executable on owned
hardware today, with the existing dml-venv and the proven manual loop.*

**R2 — Treat lineage discipline as the survival core: immutable
hash-pinned parents, a single atomic head pointer moved only by
certification, counted-not-sized corpus manifests (§2.3, §4).**
Growth will eventually produce a bad child — forgetting, drift, a
fraudulent diet discovered late. The question is whether that event is a
stillbirth with the parent intact or an archaeological dig through
overwritten artefacts. Every mechanism here is boring file discipline,
and boring is the point: it works unattended, it works in year three,
and it makes rollback a fact rather than a procedure. *Executable today;
pure data engineering over files that already exist.*

**R3 — Defend the diet like a genome: anchor and replay floors enforced
by the runner, hash-pinned feedstock with restore drills, regeneration
at honest tiers (§4).**
The slow deaths (F6, F9, F10) are all dietary. The corpus blocker has
already proven this factory will be offered hollow files and promotable
candidates at exactly the moments it is most tempted to accept them.
Floors the *runner* refuses to violate, manifests produced by counting,
feedstock pinned by hash and drilled by restoration — these make the
honest path the easy path. *Executable today; the GitHub feedstock is
9.4 MB and already verified.*

### The 2 strongest objections to this position

**O1 — Survival-first may mean never growing.**
The arithmetic is uncomfortable: G1's targets are 300M / 800M / 2B
cumulative tokens for F1/F2/F3, honest corpus supply is (by Addendum
A's own honesty section) far from those numbers and growing slowly, the
anchor floor further constrains usable mix, and my chunking + duty-cycle
+ safety-factor rules multiply wall-clock time on an already slow
DirectML path. Stack all of it and the rational endpoint of this paper
is a beautifully preserved F0 that never grows — a lineage that survives
the way a seed in a vault survives. The objection has real force: a
factory whose product is *potential* has failed differently, not less.
My honest reply is partial: the floors and gates are policy fields
Atlas-as-gate can tune on evidence, and G1/G2 exist precisely so growth
fires when the evidence supports it rather than when enthusiasm does.
But I concede the tuning risk is real, and the consensus plan should
include an explicit **starvation check**: if G1 remains unmet for a
policy-defined period, that fact escalates as a first-class problem
(corpus acquisition becomes the factory's main effort) instead of
sitting quietly as "the design working."

**O2 — The whole edifice rests on one frozen, fragile stack.**
torch-directml 0.2.5 paired to torch 2.4.1 is effectively a pinned
artefact: it DLL-fails against anything else, its upstream moves slowly
if at all, and a single Windows or driver update can orphan the only
GPU training path this design has. My protocol manages this risk
(frozen venv, reproducibility record, pre-flight detection) but cannot
remove it — and a survival paper whose foundation can be deleted by a
Tuesday Windows Update should say so in its own objections, not just its
census. The mitigations I can honestly offer: keep the training code
backend-thin (the manual loop's device surface is small: device
placement, matmul-class ops, Adam), so a future port — CPU fallback at
reduced scale on torch 2.14.1, or **new hardware** (explicitly flagged:
an NVIDIA card or a ROCm-supported AMD card would retire this entire
risk class, and that is a hardware purchase, not a plan step) — is a
port of one loop, not a rewrite of the factory. If the consensus plan
adopts only one sentence from this objection, it should be that one:
*the trainer stays backend-thin, because the backend is the least
survivable component we own.*

---

*End of Position Paper B — survival engineering. Companion positions
(A: developmental symmetry, C: as assigned) are separate files in this
directory; consensus belongs to the pass that follows, not to this
paper.*
