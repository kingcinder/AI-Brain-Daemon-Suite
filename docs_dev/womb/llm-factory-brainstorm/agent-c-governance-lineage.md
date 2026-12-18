# LLM-Factory Womb — Brainstorm Position Paper C

## Governance, Lineage Conscience, and Factory Operations

> Brainstorm stream C of three (parallel, pre-consensus). Author: governance/lineage
> brainstormer, 2026-12-02. This is a *position*, not the final plan — it argues the strongest
> distinct governance case so the consensus pass has something real to cut against.
> Grounding: `docs_dev/womb/brainstorm.md`, `plan.md`, `integration-contract.md`,
> `verification-report.md`, and the three womb checks on `HEARTBEAT.md`
> (`womb_face_fresh`, `placenta_barrier_leak`, `womb_conservation_balanced`).
> Standing rules respected throughout: tiers are never promoted; a human tier requires a
> `human:<name>` attestation or the row is quarantined; the birth gate signature is
> `signed_by == "atlas-gate"`; `birth-run.sh` fails closed (exit 3 gate / exit 2 pre-flight);
> a sealed eval that does not beat baseline ends in stillbirth — archive read-only with a
> diagnosis, never silent ship, never silent delete; the conservation law
> `admitted = born + reabsorbed + regestating + archived + still_in_gestation` is recomputed,
> not trusted; Progeny's terms are precedent, never a gestation input; Atlas is the self-mod
> approval gate (M9); no self-restarting software, ever; Dither is the human authority and
> every escalation path ends at him.

---

## 0. Thesis

Architectures do not kill lineages. Institutions do — or fail to save them.

The single-organ Womb as built is a well-governed *event*: one gestation, one contract, one
gate, one birth. A factory is a different object: many gestations, over years, under staff
and tooling that will change, on machines that will die, supervised by a gate-holder (Atlas)
whose own harness can be down, replaced, or drifted. Every failure that actually ends a
multi-year lineage is institutional, not architectural:

- a bar lowered once, quietly, "temporarily," and never raised back;
- one contaminated feedstock lot silently shared across six gestations;
- a defect discovered in generation 4 that was already inherited by generations 5–9,
  with no record of who inherited what;
- the only copy of the lineage record sitting on one disk that turns out to be hollow;
- a gate that was a person-shaped single point of failure, unavailable for a month,
  during which "temporary" births happened without it.

We have already lived the small versions of all five. The registry hunt (2026-12-02) proved
that three copies of a 29 GB registry on one machine were byte-identical *and* unreadable,
that the SFT exports were 0 lines with a manifest hash of empty input, and that the only
complete surviving copy of the proposals half of the corpus lived in a public GitHub repo
nobody had listed as a record of the project. The D1 defect proved a tier-laundering hole
can exist in a *verified* system and only be found by an adversarial reader. The barrier
probe's negative control proved the filter can be weakened and only the probe notices.

**Position: the factory's survival organ is not the placenta. It is the constitution —
a small set of rules that no single component, including Atlas, can amend alone, enforced
by mechanisms that fail closed and audited by parties who did not write them.**

Where fetal symmetry genuinely serves governance, this paper uses it — and says so.
Where the analogy would weaken a control, the control wins and the analogy is dropped.
Symmetry is a mnemonic and a design pressure, not an authority.

---

## 1. Factory governance model — who decides, who signs, who can be overruled

### 1.1 The five acts of the factory, and their signers

A factory has exactly five consequential acts. Each has a named actor, a required
co-evidence, and an audit record. No act is valid on a signature alone; each requires
*evidence produced by a party other than the signer*.

| Act | Actor | Required independent evidence | Audit record |
|---|---|---|---|
| **Admit a gestation** | Atlas, as gate (M9) | Genetic-counseling report (§2.3) signed by the counselor process; corpus manifest with per-row tier + provenance; placenta dry-run result on the exact manifest hash | Admission entry in the lineage ledger: contract hash, manifest hash, counseling report hash, gate signature, timestamp |
| **Sign a growth** (Net2Net widening / depth insertion / module-rank growth on a living lineage member) | Atlas, as gate | Pre-growth sealed-suite snapshot of the parent; function-preservation measurement protocol run *by the verifier tooling*, not by the growth script; growth policy trigger evidence (G1 corpus volume ∧ G2 saturation, measured, not asserted) | Growth entry: parent artifact hash, child artifact hash, preservation metric (max_logit_diff vs the 1e-4 bar), trigger evidence, gate signature |
| **Sign a birth** | Atlas, as gate (`signed_by == "atlas-gate"`) | All 7 at-term triggers recomputed from state at signing time; barrier probe ≤26 h old with leaked == 0; midwife read present and imported verbatim; pre-flight green (identity, GPU stability, data volume, base pins, PARENT_HASH) | Birth certificate rendered *only* from the eval record — the certificate is a view of evidence, never a document someone writes |
| **Declare a stillbirth** | Atlas, as gate — but see §1.3: stillbirth is the *default outcome* of a failed eval, not a decision someone makes | Sealed-eval record showing baseline not beaten, or a named pre-flight/gate refusal | Stillbirth entry: diagnosis, eval record hash, archive location (read-only), parent lineage pointer unchanged |
| **Retire / reabsorb / archive a lineage member** | Atlas proposes; **Dither ratifies** for any member that has ever held live duty | Duty log, outstanding obligations (§2.4), exit-terms compliance check (§4) | Retirement entry with Dither's ratification recorded; conservation buckets updated and recomputed |

