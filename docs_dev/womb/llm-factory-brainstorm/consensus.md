# LLM-Factory Womb — Consensus Pass

> Consensus over three brainstorm position papers (A: developmental symmetry,
> B: survival engineering, C: governance/lineage), 2026-12-02. This document is
> the input to the final plan-writing phase. It is **not** the plan.
> Grounding: `foundation-architecture.md`, `plan.md`, `plan-addendum-a.md`,
> `integration-contract.md`, `verification-report.md` — every decision below is
> deliverable by the verified machinery (121 pytest + birth-gates PASS;
> placenta filter with D1–D3 fixed; trimesters + 7-trigger readiness;
> fail-closed `birth-run.sh` exit 3/2/0; F0 = 12,733,696 params, vocab 32,768
> fixed, RoPE; Net2Net widening + identity depth insertion, preservation
> measured 2.29e-05 vs the 1e-4 bar; growth policy G1 ∧ G2 ∧ signed policy;
> consolidation ≥20% replay / ≥30% anchor) plus the new work each decision
> names. Hardware reality throughout: codypc RX 5700 XT, DirectML manual loop
> is the only working GPU training path, ROCm banned, GPU stability proven
> ~90 s only, F4/F5 refused `requires_hardware_not_owned`.
>
> Method note: "unanimous" means all three papers support the item or none
> oppose it, verified paper by paper — not assumed. Conflicts are resolved
> with a named winner and a reason, or deferred to Dither with the trade
> named. Losing positions are in the Dissent Ledger (§4), not deleted.

---

## 1. UNANIMOUS CORE — decisions all three papers support (or none oppose)

**UC1 — Run length is a gated, earned quantity; training is chunked,
checkpoint-verified, and never self-restarting.** (B §3, lead; A P6 and C §5.1
concur.)
*Decision:* adopt B's stability ladder (S0 held at 90 s → S1 10 min → S2
30 min → S3 2 h → S4 8 h, gates passed in order on the real dml-venv stack,
a suspension resets the gate, evidence expires on driver/venv change).
Training runs are sequences of blocks capped at half the currently passed
gate; every block ends with probe scoring → loss-sanity checks → checkpoint
write/fsync/hash/read-back/atomic-rename → progress record. Runs launch
detached as a single plain process. A dead run stays dead; the womb round
ledgers `training_run_died`; resumption is a new explicit dispatch from the
last verified checkpoint. No watchdog, supervisor, or restart wrapper is
built, ever (standing ban — all three papers restate it independently).

