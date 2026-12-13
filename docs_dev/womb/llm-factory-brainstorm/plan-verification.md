> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Verifies `llm-factory-plan.md` at 1,429 lines; current plan is 1,777 lines (Plan v3, Dec 4). Verdicts apply to the pre-fix draft, not the current plan. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Adversarial Verification — LLM-Factory Womb Plan

> Verifier: independent adversarial pass, 2026-12-02. Target:
> `llm-factory-plan.md` (1,429 lines). Checked against: `consensus.md`,
> the three position papers, `foundation-architecture.md`, `plan.md`,
> `plan-addendum-a.md`, `integration-contract.md`,
> `verification-report.md`, `toolchain/toolchain-install.md`, and the
> live build (`skills/womb-memory/`, `WOMB_STATE.md`,
> `memory/womb-state.json`).
>
> **VERDICT: VERIFIED-WITH-FIXES.** The plan faithfully encodes the
> consensus, its numbers trace to sources, and it does not invent
> capabilities. Seven fixes are required — one internal contradiction
> inherited from Paper B, five build-sequence under-assignments, and
> three honesty/traceability nits. None is a blocker; all are precise
> enough to apply without re-reading the papers (fix list at the end).

---

## 1. NUMERIC FIDELITY — PASS, with one inherited contradiction

Every numeric bar in the plan was extracted and traced:

| Plan value | Plan location | Source | Verdict |
|---|---|---|---|
| Preservation max_logit_diff < 1e-4, fp32, eval mode, ≥256 probes, train-mode negative control | §1.3, §3.2, §5.3, §8.1 | foundation-architecture.md ("≥256 probes… train-mode negative control"); measured 2.29e-05 | ✓ exact |
| Replay ≥ 20% | §2.1, §5.3, §6.2, §8.1 | Addendum A Task 7A replay discipline | ✓ |
| Anchor ≥ 30%; ≥ 50% at F0→F1 | §5.3, §6.2, §8.1, H7 | Addendum A Task 8 amendment (anchor_fraction_min 0.3); consensus C9 (50% early floor) | ✓ |
| Token targets F0 ~100M / F1 300M / F2 800M / F3 2B | §2.1, §5.2 | foundation-architecture.md ladder table; Addendum A G1 | ✓ exact |
| Param counts F0 12,733,696; F1 ~30M; F2 ~65M; F3 ~125M; F4 ~350M; F5 ~1B | §1.1, §1.3 | foundation-architecture.md ladder (incl. the 384×6 → 256×6 correction) | ✓ exact |
| Ladder S0 90 s / S1 10 min / S2 30 min / S3 2 h / S4 8 h | §4.1 table | consensus UC1; Paper B §3 table (agent-b lines 453–456) | ✓ exact |
| Block cap = half the passed gate | Exec summary, §4.2 | consensus UC1; Paper B §3.2 ("S1 passed → blocks ≤ 5 min") | ✓ rule; see nit F3 |
| Leak bar: 40 baits, leak = 0, probe ≤ 26 h | §8.1, H2 | Live state confirms shape (`womb-state.json`: probed 40, leaked 0); HEARTBEAT.md womb checks | ✓ |
| Growth budget ≤ 600 GPU-min/event, ≤ 2 events/30 d | §5.1, §8.1 | Addendum A Task 7C policy record (`max_gpu_minutes_per_event: 600`, `max_events_per_30d: 2`) | ✓ exact |
| G2 saturation < 1% across 3 cycles | §2.1 var 2 | Addendum A G2 | ✓ |
| G3 marking > 2× median / > 2× uniform, 3 measurements | §5.1 item 1 | Addendum A G3 | ✓ exact |
| H6: share > 3× uniform ×3; entropy ≥ 70% of max | §11.1 | Paper B §5, line 576 — verbatim | ✓ |
| H8 recount ≤ 90 days; H9 weekly sample / monthly full; H10 no unacked death > 24 h, abort < 5%/30 d | §11.1 | Paper B §5, lines 578–580 — verbatim | ✓ |
| Duty-cycle pause default 60 s until S3 | §4.2 | Paper B lines 477–478 — verbatim | ✓ |
| Base model 4 shards, 16,060,556,376 B, vocab 152064 | §0.2 | toolchain/base-model-completion.md record | ✓ |
| Corpus status counts (2,202 / 39,786 / ~50,000 / 1,770) | §0.5, §6.1 | Real-corpus spike + GitHub repo check records | ✓ |

