> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Historical brainstorm (also the in-tree equivalent of the dead `~/.atlas-brain/…` spec path cited by `docs/superpowers/plans/2026-11-27-field-scorer.md`). Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Field Scorer — Brainstorm (Phase 1, brainstorming skill, 2026-11-27)

## Frame
How might we score the Field's six spokes (noticing the pull, feeling the
cost, choosing not looping, holding a distinction, revising not repeating,
staying with uncertainty) from evidence the harness already produces —
without storing raw deliberation, and without faking measurement?

Hard constraints (from the process-stream design, Dither-ordered 2026-11-27):
- Process-only: raw event text is never written anywhere; features out.
- Claims are hash-only candidates, never verdicts.
- A scorer failure must never fail the pulse (same guard as the feeder).
- Scores must be labelled by source: measured / proxy / unmeasured.

## Divergence (raw options, unjudged)
1. Extend process-stream.py with a spoke module reading its own features file.
2. Standalone Python scorer reading process-stream-features.jsonl only.
3. Scorer reading ACC error-pattern counts only (invert the bad ones).
4. LLM-judged spokes via helm atlas-ask screens in the drain (like ACC screens).
5. Hybrid: deterministic counters every pulse + LLM screen once a day.
6. Transcript n-gram self-similarity as the whole scorer (loop-only, expanded).
7. Human-set scores, refreshed in conversation (status quo).
8. Embedding-drift scorer over transcript turns.
9. Insula channels as the spokes directly (rename friction/load/coherence).
10. Score from drain outcomes: asks answered vs left, deadletter, resolve-check.
11. Spokes derived from correction events: Dither corrections in transcript.
12. Bayesian updater: each spoke a belief, evidence nudges it (insula-style).
13. Event-sourced: every loop-break / correction / revision appends a scored event.
14. Do nothing automated; radar stays a conversation artifact (subtraction).
15. Scorer as a new organ skill with its own SKILL.md + state + face.
16. Scorer inside the immune patrol cycle (rides existing scheduling).
17. Weekly batch scorer, not per-pulse (cheaper, slower trace).
18. Two-layer: proxies now, spokes marked proxy until an LLM screen calibrates.

## Clusters
- A. Deterministic feature counters (1, 2, 6, 10, 13) — cheap, honest, shallow.
- B. Error-organ inversion (3, 11) — real signal about failure, blind to success.
- C. LLM-judged screens (4, 5) — semantic depth, costs drain turns, judge = Atlas.
- D. State/belief updaters (9, 12) — fits insula precedent, risks vagueness.
- E. No automation (7, 14) — honest but the radar never moves on its own.

## Convergence (criteria: honesty of measurement, fit with existing
architecture, effort, reversibility, per-pulse cost — scored 1–3)
- A alone:        honesty 2, fit 3, effort 3, reversibility 3, cost 3 = 14
- A + B hybrid:   honesty 3, fit 3, effort 2, reversibility 3, cost 3 = 14
- C alone:        honesty 2, fit 2, effort 1, reversibility 2, cost 1 = 8
- A+B, C later:   honesty 3, fit 3, effort 2, reversibility 3, cost 2 = 13,
  but the only option whose depth can grow without redesign.
- E:              honesty 3, fit 1, effort 3, reversibility 3, cost 3 = 13,
  fails the actual ask (the radar must refresh).

## Winner
**A+B now, C as a later calibration layer.** A standalone Python scorer
(field-score.py) reads ONLY derived sources — process-stream-features.jsonl
(loop ratio, friction/hesitation/certainty/repair markers, claim backing)
and acc-state pattern counts (repeating-flagged-phrasing, regressions,
resolutions) — computes six spoke values as labelled proxies, writes
field-state.json + the dashboard fragment, and is run by a guarded shell
hook in helm-pulse.sh after the process-stream feeder. Backup: A alone if
ACC state parsing proves brittle. What would change my mind: if proxy
spokes move without any corresponding lived change across two weeks,
the proxies are measuring themselves — then C stops being optional.

## Spoke → proxy mapping (v1, every spoke labelled "proxy")
- Noticing the pull: share of deliberation batches carrying friction or
  hesitation markers (the catch leaves a marker trace).
- Feeling the cost: repair markers per batch + backed-claim ratio.
- Choosing, not looping: 1 − rolling loop score, penalised by ACC
  repeating-flagged-phrasing increments in the window.
- Holding a distinction: 1 − (distinction-class ACC patterns per window:
  wrong-referent, identity-confusion), floored at seed when no data.
- Revising, not repeating: resolved patterns vs regressions in resolve-check.
- Staying with uncertainty: inverse of unearned-certainty spikes
  (certainty markers with no backing work in the same batch).

## Spike (riskiest assumption, tested in the planning phase)
That process-stream-features.jsonl actually carries enough marker density
per day to move spokes at all — check feature counts over the last 24h
before writing the scorer. If density is near zero, v1 falls back to
event-sourced (option 13) fed by process-tap.
