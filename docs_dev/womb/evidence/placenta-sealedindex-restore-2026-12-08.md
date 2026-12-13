# Placenta sealed-index restore — 2026-12-08

## Finding

`eb6ad26` removed only the `_SealedIndex` class, its one-per-call construction, and the indexed similarity call from `skills/womb-memory/scripts/placenta-filter.py`. Its other changes touched separate A5, birth, certification, evaluation, and test files. The placenta-file diff contains no accompanying behavior fix. The removal reverted candidate comparisons to scanning every sealed group.

The assigned worktree already contains the restoration from `b2a7a84` (`fix: restore indexed placenta screening`), and current `main` is at `d1344fa` with that commit in its history. The file SHA-256 is `00634e6f5de4a7e713ae54396574b785b17450e4afd40718170ac4c099d61680`. This stream made no source change. It did not touch `birth-run.sh` or its guards.

## Live source availability

The live deployment copy is not reachable from this Windows checkout, so it could not be read independently. Existing evidence `docs_dev/womb/evidence/placenta-index-regression-2026-12-06.json` records its pre-repair SHA-256 as `5cf46619f769e2c2721ad6fa2c62bdf6204aca0900100ddde23d6f66fd64d5d4`, matching the known fast source hash recorded there. Restoration review used git history: `3e92389` introduced the index, `eb6ad26` removed it, and `b2a7a84` restored it.

## Verification

Command: `python -m pytest --basetemp .pytest-placenta-20261208 -q skills/womb-memory/tests`

```text
292 passed, 6 skipped in 37.02s
```

Focused path-use test: `python -m pytest -q skills/womb-memory/tests/test_womb_round.py::test_sealed_index_matches_reference_and_filter_uses_index`

```text
1 passed in 0.09s
```

That test compares the indexed result against `_sealed_similarity` for 240 seeded groups and 101 row sets, then patches `_sealed_similarity` to raise and calls `filter_rows`. Passing proves the filter took the indexed path.

A fresh local timing used 240 seeded groups, 100 row sets, and 100 repetitions (10,000 comparisons per implementation). Each indexed result was asserted equal to its brute-force result before timing.

```text
comparisons=10000 groups=240 brute_seconds=2.316111 indexed_seconds=0.321373 speedup=7.21x
```

This is a local synthetic measurement, not a live workload benchmark.

## Publish status

Receipt and out log published on `stream/2026-12-08-s7-placenta` through authenticated GitHub MCP. No shell `git push` attempted.