**Finding N1 (moderate) — the F2 stability-gate contradiction.**
Plan §4.1's table (copied verbatim from Paper B's table, agent-b
lines 453–456) says S4 unlocks "F2/F3-scale runs." Plan §11's
rung additions and Task T12 both say F2-scale work requires **S3**
held and F3 requires S4 (also copied from Paper B — its §5, line 589:
"**F2** — S3 stability gate held. **F3** — S4 held"). Paper B
contradicts itself; the plan copied both halves without reconciling.
This is not cosmetic: H11 ("stability standing") enforces "the gate
required by the largest run attempted," and the plan gives two
different answers for F2. Bar divergence between readers is exactly
the failure class UC4 exists to prevent. → Fix F1.

**Nit N2 — §4.2's worked example is garbled.** Paper B §3.2 reads
"(S1 passed → blocks ≤ 5 min)". The plan's §4.2 reads "(S1 passed →
blocks at half the passed gate)" — circular, and the concrete example
is lost. Relatedly, §4.1's S3 row unlocks 30-min blocks while the
half-gate rule permits 60 min at S3; the table is stricter than the
rule, which is safe as a cap, but the plan never says the table values
are further restrictions within the rule. → Fix F3.

No softened, rounded, or invented numbers were found anywhere else.
In particular the plan did **not** quietly relax the 1e-4 bar, the
floors, or the G1 targets, and §14 R3 keeps B's starvation arithmetic
(300M/800M/2B vs honest supply) intact.

## 2. CONSENSUS COVERAGE — PASS on decisions; GAP in the build sequence

All eight unanimous-core items are encoded: UC1 → §4 (+T3/T4);
UC2 → §7.1–7.3; UC3 → §3; UC4 → §8.1–8.2; UC5 → §6.1/§6.5; UC6 → §6.2;
UC7 → §8.3–8.4; UC8 → §7.3/§9.3–9.4.

All eleven conflict resolutions are encoded with the consensus's
winner: C1 pruning rejected as a build item (§0.4, §13.1, §14 R1; no
pruning task exists in §12 — verified by inspection of T1–T12);
C2 criteria-theatre cap (§3.3 staffing test; mechanical-vs-human-read
split in §11.1); C3 starvation check (§6.4) + Dither-waivable delay
(§8.2d); C4 environment gate scoped to dispatch/intake, never
aborting in-flight blocks (§9.1); C5 head vs on-duty probation (§5.5,
T8); C6 records merged by size (§9.4); C7 counselor blocking-only
(§11.3, T9); C8 module stages record-only, floors deferred (§2.3);
C9 50% early anchor floor with growth-waits consequence (§6.2–6.4);
C10 depth-last ordering within the ladder (§5.1); C11 audit from
first admission, stranger test before first birth (§9.5, §11.4, T11).

**Finding C-GAP (moderate) — five consensus-mandated mechanisms have
no owning task in §12.** The design sections encode them; the build
sequence never assigns them, so "built and audited empty" (§12
header) would be false for:

1. **H1–H13 round computation** (§11.1). T5 builds only the three
   patrol aspects; T6 the DSV; T10 the two heartbeat checks. No task
   makes the round compute H1–H13 and surface failures.
2. **Defect-inheritance tooling** (§6.5: automatic
   `inherited-untested` writes to descendants/consumers, clearing by
   recorded test). T2 builds lots; inheritance propagation is a
   separate mechanism with no task.
3. **The starvation check** (§6.4: G1-unmet-for-a-period escalation
   on the face). No task implements the period tracking or the
   escalation.
4. **CPU degraded mode** (§4.5: ledgered entry/exit, re-pass ladder
   on exit). T3 covers gate-evidence expiry detection only; the mode
   machinery itself is unassigned.
