# Memory Well build receipt — 2026-12-08

**Status: implementation scaffolded; full build remains blocked by missing source/runtime interfaces and acceptance access.** No live ledger was created, because the available records are partial and would not support the requested complete history claim.

## Work resumed

- Read the v2 spec and the prior blocker note. The stream 13 ledger/gap schema and stream 16 canonicalization contracts were found on the Juno VM under `/home/hatch/workspace/memory-well-build/streams/`; the earlier canonicalization blocker is resolved. Stream 13 controls schema and sequence origin (`seq=1`).
- Added `skills/memory-well/` with canonical JSON/hash-chain code, append-only ledger and gap writer, staged batches and manifests, SQLite FTS5 index, CLI (`quote`, `get`, `context`, `about`, `verify-cite`, `status`, `reindex`), independent verifier, coverage writer, and Juno skill instructions.
- Added focused unit tests. The tested scope is listed below; this is not end-to-end acceptance.
- Extended the content-free source inventory to count cached side-chat pages without recording message bodies.
- Installed the package under `/home/hatch/workspace/custom-skills/memory_well/`. `well --help` loaded, and `well status` reported `head_seq=0`, `gaps=0`, and `index_stale=true`. Juno's automatic skill discovery/activation was not exercised.
- Added an empty-ledger guard to the skill: it now identifies historical lookup as unavailable when the ledger is empty and avoids implying that a failed search means no record exists.

## Source inventory evidence

Fresh counts measured on the Juno VM:

- OpenClaw main-lineage session: 14,558 records (8,169 assistant, 6,389 user), `2026-09-09T12:40:01.582547+00:00` through `2026-11-22T18:57:57.566765+00:00`.
- ACC corpus: 12,690 rows (6,984 assistant, 5,706 user), `2026-11-25T10:21:41Z` through `2026-12-08T16:21:49Z`.
- Wire sweep: 844 files and 9,075 turns; 30,603 main `skipped` entries, of which 8,149 contain text. Two files have non-array `skipped` values; one is a bare-list format, so these are partial reads.
- Side-chat cache: 35 `chat.read_messages` output files across 3 chat IDs; 205 wrapper turns and 583 items. All 35 pages report `has_more=true`; this is incomplete cache evidence, not a roster or full export.
- `/home/hatch/memory/*.md`: 94 files, 25,583,176 bytes; 91 date-named files.

The inventory's counts are not a reconciled ledger census. The ACC corpus and sweep are derived transcript views, not independent corroborators. The runtime DB, authoritative side-chat roster and complete pages, per-call voice ingress, external mail connectors, and independent codypc sources remain unmeasured. Cached side-chat items, ambiguous corpus/sweep overlap, heterogeneous skipped entries, and paraphrase-only notes have not been safely reconciled into records and gaps.

## Verification performed

- `python -m unittest discover -s tests/memory-well -v`: 4 tests passed (canonical escaping and Unicode, float rejection, gap-first resumable append/idempotency, FTS quote, and whitespace-tamper detection).
- `python -m compileall -q skills/memory-well/scripts skills/memory-well/bin`: passed.
- No full source backfill or live `well verify` was run; there is no ledger to verify. No 100-record fidelity sample, independent raw-source recount, 44-probe battery, five-question fresh-session skill test, forward-capture 24-hour run, VM-replacement survival test, or runtime recovery-guard measurement was completed.
- No conversation bodies were copied into the repository or printed in the tool outputs. No ledger data was written to this repository.

## Exact remaining blocker

This session has no tool/API for querying the live runtime DB, enumerating complete side chats, or asking Juno in a fresh session with the skill loaded. The VM's available side-chat files are cached partial pages only (`has_more=true` for each); the runtime DB query tool and voice-ingress mapping are not exposed. A bounded VM check found no `psql`, `muse`, or `muse-db` executable and only SSH/dashboard listeners; this does not prove the database is absent, only that its approved query interface is unavailable here. Mail connectors and the independent codypc history were not enumerated. Therefore there is no source-complete basis for the required ledger, raw-source independent verifier, or probe battery, and no way here to perform the live/24-hour/replacement acceptance. Inventing completeness or marking missing coverage as passed would be false.

The software scaffold can be continued once those source interfaces and Juno runtime acceptance surface are exposed. This receipt deliberately does not mark the requested memory well complete.

## Publication

GitHub MCP published local commit `72c4f57` as remote commit `3bdcb1856044f3d536e7887e0f0189edd8393a77`, parented to the previously confirmed remote head `d6071ad24e3830739101a9bfb48cce39583e9941`. The receipt update was published as `e721081f837885b76aae8fe2e146ea5d986fb12d`. The empty-ledger guard in local commit `91eb516` was published as `638f7481cd6c3e0b1a3e8f6d63a488d65cfc32d` and read back. Branch updates used expected-head checks. Shell `git push` was not used.

## Round 6 checkpoint — 2026-12-08

The inherited S27 files and receipt were fetched from branch ref `stream/2026-12-08-s1-memory-well`; LF-normalized Git blob SHA-1 matched for all seven files. Initial local HEAD was `2e717a2`; inherited state was committed locally as `cdd7d52`. Branch-ref read reported remote head `6b614d7af48f3f788052d3d879615c7beb824760`.

Live work stopped before verifier reproduction. `ssh juno` and `ssh juno-admin` both failed with `channel 0: open failed: connect failed: Connection refused`; `hub-vps` remained reachable, but read-only `ss` found no `:2223` listener. The failure-sequence list, fidelity fix, sample rerun, probe battery, fresh-session test, keepalive run, and recovery-guard result remain unmeasured/unrun. No ledger edit, verifier edit, or verbatim-text copy occurred. See `memory-well-fidelity-fix-2026-12-08.md`.

## Round 9 continuation — 2026-12-08

Routes were restored: `ssh juno` returned uid 1000 and `ssh juno-admin` uid 0. The production verifier reproduced 12 speaker mismatches, all in `wiresweep/skipped[]` rows. Each source row omitted `role`; ingestion stored `speaker_raw="unknown"`, while the independent verifier observed raw role `null`. The full sequence/locator list is in `memory-well-fidelity-fix-2026-12-08.md`.

Fixed `ingest.py::_speaker` to retain raw `None`, added an ingester-owned source-checked repair/rechain operation, repaired 12 ledger rows, and rebuilt four manifests plus their index. Local focused suite passed 5/5. Production verifier then passed with 44,684 records, 23,027 gaps, sample 100/100, seed 20261208, and empty defects. No verifier change or hand-edit of ledger occurred.

Stream 22 labels were updated in its existing VM source: P-01–P-27 VERBATIM, P-28 PARAPHRASE, P-29–P-42 TRANSCRIPT, P-43 UNRESOLVED, and P-44 UNVERIFIED. The battery and fresh-session test remain unrun; the persistent OpenClaw task queue would retain verbatim answers and no new destination was authorized.

One keepalive invocation exited 0. Its log showed tail/status pass, skill presence, verifier PASS, and replica disposition `unwired`; index rebuild did not run because the index was already current. Catch-up ingest failed with `ValueError: gap record must carry at least one non-empty bound`; no subsequent keepalive run was made.

Added six recovery items plus `mw-runtime-db-muse-db`. The six pass; final guard output is `DRIFT: none` and `RECOVERY-GUARD: FAIL (0 failures, 2 unguarded, 0 drift)`. The two unguarded entries are the pre-existing missing `herdr-core-juno-home` and the intentional Muse DB accepted gap; the installed guard has no accepted-gap exception. Full evidence: `memory-well-fidelity-fix-2026-12-08.md`.

