# `evaluate-proposal.sh` step 6b / Correction 3 implementation — 2026-12-08

Status: implemented locally; route verification blocked by host tooling; commit/publish pending.
Branch: `stream/2026-12-08-s8-eval-trap`

## Decision and basis

- Gate timestamp: proposal `created_at`, parsed as timezone-aware ISO-8601. This is the field `proposal-store.sh` guarantees when it creates a proposal.
- Threshold: 30 days. `core/self-mod/thresholds.json` already defines `autonomy.window_days` as 30; this is the closest existing age window and avoids introducing an unrelated duration.
- Under 30 days: continue normal automatic evaluation.
- At or above 30 days: route to `manual-review`, emit `accepted:false`, `stage:"age-gate"`, and exit 0.
- Missing, invalid, timezone-naive, or future timestamps: route to `manual-review` (fail closed).
- Boundary: exact 30 days is at/above and routes to manual review.
- Step 6b sits after proposal target validation and before baseline measurement / sandbox work. It gates automatic evaluation and avoids spending evaluation work on stale proposals.

Alternatives considered: 7 days (the ACC calibration lookahead, unrelated to proposal currency); 20 proposals (graduation clean-streak count, not elapsed age); allow stale proposals (no age routing); reject stale proposals outright. Chosen 30-day route uses the existing autonomy age window and sends uncertain/old proposals for review rather than deleting or mutating them.

## Implementation

Added the step-6b age route to `core/self-mod/evaluate-proposal.sh`; S8 EXIT trap and cleanup body were not changed. Added current `created_at` values to phase-3 legal and malformed-evaluation fixtures, plus below/boundary/above routing assertions to `tests/run_phase3_harness.sh`.

## Verification

- `git diff --check`: passed.
- `bash -n` and phase-3 harness were invoked through Git Bash. Syntax check passed. The harness was not validly measurable: environment lacked `jq` and Python on PATH. It reported 10 passed / 23 failed, including evaluator tests failing before the age gate at `jq: command not found`; these are environment failures, not route results.
- Below-threshold route: unmeasured; evaluator stopped at PID extraction because `jq` is unavailable.
- Exact 30-day boundary route: unmeasured for same reason.
- Above-threshold route: unmeasured for same reason.
- S8 EXIT-trap regression: harness invoked, but not fully verified because required `jq` and Python executables were unavailable. Harness output above records cleanup checks that did pass, but evaluator success/error/TERM coverage did not complete.
- No route output or passing evaluator result is claimed.
- GitHub MCP publishing is unavailable; commit remains local. The authenticated fetch for parent `59e0ef679999e0aaef7dbcd00288ff9903d7a4b6` returned API 422, “No commit found for SHA”. Publishing from another base would make a divergent branch. Shell `git push` was not attempted.