5. **The conservation-law amendment** (§6.5 + H1: quarantined as a
   first-class term). This *changes the verified conservation
   equation* (`admitted = born + reabsorbed + regestating + archived
   + still_in_gestation`, live in `womb-state.json` and recomputed by
   the sweep). No task amends the recompute or its tests; as written,
   implementing §6.5 would silently diverge from the heartbeat
   check `womb_conservation_balanced`, which recomputes via the
   existing equation.

→ Fix F2 (add one task or extend T5/T6/T7 scopes to own these five).

## 3. EXISTENCE HONESTY — PASS, one nit

Spot-checked every "existing" claim against the build records and the
live tree (`skills/womb-memory/scripts/` contains `certify.py`,
`birth-run.sh`, `expand.py`, `train-foundation.py`,
`growth-policy.py`, `consolidate.py`, `barrier-probe.py`, etc.;
`foundation/` contains `config-schema.json`,
`growth-policy.schema.json`, `model.py`, validators — and **no**
bar-registry, lot tooling, or ladder runner, matching the plan's NEW
WORK markings):

- §0.2: adapter-birth path "not built," waits on §4/T4 — **true**
  (the live `train-foundation.py` is the CPU foundation trainer;
  no DirectML factory runner exists). T4 is marked "NEW WORK — the
  largest single build item." ✓
- §1.1: "The validator already refuses non-32,768 vocab" — **true**
  (foundation-architecture.md: validator rejects non-32,768 for
  non-fixture configs); the full-alphabet extension is marked NEW
  WORK (T1/T6). ✓
- §4.1: ladder harness marked NEW WORK; S0 correctly described as
  the existing one-off `gpu_stress.py` proof. ✓
- §7.1 head pointer / certify-only movement: exists in the build
  design (Addendum A Task 7C: "The lineage head pointer moves only
  inside `certify.py` on a pass") — not invented by the plan. ✓
- §3.1 W9 "built and unchanged," W4 freeze-integrity "already a
  round pass": both true (freeze-integrity is a stage of the sweep
  per Addendum A Task 7A Step 5 stage order). ✓
- §11.3 counselor: "screens substantially exist" — true (extraction
  standard's 5 mechanical checks, placenta contamination screen,
  denylist); the composing tooling is T9 NEW. ✓
- Live-state claims: rounds 9, gestations 0, births 0, probes 9 /
  leaks 0 (`WOMB_STATE.md`, `womb-state.json`) — the plan asserts no
  birth and no gestation anywhere. ✓

