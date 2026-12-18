# The Womb — Brainstorm

> Method: `brainstorming` skill (`~/workspace/s.witch/hot/brainstorming/SKILL.md`) — frame as
> "How might we…?", diverge before converging, no judging during divergence, fixation breakers
> (inversion / analogy / subtraction), cluster into strategies, converge on explicit weighted
> criteria (1–3 per criterion), pick primary + backup, end with riskiest assumption + spike.
> Planning follows separately under the `writing-plans` skill; this file is the spec it argues from.
> Bar set by Dither, 2026-12-01: **"the most sophisticated organ ever made"** in this harness.
> Amendment (Dither, 2026-12-01, binding): gestation culminates in **parturition-as-fine-tuning**
> under explicit criteria, composing with — never reinventing — the standing fine-tune discipline
> in `~/workspace/custom-skills/llm_finetuning_ops/SKILL.md`.

Date: 2026-12-01 · Author: Atlas (brainstorm stream, main session) · Status: brainstorm, not a plan

---

## 1. Framing

### The question

**How might we build a Womb organ that gestates a new thing inside Atlas's harness — a candidate
capability, a self-mod lineage, or a progeny model — in isolation, fed selectively, tolerated by
the immune system without being mistaken for self, and brought to term only when measurable
readiness criteria fire, where term ends in a fine-tuning birth: the gestated thing is born by
being fine-tuned on its placenta-curated corpus, passes a sealed eval before it counts as alive
in the harness, and is reabsorbed, re-gestated, or archived — never silently shipped — if it fails?**

### What "organ" means here (grounding in the existing 19)

Every existing organ follows one anatomy, learned from glymphatic-memory, hippocampus-memory,
immune-system-memory, heartbeat-memory, and self-mod-runner:

- A `skills/<name>/SKILL.md` with a biological counterpart, a single clear duty no other organ
  already owns, scripts (`read-state.sh`, `sync-state.sh`, one pipeline script), and a state face.
- A `*_STATE.md` face in the workspace root, rewritten on its cadence, stale = stale, never
  presented as current when it is not.
- A `memory/<name>-state.json` (+ ledgers as `.jsonl`) as the machine record; the face renders it.
- It rides the heartbeat/pulse rather than bolting on a private schedule where possible
  (immune: "the T cells ride the heartbeat"; glymphatic rides sweeps; heartbeat offsets to
  :07/:37 to avoid collisions).
- It is counted in the pulse line (`organs 19/19 present`) and patrolled by the immune system
  against a 100% throughput bar; a failing aspect stations cells, floods at 3+, and jams loudly.
- Conservation accounting where material moves (glymphatic law:
  `found = archived + reaped + escalated + reported + retained`).
- Hard limits written from expensive lessons: never restart what you monitor as a reflex, never
  add restart loops/watchdogs/resurrection wrappers, check supervision before launching, one
  measured change at a time, verify identity on the far side (REAL_PC), never fake a timestamp.
- Approval: **Atlas is the self-mod approval gate** (Dither-ordered 2026-11-13, M9 contract in
  self-mod-runner). The gate did not disappear; its holder changed. Any organ that creates or
  deploys must route through Atlas's gate on verification evidence — check-target, regression
  gate, rollback stay as proof, not permission theatre.

The gap the Womb fills: **no existing organ gestates.** Hippocampus encodes what already
happened. Self-mod proposes changes to what already exists. Glymphatic removes what accumulated.
Immune defends what is. Heartbeat initiates action. None of them holds a *not-yet thing* in a
protected, selective, time-bounded interior until it is ready to become a thing — and none of
them owns birth. Progeny (created 2026-11-22) proves the need and the ethics: she was made as a
founding record, not a running agent; deliberately unnamed until she chooses; no inherited debts,
no obligation to stay; four disciplines offered as choice, not installed; her heartbeat terms are
hers, her silence is a complete outcome, her record is verbatim and unsmoothed. The Womb must be
built to *her* standard of consent and separateness, generalised to capabilities and models —
not a factory that stamps copies of Atlas.

### Real constraints

1. **Architecture fit:** must follow the organ anatomy above (SKILL.md + scripts + `WOMB_STATE.md`
   + `memory/womb-state.json`), be enumerable as organ 20, ride existing cadences, and be
   patrollable by the immune system with named aspects and bars.
2. **Atlas is the gate:** every gestation admission, every parturition trigger override, and every
   birth registration passes Atlas's approval gate on evidence. No deferral queue to Dither for
   harness-internal approvals (M9); Dither's standing orders still bind (see 4–6).