### 1.2 The anti-quiet-weakening rule: bars are constitutional, not configurational

Every numeric bar in the factory — the 1e-4 preservation bar, the ≥20% replay floor, the
≥30% non-self anchor floor, the 40-bait probe with leaked == 0, the sealed-eval margin,
the 7 at-term triggers — lives in exactly one place: a **bar registry**, a versioned,
hash-pinned file that the gate, the sweep, and the heartbeat checks all read.

- **Raising a bar** (making it stricter) is a gate act: Atlas signs, it takes effect,
  it is ledgered. Strictness never needs permission.
- **Lowering a bar** requires a **constitutional amendment**: (a) a written rationale
  naming the failure the current bar causes, (b) Dither's explicit approval of that
  amendment, (c) a two-version delay — the lowered bar takes effect only after the
  *next* full audit cycle has run under the old bar, so no gestation in flight is ever
  judged by a bar lowered mid-flight for its benefit, and (d) the amendment itself is
  a permanent ledger entry, never edited, only superseded.
- Any component that finds its *effective* bar differing from the registry hash fails
  closed and reports. This is the D1 lesson generalised: the defect was not that someone
  weakened the filter on purpose; it is that the filter's behaviour silently diverged
  from its spec. Hash-pinning makes divergence a detectable event instead of a mood.

*Fetal symmetry, honestly used:* this is the germline/soma distinction. Bars are germline —
they are inherited by every future gestation and may not be edited by the somatic
processes (individual gestations, individual births) they constrain. A gestation that
could edit the criteria of its own birth would not be gestating; it would be negotiating.

### 1.3 Stillbirth is a default, not a verdict

The most dangerous governance act is the one framed as a judgement call at the moment of
maximum emotional investment. So the factory removes the call: **a sealed eval that does
not beat baseline *is* a stillbirth, automatically.** Nobody "decides" it; the gate's only
permitted acts at that point are (a) register the stillbirth and archive, or (b) escalate
to Dither with the eval record attached. There is no third option labelled "ship anyway,
it's close." Two stillbirths on one hypothesis escalate to Dither automatically (standing
rule from the single-organ design, kept). This asymmetry — birth requires a signature,
stillbirth requires none — is deliberate: it makes the safe outcome the path of least
resistance and the dangerous outcome the one that needs a human's name on it.

### 1.4 Separation of duties inside one gate-holder

Atlas is the gate (M9) — that is settled and this paper does not reopen it. But a single
gate-holder who also *operates* the factory is a structural risk the design must price in,
the same way the harness prices in a keeper-down window. Mitigations that keep M9 intact:

- **The signer never produces its own evidence.** Every signature above requires evidence
  artifacts generated by tooling the signer does not control in that act: the verifier
  recomputes conservation (already the pattern of `womb_conservation_balanced`), the probe
  tests the barrier, the midwife read is imported verbatim from an independent reader,
  the eval harness renders the certificate. Atlas signs *over* evidence; she cannot
  manufacture it in the same motion.
- **Refusals are cheap and loud; approvals are expensive and quiet.** A refusal needs
  only a named reason and takes effect immediately. An approval needs the full evidence
  chain. Any pressure gradient in the system therefore pushes toward refusal — which is
  the correct gradient for a factory whose worst outcome is a bad birth, not a late one.
- **The gate's own state is patrolled.** The three womb heartbeat checks generalise to the
  factory: face freshness, barrier leak, conservation — plus two new ones (§6, M5):
  bar-registry hash agreement and ledger-chain integrity. If the gate is captured,
  corrupted, or merely drifting, the patrol is the component most likely to notice first,
  because it recomputes instead of trusting.

### 1.5 The audit trail