**Nit E1** — §3.2 introduces `womb_preservation_verified` and
`womb_anchor_floor` without the NEW WORK marker the plan's own
header promises ("Anything that does not yet exist is named NEW
WORK where it is introduced"). T5 does build them, so this is a
labelling lapse, not a capability invention. → Fix F4.

Note (not a defect): §0.5 describes registry surgery as "in
progress." That was true at writing; surgery has since closed
proven-negative. The section is explicitly dated ("as of writing")
and §6's design is correct under either outcome.

## 4. HARDWARE TRUTH — PASS

Every training/growth step in the plan runs on the documented stack
or is hardware-gated:

- §0.2/§4: DirectML manual loop only (torch 2.4.1 + torch-directml
  0.2.5, explicit `torch_directml.device(1)`) — matches
  toolchain-install.md (device 0 = K600, device 1 = 5700 XT; DLL
  pairing failure on torch 2.14 proven there). §0.1 correctly makes
  a device-0 run a failed pre-flight.
- Unsloth is named CPU-only and placed on **no** path (§4.4);
  PEFT's deterministic backward suspension is used as the
  op-coverage pre-flight shape (§4.3) — the plan turns the known
  crash into a test, it does not route around it dishonestly.
- ROCm: banned throughout; §4.6's D-2 wording ("a ROCm-supported
  AMD card — note ROCm itself remains banned as a *software* order
  unless Dither separately lifts it") is more careful than the
  consensus's shorthand and is honest. ✓
- F4/F5 refused `requires_hardware_not_owned` everywhere they
  appear (§0.4, §1.3, §13.1). ✓
- §4.5 CPU degraded mode uses the real toolchain-venv CPU path. ✓
- No step requires the Qwen adapter path before T4 builds it (§0.2
  states the dependency explicitly). ✓

## 5. STANDING-RULE COMPLIANCE — PASS

- **No self-restarting anything.** Searched for restart/resurrect
  semantics, not just words: §4.4 (single plain detached process,
  "no supervisor, no watchdog, no restart wrapper, no keepalive";
  death ledgered `training_run_died` as "a report, not a
  resurrection"); T4's acceptance requires non-restart to be
  *observed*; §9.3 ("no process self-starts or self-resumes").
  Resumption is a new explicit dispatch producing a
  child-in-progress — consensus UC1's own formulation, not a
  resurrection wrapper. No watchdog semantics found anywhere.
- **Tiers never promote:** §0.4, §6.2 ("Tiers never promote to
  satisfy a floor"), §10.3 (reabsorption re-lots at true tier).
- **Gate signature model** unchanged (`signed_by == "atlas-gate"`,
  §0.3/§8.3) except at the two marked amendment points: D-1 (§8.6)
  and D-2 (§4.6). Both are explicitly labelled AMENDMENT POINT and
  both state "No task in §12 depends on this decision."
- **Executability trace with D-1/D-2 never decided** (traced in
  full): Admit (§8.3: counselor report + counted manifest + gate
  signature — no veto input appears in the birth act's evidence
  list) → gestate on lots (§6.1–6.2, placenta paths as built) →
  birth (§8.3 seven triggers recomputed; `birth-run.sh` fail-closed
  as built; training via T4's DirectML runner under §4's ladder,
  S0–S1 sufficient for fixture/F0 blocks) → growth (G1 ∧ G2 ∧
  signed policy per Addendum A; §5 operator ordering; certify-only
  head movement; F1–F3 inside the owned envelope). The trace never
  touches §8.6 or §4.6. **The plan is executable with both doors
  permanently closed.** ✓

## 6. DISSENT PRESERVATION — PASS

§14 carries every losing position from the consensus §4 ledger,
unsoftened:

- Pruning (R1) — including A's unanswered case and the 1e-3 vs 1e-4
  bar asymmetry. ✓
- Criteria theatre (R2) — including "the underlying staffing
  question is not resolved" and its return at T11's audit. ✓
- Starvation (R3) — B's vault-seed quote verbatim in spirit, the
  G1 arithmetic, and "recorded, not solved." ✓
- DirectML fragility (R4) — B's Tuesday-Windows-Update quote; risk
  class retired only by D-2. ✓
- Throughput (R5) — C's warning that the constitution is the first
  suspect. ✓
- Gate drift (R6) — "detectable… not prevented," with the explicit
  warning that any future plan claiming otherwise is overstating.
  This is the strongest sentence in §14 and it survived editing. ✓
- Symmetry-as-bias (R7) — A's test ("would we want this if no fetus
  had ever existed?") adopted as a standing rule for future
  proposals. ✓

The boundary dissent (never-symmetric list) is reproduced in full
at §13.2 — all eight items from consensus §4 (pain/welfare, due
dates, bonding, termination framings, genetic determinism, identity
at conception, harness-as-substrate, milestones-as-competence),
closing with the verbatim honesty rule: "F0 has the harness's
*shape*, not its competence." No omissions, no softenings found.

## 7. TASK REALITY — PASS, two soft spots

**Dependency order is sound** and matches consensus §5 item 12's
order (bar registry → lots → ladder S1 → patrol aspects → DSV →
environment/viability → probation → counselor → paper →
stranger/audit), with one justified insertion: T4 (trainer) sits
before T5 (aspects) because the anchor-floor aspect is a
runner refusal — the aspect cannot be tested before the runner
exists. T12 (ladder S2–S4) is honestly labelled never-completing
and rung-blocking only.

**Acceptance tests are genuinely falsifiable** in T1 (divergent-bar
fixture must fail closed), T2 (un-lotted row refused on both
paths), T4 (kill mid-block → state at last verified block, death
ledgered, no restart *observed*), T5 (weakened-fixture negative
controls per aspect), T6 (verifier recomputes DSV; stage without
suite basis rejected), T7 (simulated jam refuses dispatch), T9
(seeded manifest must draw `refuse`; no approve path), T10
(tampered entry breaks the chain).

**Soft spot T-A — T3's acceptance is partly tautological.** "S1
passes and is recorded, or fails and is recorded with its context —
either is a valid result." As a *gate* philosophy this is correct
(a failed gate is a result), but as a *task acceptance* the S1
outcome cannot fail the task; only the venv-change expiry sub-check
is falsifiable. The harness-correctness criteria (loss-descent
checking actually detects a non-descending fixture; suspension
actually resets the gate) should be fixture-tested independently
of the real gate outcome. → Fix F5.

**Soft spot T-B — T8's non-regression key omits H.** T8 changes
certify/round logic (on-duty pointer, duty reversion) but lists
only P, B. The womb heartbeat checks read round state; a certify
change is exactly the class that has broken them before. → Fix F6.

**Non-regression naming (P/B/H):** P = 121 pytest —
verification-report.md line 77 ("pytest: 121 passed, 0 failed").
H = heartbeat 17/17 — verification-report.md line 28. B = 52
birth-gates — the count is correct (the suite reached 52/52 in the
PARENT_HASH fix round, recorded in the house memory record), but
**neither verification-report.md nor plan.md states 52**; the plan
asserts "birth-gates 52/52" (plan line 14) and keys §12 to it
(line 1128) without citing where the number is proven. A reader
verifying from the cited build records alone finds 37/37-era
documents and cannot confirm 52. Traceability nit, not a wrong
number. → Fix F7.

---

## FIX LIST (apply in order; each is self-contained)

- **F1 (§4.1 vs §11/T12):** Amend §4.1's S4 row from "F2/F3-scale
  runs; depth-insertion runs" to "F3-scale runs; depth-insertion
  runs," so the ladder table agrees with §11 (F2 ← S3, F3 ← S4)
  and T12. (Source of truth: Paper B §5 line 589 + plan T12.)
- **F2 (§12):** Add one task (or extend T5/T6/T7) owning: (a) H1–H13
  round computation and face surfacing; (b) defect-inheritance
  propagation + clearing (§6.5); (c) the starvation check (§6.4);
  (d) CPU degraded-mode entry/exit (§4.5); (e) the conservation-law
  quarantine term (§6.5/H1) **including** amendment of the sweep's
  recompute, its tests, and the `womb_conservation_balanced`
  heartbeat check's equation — flagged as a change to a verified
  law, with the old equation's tests updated, not bypassed.
- **F3 (§4.2):** Replace "(S1 passed → blocks at half the passed
  gate)" with "(S1 passed → blocks ≤ 5 min)" and add one sentence:
  "Block lengths in the §4.1 table are caps within this rule; where
  the table is stricter (S3: 30 min), the table governs."
- **F4 (§3.2):** Mark `womb_preservation_verified` and
  `womb_anchor_floor` as NEW WORK (built by T5) at introduction,
  per the plan header's own rule.
- **F5 (T3):** Split acceptance: (i) harness correctness — fixture
  with non-descending loss is recorded as a failed gate; fixture
  suspension resets the gate; simulated venv change expires
  evidence (all must pass); (ii) the real S1 outcome — pass or
  fail, either recorded (not an acceptance criterion).
- **F6 (T8):** Add H to T8's "must not regress" list.
- **F7 (§12 key / header):** Cite the provenance of "52/52" (the
  birth-gates suite as extended in the PARENT_HASH round) next to
  its first use, since verification-report.md predates that count.

**Blockers: none.** With F1–F7 applied, the plan is verified:
faithful to the consensus, numerically exact against the build
records, honest about what does not exist, executable on owned
hardware, compliant with the standing rules, and executable in
full if D-1 and D-2 are never decided.
