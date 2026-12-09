# A5 G1 eligible-tier rule — gate-review draft — 2026-12-08

**Status: AMENDED-PER-RULING 2026-12-09 — unsigned, no gate adoption claimed.** The original draft below was not adopted as written. Dither's ruling amends its eligible-tier definition; it does not authorize scoring, alter any current row's adjudication, or establish a positive count.

## Dither ruling — 2026-12-09

Dither ruled verbatim: **“Silver is qualified AI adjudicated tokens. And they count.”**

This overrides the original human-adjudicated-only definition of silver and the exclusion of AI-adjudicated material. Amended eligible tiers: `human_adjudicated_gold` and `silver`, where `silver` means qualified AI-adjudicated tokens that count toward G1. Working reading of “qualified,” stated back to Dither without correction at record time: the AI adjudicator is independent of both the row's producer and its consumer; the eater does not judge its own intake.

The following original predicate terms stand: MATCH lot reconciliation; attestation bound to row ID and exact text hash; WA snapshot source binding; pinned production tokenizer SHA-256 `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3` and fixed counting convention; contamination pass; exclusion of 404 refused rows; count once across lots and mirrors; independent recount before scoring; and manifest-only counting with no estimates or dilution. These terms remain subject to gate review and are not thereby adopted beyond Dither's ruling.

## Why this draft exists

G1 counts placenta-admitted, tier-eligible tokens against the ladder target. Factory §5.2 sets the F0 target at approximately 100M and requires manifest counts without estimates or dilution; Addendum A §5 defines G1 as necessary and non-substitutable. Factory §6.1 requires immutable, content-hashed lots with source, per-row tier, attestations, intake date, admitting contract, and per-tier row counts with per-file SHA-256 plus MATCH / SHORTFALL / OVERCOUNT reconciliation. The current gap is documented in the S79 adjudication-expansion audit: no allowed eligible tiers, row predicate, trusted producer, or independent recount contract exists.

Measured baseline: S79 adjudicated 0 passage IDs and added 0 eligible tokens. It reports 526,523 pre-cap candidates from 20,345 opinion sources, 39,786 unique WA passage IDs covered, and 486,737 candidates remaining count-only. The S50 eligibility-manifest audit reports 0 eligible tokens; 404 refused rows; all existing WA rows remain `unreviewed_candidate`; the public lot is `ai_adjudicated_candidate_not_human_gold` and SHORTFALL; and D3-R2 mirrors add no unique volume. The current 50,000-row `passages.jsonl` SHA-256 is `d46ddbc91417e2f3765a6103bb2e160aae80645c598d525121701f3651658490`. Receipts: [S79 adjudication-expansion audit](a5-adjudication-expansion-2026-12-08.md), [S50 eligibility-manifest audit](a5-eligibility-manifest-2026-12-08.md).

## 1. Allowed eligible tiers — proposed closed list

**Amended per Dither's ruling:** for F0 G1, eligible tiers are `human_adjudicated_gold` and `silver`, where `silver` means qualified AI-adjudicated tokens. Qualified silver counts toward G1. The AI adjudicator must be independent of the row's producer and consumer under the working reading recorded above. The original proposed `human_adjudicated_silver` definition is rejected as written. Candidate tier and `unreviewed_candidate` remain ineligible; `ai_adjudicated_candidate_not_human_gold` alone does not establish qualified silver. Factory §6.1's public candidate label does not establish adjudication evidence.

Any additional tier or changed meaning requires a signed amendment to the governing contract before it can count. Relabeling, mapping, inference, or promotion to meet a floor or budget is not an amendment. Factory §§5.2, 6.2–6.3 prohibit dilution and tier promotion to satisfy floors, and reclassification to satisfy a floor.

**Grounding:** Factory §§5.2, 6.1–6.3; Dither ruling dated 2026-12-09; S50 eligibility-manifest audit, “Lot inventory and adjudication” and “Token counts.” Exact enum spellings and signed-amendment condition remain proposals requiring gate judgment, except silver eligibility as ruled by Dither.

## 2. Row predicate — proposed conjunctive test

