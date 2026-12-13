# Turn-Boundary Integration Layer Implementation Plan

> **For agentic workers:** Native execution in this stream; no delegated agents.

**Goal:** Add the spec v1.1 Pass 1 packet builder, Pass 2 adjudicator, fixture tests, protocol, and unapplied pulse rider patch.

**Architecture:** Two stdlib Python CLIs share timestamp and atomic-write helpers. Pass 1 reads only named workspace state files; Pass 2 processes filename-ordered Juno turns and writes a flushed ledger before per-turn watermark updates. A fixture-only test suite proves detector behavior and end-to-end flag propagation.

**Tech Stack:** Python 3 standard library, pytest for requested tests, Bash unified diff.

**Spec:** User-provided Turn-Boundary Integration Layer SPEC v1 plus v1.1 corrections in task prompt.

## Global Constraints

- Stdlib only; tests use fixture directories, never live state.
- No daemons, watchdogs, keepalives, cron, or scheduled tasks.
- Never write outside this worktree; never apply the rider patch.
- Both scripts state the honesty ceiling verbatim in their headers and protocol.
- Keep missing, malformed, stale, and never-run states distinct as v1.1 defines.

## Review Focus

- Partial adjudicator runs: append and flush each verdict before watermark advancement; deduplicate from ledger tail.
- Cross-run loop comparison: persist previous five-grams per chat in watermark.
- Timestamp variability: normalize epoch, ISO Z, and offset forms consistently.
- Bad source files: report parse failures as missing without failing Pass 1.
- Window clearing: recompute flags from last 50 Juno ledger verdicts; zero-new runs preserve bytes.

---

### Task 1: Pass 1 packet builder and fixtures

**Files:** Create `skills/turn-boundary/scripts/turn_packet.py`, `scripts/banned_refrains.json`, and `tests/fixtures/`.

**Interfaces:** CLI accepts `--workspace` (default `~/.juno-brain/workspace`) and optional `--turns-dir`; writes `memory/turn-packet.json` and `.md` atomically.

- [ ] Seed field-faithful workspace fixtures, including old pulse, mixed timestamp forms, jam source, and malformed/missing cases.
- [ ] Implement shared timestamp normalization, per-source freshness, jam precedence, womb sub-checks, flags freshness, and atomic packet writes.
- [ ] Assert packet state, missing/parse behavior, old pulse staleness, jam fallback, and fixture flags propagation.

### Task 2: Pass 2 adjudicator

**Files:** Create `skills/turn-boundary/scripts/turn_adjudicator.py`.

**Interfaces:** CLI accepts `--workspace` and `--turns-dir`; reads `conv_*.json`; emits JSONL ledger, watermark, and turn flags.

- [ ] Add one fixture per named loop signal and cases for refrain, commitment, ignored user role, truncation, and per-chat scope.
- [ ] Implement normalization and named mechanical detectors, then ledger-first per-turn persistence and ledger-tail deduplication.
- [ ] Recompute flags from last 50 Juno ledger entries; assert zero-new run leaves flags byte-identical.

### Task 3: Integration docs and rider patch

**Files:** Create `SKILL.md`, `PROTOCOL.md`, `helm-pulse-rider.patch`, `APPLY.md`.

- [ ] Document turn-boundary fidelity and text/voice behavior, including refrain mention caveat.
- [ ] Create unified diff placing a guarded 30-second adjudicator-then-packet rider after immune patrol and before telemetry, passing workspace explicitly.
- [ ] Document manual patch application; do not apply it.

### Task 4: Verification, receipt, commit, publish attempt

**Files:** Create `docs_dev/turn-boundary-receipt-2026-12-08.md`.

- [ ] Run requested pytest command and capture actual summary.
- [ ] Record build, exact command/output summary, open items, and publish outcome in receipt.
- [ ] Commit deliverables on this branch; attempt GitHub MCP publication and record result.
