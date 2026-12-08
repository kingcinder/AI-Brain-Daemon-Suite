# S82 uncapped A5 passage re-derivation — 2026-12-08

## Result

Reconstructed the full pre-sampling passage ID manifest from the existing Genie staging file. The serialized manifest contains **526,523 rows** and **526,523 unique passage IDs**. This is a source-data enumeration result only; no row was adjudicated or made eligible.

The manifest is [a5-uncapped-passages-manifest-2026-12-08.jsonl.gz](a5-uncapped-passages-manifest-2026-12-08.jsonl.gz), 47,657,041 bytes, SHA-256 `5e3fe7b8bcb59a49d47a43961ada3f566c4d7b9848c8b70af287f76efc8dbe84`. Its decompressed JSONL is 176,561,992 bytes, SHA-256 `503bc10cfe10fd3c317214eda75ce9d34ee24cec1d570541960aec9b81a700e4`. `tier-eligibility.json` binds the gzip file path, row count, and file hash. Its eligible-token count remains **0**.

## Source and count reconciliation

Source: `C:\Users\cody\Documents\WA LAW ALL FILES\genie\dataset_builds\wa-appellate-rhetorical-role-v1\data\checkpoints\staging.jsonl`.

| Staging count | Rows |
| --- | ---: |
| Candidate records | 100,396 |
| Rejected records with reason `per_source_sampling_cap` | 426,127 |
| Candidate records + per-source-cap records | **526,523** |
| All other rejected staging records | 426,706 |
| Total staging records | 953,229 |

The staging file is 658,430,840 bytes, SHA-256 `e2481b48ccfd4a76b99bb777b5643acbd0955e099fdcb8d787992d9d6583cf59`. Every line parsed as JSON. I recounted rows and rejection reasons directly from the file.

The source `data/rejected.jsonl` contains 854,710 rows, 315,334,279 bytes, SHA-256 `01b5d9bbf4f45dfb34a105d4dc6c6d4340e286ddfb9c1484c96418e08f7cdb6b`. It has 1,877 more rows than staging's 852,833 rejected records. A reason-by-reason comparison accounts for the delta: 1,748 `exact_normalized_text_duplicate`, 91 `cross_split_simhash_collision_quarantined`, and 38 additional rejection records whose reasons occur only in the completed artifact. Thus the build report's rejected count matches the completed artifact, while staging records only extraction-stage candidates and rejects.

The build manifest records 526,523 `candidate_passages_generated_before_source_cap`, matching the independent sum above. The build script was read but not run or modified. Its target guard caps `--target` at 50,000, and `MAX_PER_SOURCE` is 5; reconstruction from staging was the verified route. No new full passage text file was produced, and existing Genie artifacts, including `passages.jsonl`, were not changed.

## Passage ID and split derivation

For all 100,396 candidate records, the stored ID matched the build's `stable_passage_id(source_id, 0, char_start, char_end, text_sha256)` formula. Their stored splits matched `split_for_family(source_family_id, seed="wa-appellate-rhetorical-role-v1-20261019")`.

The 426,127 per-source-cap rejection records preserve source ID, family ID, character offsets, and text SHA-256, but not passage text or split. Each stored rejection ID matched `stable_passage_id(source_id, -1, char_start, char_end, text_sha256)`, the build's generic rejection ID. I derived the candidate passage ID with the candidate formula's chunk index `0` and assigned the deterministic family split. All derived IDs were unique across both sets.

| Split | Rows |
| --- | ---: |
| train | 416,995 |
| dev | 54,392 |
| test | 55,136 |
| Total | **526,523** |

The manifest includes `row_id_basis` to distinguish stored candidate IDs from IDs deterministically derived from source-cap rejection metadata. I independently recounted the written JSONL and its unique IDs after serialization.

## Lotting, adjudication, and eligibility

No new lot or adjudication manifest was created. The G1 eligible-tier rule and row predicate remain unapproved and are reserved for S83. Staging's cap-rejection rows do not contain passage text, and no approved rule authorizes assigning an eligible tier. Adjudication therefore waits for that rule and an authorized row-level review process.

Root `tier-eligibility.json` remains `incomplete`; `tier_eligible_tokens` remains **0**. Checkpoint and checkpoint SHA-256 remain missing. No scoring, training, seed evaluation, signing, acquisition, tokenizer retraining, founding-diet decision, or birth step occurred.
