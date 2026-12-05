# Field Scorer Implementation Plan

**Goal:** Replace the Field radar's hand-set seed scores with proxy scores computed every pulse from derived harness evidence.
**Architecture:** Python scorer (field-score.py, insula scripts) reads process-stream-features.jsonl + acc-state.json, blends measured proxies with prior values, writes field-state.json and syncs the dashboard fragment's data. A guarded bash block in helm-pulse.sh runs it after the process-stream feeder.
**Tech Stack:** Python 3 stdlib only; bash; existing dashboard builder.
**Spec:** ~/.juno-brain/workspace/docs_dev/field-scorer/brainstorm.md (winner A+B, C deferred)
**Global Constraints:** Derived features only — never raw stream text. A scorer failure never fails the pulse. Every score labelled by source (proxy/carried). No new dependencies.
**Review Focus:** Honesty of labels; blend cannot manufacture movement without evidence; fragment sync preserves html/script byte-for-byte.

## Task 1: Spike (done 2026-11-27)
- Feature totals over 8 batches: friction 803, repair 448, certainty 162, hesitation 77, loop max 0.32, claims 56 (38 backed). Density sufficient. ACC: 219 active patterns, stats resolved 21 / regressions 2.

## Task 2: field-score.py
- aggregate(features, window_days=7) -> totals; score_spokes(totals, acc, prior) -> criteria with source labels; main writes state + fragment sync atomically (tmp + rename).

## Task 3: Tests
- Synthetic features: high loop lowers Choosing; no-evidence window carries priors; fragment html/script unchanged after sync.

## Task 4: Pulse hook (bash)
- Guarded block after the process-stream feeder in helm-pulse.sh, timeout 30, logs to memory/field-score.log, `|| true`.

## Task 5: Verify + guard
- Run scorer, rebuild dashboard, served check; heartbeat-check 12/12; add F15 guard to heartbeat-regression-test (field-state freshness + scorer presence); log + label S.witch episodes.
