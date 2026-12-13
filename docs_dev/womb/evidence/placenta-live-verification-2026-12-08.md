# Placenta live-copy verification — 2026-12-08

## Scope and base

- Worktree: `C:\Users\cody\AppData\Local\Temp\biometronic-streams\s7-placenta`
- Branch / HEAD before work: `stream/2026-12-08-s7-placenta` / `87cd36260b1e8a483fceb11785a4ed1f4a510825`; clean.
- Live source: `/home/hatch/.juno-brain/workspace/skills/womb-memory/scripts/placenta-filter.py` via `ssh juno`.
- Live SHA-256 read before and after tests: `5cf46619f769e2c2721ad6fa2c62bdf6204aca0900100ddde23d6f66fd64d5d4`; matches S15 receipt.
- Scratch source copied to `C:\Users\cody\codex-launch\r2\s53-scratch\placenta-filter-live.py`; byte count 10,886; SHA-256 matched live exactly. No live writes or package installs.
- S7 and S15 receipts were reread in full before work.

## Full suite against live file and same-day branch baseline

A scratch copy of the repository was made outside the worktree for each run. The live-source scratch file replaced only `skills/womb-memory/scripts/placenta-filter.py` in the live-copy scratch tree. Branch baseline scratch tree used the unmodified branch source. Both ran on Windows Python 3.12. Command shape was `python -m pytest --basetemp <scratch-path> -q <scratch-tree>\skills\womb-memory\tests`.

Live-content scratch suite output:

```text
292 passed, 6 skipped in 22.26s
```

Unmodified branch scratch baseline output:

```text
292 passed, 6 skipped in 21.53s
```

These are full suite results against the exact live file content in the scratch tree; they do not claim pytest ran inside the live VM. The live VM still has no pytest module. S15's statement that 292/6 was branch-only is superseded for the source content: the same suite now passes with the exact live file substituted. The execution remains a Windows scratch run.

## Focused live-source proof

- `_SealedIndex` matches `_sealed_similarity` for 150 deterministic queries: `PASS parity all 150 queries`.
- With `_sealed_similarity` patched to raise, live `filter_rows` quarantined a matching sealed row: `PASS live filter indexed path, reference patched to fail`; decision `quarantine`, reason `sealed_contamination`.
- Live source locations: `_SealedIndex` line 103; per-call construction line 152; indexed call line 177; `intake_rows` line 187.

## Live-source timing

The S15 receipt records workload sizes and timing values, but not its data-generation code or seed. Therefore this run reproduces S15's parameters and method, not its exact generated corpus. This run used `random.Random(20261208)`, the same live module for both implementations, parity checks before timing, 2,400 groups, 150 query sets, 3 reps per sample, 5 samples per path, and alternating timing order.

```text
INDEXED_SECONDS 0.063202600,0.063145800,0.063716500,0.063071800,0.064127900
REFERENCE_SECONDS 1.546414800,1.540231700,1.547833400,1.531923000,1.518010500
MEDIAN_INDEXED 0.063202600009
MEDIAN_REFERENCE 1.540231700012
SPEEDUP 24.369752190
```

S15 reported medians 0.1308888660005323s / 3.9736964009989606s and speedup 30.359315673059623x. The current run confirms indexed acceleration, but does not numerically reproduce S15's result because its deterministic input generator is absent from the receipt. No before/after live baseline is available.

S7-sized workload, run against exact live source with parity checked before timing, used 240 groups, 101 row sets (empty set plus 100 seeded sets), and 100 reps:

```text
S7_LIVE groups=240 row_sets=101 reps=100 indexed_seconds=0.319117300 reference_seconds=2.306752600 speedup=7.228541x
```

The S7 7.21x and S15 30.36x figures used different workload sizes and data, and S15's original sample set is not reproducible from its receipt. Current live runs show 7.23x on the small S7-shaped workload and 24.37x on this disclosed 2,400-group workload. These are not directly comparable speedup baselines.

## Live-versus-branch diff assessment

Live and branch files are not byte-identical. The complete diff has no difference outside `_SealedIndex`: live has a longer historical comment and shorter local variable names (`g`, `gid`, `h`, `n`, `inter`, `sim`) where branch uses descriptive names. The operations and Jaccard numerator/denominator are equivalent. `intake_rows` exists in both files with the same implementation; this claimed live-only behavior is not supported by the current diff. No changed line alters behavior based on source inspection. Hashes: live `5cf46619f769e2c2721ad6fa2c62bdf6204aca0900100ddde23d6f66fd64d5d4`; branch `00634e6f5de4a7e713ae54396574b785b17450e4afd40718170ac4c099d61680`.

## S15 claim-by-claim reconciliation

(a) Live SHA confirmed. `_SealedIndex`, construction, indexed call, and reference function are present at the locations above.

(b) Non-identity confirmed. Current diff is limited to `_SealedIndex` comments and local names; no behavior-changing diff found. The prior receipt's implication that live has later `intake_rows` changes is corrected: `intake_rows` is present in both with identical implementation.

(c) 150-query parity confirmed.

(d) Indexed-path quarantine proof confirmed with reference patched to raise.

(e) Timing method and workload parameters confirmed. Fresh medians are 0.063202600009s indexed and 1.540231700012s reference, 24.369752190x. S15's exact values are not confirmed; its data-generation recipe was not recorded, so fresh corpus is seeded separately.

(f) 292/6 is no longer branch-only for source content: exact live file content passed in the scratch suite, and same-day branch baseline also passed 292/6. Live VM pytest remains unavailable.

## 292/6 versus 262/4 record discrepancy

The 2026-12-06 JSON records 262 passed / 4 skipped and names commit `b2a7a84348a83173fa8a94443ae9d9ce6ffb3790`. Running that exact commit from a clean `git archive` snapshot produced `268 passed, 6 skipped in 21.43s`, not the JSON's 262/4. Current HEAD and both current scratch suites produce 292/6. Test files changed between the named commit and current HEAD; the current tree adds the ROCm stability test and updates five test files. However, the historical archive result proves the JSON's count does not match its named commit in this environment. The available evidence does not identify why the JSON count differs; it remains an unexplained historical mismatch, not silently reconciled by assumption.

## Safety and completion

No birth step was staged or run. No live ledger or replica was written. No package was installed on the live VM. No prior stream receipt or `.out` file was modified. Scratch trees and pytest basetemps are under `C:\Users\cody\codex-launch\r2\s53-scratch\`.
