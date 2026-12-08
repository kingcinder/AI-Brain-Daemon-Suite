# E1 remote-replica resync — 2026-12-08

## Fresh live measurement

Read-only route: `ssh juno`, source `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`.

| Records | Bytes | SHA-256 | Final `entry_hash` |
| ---: | ---: | --- | --- |
| 728 | 237,975 | `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281` | `efc694c7e89252a1f9b8339ad06128199d6f5b5e4472c59b4d088a63b7295df0` |

This confirms S33's live measurement. The first 236,627 bytes still hash to the 724-record reference `3970e43237fde34419fa59d118b2e82742a1d72615eeaaf32636be4328b3a7ea`.

### Growth evidence

The appended 1,348 bytes contain four records for `round_20261208T172903Z`: `barrier_probe`, `round_started`, `barrier_probe_stage`, and `round_completed`. Their `previous_hash` links form a continuous chain from the prior head through all four appended records:

`555b69a68559242da9aaf848141bc3331fb0acb99fbb70d0264c9a6819060978` → `3be1ce1247faeea8922e1a875a256dd997cda5de19574559924c2911c0b13f34` → `d3fc038a56d7400b828d6b6d1093b4c000d11626ee047bc2395ae74db3387559` → `36b58b8b1bbb16af0c78056fd8bca775b1eb61b2b5355d65281200fdc49a636f` → `efc694c7e89252a1f9b8339ad06128199d6f5b5e4472c59b4d088a63b7295df0`.

The final record reports `conservation: OK`. Live ledger remained read-only.

## GitHub private replica read verification

Repository: `kingcinder/womb-ledger`, branch `main`, path `womb-ledger.jsonl`.

1. Git tree and blob path: fetched `git/trees/main?recursive=1`, then blob `9159a411b1d090e7a6f9fe923856f4bb72ce5f45`. Tree reported 236,627 bytes. Blob fetch returned its content; this was the old 724-record object, not the fresh live object.
2. Contents API path: fetched `womb-ledger.jsonl` at `main` as base64. Decoding the wrapped base64 returned 236,627 bytes and 724 newline-terminated records. This independently confirmed the copy was stale. The prior blob SHA differed from the locally computed live Git blob SHA.

The live bytes' Git blob SHA is `776a76eff87e1465708a7e00554c495906f3e9fc`. Since GitHub was stale, updated the file through GitHub MCP using its observed prior content SHA. GitHub returned commit `5ccd35d3863af2f1e2090260949ff3d8e99914b0` and content SHA `776a76eff87e1465708a7e00554c495906f3e9fc`. A fresh tree read reports that same blob SHA and size 237,975 bytes. No rewrite was made before staleness was verified.

## Replica resync and final verification

Before writes, each SSH replica measured 724 records / 236,627 bytes / SHA-256 `3970e43237fde34419fa59d118b2e82742a1d72615eeaaf32636be4328b3a7ea`; each was an exact prefix of fresh live bytes. Juno ACL check confirmed `user:juno:rw-` on both replica files. Appended only the verified 1,348-byte tail to each Juno mirror and VPS file. VPS access used `ssh vps`; after its clean-prefix check, only the replica file mode was set to `0644` before append. No directory, live-ledger permission, or live-ledger content changed.

| Copy | Records | Bytes | SHA-256 | Match vs live |
| --- | ---: | ---: | --- | --- |
| Live `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` | 728 | 237,975 | `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281` | Source |
| Juno `womb-replicas/off-machine/womb-ledger.jsonl` | 728 | 237,975 | `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281` | Yes; byte-identical |
| Juno `womb-replicas/versioned-remote/womb-ledger.jsonl` | 728 | 237,975 | `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281` | Yes; byte-identical |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 728 | 237,975 | `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281` | Yes; byte-identical |
| GitHub `kingcinder/womb-ledger:main` | 728 | 237,975 | `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281` | Yes; live Git blob SHA and size match |

## Acceptance and scope

E1 replica synchronization is complete for this measured snapshot. T10 remains closed from S28's already-passed divergence-refusal check; it was not rerun. S31's blocked T7 drills were not run. No birth step was staged or run.
