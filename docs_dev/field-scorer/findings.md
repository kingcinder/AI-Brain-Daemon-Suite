> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Dated findings snapshot; not current scorer status. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Findings
- Codebase split (measured 2026-11-27): 42,308 shell lines / 9,530 python lines (~82/18); 342 .sh files / 37 .py files.
- Skills hot simultaneously (S.witch, 25-slot cap): brainstorming, planning, python (ep 26ad7d40), bash (ep b9c899c3). No evictions.
- Field tab exists: fragment memory/dashboard-fragments/field.json, state memory/field-state.json, scores are hand-set seed, labelled not-telemetry.
- Dashboard rebuilds on the 30-min pulse; served page reloads ~10s after a fragment change.
- Process stream outputs available to a scorer: memory/process-stream-features.jsonl (per-batch loop, friction, certainty, repair, hesitation, claim backing), memory/process-stream-state.json; ACC: memory/acc-state.json pattern counts + resolve-check.
