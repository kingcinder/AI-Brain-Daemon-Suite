# Correction 3 — validated `autonomy.window_days` age gate

Date: 2026-12-08
Branch: `stream/2026-12-08-s8-eval-trap`
Base: `63fdd93141cf166b99f21ab018ea4691fbd26072`

## Change

- `core/self-mod/evaluate-proposal.sh:38,79-113`: resolve `thresholds.json` from `SELF_DIR` by default, independent of caller CWD. `EVALUATE_THRESHOLDS_PATH` is a test seam for scratch threshold files. Parse `autonomy.window_days` and accept only a present, readable JSON integer greater than zero; Python booleans are rejected despite being integer subclasses. Missing, unreadable, malformed, non-integer, or non-positive configuration emits a manual-review result and does not abort the evaluator. Age comparison uses the validated value. Timestamp failures retain fail-closed routing. Timestamp age-gate reason now includes the configured day count; invalid config uses `autonomy_window_days_missing_invalid_or_unreadable`.
- `tests/run_phase3_harness.sh:221-289`: update boundary wording; run the age checks from a different CWD; add scratch-copy missing, string-valued, and zero config checks; retain the four S29 timestamp variants and S8 EXIT-trap assertions.
- `docs_dev/womb/evidence/t1-t21-acceptance-map.md:28`: update only Correction 3 row.
- `core/self-mod/thresholds.json` remains unchanged; configured value remains 30.

Repository scan for `created_at_missing_invalid_or_at_least_30_days_old`, the old 30-day comment, and `timedelta(days=30)` returned no matches (excluding the protected S32/S35 `.out` blocker record).

## Verification

Command: Windows PowerShell launched MSYS2 Bash with the temporary `python3` shim directory first on `PATH`, then ran:

```bash
cd /c/Users/cody/AppData/Local/Temp/biometronic-streams/s8-eval-trap
PATH="$shimPosix:/c/Program Files/Python312:/usr/bin:/bin:$PATH" bash tests/run_phase3_harness.sh
```

The shim invokes the installed `C:/Program Files/Python312/python.exe`; MSYS2 supplies Bash, `jq`, and `flock`. Final output:

```text
PASS: step 6b below configured window proceeds to evaluation
PASS: step 6b boundary configured-window boundary routes to manual review
PASS: step 6b above configured-window boundary routes to manual review
PASS: step 6b missing window_days config fails closed to manual review
PASS: step 6b invalid window_days config fails closed to manual review
PASS: step 6b zero window_days config fails closed to manual review
PASS: step 6b missing timestamp fails closed to manual review
PASS: step 6b invalid timestamp fails closed to manual review
PASS: step 6b naive timestamp fails closed to manual review
PASS: step 6b future timestamp fails closed to manual review
PASS: evaluate hard error preserves failure status
PASS: evaluate hard error removes baseline and sandbox temp dirs
PASS: evaluate TERM exit status preserved
PASS: evaluate TERM removes baseline and sandbox temp dirs
========================================
Phase 3 harness: 38 passed, 0 failed
========================================
```

`git diff --check` passed. No tests used or modified the real thresholds file; invalid configuration checks used scratch copies. Age tests ran with CWD set to the harness temporary directory and resolved the real evaluator thresholds through its own script directory.

## Remaining items

GitHub publication and remote blob readback remain pending. The pre-existing `docs_dev/womb/evidence/evaluate-proposal-step6b-window-days-2026-12-08.out` and prior receipts were left untouched.
