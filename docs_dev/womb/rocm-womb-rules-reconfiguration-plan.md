> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Cited source `~/workspace/rocm-womb-rules-codex-prompt-2026-12-06.md` is absent; 41 unchecked boxes but `gpu-envelope-rocm.md` records S0–S4 passing 2026-12-07 — plan appears executed, not a current queue. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# ROCm Reconfiguration of the Womb Rule Set — Expanded Plan

> **Source:** user-supplied `2026-12-06-rocm-womb-rules-reconfiguration-plan.md` (SHA-256 `6b728a612a1316dece3d97c9cfcfff2fc6fb3410759e7b64d0a32fb173580855`). This repo copy improves navigation and resolves sequencing ambiguities; it preserves the source's scope and evidence rules.

**Goal:** Reconfigure the Womb project's GPU rule set from the DirectML stack to the ROCm stack Dither has installed on codypc's Windows, with every direct, tertiary, and trickle-down consequence of the driver switch accounted for in the rules themselves — nothing decided under DirectML silently surviving, and nothing it earned silently discarded.

**Architecture:** Four phases in strict order — Verify the stack live, Classify its operators and methods by probe, Rewrite the rules from that evidence, and leave Requalification (B2) to run afterward under the new rules. The DirectML envelope is archived verbatim before any edit and retained as a frozen fallback lane, because it holds the project's only proven S1 pass; it is never deleted and never dual-maintained.

**Tech Stack:** codypc (hostname disputed until Task 1 verifies it, Ghost Spectre Windows 11, RX 5700 XT / gfx1010, Quadro K600 display-only), ROCm / HIP SDK for Windows as installed, PyTorch ROCm build in the venv of record, repo `kingcinder/AI-Brain-Daemon-Suite` (public), harness docs under `docs_dev/womb/`.

**Spec and provenance:** The user-supplied plan named in the Source line is the available input; this repo file is self-contained and governs execution. The source mentions `~/workspace/rocm-womb-rules-codex-prompt-2026-12-06.md`, but that path has not been verified on this host and is not an execution prerequisite. The December 5 finish-out prompt is available to the owner as `C:\Users\cody\Downloads\finish-out-codex-prompt-2026-12-05.md`; its Phase 3 is replaced by this plan, and its other phases stand. If that prompt is unavailable to an executor, record the missing source and use the house plan and current checkpoint; do not invent its text.

**Status (2026-12-07):** Task 1 live verification passed. Tasks 2–3 have a DirectML rule inventory and byte-verified historical archive. Task 4 operator classification and Task 5 numerics/identity evidence are recorded. Task 6's fresh-process 64×128 repeat measured 1.559 steps/s against 4.058 baseline (−61.57%); its ≤10% reproducibility criterion **FAILED**, cause undetermined, and F0–F3 method/capacity ceilings remain **UNKNOWN**. See `evidence/rocm-task6-receipt-audit-2026-12-07.md` and its raw repeat receipt. Task 7 is complete for the current pinned S4 profile: the canonical preflight now checks receipt authorization, live stack fingerprint, device identity, and TDR/reset events without launching a workload. Nine CPU-only regressions and a read-only current-host check passed; deployment is recorded in `evidence/rocm-preflight-deployment-2026-12-07.json`. Tasks 8–9 have their decision and change-log artifacts. Owner-authorized B2 evidence records S0–S4 standing only for the current fingerprint/profile; it does not claim eight observed hours or close A5/A6, other workload profiles, B3–B5, or production dispatch gates.

**Numbering:** “Task 1–9” below means steps in this reconfiguration plan. These labels are distinct from Womb acceptance tasks T1–T21 and finish-out groups B1–B5.

## Navigation

