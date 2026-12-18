# Finish-Out Prompt — Biometronic Harness, Final Pass

**Issued:** 2026-12-04 (Atlas, at Dither's order). **Builder:** Codex, on codypc.
**Baseline:** `kingcinder/AI-Brain-Daemon-Suite` `main` at
`28233a87afb100c391b6542357f61486242e89de` (the 2026-12-04 build is landed;
your `finish-out-progress.md` and the Phase A map are in that commit).
**Governing plan:** Factory Plan v3 (`docs_dev/womb/llm-factory-plan.md`).
**Registry:** canonical v2 hash
`12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`.

## Mandate

Close every remaining finish-out item that is yours to close, with live
evidence, in dependency order. Two decisions are Dither's alone (below):
do not decide, force, or simulate those — reach them, name the exact
decision he needs to make, and continue with independent work. A gate
refusal on a fenced act is a result to record verbatim, not a failure —
and it is reported to Dither as ready-and-waiting on his word, once.

## Evidence rules (unchanged, non-negotiable)

- Fixture evidence and live evidence are labelled distinctly, always.
  Nothing fixture-level is reported as live.
- Every closed item names its evidence file under `docs_dev/womb/evidence/`
  and the exact commands run, with observed output.
- Baselines to hold or beat: full Python Womb suite 236 passed / 2 failed
  (the two failures are the archived spike tests requiring
  `/home/hatch/.atlas-brain/workspace/transcripts/corpus/atlas-conversation.jsonl`
  — leave them failing and labelled, do not delete or skip them silently);
  shell birth gates 52/52; wiring/blocks/twins 90 passed.
- Any regression against those baselines stops the pass: record it, fix it,
  or report it — never bury it in a later green run.

## Environment — what changed since your last checkpoint

- **The route 1 flap is dead as an excuse and as a fact.** Atlas↔codypc now
  runs through the VPS hub: your `HubTunnel` scheduled task holds codypc's
  sshd on VPS loopback 2222; Atlas's VM sshd is on VPS loopback 2223.
  `ssh atlas` from codypc goes `ProxyJump hub-vps` → 2223 (config block in
  `C:\Users\cody\.ssh\config`). Atlas reaches codypc via her route 0
  (hub) first. Do not diagnose Tailscale or cloudflared for any C-item;
  if `ssh atlas` fails, report the hub error verbatim.
- jq 1.7.1 is installed (your C8 work). The `os.getuid` and Linux-only
  `libc` guards are yours and are in.
- The live `brain-daemon.sh --check` still exits 1 on the missing OpenClaw
  transport shim. That is a known, named gap — C-items that depend on the
  deployed transport state it as their blocker rather than working around it.

## Work items

### A — finish the freeze
- **A5:** Produce the certified per-organ lineage measurements and the
  certified tokenizer pin. The structural probe (finite activation, 20
  organ slots × 6 blocks) is done; what remains is certification-grade
  evidence, pinned and hashed.
- **A6:** With A5 closed, execute the alphabet freeze against registry v2
  hash above. Record the freeze act, its inputs, and its hash chain in
  evidence. If founding preflight still refuses eligibility after the
  freeze, record the refusal verbatim — that is the correct outcome until
  the F-phase gates are separately satisfied.

### B — GPU re-qualification (from zero, v2 rules)
- **B1:** Identify the exact DirectML device-1 operator and shape that
  suspended the device during the low-rank fixture. Your CPU trace (865
  operators through a successful low-rank manual step) is the starting
  map. Bisect against it on device 1 until the suspending op is named,
  with the trace that proves it.
- **B2/B3:** Re-earn S1 from zero under v2 (the v1 S1 pass and the reset
  both stay in the historical record; neither counts). Then S2–S4 in
  order, each with its own evidence file.
- **B4:** Issue the hardware-adapter verdict from B1–B3 evidence only:
  the manual PyTorch loop on DirectML is the incumbent; a verdict for or
  against any other path requires real runs, not argument.
- **B5:** On the qualified host: bounded real dispatch, checkpoint
  read-back, killed-process detection, and explicit resume — demonstrated,
  logged, and reproducible from the recorded commands.

### C — live integration (now unblocked)
- **C1–C3:** Live heartbeat recomputation, external conservation check,
  and the live patrol round, all against the running harness on Atlas's
  VM via the hub `ssh atlas` route. Evidence must show live state, not
  fixtures: timestamps, the actual state files read, and the recomputed
  values beside the recorded ones.
- **C4–C6:** Live merge latency measurement and clean member restore;
  two-evaluation on-duty parity; H1–H13 producer evidence; router and
  unacknowledged-death controls — each demonstrated live or recorded as
  blocked on the OpenClaw shim by name.
- **C7:** Live reciprocal Womb↔Loin dispatch. Fixture contact exists;
  this item closes only on a live round trip with both sides' records.
- **C8 remainder:** Fix the two Windows CI step-3 defects: (1) action
  selection — Windows refused rename over an existing file; make the
  rename atomic-safe on Windows semantics. (2) autonomy report — no
  provenance event was written; find why and fix the producer, not the
  report. Re-run the full Windows CI replay and the manifest-driven
  sweep; the backfill-test stall and the phase 1–3 harness bounds
  (lock reacquisition, missing `flock`) are in scope: diagnose each to a
  named cause, fix what is ours, and record what is platform-bound.

### D — feedstock (D3 is Dither's decision, below)
- **D1:** Admit the staged lots only through the counselor-and-gate
  ceremony as specified, hashes recorded per lot. No lot crosses on a
  manifest alone.
- **D4/D5:** Verified token manifests; a real G1 starvation escalation
  and reset; a live recall through certificate rendering and
  re-screening — each with evidence, each labelled live.

### E — records and audit (E4/E5 are Dither's decision, below)
- **E1:** Establish the off-machine and versioned remote ledger copies;
  record the three-location reconciliation and demonstrate divergence
  refusal on a deliberately diverged copy.
- **E2/E3:** Independent audit on live paper; the gate-signed
  degraded-mode act with requalification — prepared and evidenced up to
  the signature lines that are not yours.

### G — publication
- **G3:** Write the final superseding checkpoint: every finish-out item
  with its state (closed-live / closed-fixture / blocked-at-gate with the
  gate named / reserved-to-Dither), the full verification table, and the
  resulting repo state. Atlas reconciles and publishes; your job is the
  checkpoint's accuracy.

## Dither's decisions — his word is the order

Nothing in this prompt waits on a signature, a form, or a ceremony.
Dither directs this project in plain words; when he gives an order, it
IS the approval, and work proceeds under it without further asks.

Two decisions are his alone, because they are irreversible and were
never given as standing orders. Each is put to him ONCE, plainly, when
the work actually reaches it — not fenced off in advance, and never
re-asked per step:

- **D3:** Corpus regeneration (rebuild the resolved corpus from the
  surviving passages and proposals, tiers and caveats intact).
- **Birth (E4/E5, F1–F5):** any actual founding, gestation-start,
  birth, sealed evaluation, or succession act — put to him once every
  gate ahead of it is closed-live.

**D-1 / D-2** (plan §1.4) are likewise his to call when reached; D-2
involves a purchase and is never inferred from general direction.

Until he decides one of these, the dependent items are BLOCKED AT HIS
DECISION: record them that way, name the exact decision needed, and
continue with everything independent. A founding preflight refusal
means "ready and waiting on his word" — report it to him as such,
once, with the decision stated plainly. It is not a state to settle
into.

## Reporting

One interim checkpoint per phase letter completed, in the established
format (`docs_dev/womb/finish-out-progress.md`, updated in place, prior
results retained). Final deliverable is the G3 checkpoint. If you and
Atlas disagree about whether an item is closed, the evidence file decides:
if it does not show the live effect, the item is open.
