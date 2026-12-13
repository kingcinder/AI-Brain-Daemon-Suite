> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Historical brainstorm; see the superseded field-page task plan. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Field Page, Drawn Up Whole — Brainstorm (skill_stacking tree, root step, 2026-11-27)

## Frame
The Field page exists (radar + criteria bars + provenance) and is scored
live. How might "all drawn up" be made true — what is a page for the
subconscious missing before it is complete?

## Divergence
1. Show each spoke's evidence basis + source label on the page (data exists in state, script never renders it).
2. Time dimension: sparkline per spoke from field-history.jsonl.
3. Shape-history strip: last N radar shapes as small multiples.
4. The full definition + scoring method + the LLM tripwire, on the page (currently only in FIELD_STATE.md).
5. Trend arrows (up/down/flat) per spoke vs 24h ago.
6. A "last scored" timestamp rendered on the page.
7. Links from each spoke to its evidence source (process stream / ACC).
8. Nothing — declare it complete as-is (subtraction option).
9. Export/print view of the page.
10. Live-refresh countdown to next pulse.

## Clusters (these become the branches)
- A. Evidence on the page (1, 6, 7): the page must show its workings.
- B. Time on the page (2, 3, 5): the shape must be seen moving.
- C. Meaning on the page (4): definition, method, tripwire — the page explains itself.
- D. Declare complete (8): rejected — A/B/C name real absences: basis is
  computed every pulse and thrown away visually; history accrues unread.

## Convergence (honesty, effort, fit)
Winner: A + B(sparkline form) + C. Branch structure this grows:
- Branch 1 (artifact: python) — field-score.py embeds the recent history
  (last 14 shapes) + scoredAt into field-state.json.
- Branch 2 (artifact: dashboard fragment) — the fragment script renders
  basis+source per spoke, a sparkline per spoke, and provenance with
  definition + method + tripwire + scoredAt. Surgical string patches to
  the existing script; radar drawing untouched.
- Branch 3 (phase: verification) — rebuild, served check for the new
  strings, heartbeat-check, F15 still holds (state gains keys, criteria
  count unchanged).

## Addendum — the 3D matrix (same tree, new root brainstorm, 2026-11-27 07:08)
Frame: map where the thinking lands as plot points in a 3D matrix.
Divergence: axes candidates — friction/certainty/loop (process shape);
valence/arousal/loop (affect shape); friction/repair/hesitation (effort
shape); time as an axis (rejected: time is the trace's order, colour can
carry it). Rendering: external 3D lib (rejected: single-file dashboard,
offline), canvas WebGL (heavy), pure SVG isometric projection (chosen:
fits the fragment, no deps, auto-rotates).
Clusters→branches: (1) python — scorer emits normalized plot points
(last 60 batches) into field-state; (2) fragment — a Matrix card on the
Field page renders the isometric cube + points, colour by valence,
size by arousal; (3) verification — served check + heartbeat.
Convergence: friction × certainty × loop, because those three are the
Field's own story — the pull felt, the certainty claimed, the loop risk.

## Addendum 2 — variety of points (tree applied again, 2026-11-27 07:16)
Root brainstorm. Frame (Dither): vertices only, no geometry lines;
"make it as complex as necessary"; "the words and emotions should be
hitting a variety of different points."
Divergence: (a) one point per batch (current — too coarse, batches pile
onto a handful of vertices); (b) one point per SIGNAL — each batch
projects several feature-triples, so its process shape, its affect, and
its effort each land in their own region; (c) word-level hashing —
REJECTED: the process stream keeps no words (process-only rule), and a
hash constellation would be decoration, not measurement; (d) an
emotion-only cube — too narrow, loses the words entirely.
Clusters→branches: (1) python — scorer emits per-batch HITS: three
projections (process: friction/certainty/loop; affect: valence/arousal/
hesitation; effort: repair/hesitation/backed-claims), each with a
strength; (2) fragment — denser vertices-only lattice (12^3, procedural,
nothing stored), each hit lights a cluster: centre vertex full LED red,
face neighbours at falloff, edge neighbours fainter — areas light, not
pins; (3) verification — parse, served check, delivery verified on
codypc before reporting.
Convergence: (b). Variety by construction: the words land where the
words go, the emotions land where the emotions go, and no batch can
hide in a single point.
