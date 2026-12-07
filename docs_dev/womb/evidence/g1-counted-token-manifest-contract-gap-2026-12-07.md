# G1 counted-token manifest contract gap

Checked current main at `2141a31` on 2026-12-07. Scope: trace the G1 reader against the house plan and add only checks supported by the existing contract. No training, scoring, live gate act, tier change, or GPU work.

## Contract present in the plan

- Factory Plan §2.1 / §5.2 requires placenta-admitted, tier-eligible tokens; corpus budgets come from manifest-documented counts, not estimates.
- Plan Addendum A Task 7C says `gestation-sweep.py` reads corpus token counts from Task 7A manifests and that a missing metric means G1 is unmet.
- The plan does **not** define a canonical counted-token manifest schema, eligible-tier allowlist or predicate, count provenance/signature, duplicate-content rule, tokenizer binding, or independent recount procedure.
- The reader's de facto interface is `corpus_root/lineages/<lineage_id>/counted-token-manifest.json` with an `admitted_token_counts` object mapping lot hashes to nonnegative integer token counts. There is no writer for this file in the repository.

## Local hardening applied

`womb_development.read_counted_tokens()` now treats unreadable, malformed, or non-object JSON as a missing metric (`None`), so the round reports G1 unmet instead of crashing. It accepts only lowercase 64-character hexadecimal keys, matching the canonical lot-hash format in `womb_lots.py`; booleans, negative values, and non-integer counts remain refused. Regression coverage is in `tests/test_womb_development.py`.

Focused verification on Windows with CUDA/HIP visibility disabled: `test_womb_development.py` and `test_womb_autogrowth.py` passed **43/43**. The default pytest temp cleanup first hit a pre-existing ACL error under `pytest-of-cody`; rerunning with a fresh isolated `--basetemp` passed cleanly.

## Owner/spec input still required

Task 7A / the factory policy owner must define and publish:

1. A versioned manifest schema, including which file and corpus version it binds, tokenizer hash, lot hashes, row/token counts, and integrity/provenance evidence.
2. The exact per-row eligibility rule or allowed tiers, including how placenta admission and `training_eligible` are represented and checked.
3. Counting semantics for duplicate passage IDs/content, annotation-only lots, replay, and repeated epochs. The current-host A5 recheck excludes duplicate/annotation lots as additional unique source passages, but the G1 manifest contract does not encode that rule.
4. The trusted writer and independent verification procedure that produce the documented counts.

Until that contract exists, this patch validates only manifest shape, count types/ranges, and lot-hash syntax. It does not prove that a listed lot exists, that its rows are eligible, or that its token count is accurate. The latest current-host A5 audit found zero eligible F0 tokens and no live lineage manifest to recount; no G1 target is met by this change.
