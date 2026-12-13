# A5 eligibility manifest — 2026-12-08

## Result

`tier-eligibility.json` is an **incomplete blocker record**, not a scoring authorization. It records `tier_eligible_tokens: 0`. No lot manifest declares a tier eligible for the F0 100M target. No tokens were promoted or estimated. The scorer requires a positive count and will reject this file.

The runner path from the S50 dry-run is repository-root `tier-eligibility.json`, passed as `--tier-eligibility tier-eligibility.json`.

## Snapshot and binding verification

Fresh SHA-256, byte, and row counts:

| Input | Bytes | Rows | SHA-256 | Recount result |
| --- | ---: | ---: | --- | --- |
| `data/passages.jsonl` | 115,515,647 | 50,000 | `d46ddbc91417e2f3765a6103bb2e160aae80645c598d525121701f3651658490` | MATCH; train 39,786, test 5,101, dev 5,113 |
| `runs/proposals/normalized/gpt6-interactive-unreviewed-candidates-v50.jsonl` | 4,939,121 | 2,202 | `b250b44b117649fe794f47e5f9324ade9d7af3805a083c827d00f04ad5c4c9fa` | MATCH |
| `data/train_pending_review.jsonl` | 7,680,707 | 39,786 | `38564bb765836b7d73e9624f8d1e50452f14ab41b20136fd58888916d3603e94` | MATCH |
| Production tokenizer `founding-tokenizer.json` | 934,105 | — | `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3` | MATCH to pin |
| `tokenizer-pin.json` | 1,156 | — | `a7f4dc2c55745fb6c7412ac40a378403d42127a3258cfd57c418ecb4777f6e84` | Present |
| Local owner package `organ-suites.json` | 66,007 | 20 organs / 92 checks | `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961` | MATCH to stated owner bytes |
| Runner v2 input `a5-organ-suites-v2-2026-12-08.json` | 40,123 | 20 organs / 92 checks | `e28f20649e909ee8efc730bf91b1d3addb3220b5cf93afac563176cd25846060` | Fresh hash; exact `--organ-suites` bytes |

No snapshot hash mismatch occurred. The local v2 runner bundle is the byte-level binding required by the S50 runner; the owner package hash is recorded separately as source provenance.

## Uncapped pool and lot coverage

The dataset manifest and `data/build_report.md` record **526,523 candidate passages generated before the source cap** from 20,345 opinion sources. The 50,000-row `passages.jsonl` is the sampled capped artifact, not the pool. The tree does not contain a complete 526,523-row uncapped passage file. `data/checkpoints/staging.jsonl` has 953,229 rows: 100,396 candidate records seen before sampling plus 852,833 rejected records. Its 658,430,840 bytes match the checkpoint's `committed_stage_bytes`; it is not the full uncapped pool.

All lot payload passage IDs that match the WA appellate pool are inside the capped file. Across all eight lot manifests, duplicate IDs and mirrored lots reduce to **39,786 unique capped passage IDs** covered. Thus **486,737** of the 526,523 pre-cap candidates are not represented by those lots (526,523 minus 39,786). This is a row-count subtraction from the dataset manifest, not a claim that the absent uncapped rows were individually re-enumerated. The 1,540-row public-candidate lot is from a separate source and has no passage-ID overlap with the WA dataset.

## Lot inventory and adjudication

“Admitted” below describes admission to the named D3 manifest. It does not change each row's recorded tier. D3-R2 manifests are staged replacement copies; their receipt says fresh screening and gate replay remain required. They add no distinct rows. Womb-local and pending lots remain staged. All tiers below come from the manifests; no case-level labels were created or promoted.