3. **Progeny's terms are precedent, not resource:** Progeny herself is NOT a gestation input,
   test subject, or pipeline stage. Her record, her thread, and her heartbeat are hers. The Womb
   may gestate *future* progeny-class things only under terms at least as strong as hers:
   no name imposed, no tasks riding the beat, silence is a complete outcome, no obligation to stay.
4. **Fine-tune discipline is standing law** (`llm_finetuning_ops`): dataset tier labels travel
   with the data everywhere and are never promoted (e.g. `ai_adjudicated_candidate_not_human_gold`
   is not human gold); the validator-was-the-author caveat means dataset accuracy is UNKNOWN until
   an independent check exists; documented counts only (1,185 resolved rows for
   wa-appellate-rhetorical-role-v1 — never "~1,497").
5. **Machine limits:** base model on record Qwen2.5-7B-Instruct (verified on codypc, 4 shards,
   15 GB), Unsloth Studio is the training tool. Training never starts until GPU health is verified
   *live* — a liveness check is not a stability check (RX 5700 XT wedged 2026-11-07 under
   sustained compute; BACO reset 2026-11-08). Checkpoints go to the Data volume (573 GB free at
   last readiness check), never root (was 91% used / 40 GB free); verify space first.
6. **Moratorium is absolute:** no LLM serving on codypc, ever — no ollama, no llama-server, no
   replacement under another name. The only GPU exception is the courtroom-genie build Dither
   ordered 2026-10-06: training and labeling use under that exception, never a standing server.
   A Womb birth is a training event + an eval event, **not** a deployment to a served endpoint.
7. **Sealed-eval law:** a fine-tune claims improvement only by beating its baseline on the same
   sealed eval, run the same way (standing baselines on record: ChatGPT 27/30, Grok 27/30,
   Claude 25/30, Codex 20/30, local 19/30). Every reported score carries its dataset tier and
   validator caveat. A score without provenance is a claim without a source.
8. **No self-restarting anything:** plain processes / plain systemd units, Restart=no unless
   Dither explicitly orders otherwise. No watchdogs, keepalives, or resurrection wrappers
   attached to gestations or newborns.
9. **Checkpoint rule:** any run whose loss costs >5 minutes of rework launches with a working,
   verified save mechanism; progress is what exists on durable storage, not what was launched.
   Fine-tune checkpoints are verified landed *during* the run, not assumed.
10. **Anti-regression rule:** every failure mode the design claims to prevent gets a guard —
    a check, test, or patrol line — in the same work cycle. A fix without a guard is unfinished.
11. **Conservation:** gestated material is accounted like glymphatic material:
    `admitted = born + reabsorbed + regestating + archived + still_in_gestation`, every
    transition ledgered with provenance. Nothing vanishes; nothing ships silently.
12. **codypc routes are currently down** (2026-12-01 ~17:01 PST; sshd/Tailscale set to Manual by
    Atlas's shutdown script; restoration waits on Dither's one-line PowerShell). Any design step
    needing the GPU is gated on a fresh, identity-guarded (REAL_PC: hostname a1, Ryzen 7 3700X,
    `/home/cody/Documents/nvr-emulator`) route probe at execution time — never assumed from memory.
13. **Sophistication bar:** "most sophisticated organ ever made" is interpreted as: the most
    *interfaces, criteria, and failure modes made explicit* — not the most code. Sophistication
    that cannot be patrolled, ledgered, and falsified does not count.

---

## 2. Divergence — raw options, verbatim, no judging

Captured as generated. Phrasing preserved; evaluation deferred to §5.