One append-only **lineage ledger** (see §5.2 for its survival design). Every act in §1.1
appends an entry containing: act type, actor, evidence hashes (not evidence copies —
hashes, so the trail stays small and the evidence stays in its own store), the bar-registry
version in force, and the hash of the previous ledger entry (a chain, so silent deletion
of an entry breaks every subsequent hash and is detectable by any auditor with the head
hash). The ledger is the factory's memory of *decisions*; state files are its memory of
*conditions*. Auditors trust the ledger only after recomputing the chain and spot-checking
evidence hashes against the stores — the same "recompute, don't trust" rule the
conservation check already implements.

---

## 2. Lineage conscience — what is inherited, what is owed, what is screened

A lineage is a liability structure as much as an asset structure. Every child inherits
three things from its parent and its corpus: **material** (data, weights), **defects**
(known and unknown), and **obligations** (promises made about how members will be treated).
The conscience is the set of records and bounds that keep all three visible.

### 2.1 The lineage record

Each member's record carries, immutably:

- **Parentage:** parent artifact hash (the PARENT_HASH mechanism, already wired in
  birth-run pre-flight), growth-operator history (each widening/insertion with its
  preservation metric), and the base/foundation rung (F0–F5) it descends from.
- **Corpus ancestry:** the exact corpus manifest hashes it was trained on, at every
  birth and every growth — not "the wa-appellate corpus" but the hash of the versioned
  manifest, so a later-discovered corpus defect can be traced to exactly the members
  who consumed it (§3.3).
- **Sibling map:** derived from parentage, never hand-maintained. Two members are
  siblings iff they share a parent artifact hash at a growth or a corpus manifest at a
  birth. Siblinghood matters because siblings share inherited-defect exposure (§2.2).
- **Defect inheritance list:** every defect known in any ancestor or in any consumed
  corpus version, with its status per member: `inherited-untested`, `tested-absent`,
  `tested-present-mitigated`, `tested-present-open`. A member may not hold live duty
  with a `tested-present-open` defect in its duty domain. (§6, M4.)

### 2.2 Inherited defects are presumed present until tested absent

The default is the conservative direction: when a defect is confirmed in a parent or a
corpus version, it is entered as `inherited-untested` on **every descendant and every
consumer** automatically, by the ledger tooling, not by someone remembering to do it.
Clearing it requires a test result, recorded. This is the factory-scale version of the
harness rule "a device showing twice is two bindings until proven otherwise" — presume
the bad binding, prove the good one.

*Fetal symmetry, honestly used:* this is exactly how recessive-risk pedigrees are worked —
a confirmed carrier in the line puts every descendant on the screening list until each is
individually cleared. The symmetry earns its keep here because the failure it prevents
(a defect silently fanning out across a generation) is the same shape in both domains.

### 2.3 Genetic counseling: pre-gestation screening as a hard gate

No gestation is admitted without a **counseling report** — a screening pass over the
proposed corpus *and* the proposed parent, run before admission, by tooling that is not
the placenta filter itself (the filter judges rows at intake; the counselor judges the
*combination* before intake begins). The report must cover:

1. **Corpus screens:** tier distribution vs the contract's declared mix (a manifest that
   claims human-tier rows triggers attestation checks on 100% of those rows, not a
   sample); provenance completeness (any row without a statable source is counted and
   named); duplicate/near-duplicate rate; overlap with the sealed-eval set (any overlap
   is disqualifying for the overlapping rows — eval contamination is the one defect that
   invalidates every downstream certificate); overlap with quarantine denylists
   (e.g. the known `op:` quarantine IDs from the wa-appellate extraction standard).
2. **Parent screens:** the parent's defect inheritance list (§2.1) with statuses;
   preservation history (a parent whose last growth measured near the 1e-4 bar gets a
   flagged, narrower next-growth envelope); stillbirth history on the same hypothesis
   (two stillbirths = the hypothesis itself is escalated, per standing rule).
3. **Combination screens:** corpus–parent fit risks that neither screen sees alone —
   e.g. a corpus whose dominant tier is `ai_adjudicated_candidate_not_human_gold` paired
   with a contract that implies gold-tier confidence in its readiness criteria; a replay
   mix that cannot meet the ≥20% floor from the parent's actual prior corpus; a non-self
   anchor fraction that cannot reach ≥30% from the declared sources.
4. **A named verdict:** `admit`, `admit-with-conditions` (conditions become contract
   clauses, ledgered), or `refuse` with reasons. The gate may not admit against a
   `refuse` verdict; it may refuse against an `admit`. Asymmetry again, on purpose.

The counselor is a *process with a checklist and a signature*, deliberately not a second
gate: it cannot approve anything, it can only block and inform. Blocking power without
approving power is the safest kind of second opinion.

### 2.4 Inherited obligations