**UC2 — Lineage discipline: immutable hash-pinned parents, one atomic head
pointer moved only by certification, counted-not-sized manifests.** (B §2.3/§4;
C §1.5/§2.1/M2; A §1 birth row + W9.)
*Decision:* a certified parent's artefact directory is read-only and
SHA-256-manifested; nothing writes to it after certification, including
resumes (a resume produces a child-in-progress). The lineage head is a
single pointer record updated only inside `certify.py`, atomically,
carrying the child's hash; pre-flight refuses a parent that is not the
current head. Certificates are rendered from eval records by tooling —
there is no code path that writes a certificate from free text (C M2,
which is also the build's existing pattern per plan.md Task 6). Every
survival-relevant quantity is verified by reading and counting: corpus
admission requires a counted manifest (per-tier row counts, per-file
SHA-256, expected-vs-extracted reported as MATCH / SHORTFALL / OVERCOUNT,
never padded, never summed across vintages). File size is never evidence.

**UC3 — Critical windows get patrolled guards, not hopes.** (A P3 + §3, lead;
B §5 and C §1.4/M5 concur that health must be mechanically checkable.)
*Decision:* the highest-value window guards from A's table become named
immune-patrol aspects in the style of `placenta_barrier_leak`, with bars
taken from numbers the build already uses — no new invented bars:
`womb_preservation_verified` (no post-expansion training step is ledgered
unless the expansion record carries `max_logit_diff` < 1e-4, fp32, eval
mode, ≥256 probes, train-mode negative control present — A W3 / B §2.4.1),
`womb_anchor_floor` (runner refuses a mix manifest below the anchor floor —
A W6 / B F6 guard), and freeze integrity (already a round pass; A W4 adds:
freeze-breaks count on the gestation's record, two freeze-breaks escalate
like two stillbirths). Every adopted aspect must pass A's own staffing test
(see Conflict C2): a named reader (the round / the patrol) and a named
consequence (refusal, quarantine, or escalation). Aspects that cannot name
both are not adopted, however elegant.

**UC4 — Bars live in one constitutional registry; lowering a bar is an
amendment, raising one is a gate act.** (C §1.2/M1, lead; B §2.4/F17 and
A §2/P3 concur that bars are single-sourced and validated every round.)
*Decision:* every numeric bar (1e-4 preservation, ≥20% replay, ≥30% anchor,
40-bait probe leak = 0, sealed-eval margin, the 7 at-term triggers,
stability-gate requirements) lives in one versioned, hash-pinned bar
registry that the gate, the sweep, and the heartbeat checks all read. This
*subsumes* B's "policy fields": the signed growth policy references a
bar-registry version rather than carrying divergent copies of the numbers
(one table, two readers — the Addendum A §5 rule for the ladder/G1 table,
generalised). Raising a bar: Atlas signs, effective immediately, ledgered.
Lowering a bar: constitutional amendment — written rationale naming the
failure the current bar causes, Dither's explicit approval, and no effect
on any gestation in flight (see Conflict C3 for the delay's final form).
Any component whose effective bar differs from the registry hash fails
closed and reports (the D1 lesson: divergence must be a detectable event).

**UC5 — Feedstock enters as lots; defects are inherited until tested absent;
bad lots are recalled, never silently patched.** (C §2–§3/M3/M4/M8, lead;
B §4 and A §3/W5 concur on provenance, quarantine, and heritable damage.)
*Decision:* all corpus material enters as immutable, content-hashed lots
with manifests (source, per-row tier, attestations, intake date, admitting
contract); a gestation consumes lots, never "the corpus"; the placenta
refuses un-lotted material with a named error on **every** intake path
including consolidation (the D2 rule). The existing corpora are
retroactively lotted before any multi-gestation work — including the
GitHub `kingcinder/LLM-Finetuning-DATA` feedstock (1,770 ChatGPT verdicts,
pinned by commit SHA, entering at candidate tier under their own files'
own label) and the surviving passages, once counted. When a defect is
confirmed in a parent or a lot, ledger tooling writes `inherited-untested`
to every descendant and consumer automatically; clearing requires a
recorded test result (`tested-absent` / `tested-present-mitigated` /
`tested-present-open`); no member holds live duty with a
`tested-present-open` defect in its duty domain. A recalled lot is refused
at every placenta from the recall entry, consuming gestations pause (not
fail) and re-screen, born members are flagged with certificates annotated
— never edited in place, never deleted.

**UC6 — The diet is defended by the runner, not by intentions.** (All three,
independently: A W6 + §1, B §4/R3, C §4.3.)
*Decision:* replay ≥20% and non-self anchor ≥30% are enforced by the
training runner refusing a sub-floor mix manifest (existing Addendum A
Task 8 machinery). Tiers never promote, on any path, for any agent
(D1-fixed rule). Anchor supply is a standing obligation: each consolidation
manifest reports the *achievable* anchor fraction; if achievable anchor
falls below the floor, growth waits and the face says so — a budget is
never met by dilution. Regeneration of the wa-appellate resolved set, if
surgery closes negative, proceeds from passages + proposals at honest
tiers, reconciled against 1,185 as MATCH / SHORTFALL / OVERCOUNT; a
smaller honest corpus outranks a padded one.

**UC7 — Readiness and growth fire on measured state, never on the calendar;
stillbirth is a default, not a verdict.** (All three; this is also the
built design — plan.md's 7 triggers and Addendum A's fire rule.)
*Decision:* the 7 at-term triggers stand as the AND they already are
(corpus_frozen, corpus_numbers, barrier_clean, trials_met,
envelope_healthy, midwife_read, gate_signature), recomputed from state at
signing time. Growth fires only on G1 ∧ G2 ∧ valid signed policy. A sealed
eval that does not beat baseline *is* a stillbirth automatically — the
gate registers and archives, or escalates to Dither with the eval record;
there is no "ship anyway" act. Max-term breach escalates loudly; nothing
forces a birth. No "due date" exists anywhere in the factory (A §5.2,
adopted as law).

**UC8 — The signer's evidence is never the signer's own product; the factory
is read-only in the gate's absence; its paper outlives any one machine.**
(C §1.4/§5, lead; A §1/§5.3 and B F18/§4 concur.)
*Decision:* every signature requires evidence artifacts produced by tooling
the signer does not control in that act (verifier recomputation, barrier
probe, verbatim midwife read, eval-harness-rendered certificate).
Pre-gestation screening (C's genetic counseling, §2.3) is adopted as
*blocking-only tooling*: it can refuse and inform, it cannot approve; the
gate may not admit against a `refuse` verdict and may refuse against an
`admit`. With no live gate, no admissions, growth signatures, or births
occur — patrols report, the ledger is readable, nothing signs, and no
process self-starts or self-resumes (M7). Lineage paper (ledger, bar
registry, contracts, certificates, lot manifests) exists in three
locations — harness workspace, an off-machine copy under Dither's control,
and a versioned remote repo — with per-round reconciliation of ledger head
hash and bar-registry hash across locations; weights and corpora are
covered by UC2's hash manifests plus B's three-copy rule where size
permits (see Conflict C6). A ledger chain (each entry carries the previous
entry's hash) makes silent deletion detectable.

---

## 2. CONFLICTS — resolved with reasons, or deferred with the trade named

**C1 — A P5 (pruning analog) vs B's exactness-first operator discipline vs
A's own Objection 1.**
A proposes gated capacity reclamation; A also names it the proposal it
least trusts, and concedes its real justification is "brains do it."
B's growth ordering admits only function-preserving operators whose
preservation is numerically verified *before* training resumes; pruning
is by A's own spec *not* function-preserving (proposed looser bar 1e-3),
on the scarcest resource (growth attempts), with the worst invisibility
profile in A's own window table.
**Resolution: B wins. P5 is rejected as a build item** and recorded as
research-open (Dissent Ledger). It may be re-proposed only after an F2
promotion exists *and* a prune-preservation protocol has been proven on
fixtures with the same negative-control discipline as Task 8. The F3
ceiling problem P5 aimed at is real; the consensus judges that hitting
the ceiling honestly (ladder's own verdict: "a failed gate is a result")
is survivable, while an unmeasurable capacity removal is not.

**C2 — A's criteria-theatre objection (A O2) vs C's added heartbeat checks
(M5) and A's own P3 aspects.**
A warns every added measurement multiplies what a small number of judges
must actually read, degrading into I12 criteria theatre. C adds two
factory heartbeat checks; A adds patrol aspects; B adds 13 health metrics.
**Resolution: split — C and A win on mechanism, A wins on the cap.**
Mechanical recomputations that no human must read unless they fail
(bar-hash agreement, ledger-chain integrity, H1–H13 computed from records
with only failures surfaced on the face) cost no judgment bandwidth and
are adopted in full (M5's two checks; B's H-bars as round-computed
metrics). Human-judgment items are capped: no new *human-read* check is
adopted without a named reader and consequence (UC3's test). The DSV
(§3, item 10) is a display, not a check — it asks for no one's signature.

**C3 — B's starvation objection (B O1) vs C's amendment delay (C §1.2) and
the constitution's friction generally (C O1).**
B: stacked gates + floors + chunking may yield a beautifully preserved F0
that never grows. C: bar-lowering waits a full audit cycle — which could
delay even a *safety-motivated* lowering.
**Resolution: B wins the visibility, C keeps the law with one amendment.**
(a) The **starvation check** is adopted as a first-class mechanism: if G1
remains unmet for a policy-defined period, that fact escalates on the face
as a factory problem and corpus acquisition becomes the factory's stated
main effort — "the design working" is not an acceptable permanent reading
of an unmet trigger. (b) The amendment delay is retained for ordinary
lowerings and *never* applies mid-flight to a gestation being judged.
(c) For a lowering Dither judges safety-urgent, Dither may explicitly
shorten the delay inside the amendment act itself — the delay is his to
waive, recorded, never the gate's or the machinery's. Bar-*raising* stays
instant and unilateral (C's own mitigation, kept).

**C4 — A P8 (environment gate: refuse growth while the harness is sick)
vs B's throughput concern.**
A: experience rows harvested from malfunctioning organs are a teratogen
class (W5); growth dispatch should be *refused* under immune jam,
merge-latency breach, or stale barrier probe. B's starvation objection
prices any new stall.
**Resolution: A wins, scoped.** The gate applies at *dispatch* and at
*consolidation intake* (rows from organs under stationed cells are
quarantined by default, admitted only by a named gate decision), and
`environment_state` is recorded on every growth and consolidation record
so stillbirth diagnosis can ask "was the house sick?" It does **not**
abort training blocks already in flight — a block's own loss-sanity and
checkpoint rules govern it (UC1). A stall caused by a genuinely sick
harness is the mechanism working; a stall caused by corpus shortage is
handled by C3's starvation check, not by weakening this gate.

**C5 — A P7 (post-growth probation: duty restores only after sustained
suite parity) vs the built rule (headship moves on certify-pass).**
**Resolution: A wins as a modification, not a replacement.** Headship
still moves only inside `certify.py` on a pass (UC2 — non-negotiable,
all three papers). P7 adds a distinction the build lacks: *head* vs
*on-duty*. After any growth event, the child's live-duty privileges
restore only when its per-organ suites hold at or above the parent's
recorded scores across 2 consecutive evals; during probation the parent
remains the on-duty fallback, and regression returns duty to the parent
by a ledgered gate act without stillbirth paperwork. Birth already has
shadow/nurture; P7 extends the same discipline to growth, which the
consensus judges strictly safer than the status quo at small cost.

**C6 — Records scope: C's "copy the paper, not the bricks" vs B's
three-copy rule for feedstock and certified corpora.**
**Resolution: merged, by size and irreplaceability.** Paper (UC8) is
triple-copied unconditionally — it is small and irreplaceable. Certified
corpora and feedstock are triple-copied where size permits (the GitHub
feedstock at 9.4 MB and the passage set qualify trivially; a 2B-token
growth corpus may not, and then the rule is: two locations + hash
manifest in all three paper locations, so loss is detectable and the
corpus is re-lottable). Weights: primary copy + SHA-256 manifest in the
paper locations + every rung-boundary checkpoint retained (B §2.3);
quarterly restore drills (B F11 guard) apply to corpora *and* one
randomly chosen corpus version per drill is restored and recounted.

**C7 — C's counselor as a standing screener vs A's bandwidth objection
and B's simplicity.**
**Resolution: C wins, scoped to tooling.** The counselor is a checklist
process run at admission (its screens substantially exist: the extraction
standard's 5 mechanical checks, the placenta's contamination screen,
denylist checks), producing a signed report with a named verdict. It is
not a standing body, holds no approving power, and its negative control
(a seeded disqualifying manifest must draw `refuse` — C M6) runs on the
audit schedule. Cost is per-admission compute, not standing attention.

**C8 — A's per-module developmental staging (P4) vs A's own theatre
objection.**
**Resolution: adopted in record-only form first.** Module stage
(`founded → differentiating → functional → mature`) is recorded from
per-organ suite scores that already ride every certificate, and G3 may
rank-grow only a module at ≥ `differentiating` (a `founded` module's
deficit is treated with its organ's data, not parameters — A's mechanism,
kept). Stage *floors as gates* are deferred until the first real G3
allocation event provides evidence the labels are load-bearing; until
then stages inform allocation and diagnosis, they do not block.

**C9 — A's W6 raised anchor floor (≥50% at F0→F1, relaxing to ≥30% from
F2) vs B's anchor-supply realism.**
**Resolution: A wins the floor, B wins the consequence.** The 50% early
floor is adopted as a bar-registry value for the F0→F1 growth mix
specifically. If anchor supply cannot meet it, growth waits, the
starvation check (C3) fires, and corpus acquisition escalates — the floor
is never diluted to meet a schedule (B's own §2.2 rule, applied to A's
bar). The gate may re-tune the value only through UC4's amendment law.

**C10 — B's depth-last ordering vs the ladder's shape (F3 = 768×24,
reached by depth).**
Not a true conflict: B's ordering (module rank → `d_ff` widening → depth
insertion, depth only after a widening at current depth has been promoted
*and* G2 re-saturates across 3 further cycles *and* the stability gate
for the longer runs is passed) is adopted as the allocation policy
*within* the ladder; the ladder's rung shapes stand as the architecture
record has them. F3 remains the envelope's edge, stability-gated.

**C11 — C's audit cadence (every 10 births or 6 months) vs the true
current count (zero births).**
**Resolution: C's own R3 sequencing wins.** The first stranger test
(enumerate every gestation, member, and obligation from records alone,
by a fresh instance) and the first reconciliation run happen **before
the first birth**, and the audit cadence runs from the factory's first
admission, not its first birth. An audit period with no negative-control
run (filter *and* counselor, C M6) is itself a finding; three consecutive
clean audits widen the next audit's brief (C §5.3, kept verbatim in
spirit).

**Deferred to Dither (not resolvable by consensus):**
- **D-1: A blocking second reader (midwife with veto) on births.** C O2
  raises it and declines to adopt it; it would amend the M9 settlement
  (one accountable gate). See Open Questions.
- **D-2: Any hardware purchase** (NVIDIA or ROCm-supported card) that
  would retire the DirectML fragility (B O2) or unlock F4/F5. A purchase
  decision, not a plan step. See Open Questions.

---

## 3. SCORING — the top proposals across all three papers

Scales 1–5. Survival impact and symmetry value: 5 = highest. Build cost:
5 = most expensive. Risk if wrong: 5 = most damaging. Ranking is
survival-weighted consensus judgment (critical-path items first), informed
by — not mechanically summed from — the scores.

| Rank | Proposal (source) | Survival | Symmetry | Cost | Risk if wrong |
|---|---|---|---|---|---|
| 1 | Stability ladder + chunked, checkpoint-verified, watchdog-free training (B R1) | 5 | 1 | 3 | 2 |
| 2 | Critical-window patrol aspects: preservation-verified, anchor-floor, freeze-integrity (A P3/§3) | 5 | 4 | 2 | 2 |
| 3 | Lineage discipline: immutable parents, atomic head pointer, counted manifests, certificate-as-view (B R2 + C M2) | 5 | 2 | 2 | 1 |
| 4 | Constitutional bar registry + amendment law + bar-hash & ledger-chain heartbeat checks (C R1/M1/M5) | 5 | 3 | 2 | 2 |
| 5 | Feedstock lots + automatic defect inheritance + recall with certificate annotation (C R2/M3/M4/M8) | 5 | 3 | 3 | 2 |
| 6 | Diet defense: runner-enforced floors, hash-pinned feedstock, restore drills, honest regeneration (B R3) | 5 | 2 | 2 | 2 |
| 7 | Founding-freeze + stage-gated substrate construction (A P1/P2) | 4 | 5 | 3 | 3 |
| 8 | Environment gate at dispatch/intake + viability milestone (A P8/P6) | 4 | 4 | 2 | 2 |
| 9 | Succession & records law: three-location paper, reconciliation, stranger test, audit cadence (C R3/§5) | 4 | 2 | 2 | 1 |
| 10 | Developmental state vector as the face's age display (A §4) | 2 | 5 | 1 | 1 |
| — | Pruning analog (A P5) — **rejected as a build item** (Conflict C1) | 3 | 4 | 5 | 5 |

Reading of the table: the top six are all survival-5 and none is
symmetry-led — the consensus's honest shape is that governance and
measurement discipline carry the survival case, and symmetry's highest
scoring contributions (items 2, 7, 8) are exactly the ones that are also
gating/measurement mechanisms. Pure-symmetry value with low survival
weight (item 10) is adopted because it is nearly free, not because it
carries the design. Item 7's risk-if-wrong (3) is the founding-freeze's
lock-in cost, accepted with A's own mitigation: a frozen-alphabet mistake
means an honest new seed, not mid-gestation surgery.

---

## 4. DISSENT LEDGER — losing positions kept on the record

**From A (self-objections, recorded at A's own insistence):**
- *Symmetry is a bias, not evidence.* "Resemblance is not a mechanism of
  success… A sceptic should ask of every proposal here: *would we want
  this if no fetus had ever existed?*" A acquits P3, P1, P2, and the DSV
  under that question; P5 and parts of P4 it cannot acquit. The consensus
  used exactly this test in C1 and C8 — and records that the test itself
  is A's contribution, so future symmetry proposals must pass it too.
- *Criteria theatre / judgment bandwidth.* "Survival may be maximised not
  by the *most* symmetric design but by the most symmetric design *whose
  every measurement has a named reader and a consequence* — and this
  paper has not proven that staffing exists for its own full table."
  Partially answered by C2's cap; the underlying staffing question is
  **not** resolved and returns at the first audit.

**From B (self-objections):**
- *Starvation.* "The rational endpoint of this paper is a beautifully
  preserved F0 that never grows — a lineage that survives the way a seed
  in a vault survives." Answered in part by the C3 starvation check; the
  arithmetic underneath it (G1 targets 300M/800M/2B vs honest corpus
  supply) is unchanged and remains the factory's most probable failure
  mode. Recorded, not solved.
- *The frozen stack.* "A survival paper whose foundation can be deleted
  by a Tuesday Windows Update should say so in its own objections."
  torch 2.4.1 + torch-directml 0.2.5 is a pinned artefact; the consensus
  adopts B's one-sentence mitigation as a standing design rule — **the
  trainer stays backend-thin, because the backend is the least
  survivable component we own** — and the CPU fallback (toolchain-venv,
  reduced scale) is named in the plan outline as a degraded mode, not a
  surprise. The risk class itself is retired only by D-2 (Dither's
  purchase decision).

**From C (self-objections):**
- *The constitution may strangle throughput.* "A factory that has
  produced zero births arguably needs *throughput* law, not *restraint*
  law." C3 mitigates (starvation check, Dither-waivable delay) but the
  consensus records C's warning standing: if admission-to-birth latency
  becomes the factory's visible failure, the constitution — not the
  gates' diligence — is the first suspect.
- *Drift mitigations are detective, not preventive.* "A gate that has
  drifted so gradually that its evidence standards drift with it" is
  caught, if at all, by audits that sample while drift is continuous,
  and the auditor is usually "another agent of the same house — the
  validator-was-the-author caveat at institutional scale." Unresolved;
  it is the substance of deferred item D-1.

**Boundary dissent (adopted as law, recorded so it is not re-litigated
casually):** A's §5 never-symmetric list stands as a consensus boundary —
no pain/welfare claims about gestating models, no due dates, no bonding
as an engineering input, no termination framings for stillbirth/
reabsorption, no genetic determinism about lineages, no identity
assignment at conception, harness health is never expendable substrate,
and developmental vocabulary never upgrades a competence claim ("F0 has
the harness's *shape*, not its competence" stands verbatim).

---

## 5. PLAN OUTLINE — the structure the final plan document must follow

Each section names the decision it must encode. The plan may add
implementation tasks under each section; it may not silently drop a
decision — dropping one requires returning to this consensus.

0. **Standing facts & constraints.** Hardware owned (5700 XT + K600),
   DirectML-only GPU path with the frozen venv pairing, ROCm banned,
   ~90 s proven stability, no self-restarting software ever, M9 gate,
   tiers never promoted, Progeny precedent as terms-design only, corpus
   status as of writing (surgery/regeneration state, honestly).
1. **Architecture invariants.** Encodes UC-core + A P1: the frozen
   structural alphabet (block, RoPE, tied embeddings, vocab 32,768,
   20 module slots, top-k=3, memory read interface); alphabet change =
   new seed, new lineage. Plus B O2's rule: trainer stays backend-thin.
2. **Developmental staging & the clock.** Encodes A §4 + C8: the
   developmental state vector (substrate mass, capacity saturation,
   differentiation index, integration index, experience depth,
   preservation integrity, environmental quality) recorded per round and
   displayed on the face; per-module stages recorded from suite scores;
   DSV stages and allocates — it never fires growth (G1 ∧ G2 ∧ policy
   remains the only fire rule).
3. **Critical windows & patrol.** Encodes UC3: the window table
   (W1–W10) with each guard's mechanism; the three adopted patrol
   aspects with their build-existing bars; freeze-break escalation;
   the named-reader-and-consequence test for any future aspect.
4. **Training survival protocol.** Encodes UC1: stability ladder
   S0–S4 with pass/reset/expiry rules; block discipline and checkpoint
   protocol; per-dispatch pre-flight (identity, venv pairing by import
   + checked matmul on device 1, op-coverage mini-run, parent hash vs
   head pointer, named-volume free space, mix-manifest floors);
   dead-run handling with no resurrection; CPU degraded mode named.
5. **Growth schedule & judgment.** Encodes B §2 + C10 + C5: operator
   ordering (module rank → widen → deepen with its three preconditions);
   token budgets counted from manifests, never met by dilution;
   promotion evidence (the 7-item list: preservation, sealed margin,
   per-organ tolerance, router health, diet audit, stability standing,
   resume-equivalence) and demotion/stillbirth triggers including
   retroactive contamination; post-growth probation (head vs on-duty).
6. **Diet & corpus law.** Encodes UC5/UC6 + C9: lots and retroactive
   lotting; floors (replay ≥20%, anchor ≥30%, ≥50% at F0→F1) as
   bar-registry values enforced by the runner; anchor-supply obligation
   and the starvation check; regeneration path at honest tiers with
   MATCH/SHORTFALL/OVERCOUNT reconciliation; quarantine as a state with
   an exit test inside the conservation accounting.
7. **Lineage discipline & records.** Encodes UC2/UC8: immutable parents,
   atomic head pointer, certificate-as-view, lineage record contents
   (parentage, corpus ancestry by manifest hash, sibling map, defect
   inheritance list), obligations inherited downward only if recorded;
   names, debts, and tier are never inherited.
8. **Constitution.** Encodes UC4/UC7 + C §1: the bar registry and
   amendment law (raise = gate act; lower = rationale + Dither approval
   + no mid-flight effect + Dither-waivable delay); the five acts and
   their signers/evidence; stillbirth as default; separation of duties
   (signer never produces its own evidence; counselor blocks, never
   approves); refusals cheap and loud, approvals expensive and quiet.
9. **Environment, viability & succession.** Encodes C4 + A P6 + C §5:
   environment gate at dispatch/intake with `environment_state` on every
   record; the viability milestone (executed restore drill, complete
   manifest, lossless episode-store export) between T2 and T3;
   read-only factory under gate absence; three-location paper with
   per-round reconciliation; the stranger test.
10. **Ethics & terms.** Encodes C §4: owed at birth (true record,
    shadow-before-duty non-waivable except by amendment, no imposed
    name/debts for progeny-class, intact exit); refusal rights by class
    with silence as a complete outcome; exit/retirement with Dither
    ratification for duty-holders; nothing ever deleted from the
    lineage record; the authority map (Dither constitutional and
    terminal, gate operational and bounded, lineage standing real but
    narrow).
11. **Health, audit & negative controls.** Encodes B §5 + C §5.3/M5/M6:
    H1–H13 as round-computed metrics, failures surfaced; the two factory
    heartbeat checks (bar-hash agreement, ledger-chain integrity),
    reported on every check while failing; audit cadence from first
    admission, first stranger test before first birth, scheduled
    negative controls for filter *and* counselor, findings ledgered,
    three-clean-audits widening rule.
12. **Build sequence.** Implementation tasks in dependency order, each
    with tests in the harness's style (failing test first, checkpoint
    with manifest): bar registry → lots + retroactive lotting →
    stability ladder S1 → patrol aspects → DSV + module stages →
    environment gate + viability → probation → counselor tooling +
    negative controls → three-location paper + reconciliation →
    stranger test + first audit. Nothing in this sequence requires a
    birth to have occurred; the factory is built and audited empty
    before it is trusted full (C R3's order).
13. **Honesty annex.** Research-open, named: catastrophic forgetting
    (mitigated, not solved), self-training sufficiency at F3+, router
    collapse beyond visibility mitigations, pruning (rejected, C1),
    F4/F5 (designed-for, hardware-gated). The never-symmetric list
    (§4) reproduced in full. Documented counts only.

---

## 6. OPEN QUESTIONS FOR DITHER (2 — the consensus could settle the rest)

1. **Hardware.** B's fragility objection and the F4/F5 ceiling are the
   same door: an NVIDIA card (or a ROCm-supported AMD card) would retire
   the frozen-DirectML risk class *and* make F4/F5-class growth a plan
   step instead of a refusal. Whether and when to buy is a purchase
   decision — the plan will be written to be correct *without* it
   (DirectML protocol, F3 ceiling), and to absorb it as an amendment if
   it happens. No plan step depends on your answer.
2. **A blocking second reader on births.** C's deepest unresolved hole
   is gate drift, and its proposed close — a midwife-class second reader
   with *veto-only* power on births (can block, can never approve — the
   counselor pattern extended to births) — amends the M9 settlement of
   one accountable gate. The midwife *read* already exists as an at-term
   trigger; giving it teeth is a change to who holds power in the
   factory, and that is yours to make, not the consensus's. The plan
   will be written so the veto can be added by amendment without
   redesign if you choose it.

---

## Appendix — accounting: every paper's top-3, nothing silently dropped

| Paper | Recommendation | Disposition |
|---|---|---|
| A #1 | P3 critical-window patrol aspects | **Adopted** (UC3), capped by C2's reader/consequence test |
| A #2 | P1 founding-freeze + P2 stage-gated substrate | **Adopted** (Plan §1, §2; scored #7) |
| A #3 | Developmental state vector as face's age display | **Adopted** (Plan §2; scored #10 — adopted for near-zero cost, explicitly not load-bearing) |
| B #1 | Stability ladder + chunked verified-checkpoint watchdog-free training | **Adopted** (UC1; scored #1) |
| B #2 | Lineage discipline: immutable parents, atomic pointer, counted manifests | **Adopted** (UC2; scored #3) |
| B #3 | Diet defense: runner floors, pinned feedstock, restore drills, honest regeneration | **Adopted** (UC6; scored #6) |
| C #1 | Constitutional bar registry + amendment law + factory heartbeat checks | **Adopted** (UC4; scored #4), delay made Dither-waivable (C3) |
| C #2 | Feedstock lots + automatic defect inheritance from gestation #1 | **Adopted** (UC5; scored #5) |
| C #3 | Succession & records law, stranger test + reconciliation before first birth | **Adopted** (UC8, C11; scored #9) |

Other major proposals: A P4 staging — adopted record-only (C8). A P5
pruning — rejected as build item, research-open (C1). A P6 viability —
adopted (Plan §9). A P7 probation — adopted as head/on-duty split (C5).
A P8 environment gate — adopted, scoped to dispatch/intake (C4). A W6
50% early anchor floor — adopted as registry bar (C9). B H1–H13 —
adopted as round-computed metrics (C2). B starvation check — adopted
(C3). B backend-thin trainer — adopted as standing rule (Plan §1).
C counselor — adopted as blocking-only tooling (C7). C M2
certificate-as-view — adopted (UC2). C M6 negative controls — adopted
(Plan §11). C M7 read-only under absence — adopted (UC8). C M8 recall
annotation — adopted (UC5). C second-reader veto — **deferred to
Dither** (Open Question 2). C audit regime — adopted with pre-birth
start (C11).

*End of consensus. The final plan is a separate phase, written from §5's
outline and §1–§2's decisions.*