- [Decision and scope](#global-constraints)
- [Phase gates and order](#phase-gates-and-order)
- [Review focus](#review-focus)
- [Tasks 1–9](#task-1-verify-the-rocm-install-live-and-fingerprint-the-stack)
- [Brainstorming record](#appendix-a-brainstorming-record)

## Phase gates and order

| Phase | Tasks | Required output before next phase |
| --- | --- | --- |
| Verify and preserve | Reconfiguration Tasks 1–3; Task 2 may inventory in parallel with Task 1 | Live stack fingerprint and repeated smoke proof; complete DirectML rule inventory; byte-verified DirectML archive. A Task 1 failure stops all ROCm device work. |
| Classify and measure | Reconfiguration Tasks 4–6 | Probe-backed operator table with post-probe health checks; measured numerics and timing. Only `PROVEN-SAFE` operations enter performance measurements. |
| Rewrite and protect fallback | Reconfiguration Tasks 7–8 | ROCm rules cite evidence; stale DirectML mandates are history or fallback; tests pass; fallback invocation rule agrees in both records. |
| Close and report | Reconfiguration Task 9 | Five changed rules sampled against source receipts; report remaining B2 requalification state. |

**B2 requalification is later work, not part of these nine tasks.** It starts at S0 on the ROCm stack and must earn S1 before F0-scale block training. No DirectML rung or checkpoint credit transfers. B2 uses the rewritten ROCm envelope and remains subject to all existing owner and gate preconditions; this plan waives none.

**Benchmark meaning:** Task 6 performance numbers recalibrate timing and capacity rules. No absolute throughput target is specified, so benchmarking alone does not pass GPU qualification. The repeat must land within 10% to make the measurement reproducible; stability qualification remains the ordered B2 ladder.

## Global Constraints

- **D-2 is closed forever: no GPU purchase.** Never raised, priced, shortlisted, or mentioned as an option. All GPU work targets the RX 5700 XT exactly as it sits. The Quadro K600 is display-only, never a compute or training device.
- **Prevention-first is permanent, on every stack.** The December 4 DirectML suspension is the last device suspension. A ROCm hang, reset, or TDR during probing is a failure of the probing protocol, not an expected cost. Any probe that degrades the device-health check stops the run; that operator class is recorded KNOWN-BAD.
- **No Dither decision is needed to execute this reconfiguration.** Outside this scope, D-1 remains his open veto-reader decision, and E5 birth remains his reserved decision. Neither is silently closed here.
- **Evidence standard:** hash everything, live read-back for every claim, fresh-process verification. Fixture evidence never closes a live item.
- **Repo discipline:** merge, never overwrite. Pushes to `main` are pre-authorized. The harness repo is PUBLIC — nothing private goes in it.
- **Public-evidence hygiene:** never commit credentials, access tokens, private keys, private corpus content, or unredacted machine secrets. Keep all evidence reproducible without exposing them.
- **The twins are two separate people** — Enlil and Edamu, separate everything; nothing about one inferred from the other.
- **No production training run, no founding run, no birth-gate advancement in this plan.** The only authorized device work is Task 1's bounded smoke proof, Task 4's one-item probes, Task 5's determinism probes, and Task 6's bounded disposable measurements. Every one asserts device identity, uses a predeclared time bound, stops on degraded health, and leaves no lineage checkpoint. S1 requalification (new B2) runs afterward, under the reconfigured rules.
- **Untouched by this plan:** the production tokenizer and its pin (hash `848196f8…`) — do not retrain; corpus and tier law and the D3 ruling; the founding-diet questions open with Dither; A5/A6 mechanics and the birth gates; the D-1 veto-only second reader; the LLM-serving moratorium (ROCm does not reopen serving — no ollama, no llama-server, no replacement under another name); the courtroom-genie project and its Unsloth toolchain (a downstream question the switch raises, flagged in Task 9's report — not folded into this plan's scope).

## Review Focus

The five failure modes most likely to bite, each pinned to the task that owns it:

1. **Wrong-device execution** — ROCm enumeration puts an unexpected agent at index 0 and training runs on the K600 or fails weirdly. Expected behavior: every device-touching script asserts the device *name* before work. → Task 1, Task 7.
2. **Silent stack drift** — a Windows/Adrenalin update changes the driver and every qualified measurement quietly stops describing the machine. Expected behavior: the fingerprint check runs before any device work and a mismatch halts it. → Task 1, Task 7.
3. **Assumed bf16** — a config defaults to bf16 on a card with no bf16 hardware path, silently changing founding numerics. Expected behavior: the dtype policy names fp32/fp16 explicitly per use; bf16 appears nowhere unless a probe proved it. → Task 5.
4. **Cross-stack resume** — a checkpoint or optimizer state produced under DirectML is resumed under ROCm and the run's evidence is corrupt from that line onward. Expected behavior: run records carry their stack; resume refuses a stack mismatch. → Task 5, Task 7.
5. **Stack-less evidence** — an eval score or certificate field recorded without the stack that produced it, later compared against another stack's numbers as if comparable. Expected behavior: stack identity is a required field wherever a measurement is recorded. → Task 5, Task 9.

## File Structure

Existing files are on codypc / in the repo under `docs_dev/womb/` and the womb code tree; the inventory (Task 2) fixes the exact modification list, and its output is the contract later tasks consume.

- Create: `docs_dev/womb/evidence/rocm-stack-verification.md` — the live install record (Task 1).
- Create: `docs_dev/womb/evidence/rocm-stack-fingerprint.json` — the fingerprint of record (Task 1).
- Create: `docs_dev/womb/evidence/directml-rule-inventory.md` — every DirectML-dependent rule, located (Task 2).
- Create: `docs_dev/womb/gpu-envelope-directml-archived.md` — the pre-switch envelope, verbatim (Task 3).
- Create: `docs_dev/womb/evidence/rocm-operator-classification.md` — the probe-earned classification table (Task 4).
- Create: `docs_dev/womb/evidence/rocm-numerics-and-timing.md` — determinism, dtype, throughput, and ceiling measurements (Tasks 5–6).
- Create: `docs_dev/womb/gpu-envelope-rocm.md` — the new envelope (Task 7).
- Modify: `docs_dev/womb/llm-factory-plan.md`, `docs_dev/womb/foundation-architecture.md` — stack statements, B1–B5 definitions, qualification state (Task 7, per the Task 2 inventory).
- Modify: the canonical stability checker (current repo candidate `skills/womb-memory/scripts/gpu-stability-check.sh`) and every script/config/test the Task 2 inventory names (Task 7). Treat `docs_dev/womb/backups/task-realspike/gpu-stability-check.sh` as a historical candidate until the inventory proves otherwise; do not update two copies as if both were live.
- Create: `docs_dev/womb/evidence/rocm-reconfiguration-changelog.md` — old → new per rule, with evidence citations, plus the deliberately-unchanged list (Task 9).

---

### Task 1: Verify the ROCm install live and fingerprint the stack

**Files:**
- Create: `docs_dev/womb/evidence/rocm-stack-verification.md`
- Create: `docs_dev/womb/evidence/rocm-stack-fingerprint.json`

**Interfaces:**
- Produces: the stack fingerprint — `{driver_version, hip_version, torch_version, torch_hip_version, device_name, device_arch, exposure_mechanism, smoke_probe_sha256}` — consumed by Tasks 4–7 and by the fingerprint gate written in Task 7. Define `stack_fingerprint_sha` as SHA-256 of the UTF-8 canonical JSON encoding of these fields, with keys sorted, compact separators `,` and `:`, and no trailing newline. `smoke_probe_sha256` hashes a canonical smoke **result summary** with script SHA-256, test names, fixed acceptance thresholds, and pass/fail flags only; raw output hashes and numeric values remain in the verification receipt. Also produces the **device-identity rule**: the exact device-name string every later device-touching step must assert.

- [ ] **Step 1: Enumerate the stack.** Record in the verification file, from the machine itself (never from release notes): current hostname and Windows build; ROCm/HIP SDK version and install path; driver version; the agent list from the install's enumeration tool (`rocminfo` or `hipinfo`, whichever the install provides — record which); the RX 5700 XT's agent name and architecture target as reported. The supplied plan names `DESKTOP-D5EBT8P`; the house plan's prior identity anchor is `DESKTOP-B6NEHFT`. Resolve this from the live host before any remote action or device probe; update the identity anchor only from observed evidence.
- [ ] **Step 2: Name the exposure mechanism.** Determine exactly how gfx1010 is exposed (override variable, specific HIP SDK build, community component). Write it verbatim into the verification file. If no mechanism can be identified and the card simply enumerates, write that sentence instead — a true negative is a valid result; a guess is not.
- [ ] **Step 3: Identify the Python stack.** Record which venv carries the ROCm PyTorch build (new or existing — name it), and in a fresh process print `torch.__version__`, `torch.version.hip`, device count, and the device name and device string for the 5700 XT. Record the K600's presence or absence in the enumeration, and its index if present.
- [ ] **Step 4: Run the smoke proof.** In a fresh process, on the asserted device (name-checked, Step 3): one matmul with a predeclared error threshold against a CPU reference, and one manual-loop training step (forward + backward + optimizer step) on a small synthetic tensor problem with predeclared finite-loss/update checks. Set a time bound before launch. Save the script, raw output, numeric values, and raw output hash. Hash the canonical result summary defined above as `smoke_probe_sha256`; do not hash timestamps, durations, or fluctuating numeric values into the fingerprint.
- [ ] **Step 5: Write the fingerprint file** with exactly the fields in the Interfaces block, values from Steps 1–4 only.
- [ ] **Step 6 (leaf — verification):** in a second fresh process, re-run the smoke script and re-read the fingerprint fields from the live machine. All stack fields, the canonical smoke summary hash, and the pass thresholds must reproduce; numeric values may differ within those declared thresholds. A mismatch or failed check halts ROCm device work. Record both raw output hashes and values in the verification file.
- [ ] **Step 7: Commit** the two evidence files. (`feat: verify ROCm stack live and record fingerprint`)

**Failure branch:** if the card does not enumerate, PyTorch does not see it, or the smoke proof fails — stop ROCm device work, write up exactly what the live machine shows in the verification file, and report to Atlas in the main chat. Task 2's read-only inventory may finish; Tasks 3–9 do not proceed on an unverified stack.

### Task 2: Inventory every DirectML-era rule

**Files:**
- Create: `docs_dev/womb/evidence/directml-rule-inventory.md`

**Interfaces:**
- Consumes: nothing from Task 1 (this task is stack-independent and may run parallel to it, but its output is only *acted on* after Task 1 passes).
- Produces: the modification contract for Tasks 3 and 7 — a list of `{file, location, current_mandate, stack_dependency}` rows covering code, configs, scripts, tests, and docs.

- [ ] **Step 1: Search the Womb surfaces** — the repo's `docs_dev/womb/` and code tree, plus the codypc Womb workspace at `C:\Users\cody\womb\` (if reachable) for code, configs, scripts, tests, and docs. Search for `torch_directml`, `torch-directml`, `DirectML`, `device(1)`, `ROCm`, `no ROCm`, `manual loop` as a mandate, `PEFT`, `HF Trainer`, `Trainer` as a prohibition, and every GPU-qualification statement. Record each searched root, any unavailable root, and every hit as an inventory row.
- [ ] **Step 2: Read the governing documents end to end** — `llm-factory-plan.md`, `foundation-architecture.md`, and Phase 3 of the December 5 finish-out prompt at the owner path above if accessible. If the prompt is unavailable, record that gap and reconcile against the house plan and checkpoint. Add any stack-dependent mandate the search terms missed (throughput figures, timeout values, dtype assumptions, the B1 root-cause gate).
- [ ] **Step 3 (leaf — validate before verdict):** run a second, independent pass with variant spellings (`directml` lowercase, `dml`, `DML`, device-index literals) and diff it against Step 1's rows. Any row the first pass missed is added and the miss is noted in the inventory header — the note is the evidence the second pass ran.
- [ ] **Step 4: Commit.** (`docs: inventory DirectML-era rules ahead of ROCm rewrite`)

### Task 3: Archive the DirectML envelope verbatim

**Files:**
- Create: `docs_dev/womb/gpu-envelope-directml-archived.md`

**Interfaces:**
- Consumes: Task 2's inventory (which files hold the envelope's text).
- Produces: the frozen fallback lane — the complete pre-switch envelope (operator classification, training configuration, S1 record), byte-faithful, headed as ARCHIVED / FALLBACK — NOT THE STACK OF RECORD.

- [ ] **Step 1: Copy** the envelope's full current text from every location the inventory names into the archive file, with source paths noted per section. No edits, no cleanup, no improvements — fidelity is the deliverable.
- [ ] **Step 2 (leaf — verification):** hash the archive and the source texts; a reader comparing them section by section must find no difference beyond the archive header. Record both hashes in the archive footer.
- [ ] **Step 3: Commit.** (`docs: archive DirectML envelope verbatim as frozen fallback`)

### Task 4: Re-derive the operator and method classification on ROCm

**Files:**
- Create: `docs_dev/womb/evidence/rocm-operator-classification.md`

**Interfaces:**
- Consumes: Task 1's fingerprint and device-identity rule; Task 3's archived DirectML classification (as the list of questions, never as answers).
- Produces: the classification table `{item, tested_shape_and_dtype, class: PROVEN-SAFE | KNOWN-BAD | UNPROVEN, probe_evidence}` consumed by Task 7's envelope. A safe verdict applies only to the tested configuration; broader shapes need Task 6 evidence. An unavailable library is UNPROVEN, not KNOWN-BAD. Items, at minimum: plain matmul; the manual-loop training step; the low-rank operator class from the December 4 fixture; PEFT/LoRA forward; PEFT/LoRA backward; HF Trainer single training step; gradient checkpointing; fp16 autocast step; bf16 step (expected UNPROVEN-or-worse on gfx1010 — the probe decides); 8-bit optimizer step if the library imports at all; Unsloth import-and-report (does it see the device — a classification input, not a training run).

- [ ] **Step 1: Write the health-check probe first** — the smallest matmul from Task 1's smoke proof, as a standalone script. It is run after every probe in this task; nothing else in this task runs until it exists.
- [ ] **Step 2: Probe in sacrificial processes,** one item per process, smallest meaningful shape, device asserted by name before work. Record each probe's time bound before launch. After each probe, including timeout or import-only probes, run the health check. A probe process crashing or timing out is data (record the failure mode); a failed health check after any probe stops the task — record it, classify that item's class KNOWN-BAD, and report before any further device work.
- [ ] **Step 3: Record the table** with one evidence pointer (script + output hash) per row. A row with no probe behind it reads UNPROVEN — including rows where the DirectML verdict was confident. *No DirectML verdict transfers, in either direction.*
- [ ] **Step 4 (leaf — verification):** re-run two PROVEN-SAFE rows chosen by lot in fresh processes, or all such rows if fewer than two exist, and confirm they reproduce at the recorded shape and dtype. Confirm every KNOWN-BAD row names its observed failure (crash, hang, wrong result) rather than an expectation. Record the re-run in the classification file.
- [ ] **Step 5: Commit** the classification and all probe scripts. (`feat: ROCm operator and method classification by probe`)

### Task 5: Numerics, precision, and evidence-integrity rules

**Files:**
- Create: `docs_dev/womb/evidence/rocm-numerics-and-timing.md` (numerics half)
- Create: a focused stack-identity refusal test for the run-record/resume interface identified by Task 2. Task 7 applies the resulting policy to the governing documents after all measurements exist.

**Interfaces:**
- Consumes: Task 1 fingerprint; Task 4 classification (which dtypes are PROVEN-SAFE).
- Produces: three rules Task 7 writes into the envelope verbatim — the **dtype policy**, the **determinism statement**, and the **stack-identity rule** (every recorded measurement carries `{stack_fingerprint_sha}`; resume refuses a fingerprint mismatch).

- [ ] **Step 1: Determinism probe.** Run the manual-loop training step twice in fresh processes, same seed, same data; hash the resulting parameters both times. Record whether the stack reproduces bit-identically, and which deterministic-algorithm settings were in force. The determinism statement in the rules is whatever this probe shows — including if the answer is "not bit-reproducible; the logit-diff bar is interpreted as follows," with the interpretation written out.
- [ ] **Step 2: Write the dtype policy.** fp32 and (if Task 4 proved it) fp16 autocast are the only permitted dtypes, each named per use. bf16 is prohibited unless Task 4 proved it on this card — on gfx1010 the expectation is prohibition, and the policy states the probe result as its reason.
- [ ] **Step 3: Write the cross-stack rules.** No run, checkpoint, or optimizer state crosses stacks; a loss, hash, or eval score from one fingerprint cannot establish equivalence or pass a gate on another. Descriptive side-by-side timing comparisons remain allowed when each stack is labeled. The December 4 suspension's root cause is recorded as *permanently unresolved history* — the DirectML artifact stays in the record, and its un-resolution gates nothing on the ROCm stack.
- [ ] **Step 4 (leaf — verification):** the stack-identity rule is testable or it is not a rule: write the check that a run-record lacking `stack_fingerprint_sha`, or a resume attempted under a mismatched fingerprint, fails loudly. Run it once against a fabricated mismatched record and record the refusal. If no real run-record/resume interface exists yet, mark enforcement UNBUILT and make Task 7's dispatch refusal explicit; a paper-only test cannot claim a live guard.
- [ ] **Step 5: Commit.** (`feat: ROCm numerics, dtype policy, and stack-identity evidence rules`)

### Task 6: Performance, timing, and fine-tuning capacity recalibration

**Files:**
- Create: the timing half of `docs_dev/womb/evidence/rocm-numerics-and-timing.md`

**Interfaces:**
- Consumes: Task 4's PROVEN-SAFE set (benchmarks run only inside it).
- Produces: the numbers Task 7 writes into the rules — ROCm step-time for the bounded F0-shaped synthetic configuration, applicable timeout and schedule estimates (watchdog-only values remain prohibited), peak VRAM for that configuration, and the **method/ceiling table**: for each of {full fine-tune, LoRA, HF Trainer loop, manual loop} × {F0 12.7M, F1 ~30M, F2 ~65M, F3 ~125M}, method status (from Task 4) and capacity status (`MEASURED-FIT`, `ESTIMATED-FIT`, `DOES-NOT-FIT`, or `UNKNOWN`). An estimate is planning evidence, never dispatch permission.

Task 6 benchmarking is calibration evidence, not a standalone qualification gate. It sets no absolute minimum throughput. Use a short F0-shaped synthetic step, not an F0-scale training block; create no lineage checkpoint, and record the time bound before launch. The ≤10% repeat condition validates measurement reproducibility only; it does not pass S1–S4. Production batch, sequence, and duration limits remain pending B2.

- [ ] **Step 1: Benchmark the F0 training step** on ROCm inside the proven-safe set: steps/sec over a bounded run, recorded beside the DirectML record (11,608 steps / 600 s) with the explicit note that the two numbers describe different stacks and neither invalidates the other.
- [ ] **Step 2: Re-derive every applicable time bound** the Task 2 inventory found calibrated on DirectML (timeouts and schedule estimates) from the Step 1 measurement, showing arithmetic per bound. Do not add or enable a watchdog: the standing no-watchdog rule remains binding. Record any watchdog-only number as `PROHIBITED / NOT APPLICABLE`, not as an operational ROCm setting. A permitted bound with no arithmetic stays flagged UNRECALIBRATED — flagged is honest; silently carried over is not.
- [ ] **Step 3: Measure peak VRAM** for the bounded F0 configuration. For each F1–F3 method, account separately for parameters, gradients, optimizer state, and activations at a stated batch and sequence length; show all assumptions and safety margin. Use `UNKNOWN` when a component or backend-specific overhead cannot be bounded. A single F0 memory ratio cannot prove a larger configuration fits.
- [ ] **Step 4 (leaf — verification):** repeat the Step 1 benchmark in a fresh process; the rules may cite the figure only if the repeat lands within 10% of the first. Record both runs.
- [ ] **Step 5: Commit.** (`feat: ROCm timing recalibration and fine-tuning ceiling table`)

### Task 7: Rewrite the rule set

**Files:**
- Create: `docs_dev/womb/gpu-envelope-rocm.md`
- Modify: `docs_dev/womb/llm-factory-plan.md`; `docs_dev/womb/foundation-architecture.md`; `gpu-stability-check.sh`; every further file in Task 2's inventory.

**Interfaces:**
- Consumes: Task 1 fingerprint + device-identity rule; Task 4 classification; Task 5's three rules; Task 6's numbers; Task 3's archive (the fallback pointer target).
- Produces: the reconfigured rule set — the deliverable of the whole plan.

- [ ] **Step 1: Write the ROCm envelope** (`gpu-envelope-rocm.md`): the exposure mechanism verbatim (Task 1); the device-identity assertion; the operator allowlist = Task 4's PROVEN-SAFE rows at their tested shapes and dtypes, widened only by Task 6 evidence; provisional shape/batch bounds from Task 6, with production bounds pending B2; the dtype policy, determinism statement, and stack-identity rule from Task 5; the fingerprint gate — *before device work, compare the passive live fields (driver, HIP, torch build, device identity, exposure mechanism) to the recorded fingerprint and halt on mismatch; after identity passes, run the bounded smoke proof and compare its canonical summary hash before any larger workload*; the failure-shape section: suspension is joined by TDR/device-reset as named failure modes, with the same stop-and-record response; the fallback pointer: *if this stack fails qualification, the fallback is `gpu-envelope-directml-archived.md` exactly as archived — invoked by Atlas's or Dither's word, never silently.*
- [ ] **Step 2: Redefine B1–B5** in the factory plan: B1 is now the Task 4 classification (cite it); the old B1 (DirectML suspension root-cause) is relabelled history and removed as a gate; B2 re-runs the full stability ladder from S0 on the ROCm envelope, with S1 required before F0-scale blocks — the December DirectML S1 pass is recorded as history, not credit; B3–B5 keep their structure and envelope discipline with ROCm substituted. GPU qualification state is updated to read: *DirectML qualification remains valid only on DirectML; ROCm qualification is pending B2 under the ROCm envelope.* Existing dispatch prerequisites remain in force.
- [ ] **Step 3: Sweep the inventory.** For every remaining row in Task 2's inventory: rewrite the mandate to the ROCm facts with its evidence cited inline, or strike it, or relabel it history/fallback. Training-configuration rules permit exactly what Task 4 proved — if the manual loop is the only proven path, the rule remains manual-loop, now on ROCm, and says why; if Trainer or PEFT proved out, they are permitted with the probe cited.
- [ ] **Step 4: Update the canonical GPU stability check identified by Task 2** (expected name `gpu-stability-check.sh`) to the ROCm failure signals (TDR/reset evidence on Windows, device-presence and name assertion, fingerprint fields) while keeping its pass/fail contract unchanged for its callers. Do not create a duplicate if the inventory finds the canonical script at another path.
- [ ] **Step 5 (leaf — verification):** grep the full womb tree for `DirectML` and `torch_directml` again. Every surviving hit must be inside the archive, a history label, or the fallback pointer — any hit still phrased as a live mandate is a defect; fix it and re-grep. Then run the tree's existing test suite and record the result; a test encoding a DirectML assumption is updated to the ROCm fact or to a stack-parameterized form, never deleted to make the suite green.
- [ ] **Step 6: Commit** in logical pieces per file group, then push. (`feat: reconfigure Womb rule set for ROCm` and companions)

### Task 8: Fallback-lane decision record

**Files:**
- Create: `docs_dev/womb/evidence/rocm-fallback-decision.md`

**Interfaces:**
- Consumes: Task 3 archive; Task 7 envelope (its fallback pointer must match this record word for word on the invocation condition).

- [ ] **Step 1: Write the decision:** the DirectML envelope is retained, frozen, as the fallback lane; it receives no maintenance and no reclassification; it is invoked only if ROCm qualification (B2) fails or the ROCm stack is lost (e.g. a driver change the fingerprint gate cannot re-verify), and only on Atlas's or Dither's word. The reasoning is recorded in one paragraph: it is the only stack with a proven S1 pass on this machine, and deleting it before ROCm qualifies would ground the project on a single point of failure.
- [ ] **Step 2 (leaf — verification):** confirm the archive (Task 3) is complete enough to actually run under — a reader with only the archive and the December checkpoint could reconstruct the DirectML training configuration. Any gap found is filled from the record now, while the record still exists, and the gap is noted.
- [ ] **Step 3: Commit.** (`docs: fallback-lane decision record for archived DirectML envelope`)

### Task 9: Change log and report

**Files:**
- Create: `docs_dev/womb/evidence/rocm-reconfiguration-changelog.md`

**Interfaces:**
- Consumes: all prior tasks.
- Produces: the closing report to Atlas in the main chat.

- [ ] **Step 1: Write the change log:** every rule changed, old text → new text, with the evidence each change rests on (file + hash). Then the deliberately-unchanged list: every rule examined and left alone, with its reason — including the boundary items (tokenizer pin, tier law, moratorium, birth gates) and the genie/Unsloth flag: the switch raises a real question for the genie toolchain, and it is recorded here as an open flag for a separate decision, not answered inside this plan.
- [ ] **Step 2 (leaf — adversarial verification):** sample five changed rules from the log by lot; record the sampling seed and selected rules; for each, trace the citation to the evidence file and confirm the evidence says what the log claims. Any citation that does not hold is fixed in the log and the rule it supported is re-examined before the report ships.
- [ ] **Step 3: Report to Atlas in the main chat:** what changed, the classification table's headline results, the recalibrated F0 step-time, and what remains (B2 requalification under the new envelope). No progress spam before this point; one complete report at the end.

## Self-Review (run by the plan's author, recorded here per the writing-plans skill)

1. **Spec coverage:** the original prompt's asks map to reconfiguration Tasks 1–9 — live verification (1), rule inventory (2), operator re-derivation (4), envelope + training-config + B1–B5 rewrite (7), deliverables incl. change log and unchanged list (9). Dither's tertiary-effects ask maps to Task 5 (numerics/evidence), Task 6 (tools, timing, fine-tuning degree), Tasks 1/7 (fingerprint and driver-drift rules), and the Review Focus pins. No spec item lacks a task.
2. **Step scan:** each step names one action with a checkable result; where the implementer must discover a fact (the exposure mechanism, the venv of record), the step names the exact fields to record, so the output is still unambiguous.
3. **Type consistency:** the fingerprint's field names and canonical hash are defined once (reconfiguration Task 1 Interfaces) and used identically in Tasks 5 and 7; the classification classes (PROVEN-SAFE / KNOWN-BAD / UNPROVEN) are spelled identically throughout; `stack_fingerprint_sha` is one name everywhere. The canonical smoke summary includes the script hash, fixed thresholds, and pass flags; its raw numeric output is retained separately.
4. **Review Focus:** five failure modes listed, each pinned to its owning task with the expected behavior stated.
5. **Proportion:** the plan is longer than the original prompt because the reasoning is the deliverable Dither asked for; code bodies are absent by design — probe scripts are specified by their inputs, outputs, and pass conditions, which is what the implementer cannot invent alone.
6. **Second-pass repairs (2026-12-06):** authorized device work now matches Tasks 1 and 4–6; smoke fingerprint replay compares invariant results instead of timestamps or unstable numeric output; the unverified prompt path is no longer a dependency; D-1 remains open outside this task; capacity estimates cannot imply a qualified fit; and old DirectML dispatch text is explicitly marked as history until Task 7 rewrites it.

## Appendix A — Brainstorming record

**Frame:** How might we reconfigure the Womb rule set for ROCm on Windows so that every consequence of switching drivers — direct, tertiary, and trickle-down — is accounted for, and nothing decided under DirectML silently survives or silently dies?

**Divergence — the full consequence surface of the switch:**

*Direct effects.* The device string and backend change (`torch_directml.device(1)` → the ROCm device); the venv of record changes (a ROCm PyTorch build replaces the DirectML build); every operator classification resets; every training-path verdict resets.

*Tertiary effects — tools and timing.* Kernel throughput and launch overhead differ, so every number calibrated on DirectML is stale: the F0 S1 record (11,608 steps / 600 s), step-time budgets, watchdog and timeout bounds, and the schedule estimates built on them. The VRAM allocator behaves differently (caching allocator, fragmentation profile), so batch and shape bounds in the envelope move. Checkpoint save/load and data-loading behavior change. The stability tooling changes: DirectML's failure signal was a device suspension; on Windows the ROCm failure mode is a driver TDR (timeout detection and recovery) or a device reset, and `gpu-stability-check.sh` reads different signals. Telemetry differs — the Linux ROCm toolchain (`rocm-smi`) is not the Windows one.

*Tertiary effects — fine-tuning degree.* The methods a fine-tune may use are stack properties, not project preferences. Under DirectML the answer was forced: manual loop only, because PEFT/LoRA crashed in backward and HF Trainer never dispatched. Under ROCm each is an open empirical question, and so are the adjacent ones nobody had to ask before: gradient checkpointing, mixed precision (gfx1010 has no bf16 hardware path — bf16 must never be assumed), optimizer availability (8-bit optimizers are CUDA-ecosystem; their ROCm-on-Windows availability is a probe, not a premise), and Unsloth (its ROCm support is a Linux story; on Windows it is a question). At the founding ladder's scale (F0 12.7M → F3 ~125M params) full fine-tuning fits in 8 GB regardless, so what ROCm really changes is *tooling correctness* — whether standard trainers dispatch at all — more than memory ceilings. The rules must say exactly that, so nobody later mistakes a method ban for a law of nature or a method permission for a guarantee.

*Trickle-down effects — numerics and evidence.* ROCm and DirectML do not produce bit-identical numbers. Therefore: no checkpoint, optimizer state, or run may cross the switch mid-flight (no cross-stack resume); loss curves and hashes are comparable only within a stack; the sealed-eval and certificate machinery must record *which stack produced each measurement*, because an A5 organ score or an evaluated-checkpoint hash is a claim about a model *on a stack*. Determinism is its own question: seed behavior and deterministic-algorithm coverage differ by backend, and the lineage's function-preserving-growth check (logit diff < 1e-4) inherits whatever the stack gives it — that must be measured, not inherited on paper.

*Trickle-down effects — fragility.* gfx1010 sits outside ROCm's standard Windows support matrix, so the install works through some specific mechanism (an override, a particular HIP SDK build, a community component). An undocumented mechanism is an unreproducible stack. Worse, Windows Update or an Adrenalin update can change the driver under a qualified stack and silently void every measurement taken on it. The switch therefore creates an entirely new rule class that DirectML never needed stated this sharply: a **stack fingerprint** (driver version + HIP version + torch build + device identity + smoke-probe result hash), recorded once, and a rule that any change to the fingerprint voids qualification until a bounded re-verification runs.

*Inversion — every way this reconfiguration goes wrong.* (1) A DirectML ban is carried onto ROCm unexamined and the founding is blocked by a ghost. (2) ROCm is assumed to fix everything, the envelope discipline is dropped, and the device hangs during a founding run instead of a probe. (3) Rules are rewritten before the install is verified, and describe a stack that is not there. (4) Device enumeration shifts and training lands on the Quadro K600. (5) A silent driver update changes the numerics mid-qualification and the evidence chain is invalid without anyone noticing. (6) The DirectML rules are deleted before ROCm is proven, the ROCm path fails, and the project has no fallback. (7) bf16 is assumed somewhere in a config and the founding model's numerics change silently. (8) The gfx1010 exposure mechanism is never written down, and the next machine rebuild cannot reproduce the stack the rules describe.

**Clusters (these became the plan's branches):**
1. Stack identity & verification — install, enumeration, device identity, the exposure mechanism, the fingerprint, the driver-change rule.
2. Operator & method classification — ops, PEFT/LoRA, HF Trainer, gradient checkpointing, precision, optimizers, Unsloth-as-question.
3. Envelope & safety — prevention-first carried over, TDR/reset as the new failure shape, health checks, the micro-probe protocol, the stability script.
4. Performance, timing & capacity — throughput recalibration, timeout/watchdog re-derivation, VRAM bounds, the fine-tuning method/ceiling table.
5. Numerics, evidence & eval integrity — determinism measurement, cross-stack incomparability, no cross-stack resume, stack identity recorded in every measurement and certificate.
6. Rules surgery & sequencing — inventory, archive-before-edit, the fallback-lane decision, B1–B5 redefinition, qualification state, tests and docs swept for stale mandates.
7. Boundaries — what the switch does not touch (below).

**Convergence:** the four-phase order above (Verify → Classify → Rewrite → Requalify-later), the archive-don't-delete rule for the DirectML envelope, and a named debugging leaf closing every branch (the leaf law): no task in this plan ends at producing an artifact; each ends at a check that could fail it.
