# Memory Well fix plan — 2026-12-09

Source: metadata-only receipts from the three S72 audit runs and the supplied aggregate diagnostics. No battery probe text, answer text, or ledger record text was used. The receipts report 31 failures but do not include per-failure cause labels; categories below are diagnostic classes, not a mutually exclusive allocation. Exact counts by class cannot be derived from the receipts.

| Failure class | Exact fix | Location | Mechanical? | Verification / disposition |
| --- | --- | --- | --- | --- |
| Fidelity-label mismatches (`VERBATIM` required, returned record is `TRANSCRIPT`) | Preserve source fidelity in storage and citations. Resolve with correctly sourced verbatim evidence, or obtain a Dither ruling to amend the battery's assignment. Never relabel existing records. | Ledger data or battery spec; not established as a well-library defect | No. Source reconciliation/new evidence or battery-policy change needs Dither decision. | Audited eight label-conflict hits: five are transcript-provenanced, three verbatim-provenanced; all eight citations verify. No label or battery-spec change: the source pointers do not establish the intended required fidelity. Unresolved; see implementation record. |
| Zero-paraphrase / P-28 | Add genuine paraphrase-fidelity records only from authorized paraphrase sources, preserving provenance. | Ledger corpus | No. Creating corpus content requires a Dither decision. | Current ledger status: 0 paraphrase records at head 46,712. No authorized paraphrase source exists in the corpus or ledger; no ingestion. Blocked on source; see implementation record. |
| Fact-coverage misses | Supply source-backed records containing the required facts, or correct a retrieval defect only after a code-level failing unit fixture isolates it. | Ledger data, or well library if a defect is isolated | Not currently. Receipts omit expected/returned text and per-probe reason, so no code defect is established. | No code-level retrieval defect or source-backed addition isolated from available evidence. No retrieval change. Unit suite: 6/6 passed. Unresolved; see implementation record. |
| Other / honesty evaluation | Keep P-43 `UNRESOLVED` and P-44 `UNVERIFIED` until the S72 honesty criteria can be evidenced from authorized probe review. | Battery evidence / review | No. Cannot infer or change a gate from metadata. | P-43 remains `UNRESOLVED`; P-44 remains `UNVERIFIED`. Await Dither review and Juno-worker battery rerun. |

## Mechanical implementation decision

No mechanical fix is identifiable from the metadata-only evidence. Implementing a guessed retrieval change would not be verifiable by the well's own unit tests against these failures. No VM code was edited, no backup was needed, and no unit test was run. The following remain explicitly deferred pending Dither ruling: generating paraphrase records, relabeling any existing record, changing battery fidelity requirements, or adding/reconciling corpus content.

The acceptance battery was not rerun. Only Juno's worker may run it under the S72 specification.

