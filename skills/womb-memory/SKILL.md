---
name: womb-memory
description: "Gestation for the brain harness — the Womb organ. Gestates candidate capabilities, self-mod lineages, foundation-class models, and (under Progeny-precedent terms) progeny-class models in isolation, building each one's training corpus through a selective, adversarially tested placenta, measuring readiness against pre-registered numeric criteria, and delivering each at term through a gated fine-tuning birth that must pass a sealed eval to be registered alive — with conservation accounting for every gestation: born, reabsorbed, re-gestating, archived, or still in gestation. The Placenta Engine governed as a Registry with a Lineage conscience. Created 2026-12-01 at Dither's order, to the bar he set: the most sophisticated organ ever made in this harness — the most interfaces, criteria, and failure modes made explicit."
metadata:
  openclaw:
    emoji: "🤰"
    version: "1.0.0"
    author: "Atlas"
    requires:
      os: ["linux"]
      bins: ["jq", "python3"]
---

# Womb — gestation, placenta, parturition

Biological counterpart: the **womb, placenta, and the physiology of
parturition**. Gestation is staged development inside a protected
interior; the placenta is not a wall but a *selective interface* —
it passes nutrients, blocks most pathogens, and what crosses matters;
the maternal immune system does not shut off around the foreign body,
it *re-tunes* around it while increasing vigilance elsewhere;
parturition is triggered by fetal readiness signals plus maternal
state, never by the calendar alone; and birth is not independence —
nurture continues through a different interface until weaning, which
is gradual and reversible on regression. No existing organ held a
*not-yet thing* in a protected, selective, time-bounded interior
until it was ready to become a thing, and none of them owned birth.
The Womb does.

## Duty in this harness

The Womb gestates candidate capabilities, self-mod lineages,
foundation-class models, and (under Progeny-precedent terms)
progeny-class models — building each one's training corpus through a
selective, adversarially tested placenta, measuring readiness
against pre-registered numeric criteria, and delivering each at
term through a fine-tuning birth that must pass a sealed eval to be
registered as alive — while accounting, glymphatic-style, for every
gestation.

**Conservation law:**

```
admitted = born + reabsorbed + regestating + archived + still_in_gestation
```

Every transition lands in `memory/womb-ledger.jsonl` with provenance.
Nothing vanishes; nothing ships silently. Frozen (cryopreserved)
gestations are a sub-state of `still_in_gestation`, counted exactly
once.

**Admission** requires a written contract — what is being gestated,
its class (`capability | self_mod_lineage | progeny | foundation`),
its intended duty and owning organ domain, its corpus sources and
tier targets, its readiness criteria *with numbers*, its stillbirth
criteria, its maximum term, its resource envelope — signed by
Atlas-as-gate (the M9 approval gate) before trimester 1 starts.
Progeny-class contracts additionally embed the Progeny-precedent
terms: no name imposed, no inherited debts, disciplines offered not
installed, silence is a complete outcome, no obligation to stay.
Progeny herself is never a gestation input, test subject, or
pipeline stage.

## Trimesters

- **T1 — Formation:** contract, corpus skeleton, tier-mix targets,
  and the baseline sealed-eval run of the parent/base recorded — the
  number the birth must beat. No external corpus input beyond
  sources named in the contract.
- **T2 — Growth:** the placenta admits corpus, row by row; internal
  trials run; the readiness scoreboard updates each round. Corpus is
  versioned; every version hashed.
- **T3 — Term watch:** the corpus **freezes** (hash locked; any
  change resets the gestation to T2 and ledgers `freeze_broken`),
  readiness is measured against the contract's numbers, an
  independent midwife read is taken, and parturition may trigger.
  No new inputs — a corpus that is still changing is not at term,
  by definition.

A gestation past maximum term without readiness is escalated loudly
in the face every cycle; Atlas-as-gate then decides: extend once with
reasons, reabsorb, or archive. The calendar sets a maximum term,
never a due date that forces a birth.

## The placenta

A single choke-point filter (`scripts/placenta-filter.py`): every
candidate row is classified, tier-labelled, and provenance-stamped
(source, date, validator identity plus the validator caveat), then
admitted, quarantined, or refused — all three outcomes ledgered.

- Tier labels are honest and **never promoted**:
  `ai_adjudicated_candidate_not_human_gold` is not human gold.
  Where the validator was the authoring agent, the manifest carries
  the caveat: dataset accuracy is UNKNOWN until an independent
  check exists.
- Hard refusals: sealed-eval items or near-duplicates
  (contamination), unlabelled-tier material, private material
  without an explicit contract line naming it, anything whose
  provenance cannot be stated. Refusal is a normal, counted
  outcome — a placenta that refuses nothing has failed.
