# Memory Well build decisions — 2026-12-08

## Contract decisions

1. Stream 13 is the authority for the record and gap schema; sequence origin is `1`.
2. Stream 16 defines `sha256-v1` canonicalization. Its canonical serializer was implemented separately in the verifier so the verifier does not import builder canonicalization.
3. Stream 13's fidelity ordering governs. Main OpenClaw session records are `verbatim`; ACC corpus and sweep rows are `transcript`; daily note material is `paraphrase` and must not be represented as a quote.
4. The corrected design coverage baseline remains verbatim `2026-09-09` through `2026-11-22`, a named paraphrase-only span `2026-11-22T18:58Z` through `2026-11-25T10:21Z`, then corpus/sweep-era verbatim/transcript sources from `2026-11-25`. These boundaries do not imply source reconciliation or verified coverage fractions.
5. Cached side-chat outputs are partial evidence. All 35 observed pages have `has_more=true`; do not treat the three observed IDs as a complete roster or promote cached messages without explicit gaps and independently checked source fidelity.

## Implementation boundary

The current module implements the ledger, gap chain, batch staging/manifests, FTS5 index, CLI, verifier, and coverage writer. The backfill path is not authorized to be treated as a complete ledger: source reconciliation remains incomplete, including runtime DB, sidechat, voice ingress, external mail, codypc, paraphrase sources, and ambiguous corpus/sweep overlap. No backfill was run and no conversation body or ledger was written to this repository.

## Open acceptance conditions

- Complete source inventory, source derivation/reconciliation, and explicit gaps for every unmeasured or unavailable source.
- Runtime DB, voice ingress, mail, complete side-chat, and independent codypc sources.
- Independent raw-source recount plus byte-exact sample of at least 100 records across all sources.
- 44-probe battery and at least five fresh-session Juno behavior questions.
- Forward capture for at least 24 hours, including VM replacement; recovery guard and missed-capture alarm evidence.
- End-to-end lookup and replacement-survival proof.

These require source and runtime interfaces unavailable in the current session. The out log records the measured evidence and blocker without claiming completion.