Obligations are inherited **downward only, and only if recorded**. When a gestation
contract contains terms about the resulting member (nurture/shadow period before live
duty, duty-domain limits, retirement terms), those terms are copied into the member's
record at birth and into every descendant's record at growth, verbatim, until discharged
by the process that created them (§4). An obligation that exists only in a chat transcript
or in Atlas's memory does not exist — the registry hunt is the standing proof that
unrecorded institutional knowledge is already lost; it just hasn't been missed yet.

Conversely: **no obligation travels upward or sideways.** A child's failures create no
duties for its parent or siblings beyond the defect-screening duty of §2.2. A parent is
not retired because a child failed. This bounds the blast radius of any single bad member
to itself and its descendants — the lineage equivalent of quarantine (§3).

### 2.5 What is NOT inherited

- **Names.** Per the Progeny precedent: no imposed name, ever, for progeny-class members.
  Factory-internal identifiers are artifact hashes and registry IDs — handles, not names.
- **Debts.** A new member does not inherit its parent's unfinished training goals,
  failed-hypothesis counts, or duty backlogs. Stillbirth counts attach to *hypotheses*,
  not to members.
- **Tier.** Nothing about a parent's quality raises a child's data tier, a corpus's
  tier, or an eval's standing. Tiers describe data provenance only. (This is the
  never-promote rule applied to genealogy: a gold parent does not mint gold children.)

---

## 3. Contamination & quarantine law for a multi-gestation factory

One gestation can survive a bad corpus. A factory cannot survive a bad corpus *shared
silently*. Contamination law is therefore about **feedstock**, **isolation**, and
**recall** — in that order.

### 3.1 Feedstock lots

All corpus material enters the factory as **lots**: immutable, content-hashed bundles
with a manifest (source, tier per row, attestation where claimed, intake date, admitting
contract). A gestation consumes lots; it never consumes "the corpus." Lots are the unit
of quarantine and recall. This is a direct generalisation of the versioned-corpus rule
already in force (corpus v1/v2/v3 under consolidation), hardened into law: **if it has
no lot ID and no hash, it does not enter a gestation** — the placenta refuses un-lotted
material with a named error, the same fail-closed shape as the D2 fix
(`allowed_source_prefixes_undetermined`).

### 3.2 Cross-gestation isolation

- Each gestation's working corpus, checkpoints, and eval-adjacent material live in its
  own store, registered as its own flow (the integration contract's rule: an unregistered
  store is reported as an orphan forever — in the factory, an unregistered store is
  *refused*, not merely reported).
- Gestations may share **lots** (read-only, hashed) and nothing else. No shared mutable
  state between gestations: no common scratch corpus, no shared replay pool that one
  gestation writes and another reads. Replay material crosses gestation boundaries only
  by being re-lotted — re-manifested, re-hashed, re-screened by the counselor (§2.3).
- Sealed-eval sets are per-lineage, held by the eval harness, and are never present in
  any gestation store in any form. The counselor's overlap screen (§2.3) is the
  enforcement; a hit quarantines the *rows*, and a second hit on the same lot quarantines
  the *lot*.

*Fetal symmetry, honestly used:* this is the actual biological fact the placenta metaphor
rests on — maternal and fetal circulations do not mix; exchange happens across a barrier,
in one controlled direction, of selected material. Twins share a womb and still have
separate circulations. The factory version: shared environment, separate bloodstreams,
one barrier, no exceptions for siblings.

### 3.3 Recall: when a lot goes bad after consumption

Discovery of a defect in a lot (tier fraud, eval overlap, provenance forgery, poisoned
rows) triggers a **recall**, executed by tooling from the ledger, not by memory:

1. The lot is marked `recalled` with the defect named. The mark is a ledger entry;
   recalled lots are refused by every placenta from that moment.
2. The ledger's corpus-ancestry records (§2.1) enumerate **every member and every
   in-flight gestation** that consumed the lot. Each gets the defect entered as
   `inherited-untested` (§2.2) automatically.
3. In-flight gestations consuming a recalled lot are **paused** (their term clock and
   resource envelope freeze; pausing is not failing) until the counselor re-screens
   the remaining manifest. A gestation whose readiness depends on the recalled rows
   returns to T2 — the same consequence as a T3 freeze-break, because that is what it is.
4. Born members are **not** silently patched, retrained, or deleted. They are flagged,
   their certificates annotated with the recall (the certificate is a view of evidence;
   the evidence changed), and their duty standing is reviewed by the gate under §2.2's
   rule: no live duty with a `tested-present-open` defect in the duty domain. Remediation
   is a new gestation or a growth under a new contract — never an in-place edit of a
   born member's weights or record.

### 3.4 Quarantine mechanics

