# AI Brain Daemon Suite — Vision Gap Audit

[Repository documentation](docs/README.md)

A dated engineering audit tracing the suite's mission to specific modules, milestones and evidence. For a current feature-by-feature tour, start with the [technical analysis](docs/TECHNICAL_ANALYSIS.md) and [architecture guide](docs/ARCHITECTURE.md).

> **Status:** Living document. Gap report against [`VISION.md`](VISION.md),
> tracked against the milestones in [`ROADMAP.md`](ROADMAP.md). Every gap
> names the code that proves it, and every milestone check-in updates the
> status column below. This file is the audit trail for "what's missing" —
> not a promise that any gap is still open.

---

## How this audit works

- **Gaps are mapped to ROADMAP milestones.** A gap's status advances from
  `OPEN` → `IN PROGRESS` → `CLOSED` only when its ROADMAP acceptance
  criteria pass (harnesses green in CI, `--check` reports new jobs `ok`).
- **Claims cite code.** Each gap names the exact file/line that evidences it,
  so a fix is verifiable against the same code, not vibes.
- **Scope of this audit:** the three capability areas named at the start —
  scheduled self-mod, internalized inference, closed autonomous goal loop.

---

## Gap 1 — Scheduled self-mod

**Status: `CLOSED` (M1 + M2 landed 2026-08-04; M8 landed 2026-08-08)

**What exists today:**

- `core/self-mod/run-pipeline.sh` is the full orchestrator: baseline snapshot →
  ingest proposals → rank → evaluate (sandbox + regression + utility) →
  deploy (RWLock + divergence) → monitor registration. It supports
  `--generate-llm` for LLM-authored proposals.
- One self-mod job is on the schedule: `self_mod_monitor` — a **direct** job
  (hours `2,10,18`, minute `32`) that calls
  `skills/self-mod-runner/scripts/monitor-tick.sh` →
  `core/self-mod/monitor.sh`. That is **post-deploy monitoring only**
  (auto-rollback on metric breach).
- `executive_goal_cycle` (minute `28`) schedules the *goal* cycle — not the
  self-mod pipeline.

**The gap:**

- Nothing on a schedule runs the pipeline itself. The `JOBS` table in
  `deep-brain-kernel.py` states it outright: *"Pipeline runs are on-demand
  (run-pipeline.sh)."* (comment on the `self_mod_monitor` job definition).
- `skills/self-mod-runner/SKILL.md` says the skill "may later invoke
  scheduled pipeline runs" — a forward reference to something that does not
  exist. The daemon will never, on its own, propose → evaluate → deploy a
  capability improvement.
- The autonomy knob was computed but inert at the time: `graduation-tracker.sh` derives
  `review_mode ∈ {full_review, relaxed_review}` from a 20-clean streak, but
  **nothing consumed it** to change behavior. `thresholds.json` and
  `utility-weights.json` were read for scoring, not for autonomy gating.
  (Closed by M2/M8: `run-pipeline.sh` now consumes `review_mode` and the
  persisted autonomy mode; see the M2/M8 rows below.)

**Closure criteria (ROADMAP):**

- [x] M1: `self_mod_proposal_cycle` job in the `JOBS` table (weekly cadence,
      unique minute) invoking `run-pipeline.sh --generate-llm`; a
      `tests/run_phase4_harness.sh` exercises a scheduled cycle in an
      isolated temp suite; `--check` reports the job `ok`.
- [x] M2: `review_mode` is read by `run-pipeline.sh`; `full_review` queues
      for human approval, `relaxed_review` may auto-deploy under RWLock +
      divergence + monitor; harness proves both paths; any failure resets
      the streak to 0.

**Last checked:** 2026-08-22. **Next check-in:** when M0 host-hardening lands.

---

## Gap 2 — Internalized inference

**Status: `CLOSED` (M3 landed 2026-08-04; agentic-loop follow-on landed 2026-08-08)

**What exists today:**

- Local inference exists and is used by the encode pipelines:
  `llm-call.sh` (bundled in `anterior-cingulate-memory` and
  `prefrontal-cortex-memory`) hits a local OpenAI-compatible server
  (`http://localhost:1234/v1` by default) with retries — zero cloud
  dependency.