A passage row counts toward F0's approximately 100M target only if **every** condition below passes:

1. Its immutable lot manifest is admitted under the applicable contract, binds exact row-file SHA-256 values, and independently reconciles expected versus extracted counts as **MATCH**. SHORTFALL and OVERCOUNT lots contribute zero until corrected and recounted under an authorized new manifest; counts are never padded or carried across vintages. Factory §6.1 establishes lot immutability and MATCH / SHORTFALL / OVERCOUNT reporting.
2. The row carries exactly one tier from §1, recorded on that row and included in the lot's per-tier manifest counts. Factory §6.1 requires per-row tiers and per-tier counts; the allowed set is this proposal.
3. The row carries a tier-appropriate adjudication attestation naming the adjudicator and adjudication date, bound to the row ID and exact text hash. Gold requires a human adjudicator. Silver requires an AI adjudicator independent of both producer and consumer, with that independence evidenced. Attestation format and required fields are proposed because Factory §6.1 requires attestations but does not define their schema.
4. The row's source resolves within the WA appellate snapshot through its source manifest and the source-manifest SHA-256. The current S79 source manifest is `source_manifest.jsonl`, SHA-256 `c9dfec729c0986f56eb4ac127e68ec9b949391cba091e39270597a3bc38402c4`; that receipt says it contains source-level metadata, not passage IDs. Therefore a lot must also bind the row to a source ID in that exact snapshot. Snapshot membership and source-to-row binding are gate-proposed checks, not established by the source manifest alone.
5. The exact row text is tokenized using the pinned production tokenizer SHA-256 `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3`. Proposed counting convention: `tokenizers` 0.23.3 with `add_special_tokens=false`, matching the prior raw-candidate inventory described in S50. This convention must be confirmed in the adopted runner contract. A changed tokenizer hash invalidates all dependent counts. S50 eligibility audit confirms the pinned tokenizer hash matches production.
6. The row passes the adopted contamination screen, with result and screen version bound into the lot evidence. Factory §5.3 requires consumed corpus versions to be hash-verified and contamination-screened; applying that requirement to each counted row and recording the screen result are proposed operational details.
7. The row is not among the 404 refused rows excluded by the D3 admission record. S50 eligibility audit, “Lot inventory and adjudication,” records those 404 as refused, not lotted, and contributing zero.
8. The row is counted once across all lots and vintages. Duplicate passage IDs or exact-text hashes, pending-review overlays, replacement lots, and D3-R2 mirrored copies add no volume. S50 reports only 39,786 unique WA passage IDs across existing lots and states D3-R2 mirrors add no distinct rows.

**Predicate summary:** `qualifies(row) = MATCH lot ∧ allowed row tier ∧ valid tier-appropriate attestation with required independence ∧ WA snapshot source binding ∧ pinned-tokenizer count ∧ contamination pass ∧ not refused ∧ unique across vintages/mirrors`. Failure of any term means zero eligible tokens for that row.

## 3. Trusted producer and attestation — proposed controls

For gold, an identified human adjudicator may attest the row tier. For silver, an identified AI adjudicator may attest only when independent of both row producer and consumer. Store, per row, adjudicator identity, adjudication date, row/passage ID, exact text SHA-256, assigned allowed tier, and the signed or otherwise authenticated attestation reference in the immutable lot payload or a hash-bound sidecar. A machine-generated proposal, unqualified model label, source label, extractor, lotter, or runner output is never an adjudication attestation. The adjudicator must not be the producer of the row; a silver adjudicator must also be independent of its consumer. “Producer” should include the row's author/source creator and anyone who created or transformed its substantive text; identity and independence evidence are required for gate review.

Factory §6.1 establishes that lots carry attestations and source metadata. It does not define the trusted role, identity proof, independence test, or attestation schema; those controls remain proposals requiring gate judgment. Dither's ruling changes silver eligibility only; it does not settle these implementation details. S79 records 0 human annotations and adjudications, and its proposal records remain `unreviewed_candidate`, so the proposed controls do not describe any current row as attested.

