> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Historical task plan; scorer is implemented (`skills/insula-memory/scripts/field-score.py`). Paths/counts herein are capture-time. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Task: Field Scorer — measured refresh for the Field radar

## Goal
The Field tab's six spokes refresh from measured harness evidence on the
pulse cadence, replacing hand-set seed scores, with every score labelled
measured / proxy / unmeasured.

## Phases
- [x] Phase 1: Brainstorm (brainstorming skill) — brainstorm.md, winner A+B, C later
- [x] Phase 2: Plan (writing-plans skill) — implementation plan w/ tasks, tests, interfaces
- [x] Phase 3: Spike — verify marker density in process-stream-features.jsonl (24h)
- [x] Phase 4: Implement (python skill for field-score.py, bash skill for the pulse hook, simultaneously)
- [x] Phase 5: Verify — sentinel batch moves a spoke; heartbeat-check still 12/12; regression guard added

## Decisions
| Decision | Rationale | Date |
|----------|-----------|------|
| Skill order: brainstorming → planning → python+bash together | Dither's order; codebase is ~82/18 shell/python by lines | 2026-11-27 |
| Scorer consumes derived features only | Process-stream design rule: features out, raw never stored | 2026-11-27 |

## Errors Encountered
| Error | Attempt | Resolution |
|-------|---------|------------|
| brainstorming/python SKILL.md not at shelf paths | 1 | Found hot-loaded copies under ~/workspace/s.witch/hot/; python+bash loaded via switch.py (episodes 26ad7d40, b9c899c3) |
