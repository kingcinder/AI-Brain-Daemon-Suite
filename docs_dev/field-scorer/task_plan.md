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
