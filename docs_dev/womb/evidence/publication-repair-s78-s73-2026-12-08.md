# Publication repair — S78 VTA-LOG and S73 resync receipt — 2026-12-08

## Scope and guard

Identity verified: `DESKTOP-D5EBT8P`, user `cody`, `AMD Ryzen 7 3700X 8-Core Processor`.

No live ledger or replica was changed. No resync, T10 drill, or birth step ran. No force update or unguarded file-update API was used.

## S78 — VTA-LOG receipt

Local branch `stream/2026-12-08-s78-a5-vta` was clean at `4be3bf9b6989b7293bdccb4100ce826069f73497`. Receipt `a5-vta-log-fixture-2026-12-08.md` was re-read. It reports VTA-LOG remains 0 because no verbatim rejected input survives in the evidence. The A5 acceptance-map row already states VTA-LOG at 0; no map change was needed.

Remote branch lookup `github_fetch` for `stream/2026-12-08-s78-a5-vta` returned 404 (branch absent). Guarded `github_create_branch` exists, but creating it from local HEAD `4be3bf9b6989b7293bdccb4100ce826069f73497` returned 422: `Object does not exist`. No branch or content was written remotely. The guarded Git-data calls `github_create_blob`, `github_create_tree`, `github_create_commit`, `github_update_ref`, and fetch-back via `github_fetch` / `github_fetch_file` are available. The MCP surface has no call to upload/push an arbitrary local Git commit object (Git pack) so the branch can be created at this local-only HEAD. No fallback was used.

S78 remote head before: absent (lookup 404). S78 remote head after: absent (branch creation rejected; confirmed no ref created). Receipt fetch-back: unavailable because the remote branch was not created. Gap remains: S78 receipt is local only and not published.

## S73 — resync-745 receipt

Receipt `e1-remote-replicas-745-2026-12-08.md` exists in the current local tree and in local commit `e9fd871` (26 lines); local blob SHA is `bc7c126a2e93cf8ee612de211605602f9063302d`. Remote `github_fetch_file` on `stream/2026-12-08-s2-e1-sync` returned 404 before publication.

Remote S2 head before repair was `a8df0b1efbfec637aeb189cca123921f4072dfe5`. Guarded Git-data publication added the existing receipt as a new commit. The first payload omitted one byte; fetch-back exposed blob `653751b869c4770b732c7132840cddf630e73677`, size 4089, versus local blob `bc7c126a2e93cf8ee612de211605602f9063302d`, size 4090. A second append-only guarded commit corrected the receipt bytes. No published history was rewritten.

S73 corrected publication head: `535b02a46734fb65b8716ac3b855642a126f1e38`, parent `7d4f05a7f9a0a06e6fa38d2ff297f784c9489cd6`; that parent was the first guarded publication commit, parented by original head `a8df0b1efbfec637aeb189cca123921f4072dfe5`. Final fetch-back from the S2 tree confirms path `docs_dev/womb/evidence/e1-remote-replicas-745-2026-12-08.md`, blob `bc7c126a2e93cf8ee612de211605602f9063302d`, size 4090. This matches the local blob exactly.

## Heads and remaining gap

| Branch | Before repair | After repair | Fetch-back |
| --- | --- | --- | --- |
| `stream/2026-12-08-s78-a5-vta` | Absent (404) | Absent (creation rejected, 422) | Not possible; receipt remains unpublished |
| `stream/2026-12-08-s2-e1-sync` | `a8df0b1efbfec637aeb189cca123921f4072dfe5` | `535b02a46734fb65b8716ac3b855642a126f1e38` (S73 corrected publication) | S73 blob `bc7c126a2e93cf8ee612de211605602f9063302d`, exact match |

This note is committed locally and is to be published as the next guarded commit on S2. That publication will advance S2 beyond the S73 corrected-publication head shown above. The final note-publication head is the commit containing this note and is reported in the completion summary; embedding that same commit SHA inside this blob would be self-referential.