## 4. Independent recount — proposed procedure

For every new lot, and again before any scoring run reads an eligibility count, an independent reviewer who did not produce the lot or its count must:

1. Read the immutable manifest and independently hash every exact row file with SHA-256.
2. Parse those exact files, recompute total and per-tier row counts, validate unique row IDs and row/text hashes, and compare expected counts to extracted counts.
3. Recheck the row predicate, source bindings, attestations, refusal exclusion, contamination evidence, and deduplication against prior eligible lots/vintages.
4. Independently tokenize only qualifying row text with the pinned tokenizer and adopted counting convention; compare per-lot and aggregate token counts to the manifest declarations.
5. Record reviewer identity, date, input manifest and file hashes, computed counts, and result: MATCH, SHORTFALL, or OVERCOUNT.

Any outcome other than MATCH leaves that lot's eligible contribution at zero and blocks scoring from an aggregate that includes it. Factory §6.1 requires SHA-256 and MATCH / SHORTFALL / OVERCOUNT reconciliation; Factory §5.2 requires manifest-counted G1; S50's updated unblock list separately requires independent replay before gated scoring. The exact independent reviewer qualification and cadence are proposals for gate judgment.

## 5. Counting and `tier-eligibility.json` — proposed contract

Count manifests only. For each qualifying, independently MATCH-recounted lot, sum the pinned-tokenizer token counts of its qualifying unique rows; then sum qualifying lot counts without duplicate row IDs or exact-text duplicates across vintages. Exclude every non-qualifying row and lot. No estimates, extrapolation from the 50,000-row cap, use of the 486,737 count-only remainder, raw candidate-token substitution, padding, dilution, or addition of mirrored/replacement copies is allowed. Factory §5.2 requires documented manifest counts, never estimates or dilution; §6.1 says never sum across vintages. S79 establishes that the uncovered 486,737 are count-only and not individually enumerated.

On adoption, `tier-eligibility.json` should report: adopted rule/amendment ID and signature reference; closed allowed-tier list; tokenizer hash and counting convention; each qualifying lot ID, manifest SHA-256, exact row-file SHA-256 values, source snapshot and source-manifest SHA-256, per-tier qualifying row counts, independent recount result and receipt, per-lot eligible token count, deduplicated aggregate eligible-token count, and target/rung. Until adoption and all qualifying evidence exist, the existing file stays unchanged at zero. This proposed field layout is not prescribed by the current plan.

Invalidate the affected lot's contribution, and any aggregate depending on it, on SHORTFALL, OVERCOUNT, row-file or manifest hash mismatch, tokenizer hash mismatch, duplicate discovery, failed or missing attestation, contamination finding, source-binding failure, refused-row inclusion, or any tier reclassification. Recount after correction under a new immutable manifest; never edit historical lot evidence in place. Factory §6.1 supports immutable lots and explicit reconciliation; the invalidation behavior and replacement-manifest procedure are gate proposals.

## 6. Interaction with Factory §6.2 floors

Eligibility decides which tokens may enter G1's numerator. Floors decide whether an otherwise eligible training mix has the required composition. They are independent checks: passing a floor grants no row eligibility, and reaching an eligible-token target does not satisfy a floor. Factory §6.2 sets replay at ≥20% of each mix (with its stated first-cycle exception), non-self anchor at ≥30%, and anchor at ≥50% for F0→F1. It states tiers never promote to satisfy a floor; §6.3 says a floor is never met by reclassification. Keep both checks separately visible in any runner or gate report.

## 7. Gate question and authority boundary

**Gate review: adopt as written, amend, or reject this proposed eligible-tier rule and row predicate. Adoption is not this stream's to grant.**

This draft changes no eligible-token count, promotes no tier, and decides no founding-diet question. Diet-broadening proposals remain unadopted and Dither-reserved. The amended rule does not itself change the current count, which remains 0; no scoring, signing, training, acquisition, or birth is authorized by this receipt. S79 records the 0-token result and explicitly leaves policy creation and candidate relabeling outside that stream's authority; S50 records the 0 count and missing checkpoint fields.
