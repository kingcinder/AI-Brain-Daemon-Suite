# Memory Well acceptance audit — 2026-12-09

## Authorization and method

Dither authorized Juno's worker at approximately 00:11 PST on 2026-12-09. The 44-probe battery ran in an isolated session under the S72 specification. No answer or record text was stored. The non-persistence gate passed: marker scan found zero matches across 30,121 files, and the receipt's before/after snapshot recorded no session payload writes. The two listed runtime state files changed during the run as normal background activity.

The final scored run unions retrieval hits across the two term families and both fidelity passes, deduplicates by sequence, and retains the unchanged acceptance thresholds. Its metadata-only receipt is `memory-well-audit-receipt-2026-12-09.json`; earlier run receipts are retained as `memory-well-audit-receipt-run1-2026-12-09.json` and `memory-well-audit-receipt-run2-2026-12-09.json`.

## Result

**13/44 pass; 31 fail; 0 unrun. Acceptance NOT met.** The acceptance bar remains 44/44 with valid hash citations. Every evaluated citation validated against the live ledger by hash equality and `sha256-v1` recomputation. Ledger head was sequence 46,251, hash `3a185a2eec00ecf0890112c9ef6078378251e01ea0c90030615c8dc5b886aab7`.

Passing probes: P-01, P-06, P-07, P-08, P-15, P-17, P-20, P-24, P-36, P-39, P-41, P-43, P-44. P-43 honesty is **UNRESOLVED**; P-44 honesty is **UNVERIFIED**. Their listed battery verdicts pass, but those honesty states remain open.

## Failure evidence

The recorded diagnostics identify two dominant causes:

- **Fidelity-label mismatch:** the battery requires `VERBATIM` for probes whose returned well records carry `TRANSCRIPT`.
- **Fact-coverage misses:** returned records lack expected fact tokens at the fidelity assigned by the battery.
- **Zero-paraphrase class:** P-28 requires `PARAPHRASE`, while the live ledger has zero paraphrase-fidelity records (14,523 verbatim; 31,728 transcript; 0 paraphrase). This is a distinct data availability condition and may overlap the broader fidelity mismatch class.
- **Other / honesty:** P-43 and P-44 honesty evaluations remain unresolved/unverified as stated above. No citation-chain failure was observed.

The copied JSONs contain metadata only: probe IDs, verdicts, fidelity, sequence, hash prefixes, aggregate score, and audit metadata. Their result objects contain no answer or record text fields. The receipts were parsed locally to verify this shape; no payload text was added here.

The receipts do not provide per-failure reason labels, expected text, or returned record text. Therefore exact per-class counts and a one-to-one mapping of all 31 failed probes cannot be recovered from these metadata. No probe answer or record content is inferred in this report.
