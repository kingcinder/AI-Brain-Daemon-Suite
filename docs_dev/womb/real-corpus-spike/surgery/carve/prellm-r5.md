# Carve P5 — pre-llm backup registry, page range [4/7, 5/7)

**Agent:** P5 of 30 parallel carve agents (registry surgery).
**File:** `C:\Users\cody\Documents\WA LAW ALL FILES\genie\backups\genie-registry.pre-llm-20261014-183744.db`
(SHA-256 begins `0ccc7c49…` per registry-hunt.md; 13,458,956,288 B — size re-verified live this run.)
**Method:** codypc-exec, identity-guarded (DESKTOP-B6NEHFT / cody / AMD Ryzen 7 3700X, probed fresh). Original opened `'rb'` only from Python on codypc; never written, never checkpointed. Scan = per-page leaf first-byte + byte-search of the 8 role words and the tier string, hits aggregated per page; cross-page straddles handled via 64 B seam overlap. Map only — no record decoding attempted.

## Range

- Page size (header offset 16): **4096**
- Total pages: **3,285,878**
- Range [4/7, 5/7): pages **1,877,645 – 2,347,055** (1-based, inclusive) — **469,411 pages scanned** (~1.92 GB), 7.1 s on codypc.

## Page census (first byte, whole range)

| First byte | Pages | Meaning |
|---|---|---|
| 0x0D | 174,918 | table leaf |
| 0x0A | 9,019 | index leaf |
| 0x05 | 763 | interior |
| 0x02 | 90 | interior (index) |
| 0x00 | 284,621 | zero-headed (free / overflow / wiped) |

## Needle results

| Needle | Occurrences | Pages |
|---|---|---|
| HOLDING | 179 | 146 |
| ANALYSIS | 3,365 | 645 |
| ORDER | 6,372 | 3,256 |
| FACTS | 3,407 | 2,093 |
| BACKGROUND | 1,983 | 445 |
| PROCEDURAL_HISTORY | 152 | 80 |
| STANDARD_OF_REVIEW | 353 | 107 |
| OTHER | 1,609 | 1,317 |
| **`ai_adjudicated_candidate_not_human_gold`** | **0** | **0** |

**Hit pages total: 7,150** (6,831 table-leaf 0x0D; 319 zero-headed 0x00 — needle text on overflow/free pages, single common words only). Full per-page map: `prellm-r5.hits.jsonl` (7,150 lines, 1,708,586 B; pulled from codypc and byte-size-verified).

## Distinctive pages (PROCEDURAL_HISTORY and/or STANDARD_OF_REVIEW): 120, all table-leaf

Two clusters only:

1. **Pages 2,151,848–2,151,852** — `passages`-table leaves whose rows carry a role value (FACTS / ANALYSIS / PROCEDURAL_HISTORY / BACKGROUND / CONCLUSION …) with provenance string `courtroom-rules-v2` and 2026-10-14 11:38–11:39 timestamps.
2. **Pages 2,217,512–2,217,806** — dense structure/label record region (67 pages carry BOTH distinctive roles). Excerpts show `opinion-structure-v1` records: `op:<id>` keys, `verified` / `majority` fields, and JSON label arrays, e.g. `{"line":15,"heading":"STANDARD OF REVIEW","label":"STANDARD_OF_REVIEW","metadata_prefix_verified":false}` (p. 2,217,518, op:6216542), `{"line":10,"heading":"PROCEDURAL BACKGROUND","label":"PROCEDURAL_HISTORY",…}` (p. 2,217,512, op:4221240).

Of the 120 distinctive excerpts (all excerpted, ≤2 KB each, in the hits file): 109 contain `courtroom-rules` + `passages` markers, 73 contain `heading:` fields, 17 contain `opinion-structure` JSON label records with `op:` ids.

## Verdict for this range

- **Tier-marked resolved rows: none.** The tier string occurs **0 times** in all 469,411 pages. Whatever the resolved adjudicated set is, its tier stamp does not appear in this seventh of the pre-llm backup.
- What this range holds instead is the **pre-LLM label substrate**: rules-derived passage roles (`courtroom-rules-v2`, `heading:exact-v2`) and `opinion-structure-v1` per-line heading→label proposals, all dated 2026-10-14, with `metadata_prefix_verified:false` — consistent with this backup predating the LLM adjudication stage that would have stamped `ai_adjudicated_candidate_not_human_gold`.
- Highest-value pages for any decode follow-up: the cluster at **2,217,512–2,217,806** (structure/label records) and **2,151,848–2,151,852** (role-carrying passage rows).

## Artifacts

- This report: `surgery/carve/prellm-r5.md`
- Hit map: `surgery/carve/prellm-r5.hits.jsonl` (per hit page: page, first-hit absolute offset, leaf type, per-needle count + first offset-in-page; strings + ≤2 KB excerpt on distinctive pages)
- On codypc (scratch only): `C:\Users\cody\womb\scratch\carve-p5\` — scanner `carve_prellm_r5.py`, `prellm-r5.hits.jsonl(.gz)`, `prellm-r5.summary.json`. Original registry file untouched.
