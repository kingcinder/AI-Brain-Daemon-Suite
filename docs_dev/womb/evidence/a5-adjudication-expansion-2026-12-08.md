# A5 adjudication expansion — 2026-12-08

## Result

No new qualifying lot was established. This round adjudicated **0 passage IDs** and added **0 eligible tokens**. Root `tier-eligibility.json` remains `incomplete` at **0**.

The remaining pool is **486,737 candidates by count only**: 526,523 candidates generated before the source cap, minus 39,786 unique WA passage IDs already covered by existing lots. This subtraction comes from the dataset manifest and prior lot recount. It does not enumerate those 486,737 passage IDs.

## Inputs inspected

| Input | Recount | SHA-256 | What it establishes |
| --- | ---: | --- | --- |
| `source_manifest.jsonl` | 20,133 source records; 22,420,117 bytes | `c9dfec729c0986f56eb4ac127e68ec9b949391cba091e39270597a3bc38402c4` | Source-level metadata; no passage IDs |
| `source_manifest_with_official_index_candidates.jsonl` | 20,133 source records; 39,671,488 bytes | `5dd89983a9d278b6d667a6491ffef17cd597a01a80f32a4de8b6a1a3f15546e9` | Source-level metadata and official-index candidates; no passage IDs |
| `unreviewed_model_proposals.jsonl` | 7,799 records; 7,494 unique passage IDs; 25,596,385 bytes | `a572c04e065cc559982a2a41b6ef48825b4439398f5e3538fc1fc23ac351c621` | All 7,494 IDs overlap the capped `passages.jsonl`; none enumerates an uncovered candidate |
| `passages.jsonl` | 50,000 capped rows; 115,515,647 bytes | `d46ddbc91417e2f3765a6103bb2e160aae80645c598d525121701f3651658490` | The sampled artifact, not the uncapped 526,523-row pool |
| `unreviewed_model_proposals.manifest.json` | 7,799 proposals; 7,494 unique passages | — | `unreviewed_candidate_only`; not training eligible without human review and a silver-quality gate |

The dataset build manifest reports 526,523 candidate passages before source cap and 50,000 selected candidates. The full uncapped passage file is absent. The source manifests have source records, not passage rows. Proposal IDs are all inside the capped sample. Therefore the inputs do not provide row IDs or text for the 486,737 count-only remainder.

## Adjudicated and remaining

| Set | Passage IDs | Verdict / tier | Eligible tokens |
| --- | ---: | --- | ---: |
| New lots adjudicated this round | 0 | No row-level uncovered IDs available to adjudicate; no new lot manifest created | 0 |
| Remaining uncovered pool | 486,737 by count only | Not individually enumerated; no passage-level verdict or tier assigned | 0 |
| Proposal records in the capped sample | 7,799 records / 7,494 unique IDs | `unreviewed_candidate`; all IDs overlap existing capped data | 0 |

No existing lot changed. No candidate was promoted, inferred, estimated, or counted from model output. No seed score was used.

## Qualification blocker

Two rules block a positive count:

1. No row-level uncovered candidates or independent adjudication records were present in the inspected inputs. The dataset card reports 0 human annotations and 0 adjudications. The proposal file explicitly remains unreviewed.
2. The open G1 manifest-contract gap names the missing **allowed eligible tiers and row predicate**, trusted producer, and independent recount requirements. No current contract establishes that these candidate records qualify for A5. This stream cannot create that policy or relabel candidate rows.

The 100,000,000-token F0 floor remains blocked. The exact uncovered rows must be enumerated from an authorized source, then independently adjudicated under an approved eligible-tier rule. Only resulting lot manifests can supply a positive manifest-derived count. The evaluated checkpoint and its SHA-256 also remain missing.

No acquisition, tokenizer retraining, training, scoring, signing, founding-diet decision, live-ledger write, or birth step occurred.
