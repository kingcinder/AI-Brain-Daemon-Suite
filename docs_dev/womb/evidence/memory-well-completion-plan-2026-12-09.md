# Memory Well completion implementation plan — 2026-12-09

> **For agentic workers:** Execute the focused tasks below in order. Keep all ledger and queue payloads outside the repository.

**Goal:** Make the Memory Well package safely ingest and retrieve historical records, then report live acceptance only from measured evidence.

**Architecture:** Keep the append-only JSONL ledger as the source of truth. Keep the SQLite FTS index rebuildable. Run ingestion under the existing whole-run lock, register gaps before advancing capture watermarks, and redact sensitive values at every retrieval boundary.

**Tech Stack:** Python 3, standard library, SQLite FTS5, JSONL, shell entry points.

**Spec:** `docs_dev/womb/memory-well-codex-prompt-v2.md`

## Global Constraints

- Never copy the well ledger into this repository or any other destination without explicit destination authorization.
- Preserve fidelity labels and provenance; never upgrade transcript or paraphrase records.
- Register missing spans instead of implying coverage.
- Keep the processor deterministic and model-free; semantic judgment remains separate from parsing.
- Do not add a self-restarting service outside the existing ordered runtime machinery.

## Review Focus

- Credential-shaped text: retrieval returns a citation and sensitive marker without secret text.
- Non-text turn bodies: ingestion retains an empty text body, type, and source locator.
- Interrupted writes: a resumed batch verifies the staged prefix before appending the remainder.
- Concurrent ingestion: a second writer exits while the whole-run lock is held.
- Gap-free batches: verifier accepts an empty gap registry and preserves the required file layout.

---

### Task 1: Retrieval safety and source fidelity

**Files:**
- Modify: `skills/memory-well/scripts/memory_well/cli.py`
- Modify: `skills/memory-well/scripts/memory_well/ingest.py`
- Modify: `skills/memory-well/scripts/memory_well/ledger.py`
- Modify: `skills/memory-well/SKILL.md`
- Modify: `skills/hippocampus-memory/SKILL.md`
- Test: `tests/memory-well/test_memory_well.py`
- Create: `tests/memory-well/run-tests.sh`

**Interfaces:**
- Consumes: existing `WellStore`, `make_record`, `_turn_text`, `_hit`, `capture_sweep`, and `whole_run_lock`.
- Produces: sensitive-safe CLI hits; preserved non-text sweep records and retrieved type; a present empty `gaps.jsonl` after every committed batch; a Hippocampus cross-link to verbatim history.

- [x] Add CLI regression asserting sensitive text never appears in JSON quote output.
- [x] Add sweep regression asserting image-only turn remains as empty text with type and locator.
- [x] Return non-text type through `well get`; verify manifest runner invokes the Python suite through a shell wrapper.
- [x] Add lock contention and interrupted append/resume regressions.
- [x] Run `python -m unittest discover -s tests/memory-well -v`.
- [x] Run the full harness CI gate.

### Task 2: Live completion proof

**Files:**
- Live VM only; keep runtime ledger, battery, and processor state outside this repository.

**Interfaces:**
- Consumes: installed Memory Well package, configured sources, existing sweep cadence, and independent recovery-guard path.
- Produces: source-reconciled inventory, 44-probe result, fresh-session behavior result, 24-hour capture record, replacement proof, and current queue/scheduler receipt.

- [ ] Reconnect to the VM and inspect current queue depth, installed processor, sweep cadence, decay task, and independent alarm.
- [ ] Resume deterministic processing only through the installed processor; record commits and quarantine/refusal counts without moving queue payloads off-box.
- [ ] Prove semantic acceptance, monitoring, and replacement survival against the prompt's criteria.

## Current execution evidence

Task 1 passes 10/10 local tests, 61/61 harness unit tests, 50/50 manifest-declared tests, compile check, and whitespace check. ShellCheck was unavailable and skipped. Task 2 remains unrun because the current read-only SSH probe failed with connection refused. No claim of live deployment, queue drain, or complete Memory Well acceptance is made.
