# Memory Well access, backfill, and wiring follow-up — 2026-12-08

**Status: access repaired; measured local-file backfill committed; verifier FAIL; forward and survival acceptance incomplete; replica intentionally unwired.** The ledger remains on the VM at `/home/hatch/workspace/memory-well`; no conversation text was copied into this repository or an external replica.

## Task 1 — Juno access path

- Before repair, the skill root and its `bin`/`scripts` directories had `user:juno:r-x` masked to `---`. `memory-well` had Juno read-only ACL. The OpenClaw ancestors, session directory, and session file had no Juno ACL.
- Restored effective read/execute masks and default masks on the skill directories; granted Juno `rwx` plus default `rwx` on `/home/hatch/workspace/memory-well`; granted traversal on OpenClaw ancestors and read-only access to its `sessions` directory and `juno-conversation.jsonl`.
- The verifier wrapper initially entered verification on `--help` and used Juno's empty `/home/juno/workspace/memory-well` default. Fixed the CLI to show help without running verification and set the installed default root to `/home/hatch/workspace/memory-well`.
- Re-ran both `namei -l` paths, `test -w`, a zero-byte create/remove probe, the one-byte `head -c 1` session probe, verifier `--help`, and `well status`. All access probes passed after the repair. `well status` read the production ledger at the expected path.
- Added the ACL restoration commands to the keepalive ACL section without changing the existing S9 lines. A keepalive invocation was followed by `getfacl` read-back; the skill masks/default masks, well write ACL, and OpenClaw read ACL were present.
- Final re-probe from `ssh juno` again passed `namei -l` on the skill path, `head -c 1` on the session file, `test -w`, and verifier `--help`. `getfacl` showed the well's Juno/default `rwx`, the skill's effective/default `r-x`, and Juno read access on the session directory/file. `ssh juno-admin` currently fails with `Permission denied (publickey)`, so the later keepalive-block run and recovery-guard work remain unverified/unrun.

## Task 2 — measured backfill and verification

- The first backfill attempt found a sweep file whose Juno ACL mask was `---`; its source body was not read. Applied read-only ACLs to turns/results files, then retried.
- A CLI default sent the first attempt to `/home/juno/workspace/memory-well`, not the requested target. It staged uncommitted ledger/gap data there; no batch committed. After verifying the exact path, removed that run's staging tree. No data remains at that wrong target.
- The explicit `/home/hatch/workspace/memory-well` attempt next failed on an aggregate skip without any schema-valid bound. Added a filename-time fallback. The run staged a pending batch and spent several minutes on repeated conflict/gap scans; investigation found per-conflict rescans over the full record set and per-gap whole-file rescans/fsyncs.
- Optimized conflict linking, batched gap-chain append in 1,000-row checkpoints, and taught backfill to resume its one staged pending batch. Local compile and focused suite passed: 4/4.
- The resumed batch committed as `b20261208T174355Z-legacy_store-001`: 44,609 ledger records and 22,828 batch gaps. Fidelity counts: 14,523 `verbatim`, 30,086 `transcript`, 0 `paraphrase`. Five `source_absent` gaps were added for runtime DB, complete side-chat roster, voice mapping, mail connectors, and independent codypc history. Total gaps: 22,833; expected counts for those sources remain unknown.
- `well reindex --full` passed. Final `well status`: `head_seq=44609`, `gaps=22833`, `index_stale=false`. `coverage.md` was generated with denominators unknown and no coverage fractions.
- Independent verifier ran against the VM ledger. Chain and manifest checks produced no failures; the required 100-record fidelity sample ran and failed with source-speaker mismatches. Overall verifier status is `FAIL`; no sample or acceptance pass is claimed.
- The exact `well-verify --help` access probe now prints usage and exits successfully. Its earlier full-verification execution against the empty default path is not treated as a production verification result.
- The 44-probe battery did not run. Stream 22's probe fidelity labels predate the corrected coverage picture; v2 requires re-baselining those labels before the battery. The required fresh-session behavior test also did not run.

## Task 3 — forward capture and survival

- Added the post-sweep capture stage to `conversation-wire-sweep__interval@15m.md`. It consumes that run's own turns/results pair and uses the separate well watermark; a failure does not roll back the sweep watermark.
- Seeded the separate watermark with 849 paired historical sweep runs already included by backfill. Added an hourly side-chat disposition step; full side-chat capture remains blocked because the available pages are incomplete and no `well-ingest sidechat` action exists.
- Added one keepalive block for catch-up ingest, ledger/gaps and tail checks, stale-index rebuild, verifier cadence, replica-disposition receipt, and skill presence. The block contains none of the prohibited ACL or account-management commands.
- The keepalive run after this block was added dropped the SSH tunnel before its exit and log could be read. Later `ssh juno-admin` probes returned `channel 0: open failed: connect failed: Connection refused`; read-only `ss` on `hub-vps` showed no listener on the forwarded `:2223` port. Block execution is unverified. Recovery inventory items were not added and recovery-guard was not run. Do not claim new-item PASS, `DRIFT: none`, or the expected single signature change.
- No daemon round or heartbeat check line was added.

## Task 4 — replica decision

No authorized destination for verbatim text was established. The v2 secrecy rule requires Dither's explicit order naming the destination, and the S19 receipt records the destination as unspecified. The private womb-ledger repo pattern, a VPS path, and a local mirror are not authorization by themselves. No replica was written. Dither must name the exact destination and authorize the verbatim-text copy before this can be wired.

## Publication

This receipt contains counts and operational metadata only; it contains no conversation text. Repository publication is through authenticated GitHub MCP; shell `git push` was not used.
