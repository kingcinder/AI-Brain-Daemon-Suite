# Memory Well live acceptance runbook

Status: preparation only. Do not record acceptance until the runtime evidence exists.

## Gate A — identity and read-only inventory

- Confirm the authorized SSH endpoint and expected hostname before reading runtime state.
- Confirm installed package revision, actual wire-sweep cadence and execution mechanism, daemon job table, recovery guard, keepalive restore path and external verification-state location.
- Inspect only metadata: queue depth, capture watermark, scheduler receipts and counts. Keep ledger, queue, transcripts, probe definitions and answers on the authorized host. Do not export them or commit them.
- Confirm that capture and monitor have different scheduling mechanisms. Do not enable monitoring if independence is not demonstrated. Configure only the measured sweep interval.
- Confirm the current integration PR and its full verification gate are green before staging deployment.

## Gate B — recovery preflight and integrity

Run the installed candidate's `bin/well-recovery-preflight --root <absolute-well-root> --state <authorized-external-state> --sweep-interval-seconds <measured-interval>` locally on the authorized host. Record its metadata-only result and duration locally. The command takes the existing lock, reads actual ledger/index counts, checks the final batch report and capture age, and requires external anchor presence plus a current verification status. It does not verify the anchor chain itself or modify data other than acquiring the lock. The guard's cadence budget is unknown until measured; if exceeded, do not schedule this full count pass as a frequent check.

Run the independent full verifier with WELL_HOME and an explicitly authorized external WELL_STATE. Never relocate existing anchors without approval or create a fresh anchor history to mask missing evidence. Verify independent raw-source count reconciliation and the >=100-record fidelity sample; a hash-chain pass alone is insufficient. Confirm dated reports and external daily anchor continuity.

## Gate C — semantic acceptance

Use the existing 44-probe battery definitions on the authorized host, not a reconstruction. Rebaseline fidelity traps per the governing v2 spec. Structural FTS metadata is not an answer pass. Conduct the actual fresh-session probes locally; independently judge the cited text and fidelity against source evidence. Preserve evidence in the authorized runtime only. Record counts by month, raw-source sample provenance and negative probes. The written spec requires 40/44 verbatim cited passes, >=75% per month, >=10 raw-source probes, >=5 negative probes and zero fabricated verbatim quotes. The specification also says named gaps do not count as passes; do not reinterpret the negative-probe scoring or lower the floor without a documented decision by the owner. Run the separate five-question fresh-session behavior test.

## Gate D — continuous capture and replacement

Record start and end times at least 24 hours apart, actual batch receipts, independently reconciled source counts and zero unregistered gaps. Include an authorized real replacement during the window. Separately, a simulated wipe of non-home layers can establish replacement survivability per v2, but is not a substitute for the real replacement requirement in the capture window. After replacement prove recovery guard and lookup behavior, continuity of external anchors, and monitor failure detection. Do not perform destructive replacement as part of this preparation.

## Gate E — closeout

Record evidence locations, hashes, counts, failures and duration. Explicitly name unresolved gaps, missing source coverage, unavailable mechanisms and recovery fragilities. No semantic answers or private records belong in GitHub. No live gate has been executed by this preparation commit.
