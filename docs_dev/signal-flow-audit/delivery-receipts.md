# Signal delivery receipt pilot

The existing bus checkpoint is a scanning cursor, not a delivery acknowledgement.
A registered route now creates a durable pending receipt before launching its
recipient. The worker claims that receipt exclusively and records running,
handler_exited_ok, handler_failed, unavailable or launch_failed. Unfinished
receipts remain inspectable. A repeated claim is rejected; failed or uncertain
effects are not automatically replayed.

Handler exit success is not proof of semantic processing or persisted domain
state. This pilot does not establish exactly-once delivery: interruption between
receipting a route and advancing the scan cursor can still cause a distinct
attempt on a subsequent scan. A stable source-event identity and transactional
outbox, plus recipient-owned idempotency and application acknowledgement, are
required before claiming that guarantee. The broadcast path, suppression
retry, publisher durability, queue retention, and receipt escalation/monitoring
are separate work. No live deployment is authorized by this branch.

The bus scan now processes only the captured line-count prefix so concurrently
appended signals are not scanned beyond the saved cursor. This does not solve
bus rotation or concurrent partial writes.

Regression fixture covers successful and failed handler exit, missing handler,
duplicate claim and a simulated interrupted claim. Measure dispatch latency,
receipt backlog, disk overhead, missed deliveries and duplicate effects in an
isolated workspace before deploying. Do not interpret receipt files as proof
of cognitive efficacy. Retain existing safety controls.

## Recipient acknowledgement pilot

Three explicit signal paths now record an application acknowledgement after the
recipient's state write, while its state lock is held: insula to prefrontal
cortex (uncertainty), amygdala to hippocampus (salience), and Memory Well to Thalamus (health observation). The receipt helper
reads the expected recipient state and stores a hash and the confirmed values.
Successful exit without an acknowledgement on these three paths is classified
application_unconfirmed. Other routes remain handler-exit-only, not proven
application delivery. The recorded state proves the immediate write, not that
a later reasoning or consolidation pass used the information.

Read-only health inspection: run the receipt helper with status and the
workspace memory/thalamus-delivery-receipts directory. It reports per-status
counts and stale or failed receipts, with nonzero status for unresolved entries.
The default stale threshold is 300 seconds, configurable at invocation. This is
an inspection command, not a scheduled alert, retry loop, or repair authority.
No existing safeguards are relaxed. Stable source identity, transactional
outbox, remaining recipient contracts, bounded retention and live validation
are still outstanding. Do not deploy on the strength of this pilot alone.

## Identified event deduplication and diagnostics

New publish.sh signals carry a UUID. Gated envelopes retain their original
signal_id across immediate dispatch and the bus scan. Receipt registration
for identified events uses a deterministic per-route identity, atomically
creates the first record, and refuses a conflicting payload under the same
identity. A claimed receipt is never automatically replayed. Legacy events
without IDs remain distinct and do not gain crash deduplication. The direct
and scan paths may still score or broadcast the same envelope more than once;
this change deduplicates recipient handler dispatch, not every side effect.
The direct ingress path now uses the same urgency scoring as the bus scan.

The thalamus state face now shows unresolved and per-status receipt counts.
This is diagnostic visibility, not a new immune repair or safety policy.
A receipt can remain pending or running after a crash; this is intentional.
Transactional application idempotency, safe recovery and retention, publisher
write durability, remaining 36 application-level route contracts, and
runtime performance measurements are not established by this change.

The first prepare of a producer ID binds its source, signal and canonical event digest under events/. Subsequent delivery to a different recipient must match that binding. ID-less legacy rows get unique receipts. A stale acknowledgement blocks launch and remains available for review. This mechanism covers dispatch only. Retain bindings while deduplication is required. It does not establish exactly-once scoring, broadcasting or cursor recovery.
