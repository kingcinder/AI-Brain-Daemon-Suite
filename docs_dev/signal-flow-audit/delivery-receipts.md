# Signal delivery and reconciliation

## What each record proves

The publisher serializes JSONL writes under a lock and persists one append intent before writing. Recovery compares the log generation and retained prefix before completing an interrupted append. A partial tail without a matching intent stops append. A scan consumes only complete rows in its snapshot and stages a cursor. Rotation or truncation invalidates the cursor and restarts scanning. A 4 KiB boundary digest cannot detect every possible in-place rewrite. Retain rotated logs until an operator accounts for unread rows.

New publishers supply UUIDs. Direct ingress and scanning use the same envelope shape. The effect journal binds each ID to a canonical SHA-256 digest before ingress or scoring. A conflicting digest fails. A repeated completed stage returns its stored outcome. An interrupted stage blocks automatic replay and may block the cursor. Reconcile it with the log, queue and receiver evidence. Do not infer completion from a pending record. The gate launches broadcast asynchronously, so a completed score cannot prove broadcast delivery. Expired suppression is an intentional later scoring attempt.

Legacy rows without IDs get independent receipts. Keep original logs unchanged. During migration, let existing rows drain under operator observation and switch producers to fresh IDs for new events. Never infer equivalence from matching payloads. The migration cannot retrospectively deduplicate unidentified events.

The gate registers each recipient intent before committing the scan cursor. A durable exclusive claim precedes handler launch. A missing handler, nonzero exit, interrupted claim or missing application acknowledgement needs review. The receiver confirms its own state under lock. A successful check can include an already-present attention flag or goal. The worker checks the target, event digest, state hash format and time window. A confirmed cooldown records an intentional skip separately from an executed test. Neither a cursor nor a successful handler exit establishes downstream use. The effect, receiver write and acknowledgement are separate transactions.

## Coverage and health

Regenerate with `python3 docs_dev/signal-flow-audit/route_inventory.py` and verify with `--check`. The [inventory](route-inventory.json) maps 39 routes to 12 handlers. Tier A covers 34 memory, arbitration and capture-integrity paths. Tier B covers five replay-sensitive verification requests with durable result or cooldown confirmation. No route relies on diagnostic-only delivery.

From the repository root, inspect a local workspace with this command.

```sh
python3 skills/thalamus-memory/scripts/delivery-receipts.py status "$WORKSPACE/memory/thalamus-delivery-receipts"
```

The default stale threshold is 300 seconds. Thalamus and Verification report aggregate warnings for stale or unreadable effects and unresolved deliveries. Test success and delivery health remain independent. There is no automatic repair or retry permission.

The helper also accepts `compact DIRECTORY KEEP` to retain the newest KEEP detailed confirmations. Choose the count under the operator's evidence policy and preserve any required audit export first. This explicit operation removes redundant acknowledgement files and reduces older confirmed records to metadata and hashes. It preserves claims, identity bindings, unresolved work and the state digest. No automatic schedule or retention period is configured. Minimal deduplication metadata still grows with unique events. A crash during compaction may leave redundant files. Total storage is not bounded.

## Isolated measurement

Run `python3 -I docs_dev/signal-flow-audit/measure_delivery.py` on Linux with Bash, flock and jq. The fixture uses a disposable home and two fresh workspaces. It measures the same PFC uncertainty writer directly and with receipt tracking. The tracked run first registers 32 events, drains them sequentially, checks state after every write and attempts each duplicate claim once.

On 2026-12-12 in the offline Alpine guest with two virtual CPUs, 1536 MiB RAM, Linux 6.12.121 and Python 3.12.16, registration took 12.69 ms total. Direct median and p95 were 15.69 and 15.83 ms. Tracked median and p95 were 61.68 and 64.15 ms excluding preparation. Both runs verified all 32 values. The backlog moved from 32 pending to 32 acknowledged with zero pending. All 32 duplicate claims were refused. Logical receipt bytes fell from 45,417 to 31,436 when keeping four detailed confirmations. This single in-memory filesystem run excludes bus scanning, production storage, asynchronous fanout and downstream consumption. No production latency budget or live acceptance follows from it.
