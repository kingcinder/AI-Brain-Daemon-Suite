# A5 G1 tier-rule amendment receipt — 2026-12-09

## Ruling

Dither ruled verbatim: “Silver is qualified AI adjudicated tokens. And they count.”

The original draft's human-adjudicated-only silver definition and exclusion of AI-adjudicated material are overridden. This receipt records Dither's ruling only; it does not claim gate adoption of the full predicate or authorize scoring. Working reading of “qualified,” stated back without correction at record time: the AI adjudicator is independent of the row's producer and consumer.

## Amended rule

Eligible tiers are `human_adjudicated_gold` and `silver`, with silver meaning qualified AI-adjudicated tokens that count toward G1. The original MATCH lot reconciliation, attestation bound to row ID and exact text hash, WA snapshot source binding, pinned production tokenizer SHA-256 `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3` with fixed counting convention, contamination pass, 404-refused exclusion, count-once across lots/mirrors, independent recount before scoring, and manifest-only counting without estimates/dilution all stand. See amended draft for full predicate and original proposal history.

## Manifest re-derivation

**Eligible count: 0 tokens.** Basis: the 2026-12-08 eligibility-manifest audit inspected all eight lot manifests. Every WA row is `unreviewed_candidate`. The only AI-labeled lot declares `ai_adjudicated_candidate_not_human_gold`, has 1,540 extracted of 1,770 expected rows (SHORTFALL), and has no manifest evidence establishing an AI adjudicator independent of both producer and consumer. Its candidate label is not qualified silver, and SHORTFALL independently disqualifies it. Other staged, pending, refused, and mirrored rows remain ineligible or duplicate. No eligible row set exists to recount with the pinned tokenizer; no token count was invented. The existing `tier-eligibility.json` remains `incomplete` with `tier_eligible_tokens: 0` and records this reason.

A lot can qualify only with immutable admitted manifest and MATCH reconciliation; row-level silver tier; AI adjudicator identity and independence evidence distinct from row producer and consumer; attestation bound to row ID and exact text hash; WA snapshot/source binding; pinned-tokenizer row counts; contamination pass; refused-row exclusion; cross-lot deduplication; and independent MATCH recount.

## Open

- No current lot qualifies as silver; no positive eligible-token count.
- Independent-adjudicator evidence and qualification schema remain to be supplied in actual manifest evidence.
- Full predicate remains pending gate review; no gate adoption beyond Dither's ruling is claimed.
- Evaluated checkpoint and checkpoint SHA-256 remain missing; scoring stays blocked.
- No scoring, training, signing, birth, or founding-diet decision occurred.