| Location / lot hash | Contract; source + revision | Expected / extracted; recount | Tier counts | Eligible tokens | WA pool / capped coverage | Standing |
| --- | --- | --- | --- | ---: | --- | --- |
| `womb-lots/23f50c541db4017193fb9455520d9f3a416cc19f44bc603a6aaf81c89d71beb0` | `staged-local-passages`; `data/passages.jsonl` + `d46ddbc91417e2f3765a6103bb2e160aae80645c598d525121701f3651658490` | 39,786 / 39,786; MATCH | `unreviewed_candidate`: 39,786 | 0 | Yes / yes; all 39,786 train rows | Staged, unreviewed; ineligible |
| `womb-lots/631a7fcab28aebdafdc046054c6f44ca214e5268d7336381e1e53282713d96a7` | `staged-local-proposals`; `runs/proposals/normalized/gpt6-interactive-unreviewed-candidates-v50.jsonl` + `b250b44b117649fe794f47e5f9324ade9d7af3805a083c827d00f04ad5c4c9fa` | 2,202 / 2,202; MATCH | `unreviewed_candidate`: 2,202 | 0 | Yes / yes; IDs overlap capped train rows | Staged annotation layer, unreviewed; ineligible |
| `womb-lots/9497192f3432e01cfd04cff9f5e1315e71ad5d88586bdd15facd66b32f19e931` | `staged-public-candidate`; `kingcinder/LLM-Finetuning-DATA` + `4fae872b2b5c41729541bf1a65da34ffe3a338d5` | 1,770 / 1,540; SHORTFALL | `ai_adjudicated_candidate_not_human_gold`: 1,540 | 0 | No / no; separate source | Shortfall; non-human-gold; ineligible |
| `womb-lots/c519147e05c7d9c167f07c59ad8dd243c4486bb9eab278e314639a2bc85dd854` | `staged-local-pending_review`; `data/train_pending_review.jsonl` + `38564bb765836b7d73e9624f8d1e50452f14ab41b20136fd58888916d3603e94` | 39,786 / 39,786; MATCH | `unreviewed_candidate`: 39,786 | 0 | Yes / yes; duplicate review layer for capped train rows | Pending review; ineligible |
| `d3-admitted-2026-12-05/4f2e36a99270ec8370d0be21a29c3c77e9e2de44ff0abd7288da42d3a03a563a` | `d3-regenerated-wa-appellate-feedstock`; proposal source + `b250b44b117649fe794f47e5f9324ade9d7af3805a083c827d00f04ad5c4c9fa` | 2,193 / 2,193; MATCH | `unreviewed_candidate`: 2,193 | 0 | Yes / yes; IDs overlap capped train rows | Admitted lot; row tier remains unreviewed; ineligible |
| `d3-admitted-2026-12-05/9ce2cba95c055b7a1eb93c5c2098273c45c4b424377e21ca62083eba5ef378f5` | `d3-regenerated-wa-appellate-feedstock`; `data/passages.jsonl` + `d46ddbc91417e2f3765a6103bb2e160aae80645c598d525121701f3651658490` | 39,391 / 39,391; MATCH | `unreviewed_candidate`: 39,391 | 0 | Yes / yes; subset of capped train rows | Admitted lot; row tier remains unreviewed; ineligible |
| `d3-r2-2026-12-05/6019fc4d3b9e86871e9a9ece0539f653764af39b27c708d9607820c8be36d6fd` | `d3-regenerated-wa-appellate-feedstock-r2`; `data/passages.jsonl` + `d46ddbc91417e2f3765a6103bb2e160aae80645c598d525121701f3651658490` | 39,391 / 39,391; MATCH | `unreviewed_candidate`: 39,391 | 0 | Yes / yes; exact row-file hash mirrors D3 admitted lot | Staged replacement; not a new admission; pending screening; ineligible |
| `d3-r2-2026-12-05/9b0537631184a9188007a4583172bfc5bca13795d8261b5352c74aa5015ecd54` | `d3-regenerated-wa-appellate-feedstock-r2`; proposal source + `b250b44b117649fe794f47e5f9324ade9d7af3805a083c827d00f04ad5c4c9fa` | 2,193 / 2,193; MATCH | `unreviewed_candidate`: 2,193 | 0 | Yes / yes; exact row-file hash mirrors D3 admitted lot | Staged replacement; not a new admission; pending screening; ineligible |