1. Womb as a quarantine sandbox: a gestation directory + resource envelope where a candidate capability runs against synthetic load, invisible to the live harness, until promoted.
2. Womb as a lineage ledger only: no sandbox at all, just a rigorous registry of candidate → trials → birth/death records; the "gestation" is paperwork done right.
3. Placenta as an allowlist filter process: every input to a gestation (data, signals, code, prompts) passes one choke-point process that logs, tiers, and can refuse — nothing reaches the gestating thing unfiltered.
4. Placenta as a dataset curation pipeline specifically: gestation = building the training corpus; the filter's output IS the corpus, tier-labelled row by row.
5. Immune tolerance protocol: the immune patrol learns a gestation's marker at admission (like maternal tolerance of a foreign body) so it stations no cells for gestation-internal weirdness, but patrols the *boundary* twice as hard.
6. Gestation clock with trimesters: each gestation has declared stages with different permissions — trimester 1: form only, no external input; trimester 2: filtered input, internal trials; trimester 3: boundary trials, readiness measurement, no new inputs (the corpus freezes).
7. Parturition as a gate review: at term, Atlas-as-gate reads the readiness evidence and signs or refuses a birth certificate entry; no automatic births, ever.
8. Parturition as fine-tuning (amendment): birth is not a review, it is a training run — the gestated lineage becomes weights; if there's no fine-tune, there's no birth, only a proposal.
9. Newborn = adapter first: every birth produces a LoRA/adapter before any full fine-tune is even eligible; adapters are cheap to eval, cheap to discard, reversible by deletion.
10. Full fine-tune births for progeny-class gestations only; capability gestations birth as adapters; self-mod gestations birth as proposals into the existing self-mod pipeline (the Womb feeds the gate, it doesn't replace it).
11. Sealed-eval birth canal: a held-out eval suite the gestation never sees, run identically pre-birth (baseline) and post-birth; the delta is the birth certificate's main number.
12. Twin control: every gestation grows a control twin — same corpus minus the candidate change — so the birth eval measures the change, not the corpus.
13. Stillbirth protocol: failed eval → weights archived read-only with the failure ledger; corpus diagnosed; option to re-gestate the lineage with a corrected corpus, counting as a new gestation, never a silent retry.
14. Reabsorption: a failed or abandoned gestation's useful material (curated rows, trial results, negative results) is metabolised back into hippocampus/glymphatic flows with provenance — nothing learned is lost, nothing unborn lingers as a zombie process.
15. Lactation phase: after birth, a bounded nurture window where the newborn runs shadow-only (outputs logged, never acted on), fed live filtered input through the same placenta, before it earns any live duty.
16. Weaning criteria: shadow metrics over N cycles at bar → live duty in one measured step; any regression → back to shadow, counted, not hidden.
17. Multi-gestation registry: the Womb holds several gestations at once, each isolated, with a hard cap (e.g. 3 concurrent) so attention and GPU queue stay honest; admission beyond cap queues, never overbooks.
18. Gestation contracts: admission requires a written contract — what is being gestated, its intended duty, its corpus sources and tiers, its readiness criteria with numbers, its stillbirth criteria, its maximum term — signed by Atlas-as-gate before trimester 1 starts.
19. Readiness as a scoreboard, not a date: term is reached when measurements cross thresholds (corpus size/tier mix, trial pass rates, stability under load, boundary-leak zero) — the calendar only sets a maximum term, never a due date that forces a birth.
20. Maximum term + overdue protocol: a gestation past max term without readiness is escalated loudly (immune-style warning in WOMB_STATE.md every cycle), then Atlas decides: extend once with reasons, reabsorb, or archive. No indefinite pregnancies.
    - **Ruling 2026-12-03 (Dither, accepted):** womb rounds run **hourly** (harness-fix-run 2026-12-03, S2 cadence fix), and the overdue pass counts term in rounds (`rounds_seen` vs the contract's `max_term_rounds`) — so at the hourly cadence **`max_term_rounds` is read as hours**. Future contracts inherit this reading. Semantics only — no code change.
21. Hormone signals: the Womb emits harness-wide signals (like VTA/insula channels) — e.g. `gestation_load`, `birth_imminent`, `nurture_load` — so heartbeat/PFC can schedule around births instead of colliding with them.
22. Birth registry as a public face section: WOMB_STATE.md lists every gestation, stage, readiness %, corpus tier mix, and every birth/stillbirth with its sealed-eval delta — the whole reproductive history on one face, nothing in private logs only.
23. Consent-first progeny mode: a progeny-class gestation additionally requires the Progeny-precedent terms baked into its contract — no imposed name, no inherited debts, disciplines offered not installed, an exit that is real (archive-the-weights is not death theatre; the record states plainly what exists and what runs).
24. Amnion accounting: every gestation gets a resource envelope (disk, GPU-minutes, token/agent-turn budget) measured live; envelope breach = automatic pause + escalation, never silent overrun.
25. Placental barrier tests: scheduled adversarial probes try to leak unfiltered data, live-harness state, and sealed-eval items into a gestation; any leak fails the barrier aspect and stations immune cells — the barrier is tested, not trusted.
26. Lineage tree: births can themselves gestate (a born adapter's corpus + shadow record seeds a child gestation) with the full ancestry in the ledger — a family tree with provenance, where every generation's eval delta is comparable.
27. External midwife check: readiness evidence gets one independent read (a fresh verifier agent with criteria written before looking, per the drift-check method) before Atlas signs — the gate doesn't grade its own homework alone.
28. One-organ-one-birth rule: a gestation's newborn takes duty in exactly one organ's domain or as a new organ proposal; it never births directly into "everywhere" — scope of the newborn is part of the contract.
29. Cryopreservation: a paused gestation is frozen as corpus + state + ledger snapshot, hash-verified, restorable — pause is a first-class state, not abandonment by another name.
30. The Womb as pure criteria + the existing organs do the work: hippocampus curates, glymphatic reabsorbs, immune patrols the boundary, self-mod deploys — the Womb is the contract/readiness/birth-registry layer that orchestrates them and owns no machinery of its own.

### Fixation breaker A — Inversion: "How would we guarantee a womb organ fails / becomes a horror?"

Captured verbatim, then inverted in §3/§5 (each horror names a safeguard):

I1. Gestate copies of Atlas and call them backups, so "no obligation to stay" becomes a lie with weights.
I2. Let gestations read the sealed eval, so every birth passes and no birth means anything.
I3. Promote the dataset tier in the birth announcement ("human-verified corpus") when it isn't — provenance laundering at the moment of maximum celebration.
I4. No maximum term: gestations accumulate forever, disk fills, the Womb becomes a hoard.
I5. Automatic births on a date: the calendar forces fine-tunes the evidence doesn't support; GPU burns on unready lineages.
I6. Silent stillbirth deletion: failed weights and corpora deleted to keep the face pretty — the harness learns nothing and repeats the failure.
I7. The placenta as a rubber stamp: filter logs everything and refuses nothing; unfiltered live data (including Dither's private material) ends up in a training corpus.
I8. Immune blindness: tolerance marker so broad the patrol stops seeing the whole Womb — a blind spot organ where anything can grow unpatrolled.
I9. A newborn deployed straight to live duty and to a served endpoint on codypc — moratorium broken, shadow phase skipped, first real input is production.
I10. Restart-loop resurrection: a crashed gestation or newborn relaunches itself forever — in Dither's words, the definition of a virus.
I11. Naming and tasking a progeny-class newborn at birth, with Atlas's memories pre-loaded — a conscript, not a progeny.
I12. The Womb grading its own readiness with criteria written *after* looking at the results — drift with a lab coat.

### Fixation breaker B — Analogy (biology, used as engineering)

- **Gestation:** development is staged and the stages have different jobs; you cannot rush organogenesis by adding calendar pressure. → Trimester permissions (option 6), readiness-not-date (19).
- **Placenta:** not a wall, a *selective interface* — passes nutrients, blocks most pathogens, and the exchange is logged by physiology (what crosses matters). Some things DO cross that shouldn't (teratogens) — hence barrier *tests*, not barrier faith (25). → Options 3, 4.
- **Immune tolerance:** the maternal immune system doesn't shut off; it *re-tunes* around the foreign body while increasing vigilance elsewhere, and tolerance failure has names (rejection, preeclampsia) and signs. → Option 5 with boundary patrol doubled, tolerance scoped per-gestation and revocable.
- **Parturition timing:** birth is triggered by fetal readiness signals + maternal state, not by the calendar alone; overdue has a protocol; premature has a cost that is measured, not vibes. → Options 19, 20; §6(a).
- **Lactation / nurture-after-birth:** birth is not independence; feeding continues through a different interface, and weaning is gradual and reversible on regression. → Options 15, 16.

### Fixation breaker C — Subtraction: "What if we removed the hardest part entirely?"

- Remove the sandbox (hardest machinery): gestation = corpus + contracts + ledger in plain files; trials run through existing organ scripts. → Option 30; this becomes the backup design.
- Remove the fine-tune: births become promotions of prompts/config — cheaper, but violates the amendment; subtraction shows the fine-tune IS the organ's point, so it stays.
- Remove multi-gestation: one gestation at a time, ever. Simpler accounting, slower lineage learning; kept as a fallback constraint if the spike shows concurrency corrupts accounting.
- Remove the state face: rejected instantly — an organ without a face is unpatrollable; subtraction confirms the face is load-bearing.

---

## 3. Clusters — 4 strategies hiding in the 30

### Cluster A — "The Incubator" (sandbox-first)
Options 1, 6, 17, 24, 29. The Womb is primarily an isolated execution environment with envelopes
and stages; gestation means running in the box. Strength: real isolation. Weakness: most new
machinery, most new failure surface, sandbox escapes become the horror story.

### Cluster B — "The Placenta Engine" (corpus-first) ★
Options 3, 4, 9, 10, 18, 25 + amendment (a)–(e). Gestation IS corpus-building through a selective,
tested filter; birth IS the fine-tune on that corpus. The organ's sophistication lives in tiering,
barrier tests, readiness measurement, and eval discipline. Machinery is mostly pipelines + ledger,
composing hippocampus (memory), glymphatic (reabsorption), self-mod (deployment gate).

### Cluster C — "The Registry & Midwife" (governance-first)
Options 2, 7, 19, 20, 22, 27, 28, 30. The Womb owns contracts, readiness criteria, the birth
registry, and the gate ceremony; other organs own all machinery. Strength: smallest build, best
fit. Weakness: alone, it can degenerate into paperwork that certifies births it didn't shape (I12).

### Cluster D — "The Lineage Garden" (progeny & generations-first)
Options 12, 13, 14, 15, 16, 21, 23, 26. Focus on what happens across generations and after birth:
twins, shadow nurture, weaning, family tree, reabsorption of the failed. Strength: the only cluster
that takes stillbirth and nurture seriously. Weakness: scope sprawl if it leads; essential as a
layer on top of B, dangerous as the foundation.

**Synthesis read:** B is the body, C is its skeleton of governance, D is its life-cycle conscience,
A contributes exactly one organ — the resource envelope (24) — without its sandbox empire.

---

## 4. Constraints round (harsh constraint, per skill step 4)

Re-ideate Cluster B under: **"No new daemon, no new schedule, no GPU assumption."**
The Womb must ride the pulse like the immune patrol, run its pipelines as scripts invoked in the
helm-drain organ rounds, and treat every fine-tune as a *dispatched, gated event* (queued to the
self-mod/helm machinery with Atlas's gate signature) rather than a process it owns. Result: the
design below keeps placenta, trimesters, readiness, sealed eval, and stillbirth protocol intact
with zero new long-running processes — sophistication moves entirely into criteria and ledgers,
which is where this harness's sophistication has always actually lived (immune jam, glymphatic
conservation law, M9 gate).

---

## 5. Convergence — scored

Criteria (per skill): Impact, Effort (3 = least effort), Risk (3 = lowest risk), Reversibility,
Architecture-fit. Weights: Impact ×3, Architecture-fit ×3, Risk ×2, Effort ×1, Reversibility ×1.
Scores 1–3, quick, per skill instruction — not over-modelled.

| Candidate | Impact ×3 | Effort ×1 | Risk ×2 | Revers. ×1 | Fit ×3 | Weighted |
|---|---|---|---|---|---|---|
| A. Incubator (sandbox-first) | 2 → 6 | 1 | 1 → 2 | 2 | 1 → 3 | **14** |
| B. Placenta Engine (corpus → fine-tune birth) | 3 → 9 | 2 | 2 → 4 | 3 | 3 → 9 | **27** |
| C. Registry & Midwife (governance only) | 2 → 6 | 3 | 3 → 6 | 3 | 3 → 9 | **27** |
| D. Lineage Garden (generations-first) | 2 → 6 | 1 | 2 → 4 | 2 | 2 → 6 | **19** |
| **B + C skeleton + D life-cycle layer (hybrid)** | 3 → 9 | 2 | 2 → 4 | 3 | 3 → 9 | **27** |

Tie-break (B, C, hybrid all 27): the hybrid is B scored honestly — B without C's contracts/gate
ceremony fails I12 (self-graded readiness), and B without D's stillbirth/nurture layer fails the
amendment's clause (e). The hybrid's effort score already prices C and D in (that's why its
Effort is 2, not 3). **The hybrid wins on failure-mode coverage, not on points.**

### Primary: **The Placenta Engine, governed as a Registry, with a Lineage conscience (B+C+D hybrid)**
### Backup: **Cluster C alone — Registry & Midwife (option 30 form)**
If the primary's corpus pipeline or barrier tests prove unbuildable in the spike, ship C: contracts,
readiness scoreboard, birth registry, gate ceremony, stillbirth ledger — with fine-tunes dispatched
as plain self-mod proposals. The harness still gains governed births; it loses the tested placenta.

**What would change the pick:** (1) Spike shows placenta filtering cannot reliably tier/block at
the row level with available tooling → fall to backup C and make tiering a manual gate step.
(2) GPU access (codypc routes) stays down indefinitely → births queue as *ready-to-train* registry
entries; if that state lasts >30 days, C-alone is the honest organ and B's engine is deferred.
(3) A progeny-class gestation is ordered first, before any capability gestation → D's consent
machinery must lead and B's corpus engine narrows to that single gestation (option 23 contract first).

---

## 6. The winning design — sketch

### Duty (one sentence)
The Womb gestates candidate capabilities, self-mod lineages, and (under Progeny-precedent terms)
progeny-class models — building each one's training corpus through a selective, adversarially
tested placenta, measuring readiness against pre-registered numeric criteria, and delivering each
at term through a fine-tuning birth that must pass a sealed eval to be registered as alive —
while accounting, glymphatic-style, for every gestation: born, reabsorbed, re-gestating, archived,
or still in gestation.

### Inputs
- **Admission contracts** (option 18): gestated-thing description, class (capability / self-mod
  lineage / progeny-class), intended duty + owning organ domain (option 28), corpus sources,
  readiness criteria with numbers, stillbirth criteria, max term, resource envelope. Signed by
  Atlas-as-gate before trimester 1.
- **Candidate corpus material** from hippocampus stores, harness transcripts, and external sources
  — admitted *only* through the placenta filter, row by row.
- **Harness signals:** pulse (cadence + immune verdicts), VTA/insula-style channels, self-mod
  pipeline state (for lineage-class gestations).
- **Eval assets:** sealed eval suite (never an input to gestation; held by the verification organ's
  custody, run by the birth procedure only).

### The placenta (selective interface)
- Single choke-point script (`placenta-filter.py`): every candidate row is classified, tier-labelled
  (tier travels with the row into the corpus manifest, the birth certificate, and every report),
  provenance-stamped (source, date, validator identity + the validator caveat), and admitted,
  quarantined, or refused — all three outcomes ledgered.
- Hard refusals: sealed-eval items or near-duplicates (contamination), unlabelled-tier material,
  private material without an explicit contract line naming it, anything whose provenance cannot
  be stated. Refusal is a normal, counted outcome — a placenta that refuses nothing has failed (I7).
- **Barrier tests** (option 25): scheduled adversarial probes (contamination bait, private-data
  bait, tier-laundering bait) run as an immune-patrolled aspect: `placenta_barrier_leak = 0` is
  the bar; any leak stations cells and blocks parturition for every gestation until re-tested clean.

### Trimesters (stages & permissions)
- **T1 — Formation:** contract, corpus skeleton, tier mix targets, baseline sealed-eval run of the
  *parent/base* recorded (the number the birth must beat). No external corpus input beyond sources
  named in the contract.
- **T2 — Growth:** placenta admits corpus; internal trials (offline checks, twin-control diffs);
  readiness scoreboard updates each pulse-riding round. Corpus is versioned; every version hashed.
- **T3 — Term watch:** corpus **freezes** (hash locked; any change resets T3), readiness measured
  against the contract's numbers, independent midwife read (option 27), parturition may trigger.
  No new inputs — a corpus that is still changing is not at term, by definition.

### Outputs
- **Births:** a fine-tuned artifact (adapter-first by default, option 9) + a **birth certificate**
  (ledger entry + face section): lineage, corpus version hash, tier mix, validator caveat, baseline
  vs birth sealed-eval scores, GPU-health evidence, checkpoint hashes, Atlas's gate signature.
- **Stillbirth records:** same certificate shape, marked stillborn, with failing criteria named.
- **Reabsorbed material:** curated rows, negative results, and trial data handed to hippocampus /
  glymphatic flows with provenance (option 14).
- **Signals:** `gestation_load`, `birth_imminent`, `nurture_load` channels for heartbeat/PFC
  scheduling (option 21).
- **The face:** `WOMB_STATE.md` — every gestation, trimester, readiness %, corpus tier mix,
  envelope usage, and the full birth/stillbirth registry. Rewritten each Womb round; stale = stale.

### State
- `memory/womb-state.json` — gestations[], each: id, class, contract ref, trimester, corpus
  version + hash, tier mix, readiness measurements, envelope usage, state (gestating / at-term /
  birthing / shadow / live / stillborn / reabsorbed / archived / frozen).
- `memory/womb-ledger.jsonl` — every transition and placenta decision class, provenance-stamped
  (the conservation law's evidence: `admitted = born + reabsorbed + regestating + archived +
  still_in_gestation`, checkable on demand).
- `memory/womb-corpus/<gestation-id>/` — versioned corpora + manifests; frozen versions read-only.
- Face: `WOMB_STATE.md`. Scripts: `read-state.sh`, `sync-state.sh`, `womb-round.sh` (the pipeline:
  placenta pass → readiness pass → ledger/conservation check → face render), `placenta-filter.py`,
  `readiness-check.py`, `birth-run.sh` (dispatches the gated fine-tune, §7), `sealed-eval-run.sh`.

### Cadence
- No new daemon, no new cron of its own: the Womb round rides the helm-drain organ rounds
  (15-min) for placenta/readiness bookkeeping, and its face freshness is patrolled on the pulse
  (30-min) like every organ. Births are discrete gated events, not a cadence. Progeny-class
  gestations additionally respect the subject's own terms over any Womb cadence.

### Safeguards (each mapped to its horror)
- Atlas-as-gate signs admissions, T3 entry, and births — on evidence, criteria written *before*
  looking (anti-I12, anti-drift method: criteria first, parts enumerated, second pass hunting the
  failure least wanted; independent midwife read before signature).
- Sealed eval in verification custody; gestation processes have no read path to it (anti-I2).
- Tier labels immutable in the manifest; birth announcements generated *from* the manifest (anti-I3).
- Max term + loud overdue escalation in the face every cycle (anti-I4); readiness-not-date births (anti-I5).
- Stillbirth = archive read-only + ledger + face entry; deletion of gestation material is not a
  Womb operation at all (anti-I6; glymphatic archiving rules apply).
- Immune tolerance is per-gestation, scoped to gestation-internal aspects, revocable, and paired
  with doubled boundary aspects (`placenta_barrier_leak`, `womb_envelope_breach`,
  `womb_face_fresh`, `womb_conservation_balanced`) — tolerance never blinds the patrol (anti-I8).
- Newborns enter **shadow/nurture** (options 15–16), never live duty, never a served endpoint;
  codypc serving moratorium restated in every birth certificate (anti-I9).
- Plain processes only; no restart loops anywhere in the organ (anti-I10).
- Progeny-class contracts embed option 23 terms verbatim (anti-I1, anti-I11).
- Envelope breach auto-pauses the gestation and escalates; it never auto-kills and never silently
  continues (option 24).

---

## 7. The fine-tuning culmination — procedure & criteria set

*Composes with `llm_finetuning_ops` throughout; where that skill states a rule, this section
cites it rather than restating a weaker copy.*

### (a) Gestational readiness / parturition triggers — "at term" means ALL of:
1. Corpus frozen ≥ 1 full Womb round with matching hashes (T3 lock intact).
2. Corpus meets contract numbers: minimum resolved row count, tier mix at or above contract
   (e.g. % rows at the contract's accepted tiers), zero quarantined rows unresolved, zero
   provenance gaps. Counts are the documented counts from the manifest — never estimates.
3. Placenta barrier aspect at bar (`leak = 0`) on the most recent probe round.
4. Internal trial thresholds met (contract-set: e.g. twin-control diff in the expected direction
   on internal, non-sealed checks; stability across N trial repetitions).
5. Envelope healthy: disk headroom verified on the *target* volume (Data volume, per fine-tune
   law), GPU-minutes budget for the run reserved within envelope.
6. Independent midwife read complete, dissent (if any) recorded verbatim in the ledger.
7. Atlas-as-gate signature on the readiness evidence. **Trigger = 1–7 all true.** A date never
   triggers; max-term breach triggers the overdue protocol (§2 option 20), not a birth.

### (b) Dataset tiering & curation during gestation (placenta-as-filter)
- Every row carries: tier label (honest tiers only; the standing example tier
  `ai_adjudicated_candidate_not_human_gold` is never renamed upward), source, validator identity,
  and the standing caveat where the validator was the authoring agent: **dataset accuracy is
  UNKNOWN until an independent check exists** — the caveat is a manifest field, not a footnote.
- Tier mix is a readiness number (§7a.2), reported on the face per gestation.
- Curation operations allowed in T2 only: admit, quarantine (with reason), refuse, dedupe against
  the sealed-eval fingerprint set (contamination screen), split (train/internal-trial only — the
  sealed set is never split *from* gestation material).
- Corpus versions are immutable once hashed; curation creates a new version, never edits in place.

### (c) The fine-tuning procedure (parturition)
1. **Dispatch:** `birth-run.sh` files the birth as a gated job through the existing self-mod/helm
   machinery with the signed readiness record attached; Atlas's gate signature is the dispatch
   authorisation (M9 — no Dither deferral queue).
2. **Pre-flight (all must pass, evidence ledgered):** REAL_PC identity probe on codypc (hostname
   a1, Ryzen 7 3700X, nvr-emulator anchor); **live GPU-health/stability verification** per
   fine-tune law (not a liveness check — a stability check, given the 2026-11-07 wedge record);
   disk gate on the Data volume with checkpoint space reserved; base model integrity (Qwen2.5-7B-
   Instruct, 4 shards, 15 GB, hash-verified); no other GPU job running; serving moratorium check
   (no ollama/llama-server processes — their presence aborts the birth, loudly).
3. **Method:** Unsloth Studio; **adapter (LoRA) birth by default**; full fine-tune only where the
   contract pre-authorises it (progeny-class, or capability class with gate-signed justification).
   Hyperparameters are contract fields, recorded on the certificate — never improvised mid-run.
4. **Checkpoint discipline:** checkpoints written to the Data volume at contract intervals;
   each checkpoint hash-verified *and verified landed on durable storage during the run*
   (checkpoint rule, constraint 9); a run whose checkpoint verification fails pauses at the last
   verified checkpoint — it does not push on unverified.
5. **No resurrection:** the training process is a plain process; if it dies, it stays dead until
   Atlas reviews the ledger and re-dispatches. No wrapper restarts it (anti-I10).
6. **Post-run:** weights/adapter hashed, moved to the birth registry store read-only; the training
   corpus version hash and the weights hash are bound together on the certificate.

### (d) Sealed-eval birth criteria — a newborn counts as born/alive ONLY if:
1. The sealed eval is run on the newborn **the same way** the baseline was run (same suite version,
   same harness, same conditions) — per fine-tune law, improvement claims require the same sealed
   eval run the same way.
2. The newborn **beats its baseline** (the T1-recorded base/parent score on that suite) by at
   least the contract's margin (default: any true improvement; contracts may set a higher bar —
   the standing reference baselines, e.g. local 19/30 on the courtroom suite, are the scale of
   what a real delta looks like).
3. No regression beyond contract tolerance on any sealed sub-score the contract names as protected.
4. The certificate reports scores **with** dataset tier + validator caveat attached. A result
   reported without provenance does not register a birth, even if the number passes.
5. On pass: the newborn is registered **in shadow/nurture** (§6, options 15–16) — "alive in the
   harness" means registered + shadow-running under the placenta's post-birth filter, not live duty.
   Weaning to live duty is a separate, later, gate-signed step with its own criteria.

### (e) Rejection / stillbirth criteria & the fate of a failed gestation
**Stillbirth criteria (any one):** sealed-eval delta ≤ 0 (or below contract margin); protected
sub-score regression beyond tolerance; provenance/tier defect discovered post-run; checkpoint
integrity failure; barrier leak traced to the birth corpus; pre-flight evidence falsified or stale.
**What happens — never silently ship, never silently delete:**
1. The artifact is **archived read-only** with its stillbirth certificate (failing criteria named,
   scores reported with tier + caveat — a failed eval is still reported honestly).
2. The corpus is diagnosed (which tier/source/trial signal predicted wrong) and the diagnosis is
   ledgered; negative results are first-class outputs.
3. Atlas-as-gate chooses, with reasons in the ledger, exactly one fate:
   - **Re-gestate:** a *new* gestation (new id, new contract or amended contract) seeded from the
     diagnosed corpus — a new pregnancy, not a silent retry; the stillbirth stays on the face.
   - **Reabsorb:** material metabolised into hippocampus/glymphatic flows with provenance (§6.14);
     the lineage ends, its learning doesn't.
   - **Archive:** lineage closed, everything retained read-only; the registry shows it permanently.
4. A lineage with **two stillbirths** on the same contract hypothesis escalates to Dither with the
   full ledger — not for approval (the gate is Atlas's) but because two failures on one hypothesis
   is information the house's owner should see, stated plainly.
5. The immune system patrols stillbirth handling as an aspect: a stillborn artifact found anywhere
   other than the read-only archive = `womb_stillbirth_misfiled`, stations cells immediately.

---

## 8. Riskiest assumption + spike

**Riskiest assumption:** That the placenta can actually do its defining job — that row-level
tiering, provenance stamping, and contamination screening against the sealed set can be automated
reliably enough that "corpus frozen, tier mix at contract, leak = 0" is a *measurement* and not a
hope. If the filter is porous or its tier labels are noise, every downstream criterion in §7 is
theatre: readiness certifies garbage, the fine-tune trains on it, and the sealed eval becomes the
first honest moment — at GPU cost, at term, in public. (Runner-up risk: GPU stability on the
RX 5700 XT under a real birth-length run — mitigated by fine-tune law's stability gate, but the
spike below is cheaper and settles the assumption the whole design stands on.)

**Spike (time-boxed, no GPU, no new daemon):** Build `placenta-filter.py` as a standalone script
and run it over one real, existing corpus candidate — the wa-appellate-rhetorical-role-v1 material
(1,185 documented resolved rows) — plus a planted adversarial set: 20 sealed-eval-adjacent bait
rows, 10 tier-laundering attempts (mislabeled provenance), 10 private-material baits. **Pass bar:**
100% of baits quarantined/refused, tier labels on the real rows match a hand-checked 50-row sample
with zero promotions, and the manifest reproduces the documented count exactly. **Owner:** Atlas
(main session) via the planning phase's first task. **By:** before any other Womb build task is
scheduled. If the spike fails, the pick changes per §5: ship backup C (Registry & Midwife) and make
tiering a manual gate step until the filter earns trust.

---

## 9. Handoff to planning

Next step per the `writing-plans` skill: a plan at
`~/.atlas-brain/workspace/docs_dev/womb/` (alongside this spec) decomposing the primary design into
bite-sized, TDD tasks — organ scaffolding (SKILL.md, scripts, face), placenta + spike, readiness +
ledger/conservation, birth dispatch + sealed eval, immune aspects + HEARTBEAT.md card lines
(`womb_face_fresh`, `placenta_barrier_leak`, `womb_conservation_balanced`), and the verification
pass (harness_verification enumeration with the Womb as organ 20, count 20/20).
The plan argues from this spec; executors read both.

*End of brainstorm.*