- `core/self-mod/generate-proposals-llm.sh` prefers a **direct local
  OpenAI-compatible call** (`LLM_LOCAL_ONLY=1`, `--provider llamaserver`)
  and only falls back to `hermes chat` with `--provider openrouter` if
  explicitly requested. Verified end-to-end in
  `docs/verification/full_cycle_20260720T234945Z` (a full self-mod cycle ran
  against a local Quality GGUF).
- `semantic-match.sh` uses the local LLM for goal/inhibition matching (with
  heuristic fallback).

**The gap:**

- The **daemon's spawn jobs** — the agent turns for hippocampus encoding,
  amygdala, VTA, basal ganglia, social, ACC error analysis — are hardwired
  to `hermes chat -q … --source daemon` in `deep-brain-kernel.py::run_spawn`
  (the `cmd = ["hermes", "chat", ...]` line). If `hermes` is not in PATH,
  the job is skipped (`run_spawn`'s `shutil.which("hermes")` guard).
- So the Suite's *skills* already reasoned locally, but the *daemon* still
  depended on the external harness for every spawn-type job. There was no
  `SPAWN_PROVIDER` configuration anywhere.
- The local server was a raw chat-completions endpoint only — there was no
  internal agentic loop (tool use, hooks, session memory) yet to fully
  replace hermes.

**Closure criteria (ROADMAP):**

- [x] M3: a `spawn-provider.sh` shim dispatches `spawn` jobs to `hermes` or
      the local `llm-call.sh` endpoint (`SPAWN_PROVIDER=hermes|local`),
      keeping pidfd/lock/timeout machinery intact; a harness test runs a
      fake spawn via both providers; `--status` still records outcomes.
- [x] Follow-on (**landed 2026-08-08**): internal agentic loop —
      `core/agent-loop/agent-loop.sh` + `tools.sh` — a multi-turn tool-use
      loop against the suite's local LLM with an allowlisted tool registry
      and session memory (stable per-job session ids across scheduled runs).
      `SPAWN_PROVIDER=agentloop` routes spawn jobs through it (alongside
      `hermes` and `local`), so spawn jobs can reason *and act* without
      hermes at all. Covered by `tests/run_phase10_harness.sh` (tool calls,
      session accumulation, unknown-tool rejection, honest failure, daemon
      dispatch via the shim).

**Last checked:** 2026-08-22. **Next check-in:** when M0 host-hardening lands.

---

## Gap 3 — Closed autonomous goal loop

**Status: `CLOSED` (M4 landed 2026-08-04)

**What exists today:**

- Goals flow **in**: `core/executive/propose-goals.sh` promotes proposals
  into `pfc-state.json` under caps (max-active `5`, min-confidence `0.65`,
  max-promote `2`, hard gate `E ≥ 0.75` blocks promotion).
- Goals influence **decisions**: `decide.sh` reads active goals, boosts
  matching options (semantic via `semantic-match.sh` or heuristic), and
  writes decisions to `decisionLog` (capped at 30).
- Goals are **counted**: `_count_active_goals()` in `deep-brain-kernel.py`
  feeds the executive-load `G` term.

**The gap — nothing closes the loop:**

- `skills/prefrontal-cortex-memory/scripts/goals.sh` has `add | list |
  complete`, but `complete` is **manual-only** — nothing marks a goal
  complete, failed, or deadline-missed based on outcomes.
- No code consumes `decisionLog` entries to determine whether a goal was
  actually pursued or accomplished.
- ACC error memory (`skills/acc-error-memory/scripts/log-error.sh`,
  `get-lessons.sh`) logs errors/lessons but is **not wired to goal
  lifecycle** — no "goal X failed → lesson → adjust".
- `core/executive/isolated-reflect.sh` even *proposes* "Complete or defer
  lowest-priority active goals to reduce executive load below 0.75" (in its
  `candidate_goals` list) — the system senses stale goals yet has no
  mechanism to act on them. Goals accumulate as `active` forever; since `G`
  counts them, executive load can stay inflated with dead goals.

**Closure criteria (ROADMAP):**

- [x] M4: a goal-outcome recorder (goal → spawn task text; success/failure/
      deadline outcome written back into PFC state); auto-completion and
      deferral of stale goals; decisionLog outcomes feed ACC error
      calibration so flagged-uncertainty→error becomes real signal for the
      next proposal cycle; a harness test proves the full
      goal → action → outcome → learn round trip.

