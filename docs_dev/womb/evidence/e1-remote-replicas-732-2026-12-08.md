Warning: fs was declared with const; use let for reassignable variables.
# E1 remote replica resync — 2026-12-08

## Status

All four replicas were synchronized to the live 737-record head observed during this run. The task began with the expected 732-record measurement, but the live ledger grew by five more records during verification. The final measured source and all replicas are 737 records / 241,382 bytes / SHA-256 `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479`. E1 is complete for this verified point-in-time snapshot. No birth step was staged or run. The live source remained read-only.

## Session-start verification

Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` via `ssh juno`.

| Observation | Records | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| Session start | 732 | 239,323 | `908dfcbc4f9958cca3ae56b9e94eb49912cac289a2514952ce366720609a8bbc` |
| After live growth during verification | 737 | 241,382 | `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` |

Both SSH routes resolved to host `htch-runtime`: `ssh juno` returned `uid=1000(juno) gid=1000(juno) groups=1000(juno)`; `ssh juno-admin` returned `uid=0(root) gid=0(root) groups=0(root)`.

The 728-record Juno off-machine mirror snapshot was 237,975 bytes with SHA-256 `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281`. The first 728 lines of the fetched live snapshot compared byte-for-byte equal to that mirror. Lines 1–292 predate hash fields and were not treated as chain breaks. The four expected entries 729–732 link from the verified 728 head; five further entries 733–737 appended before the final live measurement. Every link from line 729 through 737 was checked against the preceding `entry_hash`:

| Line | `previous_hash` | `entry_hash` | Result |
| ---: | --- | --- | --- |
| 729 | `efc694c7e89252a1f9b8339ad06128199d6f5b5e4472c59b4d088a63b7295df0` | `48cf657317b91da1a90b747494459dcce4cf0759d69eda609ab74c974c1adaee` | linked |
| 730 | `48cf657317b91da1a90b747494459dcce4cf0759d69eda609ab74c974c1adaee` | `2884c376c6d566e1097544b3a95b574cfe7bb81bd4e202b73abd19409a3935f6` | linked |
| 731 | `2884c376c6d566e1097544b3a95b574cfe7bb81bd4e202b73abd19409a3935f6` | `e231bd776d86c92a6d502ae075c7bfe0fb1638cf736dab8ad17dd69f0b6d7f49` | linked |
| 732 | `e231bd776d86c92a6d502ae075c7bfe0fb1638cf736dab8ad17dd69f0b6d7f49` | `a9a98fe8fda507e1ba8eb9e33cffcb0da7e83aa12c9b84379c6e1bcc995b1880` | linked |
| 733 | `a9a98fe8fda507e1ba8eb9e33cffcb0da7e83aa12c9b84379c6e1bcc995b1880` | `a850b0b6cf3501308321426bc3217cebb87e1163ad1437e60064c1bd992ddace` | linked |
| 734 | `a850b0b6cf3501308321426bc3217cebb87e1163ad1437e60064c1bd992ddace` | `0eed19a8e0034421974e4d32b5222d4309c8e77fb6f45543d185e8708b9378df` | linked |
| 735 | `0eed19a8e0034421974e4d32b5222d4309c8e77fb6f45543d185e8708b9378df` | `76229b2d1d52f770a43b1df3903e412183c11955a8da8f178dae49ed68d27b87` | linked |
| 736 | `76229b2d1d52f770a43b1df3903e412183c11955a8da8f178dae49ed68d27b87` | `1918acdbad74dd0ab8f13808b95d72cf36efc1933ed9857af8c189b60773e2db` | linked |
| 737 | `1918acdbad74dd0ab8f13808b95d72cf36efc1933ed9857af8c189b60773e2db` | `02c4b1bc478098c59c15980ca461ced2806c30baa9468a808b0a0c1c34684203` | linked |

The measurement fetch after the initial 732 observation returned the full 737-record snapshot; its byte count and SHA-256 matched the subsequent fresh remote measurement. Thus growth was explained through the latest measured head before synchronization.

## Replica synchronization

The two Juno mirror files and VPS file measured 728 records / 237,975 bytes / SHA-256 `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281` before writes. Each had the verified 728-record prefix. Appended only the verified 3,407-byte tail from the local fetched snapshot. Post-sync remote `wc -l -c` and `sha256sum` results:

| Replica | Pre-sync | Post-sync | Match |
| --- | --- | --- | --- |
| Juno off-machine `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 728 / 237,975 / `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281` | 737 / 241,382 / `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` | yes |
| Juno versioned-remote `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 728 / 237,975 / `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281` | 737 / 241,382 / `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` | yes |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` via `ssh vps` | 728 / 237,975 / `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281` | 737 / 241,382 / `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` | yes |
| GitHub `kingcinder/womb-ledger:main`, `womb-ledger.jsonl` | 728 / 237,975 / `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281`; blob `776a76eff87e1465708a7e00554c495906f3e9fc` | 737 / 241,382 / `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479`; blob `a3fb405886190ab506fd1edf39d302796836e0e9` | yes; byte-identical |

The documented `~/.juno-brain/...` mirror path failed under `ssh juno`: its passwd home is `/home/juno`, and that path did not exist. `find /home` located both files under `/home/hatch/.juno-brain/...`; explicit paths worked. No ACL or permission change was needed. The initial failed path probe did not write any file.

Juno tails were appended through `ssh juno` using base64-decoded tail bytes. VPS tail was appended through the proven `ssh vps` alias. The live source was never written.

## GitHub and local publication

GitHub branch-name lookup found `main`; the observed `kingcinder/womb-ledger:main` head before update was `5ccd35d3863af2f1e2090260949ff3d8e99914b0`, parent `8505de2b6e8cf06847445db119fb4eac8348f3f4`. Its tree contained the known 728-record blob `776a76eff87e1465708a7e00554c495906f3e9fc` (237,975 bytes). MCP sequence: created blob `a3fb405886190ab506fd1edf39d302796836e0e9`; created tree `328425055d48f746b3e75b6a575f084bb28fa374` from `d3faaca81ea94a3f81b54cb55625ef4069fd9ae6`; created commit `266d03d49faacb229ef2e6bd4e2c041ce5bb8df6` with parent `5ccd35d3863af2f1e2090260949ff3d8e99914b0`; moved `main` with expected head `5ccd35d3863af2f1e2090260949ff3d8e99914b0`, `force=false`. Fresh branch-ref read returned head `266d03d49faacb229ef2e6bd4e2c041ce5bb8df6`; fetched file and tree both returned blob `a3fb405886190ab506fd1edf39d302796836e0e9`, size 241,382 bytes. Decoded branch-ref content measured 737 lines and SHA-256 `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479`, byte-identical to live.

Local documentation commit 1: `a214fce` (`docs: record E1 replica resync to verified ledger head`). A follow-up local commit records final MCP publication evidence.