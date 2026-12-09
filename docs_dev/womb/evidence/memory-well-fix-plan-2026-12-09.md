# Memory Well fix plan — 2026-12-09

Source: metadata-only receipts from the three S72 audit runs and the supplied aggregate diagnostics. No battery probe text, answer text, or ledger record text was used. The receipts report 31 failures but do not include per-failure cause labels; categories below are diagnostic classes, not a mutually exclusive allocation. Exact counts by class cannot be derived from the receipts.

| Failure class | Exact fix | Location | Mechanical? | Verification / disposition |
| --- | --- | --- | --- | --- |
| Fidelity-label mismatches (`VERBATIM` required, returned record is `TRANSCRIPT`) | Preserve source fidelity in storage and citations. Resolve with correctly sourced verbatim evidence, or obtain a Dither ruling to amend the battery's assignment. Never relabel existing records. | Ledger data or battery spec; not established as a well-library defect | No. Source reconciliation/new evidence or battery-policy change needs Dither decision. | After a ruling and authorized data/spec work, run well unit tests and citation verifier; Juno's worker alone may rerun S72 acceptance. Deferred. |
| Zero-paraphrase / P-28 | Add genuine paraphrase-fidelity records only from authorized paraphrase sources, preserving provenance. | Ledger corpus | No. Creating corpus content requires a Dither decision. | Requires source/provenance review, ingestion tests, ledger verification; then Juno worker runs battery. Deferred. |
| Fact-coverage misses | Supply source-backed records containing the required facts, or correct a retrieval defect only after a code-level failing unit fixture isolates it. | Ledger data, or well library if a defect is isolated | Not currently. Receipts omit expected/returned text and per-probe reason, so no code defect is established. | Add a synthetic, non-sensitive unit fixture for any isolated retrieval bug; run well library unit tests. Source additions require authorization and Juno battery rerun. Deferred. |
| Other / honesty evaluation | Keep P-43 `UNRESOLVED` and P-44 `UNVERIFIED` until the S72 honesty criteria can be evidenced from authorized probe review. | Battery evidence / review | No. Cannot infer or change a gate from metadata. | Dither review; Juno worker rerun only if authorized. Deferred. |

## Mechanical implementation decision

No mechanical fix is identifiable from the metadata-only evidence. Implementing a guessed retrieval change would not be verifiable by the well's own unit tests against these failures. No VM code was edited, no backup was needed, and no unit test was run. The following remain explicitly deferred pending Dither ruling: generating paraphrase records, relabeling any existing record, changing battery fidelity requirements, or adding/reconciling corpus content.

The acceptance battery was not rerun. Only Juno's worker may run it under the S72 specification.
