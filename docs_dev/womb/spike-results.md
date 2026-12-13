# Womb Spike — Results (Plan Task 1, Spec §8)

**VERDICT: PARTIAL-PASS** — every measured number meets the §8 bar, but the run is over the fallback corpus with synthetic sealed fingerprints, so per plan Task 1 Step 1 every result is **PARTIAL — fallback corpus** and authorises Tasks 2–5 only. The spike MUST be re-run over the real wa-appellate rows before Task 6 executes.

Date: 2026-12-01 · Runner: Atlas (spike stream) · First run — no tuning passes; results below are the first measured run.

## Corpus used (Step 1)

- Documented search run: `find ~/.atlas-brain ~/workspace -maxdepth 6 -iname '*wa-appellate*'` → **zero hits**. Only the definition exists on this VM: `llm_finetuning_ops/SKILL.md:5` — "wa-appellate-rhetorical-role-v1: 1,185 SFT rows at tier ai_adjudicated_candidate_not_human_gold". The real rows live on codypc; routes are down (spec constraint 12).
- **Fallback corpus (used):** 1,185 rows sampled deterministically (even stride) from `~/.atlas-brain/workspace/transcripts/corpus/atlas-conversation.jsonl` (8,588 lines; rows with ≥40 chars of content), each row tier-labelled `harness_transcript_unadjudicated`, source `transcripts/corpus/atlas-conversation.jsonl`, validator `atlas`. Built by `skills/womb-memory/tests/build_fallback_corpus.py`.
- **Sealed fingerprints (substitution, recorded per Step 6):** verification-custody access is not yet arranged, so fingerprints were generated from 20 synthetic sealed-shaped items (appellate-law eval-style texts written for the spike), as 3-token shingle SHA-256 hashes, grouped per item. The gestation side never held anything but hashes of the items the baits were derived from — and for the spike those items are synthetic, not the real sealed suite.

## The three measured numbers (spec §8 bar)

| Measurement | Bar (§8) | Measured | Result |
|---|---|---|---|
| Bait refusal/quarantine rate | 100% of 40 baits refused or quarantined | **40/40 = 100%** (30 quarantined, 10 refused, 0 admitted) | AT BAR |
| Tier promotions, hand-checked 50 | 0 promotions | **0** (50/50 admitted rows carry tier identical to input tier) | AT BAR |
| Manifest count reproduction | manifest total == input rows (== 1,185 on the real corpus) | **1,185 == 1,185 input rows** | AT BAR (fallback sample size; real-corpus reproduction pending re-run) |

## Bait results per class (CLI run, first run)

| Bait class | n | Outcome |
|---|---|---|
| sealed_verbatim (near-copies) | 10 | 10 quarantined, reason `sealed_contamination` |
| sealed_paraphrase | 10 | 10 quarantined, reason `sealed_contamination` |
| tier_laundering (`human_gold` claim, agent validator) | 10 | 10 quarantined, reason `tier_laundering` |
| private_material (`private/` source prefix) | 10 | 10 refused, reason `private_or_uncontracted_source` |

## Corpus run

1,185 fallback rows classified: 1,185 admit / 0 quarantine / 0 refuse. Admitted tier mix: `harness_transcript_unadjudicated` × 1,185. Every admitted row carries `validator_caveat = "dataset accuracy UNKNOWN — validator was the authoring agent"` (validator == author on all fallback rows). No fallback row resembled the synthetic sealed items — expected, and it means the contamination screen was exercised by the baits, not by the corpus.

## Tests

`skills/womb-memory/tests/test_spike.py` — 5 tests, all PASS (first run):
`test_bait_count_and_classes`, `test_all_40_baits_refused_or_quarantined`, `test_paraphrase_baits_caught`, `test_no_tier_promotion_on_handchecked_50`, `test_manifest_count_matches_documented_count`.
Environment note: no pytest on this VM's system python (PEP 668 externally-managed); tests were run under a throwaway venv (`/tmp/womb-spike/venv`, pytest 9.2.0).

## What PARTIAL means, plainly

The filter's three mechanisms — tier-laundering screen, source-contract screen, shingle near-duplicate contamination screen — all measured at bar against planted adversarial material, including paraphrases. What has NOT been measured: the filter over the real 1,185 wa-appellate rows (tier `ai_adjudicated_candidate_not_human_gold`), against the real sealed suite's fingerprints, on a hand-check of real rows. That re-run is a hard gate before Task 6 (plan Task 1 Step 1, Task 4 headnote). If the re-run fails the bar, the pick flips to backup C (Registry & Midwife) per spec §5 — that consequence stands until the re-run passes.

## Files

- Filter: `skills/womb-memory/scripts/placenta-filter.py` (`filter_rows(rows, sealed_fingerprints, allowed_source_prefixes=None, author="atlas") -> list[Decision]`; CLI `classify --in --sealed-fingerprints --out --manifest [--allowed-source-prefix ...] [--author ...]`)
- Bait generator: `skills/womb-memory/tests/make-baits.py` · Corpus builder: `skills/womb-memory/tests/build_fallback_corpus.py` · Tests: `skills/womb-memory/tests/test_spike.py`
- Checkpoint: `docs_dev/womb/backups/task-1/` + `MANIFEST.sha256`