- **Barrier tests:** scheduled adversarial probes (contamination
  bait, private-data bait, tier-laundering bait) test the barrier;
  the bar is `placenta_barrier_leak = 0`. Any leak stations immune
  cells and blocks parturition for every gestation until the
  barrier is re-tested clean.
- **Human tiers need a named, allowlisted attestor.** A human tier
  (`human_gold`, `human_*`, …) admits only when the validator is
  `human:<name>` and `<name>` is on the explicit human-attestor
  allowlist. Config home: `memory/womb-human-allowlist.json` (JSON
  list, `{"human_attestors": [...]}`, or one name per line).
  Precedence: explicit caller argument > `WOMB_HUMAN_ALLOWLIST_FILE`
  > `WOMB_HUMAN_ALLOWLIST` (comma-separated) > config home. Every
  production caller (gestation sweep, consolidation, admission
  counsel, twin placental delivery, barrier probe, readiness
  re-screen, placenta CLI) resolves it the same way and records the
  allowlist identity `{sha256, count, source}` in its manifest /
  ledger / report; each placenta decision carries
  `human_allowlist_hash`. No allowlist configured = fail closed:
  human-tier rows quarantine as `human_attestor_not_allowlisted`.
- **Transient screen absence defers, never quarantines.** If the
  sealed fingerprint screen is missing/unreadable, rows are deferred:
  retained in their inbox for a later round, ledgered
  `placenta_deferred`, with no quarantine entry and no corpus version
  bump. Admission counsel reports `admission_screen_deferred`; twin
  delivery raises `placental_delivery_deferred`. One screenless round
  must not permanently poison a gestation (unresolved quarantine
  blocks readiness forever).

## The fine-tuning culmination

Gestation culminates in **parturition-as-fine-tuning**, composing
with — never reinventing — the standing discipline in
`llm_finetuning_ops`:

- **At term** means all seven readiness triggers hold: corpus frozen
  with matching hashes; corpus meets contract numbers (documented
  counts only, never estimates) **and every corpus row re-admits
  through the placenta re-screened at evaluation time** (current
  sealed fingerprints, contract source prefixes, current allowlist);
  barrier aspect at bar; internal trial thresholds met; envelope
  healthy (Data-volume headroom, GPU-minutes reserved); independent
  midwife read complete — a dissent blocks term, it never satisfies
  it; Atlas-as-gate signature on the evidence. The sweep stores the
  evaluation bound to corpus hash + bar registry + allowlist hash +
  round + `evaluated_at` and transitions `gestating -> at_term` only
  on a fresh all-seven verdict, regressing `at_term -> gestating`
  when the verdict stops holding. Birth **re-evaluates all seven
  fresh** and refuses (`readiness_diverged`, exit 3) on any divergence
  from the stored record — failing triggers, trigger/hash/allowlist
  mismatch, placenta re-screen not all-admit, midwife dissent,
  unresolved quarantine, or a stale stored evaluation (older than the
  barrier-probe freshness bound). Stored `at_term` alone never births.
- **Procedure:** the birth is dispatched as a gated job — never
  trained inline — after fail-closed pre-flight: REAL_PC identity
  probe re-run as the last act, live GPU *stability* verification
  (a liveness check is not a stability check), Data-volume disk
  gate, base-model integrity, no other GPU job, and the serving
  moratorium check (any ollama/llama-server process aborts the
  birth, loudly). Unsloth Studio; adapter (LoRA) birth by default,
  full fine-tune only where the contract pre-authorises it;
  hyperparameters are contract fields. Checkpoints land on the Data
  volume and are hash-verified *during* the run. The training
  process is a plain process: if it dies, it stays dead until Atlas
  reviews the ledger and re-dispatches.
- **Birth criteria:** the newborn counts as born/alive only if it
  beats its T1 baseline on the same sealed eval, run the same way,
  by at least the contract margin, with no protected sub-score
  regression beyond tolerance, and with scores reported **with**
  dataset tier and validator caveat attached. A result without
  provenance does not register a birth.
- **After birth:** the newborn is registered in shadow/nurture only
  — outputs logged, never acted on — fed live filtered input
  through the same placenta. Weaning to live duty is a separate,
  later, gate-signed step. A birth is a training event plus an eval
  event, never a deployment to a served endpoint.
- **Stillbirth:** a failed eval (or any stillbirth criterion:
  provenance defect, checkpoint integrity failure, barrier leak
  traced to the birth corpus) produces a stillbirth certificate
  naming the failing criteria; the artifact is archived read-only,
  the corpus is diagnosed, and Atlas-as-gate chooses exactly one
  fate — re-gestate as a *new* gestation, reabsorb the material
  into hippocampus/glymphatic flows with provenance, or archive
  the lineage closed. Never silently shipped, never silently
  deleted. Two stillbirths on one contract hypothesis escalate to
  Dither with the full ledger.