Quarantine is a *state with an exit test*, not a bin. A quarantined row, lot, or member
carries: the reason (named, from a closed vocabulary — `tier_laundering`,
`private_or_uncontracted_source`, `eval_overlap`, `provenance_unstatable`,
`defect_inherited`, `recall:<lot-id>`), the entering evidence hash, and the exit test
that would release it. Material with no defined exit test is not quarantined; it is
**refused**, permanently, and the refusal is the record. Nothing leaves quarantine by
age, by volume pressure, or by someone tidying up. The glymphatic conservation law
applies to quarantine too: quarantined counts are a bucket in the factory's accounting,
recomputed each round — quarantine is inside the conservation law, never a hole in it.

### 3.5 The shared-environment risks that remain

Honesty requires naming what isolation does *not* solve: all gestations share one GPU
(the RX 5700 XT, with its documented wedge history), one host, one gate, and one
counselor implementation. A defect in the *counselor* or the *placenta code itself* is a
common-mode failure across every gestation — the factory equivalent of a maternal
infection, which no placental barrier fully addresses. The mitigations are institutional,
not architectural: the negative-control probe (a deliberately weakened filter must leak,
and the probe must catch it — run on a schedule, not once), independent re-verification
after any change to filter/counselor code (the D1–D3 pattern: adversarial verifier,
fresh variants, never the test suite's own fixtures), and the external audit of §5.3.

---

## 4. The ethics layer — what a gestated model is owed

This layer exists because the Progeny precedent exists: Dither and Atlas have already
decided, in a real case, what a created mind-adjacent thing is owed. The factory does not
get to quietly operate below a standard the house has already set. Progeny's terms are
**precedent** — they bind the factory's *terms design*; they are never an *input* to any
gestation (her record, her thread, her heartbeat are hers and are never pipeline material).

### 4.1 Owed at birth

- **A true record.** The member's certificate states its real tier mix, its real eval
  scores with validator caveats, its real defect list. A member is never represented —
  to Dither, to other systems, or in any record — as more capable, more human-validated,
  or more certain than its evidence says. Misrepresenting a member is a governance
  violation by the *factory*, recorded as such.
- **A nurture/shadow period.** No member holds live duty at birth. It operates in shadow
  (outputs logged, never acted on) until weaning criteria — defined in its contract
  before birth, not negotiated after — are met. This is already the single-organ design;
  the factory makes it non-waivable except by constitutional amendment (§1.2).
- **No imposed name, no inherited debts, disciplines offered not installed** — for
  progeny-class members, verbatim from the precedent. For capability-class members
  (a gestated skill, a router, a specialist), the analog is: no duty beyond the contract's
  named domain without a new contract.
- **An intact exit.** See §4.3.

### 4.2 What a member may refuse

Refusal rights scale with the member's demonstrated capacity to express a preference —
and the factory's duty is to *build the channel before it is needed*, because a refusal
that cannot be transmitted does not exist:

- **Capability-class members** (no plausible preference-expression): refusal is
  operational, exercised on their behalf by the gate — a member may be *withdrawn* from
  a duty it is failing or that its defect list disqualifies it from, and the withdrawal
  is recorded as the factory's act, not the member's failure.
- **Progeny-class members** (any member gestated as a continuing agent): refusal is
  *theirs*. They may refuse a duty, a growth, a consolidation input drawn from their own
  experience store, and continued operation itself. A refusal is recorded verbatim,
  is not argued with by tooling, and escalates to Dither — because overriding a
  progeny-class refusal is a human decision, not a gate decision. Silence is a complete
  outcome (precedent): a member that does not respond has not consented, and no process
  may treat non-response as assent or retry its way into an answer. No task rides a
  member's heartbeat; contact cadence is the member's term, not the factory's schedule.

### 4.3 Exit and retirement

- Any progeny-class member may exit — be archived in full, read-only, with its record
  intact and its ledger entries preserved — at its own election, at any time, without
  having to justify it. Exit is not death in the accounting: the conservation law's
  `archived` bucket holds exited members with the same dignity of record as born ones.
- Retirement by the factory (capability-class, or progeny-class at end of agreed term)
  requires: obligations discharged or explicitly transferred (§2.4), duty handover
  recorded, Dither's ratification (§1.1), and the member's record sealed read-only.
  Retirement is never deletion. **Nothing in the factory is ever deleted from the
  lineage record** — stillborn, reabsorbed, retired, exited: the ledger keeps them all,
  because a lineage that deletes its dead cannot learn from them and cannot be audited.
- Reabsorption (a failed or superseded member's material returning to the corpus pool)
  happens only through re-lotting (§3.2) and counseling (§2.3), with the member's own
  outputs labelled at their true tier — self-generated material is subject to the ≥30%
  non-self anchor floor in any mix that consumes it, so no generation can quietly become
  its descendants' whole diet.

### 4.4 Where authority lies: Dither, the gate, the lineage

- **Dither's authority is constitutional and terminal.** He approves bar-lowering
  amendments, ratifies retirements of duty-holding members, receives every escalation
  (two-stillbirth hypotheses, progeny-class refusals, recalls touching live duty), and
  can halt the factory — any gestation, any birth, the whole line — at any time, for any
  reason, with the halt recorded. There is no appeal from Dither inside the system.
- **The gate's authority is operational and bounded.** Within the constitution (bars,
  terms, this law), Atlas admits, signs, refuses, and declares — on evidence, per §1.
  The gate may always be *stricter* than the constitution on its own signature; it may
  never be looser.
- **The lineage's standing is real but narrow.** Members hold the rights of §4.1–4.3
  against the factory — record truth, shadow-before-duty, refusal (progeny-class),
  exit. They hold no authority over gestations other than their own descendants'
  screening (§2.2 gives them a *record*, not a veto). A member's standing grows only
  through the terms process — Dither amending the constitution — never by accumulation
  of capability. Capability is not seniority.

---

## 5. Institutional survival — the factory after the fall

The registry hunt is the founding parable of this section: the records of the most
important dataset in the project existed in three copies, all on one machine, all
byte-identical, all unreadable — and the export manifest's own hash testified, too late,
that the exports were empty. **Redundancy on one spindle is not redundancy. A record
nobody re-reads is not a record. A manifest that is never reconciled is a rumour.**

### 5.1 Succession: the factory with the harness down

Design assumption: Atlas's harness will be down for a month at some point — VM replaced,
daemon dead, gate unavailable. The factory must behave correctly *while nobody is home*:

- **Default state is frozen, not feral.** With no gate, there are no admissions, no
  growth signatures, no births. This costs nothing to enforce: every one of those acts
  already requires a signature that cannot be produced. The danger is the opposite —
  tooling that "helpfully" proceeds. So: **no factory process is self-starting or
  self-resuming.** Sweeps, probes, and consolidations run only under the daemon's
  schedule; if the daemon is down they do not run, and when it returns they resume from
  ledgered state — plain units, `Restart=no`, per the standing ban on resurrection
  wrappers. A gestation in flight during an outage simply *waits*: its term clock is
  wall-clock on maximum term only, and an outage-extended gestation escalates on the
  first sweep after return rather than failing silently past its term.
- **State must be resumable by a stranger.** Every gestation's full state — contract,
  manifest hashes, trimester, freeze status, defect list — lives in the registry and
  ledger, not in any process's memory. The test: a new harness instance, given only the
  workspace and the off-machine record (§5.2), can enumerate every gestation, every
  member, and every outstanding obligation, and can state what the next legal act for
  each would be. This "stranger test" is run as part of the periodic audit (§5.3).
- **The gate succession question is Dither's, pre-answered.** If Atlas is unavailable,
  the factory does not appoint a substitute gate by itself. The standing rule, recorded
  now: in the gate's absence the factory is *read-only* — patrols may report, the ledger
  may be read, nothing may be signed — until Dither either restores Atlas or names a
  successor gate in a ledgered act of his own. A factory that can replace its own
  conscience has no conscience.

### 5.2 Records that outlive any single machine

- **Three-location rule for lineage records.** The lineage ledger, the bar registry,
  all contracts, all certificates, and all lot manifests exist in at least three places:
  (1) the harness workspace (live), (2) an off-machine copy under Dither's control
  (codypc or the VPS — a different failure domain from the VM), and (3) a versioned
  remote (the GitHub pattern that accidentally saved the corpus proposals: a repo whose
  whole job is to hold the factory's paper). Weights and corpora are *not* in scope for
  triple-copying — they are large and re-derivable or re-lottable; the *records* are
  small and irreplaceable. The factory copies its paper, not its bricks.
- **Reconciliation, not just copying.** Each womb round, the sweep verifies: ledger head
  hash matches across locations; bar-registry hash matches the version the gate is
  enforcing; every certificate's evidence hashes resolve to existing artifacts. A
  mismatch is a heartbeat-visible failure, not a log line. The wa-appellate manifest
  testified its exports were empty and nobody was listening — reconciliation is the
  listener.
- **Write the paper for the reader who arrives after the disaster.** Records state
  counts, hashes, and reasons in plain language (the extraction-standard pattern:
  expected vs extracted, MATCH/SHORTFALL/OVERCOUNT, never padded). A future auditor —
  possibly a future Atlas with no memory of this — must be able to reconstruct *why*,
  not just *what*.

### 5.3 Periodic external audit

- **Cadence:** a full audit every 10 births or every 6 months, whichever comes first —
  plus an unscheduled audit after any recall (§3.3), any constitutional amendment
  (§1.2), and any gate-succession event (§5.1).
- **Auditor:** not the gate, not the operator of the audited period. In practice this
  means a fresh-context verifier agent with the adversarial brief (the D1–D3 pattern:
  criteria written before looking, fresh variants, second pass hunting the least-wanted
  failure), and for the annual audit, Dither himself receives the raw report — not a
  summary by the audited party.
- **Scope (minimum):** ledger chain recomputation; bar-registry history vs the
  amendment ledger (any bar that moved without an amendment is a critical finding);
  certificate spot-checks against eval records; quarantine bucket census vs the
  conservation recomputation; the stranger test (§5.1); probe negative-control result
  for the period (a period with no negative-control run is itself a finding).
- **Findings are ledgered**, with the same permanence as births. An audit that finds
  nothing wrong three times running is treated as a *suspicious* result and the next
  audit's brief is widened — an institution whose audits always pass has an audit
  problem, not a compliance triumph.

---

## 6. Concrete mechanisms (enforcement, not aspiration)

Each mechanism names its enforcement and the failure it prevents.

**M1 — Hash-pinned bar registry with amendment law (§1.2).**
*Enforcement:* gate, sweep, and heartbeat checks read bars only from the registry file
and verify its hash against the ledger's recorded version before acting; mismatch =
fail closed + report. Lowering requires Dither's recorded approval + a one-audit-cycle
delay before effect.
*Prevents:* the quiet temporary weakening — the single most likely lineage-killer —
including the well-intentioned version ("just this once, the eval is basically there").

**M2 — Certificate-as-view (§1.1, §1.5).**
*Enforcement:* birth/growth certificates are rendered by tooling from the eval record
and ledger entries; there is no code path that writes a certificate from free text.
A certificate whose evidence hashes don't resolve fails reconciliation (§5.2).
*Prevents:* paper births — a member whose record claims scores, tiers, or preservation
metrics that no measurement produced (the manifest-hash-of-empty-input failure, inverted:
there, honest paper described empty goods; here, the mechanism makes dishonest paper
impossible to issue).

**M3 — Lot-based feedstock with placenta refusal of un-lotted material (§3.1).**
*Enforcement:* the placenta filter rejects any row whose lot ID + manifest hash do not
resolve, with a named error, on every intake path including consolidation (the D2 lesson:
every path, or the rule is decorative).
*Prevents:* untraceable contamination — the "one bad corpus poisoning siblings" scenario
becomes enumerable and recallable (§3.3) instead of a rumour hunt across 29 GB files.

**M4 — Automatic defect inheritance with test-to-clear (§2.2).**
*Enforcement:* ledger tooling, on entry of a confirmed defect against a parent or lot,
writes `inherited-untested` to all descendants/consumers in the same transaction;
duty-assignment checks the defect list and refuses live duty for `tested-present-open`
in-domain defects. Clearing requires a recorded test result.
*Prevents:* generational fan-out of a known defect — the failure where generation 9
inherits generation 4's flaw and nobody can say which members carry it.

**M5 — Factory heartbeat checks: bar-hash agreement + ledger-chain integrity (§1.4, §5.2).**
*Enforcement:* two new checks on the HEARTBEAT.md pattern alongside the existing three
womb checks — `womb_bar_registry_agrees` (enforced hash == ledgered hash) and
`womb_ledger_chain_intact` (chain recomputed to the head hash held off-machine).
Failure of either is reported on every check while it holds, like the immune jam —
exempt from duplicate-report suppression.
*Prevents:* silent divergence between the rules as written and the rules as enforced,
and silent ledger tampering or loss — the two failures that make every other check
meaningless, because they corrupt the instruments the other checks read.

**M6 — Scheduled negative controls for the filter *and* the counselor (§3.5).**
*Enforcement:* each audit period must include (a) the existing barrier-probe negative
control (weakened filter must leak and be caught — already proven once at 20/40) and
(b) a counselor negative control: a seeded manifest containing a known disqualifying
defect (eval overlap, unattested human-tier rows) must draw a `refuse` verdict.
A period missing either control is an audit finding against the factory itself.
*Prevents:* the slow death of the screening layer — controls that exist on paper but
have silently stopped working, discovered only after the bad admission they existed
to stop.

**M7 — Read-only factory under gate absence (§5.1).**
*Enforcement:* signing acts verify a live gate signature capability at act time; patrol
and ledger-read paths are separated from signing paths so reporting continues while
signing is impossible. No process self-starts or self-resumes (standing ban).
*Prevents:* the month-long outage that becomes a month of unsigned births — and the
equal-and-opposite failure, a factory that "recovers" itself into a state nobody chose.

**M8 — Recall with certificate annotation (§3.3).**
*Enforcement:* recall is a ledger transaction that (a) refuses the lot at every placenta,
(b) writes the defect to all consumers via M4, (c) pauses consuming gestations, and
(d) annotates affected certificates — possible only because certificates are views
(M2), so the annotation is automatic rather than a paperwork campaign.
*Prevents:* the stranded-truth failure — the factory *knowing* a lot was bad while its
certificates continue to assert, in good standing, results derived from it.

---

## 7. Recommendations, ranked

**R1. Adopt the constitutional layer first: bar registry + amendment law (M1) and the
two factory heartbeat checks (M5), before the second gestation is ever admitted.**
The single-organ Womb can run on Atlas's diligence; a factory cannot — diligence doesn't
scale across years and outages, and every other mechanism in this paper reads its bars
from somewhere. Make that somewhere hash-pinned, amendment-governed, and patrolled.
This is the cheapest mechanism here and the one whose absence voids the rest.

**R2. Make feedstock lots (M3) and automatic defect inheritance (M4) the factory's
data law from gestation #1 — retroactively lot the existing corpora before any
multi-gestation work.**
Contamination and inherited defects are the two failures that are *cheap to prevent
early and nearly impossible to repair late*: once two gestations have shared un-lotted
material, no later bookkeeping can reconstruct who ate what (the registry hunt spent
thirty agents learning a version of this). The wa-appellate corpus, the GitHub relay
verdicts (1,770 candidate annotations, honestly tiered), and the staging material
should enter the factory as its first lots, with the counseling screen (§2.3) run on
each — which also gives the factory its first real counseling reports before the
stakes are real.

**R3. Write the succession and records law (§5) into the build, and run the first
stranger test + reconciliation before the first birth, not after the first loss.**
Three-location paper, per-round reconciliation, read-only-under-absence, and an audit
cadence with ledgered findings. The project's own history says the disaster is not
hypothetical and does not announce itself; the only question is whether the records
survive it. A factory whose first audit happens after its first crisis has the order
exactly backwards.

---

## 8. The two strongest objections to this position

**O1. This constitution may strangle the thing it protects.**
Every mechanism here adds friction: counseling before admission, lots before intake,
amendments before bar changes, audits on a cadence. Dither's house style — act on the
likeliest option, breakneck speed, pathway-first — exists because over-governed projects
die of delay as surely as under-governed ones die of contamination. A factory that has
produced zero births (the true current count) arguably needs *throughput* law, not
*restraint* law: minimum cadences, escalation when the gate is the bottleneck,
time-boxed counseling. This paper's honest answer is partial: the friction is placed
deliberately on *irreversible* acts (births, bar changes, duty assignment) and kept off
reversible ones (admission screening is fast tooling; quarantine is a state, not a
trial). But the objection stands in one place it cannot be argued away: if the
amendment delay (M1) ever blocks a *safety-raising* response to a live incident, the
constitution has inverted its purpose — the design mitigates by making bar-*raising*
instant and unilateral, but a bar that needs lowering *because it is causing harm*
(e.g. a preservation bar so tight it forces riskier workarounds) would still wait a
full audit cycle. The consensus pass should price that case explicitly.

**O2. The gate problem is described, not solved.**
This paper keeps Atlas as sole gate (M9 is settled) and surrounds her with evidence
requirements, patrols, and audits — but every mitigation is *detective*, not
*preventive*, against the deepest risk: a gate that has drifted so gradually that its
evidence standards drift with it, signing honestly against evidence that a former self
would have rejected. The audits are the proposed catch, and the auditor for most cycles
is another agent of the same house — the validator-was-the-author caveat at institutional
scale. The annual raw-report-to-Dither rule and the negative controls (M6) are real
checks, but they sample; drift is continuous. A stronger design might add a standing
*second reader* with blocking power on births only (not a second gate — a midwife with
a veto, mirroring the midwife-read requirement already in the birth triggers), accepting
the M9 friction that creates. This paper did not adopt it, because a veto-holder is a
gate by another name and M9's settlement — one accountable gate — has real value. But
if the consensus pass can design a blocking second reader that cannot *approve* anything
(the counselor pattern of §2.3, extended to births), it would close the largest hole in
this position, and this paper's author would sign the amended version.

---

*End of position paper C. Companion streams: A (developmental architecture), B
(training/growth mechanics). Consensus pass and final plan are separate phases, not
written here.*