**Last checked:** 2026-08-22. **Next check-in:** when M0 host-hardening lands.

---

## Cross-cutting findings

1. **The autonomy knobs exist but are not wired.** `graduation-tracker.sh`
   (streak, `review_mode`), `thresholds.json`, and `utility-weights.json`
   are all computed or read, but nothing *changes behavior* off them yet.
   The "self-direction" machinery is architecture-ready but inert.
2. **Two of three gaps are literally "no trigger" and "no return loop."** The
   daemon is an excellent scheduler/supervisor, but it is not yet a
   self-architect: it cannot start its own improvement pipeline (Gap 1) and
   it cannot close a goal's lifecycle (Gap 3).
3. **The foundation is real.** Local-only inference, a working gated self-mod
   pipeline, goal promotion with caps, provenance, and a green CI harness
   suite are all in place. The gaps are wiring and loops, not missing
   groundwork — consistent with ROADMAP's M0 (hardening) → M1–M4 (wiring)
   stage.

---

## Summary table

| Vision requirement | Status | Closest roadmap step |
|---|---|---|
| Suite proposes its own changes on its own schedule | ✅ Weekly `self_mod_proposal_cycle` job; `review_mode` gates deploys | M1 + M2 (landed) |
| Suite reasons without the external harness | ✅ Spawn jobs route via `spawn-provider.sh` — `hermes`, `local` `llm-call.sh`, or the **internal agentic loop** (`SPAWN_PROVIDER=agentloop`, tool use + session memory, no hermes needed) | M3 + Gap-2 follow-on (landed) |
| Goals close the loop: set → act → learn → reset | ✅ Goal injection → outcome recorder → ACC calibration | M4 (landed) |
| Suite learns what to improve from its own measured weaknesses | ✅ `health-context.sh` feeds failure streaks/lessons/sweep failures into proposal prompts | M5 (landed) |
| Suite grows brand-new modules under the registry gate | ✅ `new_module` proposals (manifest + scripts + tests) evaluate/deploy/rollback | M6 (landed) |
| Steward-only operation: mode computed, persisted, reported | ✅ `deep-brain-kernel.py --autonomy` → `autonomy-state.json`, exit 0/1 | M7 (landed) |
| Autonomy mode is a real control (crystallization point) | ✅ `--autonomy-gate` consumes the mode; auto_mode self-deploys, steward_mode keeps review gating | M8 (landed) |

**Overall:** the Suite is solidly at **Stage 1** of the vision (experience
synthesis under an external harness), with the machinery for Stage 2 present
and now powered. The Stage-2 wiring milestones have all landed:
M1+M2 (the Suite proposes and gates its own changes on a schedule), M3 (the
Suite's own reasoning path is a first-class provider, not a hermes
hardwire), M4 (goals close the loop: set → act → learn → reset), M5
(outcome-driven proposals), M6 (self-directed new-module expansion), M7
(steward-only autonomy mode), and M8 (the autonomy mode is consumed as a
real control — auto_mode self-deploys on schedule, and a steward-gated
weekly cycle defers with a visible alert instead of churning). The Gap-2
**agentic-loop follow-on has also landed** (2026-08-08):
`core/agent-loop/` gives spawn jobs internal tool use + session memory via
`SPAWN_PROVIDER=agentloop`, so the daemon no longer needs hermes even for
its agent turns. The remaining open item is Stage-1 hardening on a real
host — **M0 is now `IN PROGRESS`** (last check-in 2026-08-22): the
checkable checklist lives in `SETUP_COMMANDS.md` §5. On this host,
criterion 1 (all 30 jobs `ok` via `--check`) is **verified**, and criterion 2's machinery is
verified/armed across all three sub-checks: PSI poll-mode fallback active
(`/proc/pressure/*` readable), rootless cgroup delegation confirmed
(`DelegateControllers=cpu cpuset io memory pids`), and GPU VRAM resolved
via the **Vulkan memory-budget path** — `_parse_vulkaninfo_text()` now
matches this Vulkan-Tools version's per-heap `size`/`budget` schema,
summed only over `MEMORY_HEAP_DEVICE_LOCAL_BIT` heaps with `percent =
(size − budget) / size × 100` (budget = remaining allocatable; usage
deliberately ignored) — corrected 2026-08-08, daemon restarted onto it;
previously it used the amdgpu sysfs fallback because the build emits no
`heapBudget`. Live-verified at ~89.7% with `llama-server` holding ~7.16
GiB (matches sysfs `mem_info_vram_used`). **Deferral firing observed
2026-08-08 11:00:29 PDT** — `hippocampus_encoding` (spawn job) was
deferred on the VRAM gate at 89.7% (> 80% limit, protecting active
inference). Of the two observation-based checks, only the 24h clean
`--status` window remains pending.