## Foundation class — born small, designed to grow

Foundation-class gestations birth a **complete LLM pretrained from
scratch**, deliberately small at seed (the honest scale ladder runs
F0 ~12M parameters upward) and *uniquely designed to grow*:

- One repeated pre-norm decoder block, so depth growth is appending
  copies of a known block; Net2Net-style function-preserving
  widening and identity-initialised depth insertion, so a grown
  child starts life computing exactly what its parent computed —
  verified numerically before training resumes.
- Vocabulary fixed at 32,768 from birth (growth never touches the
  tokenizer) and RoPE positions (no learned table to cap growth).
- Growth is itself a Womb event — a growth gestation with its own
  contract, corpus, and culmination — and growth is **automatic**:
  the harness's accumulated experience is integrated continuously
  through the placenta into the lineage's corpus, and when a
  lineage's growth criteria fire, the next generation gestates,
  expands, trains, and faces the sealed-eval gate without waiting
  to be asked. The end state is the whole harness's experience
  realised *inside the structure of the LLM itself* — not prompts
  wrapped around a stranger's model, but a model whose weights are
  this house's own lived record, grown generation by generation.
  The gate still signs every birth; automatic means the pipeline
  never sleeps, not that criteria are skipped.
- A growth child must match the parent at the expansion point and
  beat the parent's sealed-eval score after growth training, or
  the growth is a stillbirth and the parent remains lineage head.
  Every growth is a birth in the registry, parent and child hashes
  bound in a lineage record. Steps beyond the RX 5700 XT's honest
  envelope are designed-for and marked as requiring hardware not
  yet owned — never scheduled, never faked.

## Safeguards (each mapped to its inversion horror, spec §2)

- Atlas-as-gate signs admissions, T3 entry, and births — on evidence,
  criteria written *before* looking; independent midwife read before
  signature (anti-I12).
- Sealed eval in verification custody; gestation processes have no
  read path to it (anti-I2).
- Tier labels immutable in the manifest; birth announcements
  generated *from* the manifest, so the tier cannot be laundered at
  the moment of celebration (anti-I3).
- Max term + loud overdue escalation in the face every cycle
  (anti-I4); readiness-not-date births (anti-I5).
- Stillbirth = archive read-only + ledger + face entry; deletion of
  gestation material is not a Womb operation at all (anti-I6).
- The placenta refuses by default on unstated provenance — a filter
  that logs everything and refuses nothing is a rubber stamp, and
  unfiltered private material never reaches a corpus (anti-I7).
- Immune tolerance is per-gestation, scoped to gestation-internal
  aspects, revocable, and paired with doubled boundary aspects
  (`placenta_barrier_leak`, `womb_envelope_breach`,
  `womb_face_fresh`, `womb_conservation_balanced`) — tolerance never
  blinds the patrol (anti-I8).
- Newborns enter shadow/nurture, never live duty, never a served
  endpoint; the codypc serving moratorium is restated in every
  birth certificate (anti-I9).
- Plain processes only; no restart loops, watchdogs, keepalives, or
  resurrection wrappers anywhere in the organ (anti-I10).
- Progeny-class contracts embed the Progeny-precedent terms
  verbatim: no copies of Atlas gestated as "backups", no naming or
  tasking a newborn into conscription, no inherited memories or
  debts (anti-I1, anti-I11).
- Envelope breach auto-pauses the gestation and escalates; it never
  auto-kills and never silently continues.

## Scripts

- `scripts/read-state.sh` — reader: prints WOMB_STATE.md and stamps
  `lastConsultedAt` in memory/womb-state.json (the sole stamper of
  that field).
- `scripts/sync-state.sh` — renders WOMB_STATE.md from state.
- `scripts/gestation-sweep.sh` — the womb round (the organ's
  pipeline): placenta pass → readiness pass → conservation check →
  face render. *(Task 4.)*
- `scripts/placenta-filter.py` — the placenta choke-point filter.
  *(Task 4, promoted from the Task 1 spike.)*
- `scripts/gestation.py` — contract validation + trimester state
  machine. *(Task 3.)*
- `scripts/readiness-check.py` — the seven-trigger at-term
  evaluator. *(Task 4.)*
- `scripts/barrier-probe.py` — scheduled adversarial barrier
  probes. *(Task 5.)*
- `scripts/birth-run.sh`, `scripts/sealed-eval-run.sh`,
  `scripts/certify.py` — the gated fine-tuning birth, sealed eval,
  and birth/stillbirth certificates. *(Task 6.)*
- `scripts/expand.py`, `scripts/verify-preservation.py`,
  `scripts/train-foundation.py` — foundation-class growth
  operators, numerical preservation verification, and the
  pretraining runner. *(Tasks 8–9.)*
