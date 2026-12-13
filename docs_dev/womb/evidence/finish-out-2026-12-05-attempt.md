# December 5 finish-out attempt

The user supplied `finish-out-codex-prompt-2026-12-05 (1).md` as the run instructions. The existing checklist remains the baseline.

## A5 input check

`ssh atlas 'cat /home/hatch/.atlas-brain/workspace/skills/verification-memory/sealed-suite/suite-manifest.json'` returned the live `womb-sealed-eval` manifest, version `v1-2026-12-04`. It describes one 10,214-item corpus likelihood suite. Its scorer requires exact `sealed_outputs.jsonl` inference output from an evaluated artifact. The manifest does not define 20 per-organ scores. No evaluated F0 checkpoint or signed founding alphabet certificate was supplied in the new prompt or the accessible live gate directory. The 20-score A5 certificate cannot be issued from the available measurements.

## D-1 veto implementation

Dither's supplied instruction adopts an independent veto. `certify.py` now requires a named independent midwife record before issuing a passing birth certificate. Its `dissent` verdict records `birth_vetoed` with the reader and reason and exits 3. A `concur` verdict only clears this veto. The existing signature and sealed evaluation still determine birth eligibility. `llm-factory-plan.md` §8.6 records the M9 amendment.

`python -m pytest -q skills/womb-memory/tests/test_womb_twins.py` returned 2 passed. The full Womb Python suite returned 236 passed, 2 skipped Linux ACL cases, and the same 2 archived corpus failures reported in the previous checkpoint. The first shell run returned `PASS=38 FAIL=16` because the Windows launcher lacked the existing Git Bash path, Python subprocess, and temporary-directory fixture shims. Repeating with those shims returned `PASS=54 FAIL=0`, including both new veto assertions.

The archived transcript exists on Atlas at 3,474,856 bytes. Running `test_no_tier_promotion_on_handchecked_50` there passed. `test_manifest_count_matches_documented_count` then exposed a real stale test invocation: the placenta CLI now requires `--lot-store`, `--contract`, and `--memory`. The local test now passes those arguments. A direct Atlas replay returned `total=1185 admit=0 quarantine=0 refuse=1185` and verified both the output and manifest had 1,185 rows. The zero admits are expected for these unlotted fallback rows. The local Windows Python suite still cannot open the Atlas-only transcript.

## Remaining critical path

A5 needs 20 versioned, replayable organ suites, an evaluated F0 checkpoint, and an independent measurement review. The single sealed corpus scorer cannot supply those values. A6 and subsequent founding gates remain closed. The D-1 implementation is local and has not been deployed or pushed.
