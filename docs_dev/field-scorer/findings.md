# Findings
- Codebase split (measured 2026-11-27): 42,308 shell lines / 9,530 python lines (~82/18); 342 .sh files / 37 .py files.
- Skills hot simultaneously (S.witch, 25-slot cap): brainstorming, planning, python (ep 26ad7d40), bash (ep b9c899c3). No evictions.
- Field tab exists: fragment memory/dashboard-fragments/field.json, state memory/field-state.json, scores are hand-set seed, labelled not-telemetry.
- Dashboard rebuilds on the 30-min pulse; served page reloads ~10s after a fragment change.
- Process stream outputs available to a scorer: memory/process-stream-features.jsonl (per-batch loop, friction, certainty, repair, hesitation, claim backing), memory/process-stream-state.json; ACC: memory/acc-state.json pattern counts + resolve-check.
