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

No open item for this fix. GitHub MCP branch-name lookup returned expected base `63fdd93141cf166b99f21ab018ea4691fbd26072`. The first fix commit, `d6c0af85766f113516a7330de1292db7bf2c5344`, was published with `github_update_ref`, `expected_sha=63fdd93141cf166b99f21ab018ea4691fbd26072`, and `force=false`. Branch-name lookup then returned `d6c0af85766f113516a7330de1292db7bf2c5344`. Branch-ref file readback matched every LF-normalized blob SHA:

| File | LF-normalized blob SHA |
| --- | --- |
| `core/self-mod/evaluate-proposal.sh` | `28d0ef5f3bd805e133dd47942d3eb547801727b1` |
| `tests/run_phase3_harness.sh` | `bce3341125c23b71856cdaf96191ce57fdd15f32` |
| `docs_dev/womb/evidence/t1-t21-acceptance-map.md` | `328baf8f2f8b06bfaf3e961a65b1ccace65009f3` |
| `docs_dev/womb/evidence/evaluate-proposal-step6b-window-days-fix-2026-12-08.md` | `9a5ffe948cc3b3a69f786493c522aff6aaca50df` |

The pre-existing `docs_dev/womb/evidence/evaluate-proposal-step6b-window-days-2026-12-08.out` and prior receipts were left untouched.
