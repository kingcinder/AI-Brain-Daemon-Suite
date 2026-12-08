# Memory Well verification and wiring — 2026-12-08

**Status: source backfill not completed; live forward and survival wiring not completed.** Juno can enumerate/read the ACC corpus and sweep directory, but cannot read the OpenClaw session store, execute the installed verifier, or write the well directory. No historical conversation text was read or copied through the admin account. No coverage or acceptance result is claimed.

## Branch and source-access check

- Worktree: `stream/2026-12-08-s1-memory-well`, local base `bbd1328` (`docs(memory-well): record empty-ledger guard`).
- GitHub MCP read confirmed remote branch head `8e79ee2f04e0a8dd3e54ac863463be519931f280` before edits. No shell push was attempted.
- `ssh juno` reports `uid=1000(juno) gid=1000(juno) groups=1000(juno)`.
- `namei -l /home/hatch/workspace/custom-skills/memory_well/bin/well` showed `/home/hatch/workspace` as `root:nogroup` mode `2770`, `custom-skills` as `root:nogroup` mode `750`, and `memory_well` as `root:root` mode `700`.
- Exact verifier access attempt: `ssh juno "python3 /home/hatch/workspace/custom-skills/memory_well/bin/well-verify --help"` returned `python3: can't open file '/home/hatch/workspace/custom-skills/memory_well/bin/well-verify': [Errno 13] Permission denied`.
- Zero-byte access probes under `ssh juno` found the sweep directory and ACC corpus readable; the OpenClaw probe returned `head: cannot open '/home/hatch/.openclaw/agents/main/sessions/juno-conversation.jsonl' for reading: Permission denied`. No source body bytes were read in these probes.
- `test -w /home/hatch/workspace/memory-well` returned false for Juno. No bounded backfill ran, because the installed ingester path is denied and the target well directory is not writable by the read-only account. No ledger records were ingested.

## Verification results

- The pre-existing focused suite passed: `python -m unittest discover -s tests/memory-well -v` — 4 passed.
- `python -m compileall -q skills/memory-well/scripts skills/memory-well/bin` passed.
- Added a local `well-ingest sweep --turns ... --results ...` adapter. A temporary fixture produced 2 records and 1 aggregate gap; repeating the same run returned `already_captured`, confirming the separate capture watermark prevents a second append.
- The independent verifier rejected that two-record temporary fixture with `fidelity sample failed or could not be reproduced`. This is not a production verification result; no source-backed ledger was available.
- The required ≥100-record raw-source fidelity sample did not run. The 44-probe acceptance battery did not run. Neither result is marked passed.
- Coverage remains unknown. No fractions or completeness claims are reported. The inventory counts in the build receipt remain unreconciled source counts, not ledger counts or denominators.

## Source coverage and gaps

No source was ingested. The following source classes remain explicit gaps, with expected counts unknown:

- OpenClaw main-lineage session store: denied to `ssh juno` by parent traversal.
- Conversation-wire-sweep turns and results: source directory readable, but not ingested; `skipped[]` was not read.
- ACC corpus: readable, but not ingested.
- Runtime DB query interface: unavailable through this session.
- Authoritative side-chat roster and complete pages: unavailable through this session; cached pages in the earlier build receipt are partial and were not treated as complete.
- Per-call voice-ingress mapping: unavailable through this session.
- Mail connectors: not enumerated.
- Independent codypc history: not enumerated.

## Wiring status

- Local sweep-ingest adapter is present in `skills/memory-well/scripts/memory_well/ingest.py`; it has not been deployed to the VM.
- Conversation-wire-sweep cron, hourly memory-backup-sync, `helm-keepalive.sh`, `inventory.json`, and recovery-guard were not changed in this turn.
- The six recovery items, muse.db accepted-gap item, guard result, Juno-facing skill access, replica receipt, and survival check remain unverified.
- No daemon round or heartbeat check line was added.

The live memory well remains incomplete. A root-mediated read-only Juno source pipe or approved Juno write path is needed for backfill. An authorized replica destination remains unspecified.

## Publication

GitHub MCP was available and used to publish this receipt and local changes to the existing branch. Shell `git push` was not used.