**2026-08-22 update:** the `docs/2026-08-22-comprehensive-improvement-plan.md`
12-initiative plan completed in parallel with M0 — shell hardening,
per-skill unit tests (30 passing), 10 closed-loop feedback arcs (the original
seven plus the learning-signal arcs VTA RPE→ACC, amygdala salience→
hippocampus encoding weight, and insula discrepancy→PFC confidence),
semantic knowledge extraction, install/uninstall isolation, multi-agent
action selection, M6 new-module creation, and `--no-systemd --no-cgroups`
portability. M1/M2/M4/M5/M6 are all marked LANDED in ROADMAP.md; the
full-suite assertion count is now 49 across the unit + closed-loop +
action-selection + semantic + M5 test suites. See the plan doc's progress
log for commit hashes.

---

*Check-in protocol: after each ROADMAP milestone lands, flip the
corresponding checkbox in `ROADMAP.md` and update the status headers above
in the same pass (so the two docs don't drift apart), re-run the full local
suite + CI, and record the change here with a date.*

---

## Check-in — 2026-11-25 (deployment audit, live instance)

The three gaps above remain **CLOSED**; nothing in this check-in reopens
them. What changed is the deployment they were closed *in*, and a new
gap class found by the full verification pass of 2026-11-25:

- **Deployment.** Since the Stage 3 cutover (2026-11-10) the suite's
  live instance runs in the agent Atlas's own workspace under the
  `systemd/` units (daemon: `brain-daemon.sh`, 25-job table; keeper:
  `bin/helm-keeper`). The external harness is no longer in the loop.
  The self-mod approval gate is Atlas's (2026-11-13); the ledger stands
  at 17 proposals — 9 deployed, 5 rejected, 2 rolled back, 1 ranked —
  in `steward_mode` with auto-deploy off. Gap 1's "the daemon will
  never, on its own, propose → evaluate → deploy" is answered in the
  current shape by the scheduled `self_mod_proposal_cycle` job plus the
  transferred gate: the pipeline runs on schedule, and the approval it
  waits on is the agent's own, exercised on verification evidence.
- **New gap class — processing without reporting, and passes without
  drivers.** The 2026-11-25 verification pass found organs that
  *processed* correctly while being invisible or unscheduled: both ACC
  organs produced no dashboard fragments (D1); the VTA reward agent
  phase had no driver for 10 days (D2); four organ passes had no
  schedule (D3); the flow registry had drifted from the real readers
  (D4); a far-side queue had no drainer (D5); screening counters were
  never incremented (D6). All six are closed (D5 by census, hash-verified
  archive, and clearing, the same day). Root pattern: the Nov 22 driver
  loss — components whose *agent phase* lived outside the daemon table
  silently stopped when their driver disappeared. The standing guard
  against this class is now structural: the heartbeat card's freshness
  and consultation checks (11/11 PASS at the pass), the drain rounds
  driving the ACC/VTA agent phases on a 15-minute cadence, and the
  regression suite (F1–F11, 58/58). Full detail: `CURRENT_STATE.md`.
- **M0 note.** The M0 host-pillar checks referenced below were written
  for the kernel engine on the original host. For the live deployment,
  health is gated continuously by the heartbeat card, not by a one-time
  host checklist; `SETUP_COMMANDS.md` §0 carries the current commands.

**Last checked:** 2026-11-25. **Next check-in:** when the dashboard
server gains a supervisor, or the glymphatic consultation watermark is
wired into a round — the two residual notes in `CURRENT_STATE.md`.