The D3 admission record separately excludes **404 refused rows**. They are not lots and contribute zero. All eight manifests were read in full. No lot remains uninspected; the staged/public lots remain unadjudicated for F0 eligibility because their recorded tiers do not establish eligible training data. The D3-R2 contract and staging receipt require fresh independent screening and gate replay; neither is claimed here.

## Token counts

Eligibility was counted from manifest tier declarations, not inferred from text. Every accepted D3 row is `unreviewed_candidate`; the other candidate lot is `ai_adjudicated_candidate_not_human_gold`; pending, refused, and staged rows are not eligible. Therefore each lot contributes **0 eligible tokens**, and the aggregate is **0**. Since no file has an eligible tier, this stream did not tokenize any rows to manufacture an eligible count.

For audit context only, the earlier verified read-only inventory `a5-training-input-inventory-2026-12-06.json` counted raw candidate tokens from the D3 row files with the pinned tokenizer SHA above, `tokenizers` 0.23.3, and `add_special_tokens=false`:

| D3 row file | Rows | Raw candidate tokens | Tier | Use here |
| --- | ---: | ---: | --- | --- |
| passages `rows.jsonl`, SHA `af1350e698167560b2c39f535fc701867dc508388556d13e03a1b3865c2687fe` | 39,391 | 8,444,716 | `unreviewed_candidate` | Not eligible |
| proposals `rows.jsonl`, SHA `0bcd5f7d37125bcd9032f8a1ad0e678b0c3efcbbbbb0af94d63e41362ac5bf26` | 2,193 | 683,964 | `unreviewed_candidate` | Not eligible |

Those counts sum to 9,128,680 raw candidate tokens. They are not tier-eligible tokens and are not counted toward the F0 target. Duplicate staged, pending, and D3-R2 copies add no volume. No token count is assigned to the public-candidate shortfall lot.

## Manifest bindings and gaps

The incomplete file records:

- Eligible tokens: **0**.
- Evaluated checkpoint: **MISSING**. Exact S50 unblock: “Needs a checkpoint produced and identified by an authorized evaluation/qualification process. It must come from that process, not this stream and not a training run by this stream.”
- Checkpoint SHA-256: **MISSING**. Exact S50 unblock: “Needs the hash of that exact evaluated checkpoint, produced by the same authorized process.”
- Tokenizer SHA-256: `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3`.
- Runner v2 suite input SHA-256: `e28f20649e909ee8efc730bf91b1d3addb3220b5cf93afac563176cd25846060`; owner package provenance SHA-256: `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961`.

The manifest remains invalid for scoring because eligible tokens are zero and checkpoint/hash are missing. The known untrained seed `4df8d0db35c1373453a5b6b762b68fdc16a3f5a41d3618bf23bad8d1115d1fd1` was not used.

## Updated unblock list

1. **Open — evaluated F0 checkpoint.** Must come from an authorized evaluation/qualification process.
2. **Open — checkpoint SHA-256.** Must be produced for that same checkpoint by that process.
3. **Open — eligibility.** This stream found zero eligible tokens. A positive count needs a qualifying admitted tier established by authorized lotting/adjudication, then counted from the exact row files with the pinned tokenizer. No eligibility or broadening decision is made here.
4. **Addressed — safe owner-driver checks.** Six of seven bars established after S59; VTA-LOG remains 0 because the owner rejection fixture is absent. No fixture was invented.
5. **Open — gated scoring.** After valid inputs exist, rerun dry-run, score only after all instruments complete, then obtain independent replay and authorized gate review.

No scoring, training, seed evaluation, signing, birth step, corpus acquisition, tokenizer retraining, or founding-diet decision occurred.
