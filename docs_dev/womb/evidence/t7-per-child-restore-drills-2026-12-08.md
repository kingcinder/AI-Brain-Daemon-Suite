# T7 per-child restore and episode-transfer drills — 2026-12-08

## S46 retry result

**T7 remains open. Both SSH routes work, and the live ledger prefix and chain verify. Both child drills are blocked because the live per-child restore artifacts and controls are absent from the authoritative Womb memory tree.** No drill ran.

### Route and ledger evidence

- `ssh juno`: hostname `htch-runtime`, boot ID `4b4a0fad-b51d-45c0-b558-85f871f37592`; read access to `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` works.
- `ssh juno-admin`: `uid=0`, hostname `htch-runtime`.
- Live ledger: **732 records / 239,323 bytes / SHA-256 `908dfcbc4f9958cca3ae56b9e94eb49912cac289a2514952ce366720609a8bbc`**.
- Read-only snapshot from `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl`: **728 records / 237,975 bytes / SHA-256 `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281`**.
- First 728 live records match the snapshot byte-for-byte: 237,975 bytes, SHA-256 `e62af3a4f61d8bb25d918dd1df3edc4bb9198882afb2483971a3bf0c66d4c281`.

Hash-chain links, read from the live JSONL:

| Record | `previous_hash` | `entry_hash` |
| --- | --- | --- |
| 728 | `36b58b8b1bbb16af0c78056fd8bca775b1eb61b2b5355d65281200fdc49a636f` | `efc694c7e89252a1f9b8339ad06128199d6f5b5e4472c59b4d088a63b7295df0` |
| 729 | `efc694c7e89252a1f9b8339ad06128199d6f5b5e4472c59b4d088a63b7295df0` | `48cf657317b91da1a90b747494459dcce4cf0759d69eda609ab74c974c1adaee` |
| 730 | `48cf657317b91da1a90b747494459dcce4cf0759d69eda609ab74c974c1adaee` | `2884c376c6d566e1097544b3a95b574cfe7bb81bd4e202b73abd19409a3935f6` |
| 731 | `2884c376c6d566e1097544b3a95b574cfe7bb81bd4e202b73abd19409a3935f6` | `e231bd776d86c92a6d502ae075c7bfe0fb1638cf736dab8ad17dd69f0b6d7f49` |
| 732 | `e231bd776d86c92a6d502ae075c7bfe0fb1638cf736dab8ad17dd69f0b6d7f49` | `a9a98fe8fda507e1ba8eb9e33cffcb0da7e83aa12c9b84379c6e1bcc995b1880` |

The snapshot prefix and all four appended links verify. Ledger count and content remain point-in-time evidence. No live ledger or replica was written.

### Live artifact inventory

Authoritative root inspected read-only: `/home/hatch/.juno-brain/workspace/memory`.

- Its Womb directories are exactly `womb-corpus`, `womb-lots`, and `womb-replicas`; `womb-viability` does not exist (`ls` returned `No such file or directory`).
- Search under `memory` and `docs_dev/womb` found no path named for Enlil or Edamu.
- Search under `memory` found no `checkpoint.pt` or `episodes.jsonl`.
- A broader read-only search across the full live workspace, excluding `.git` and `__pycache__`, also found no child-named path, checkpoint, episode store, or Womb viability directory.
- The Womb lots inventory has hash-named directories containing `rows.jsonl` and `manifest.json`; it has no child-named checkpoint or episode stores.
- `memory/womb-state.json` exists as a shared control state, but no per-child control inputs, restore manifest, or viability report were found.

These listings prove only the searched live roots and names. No fixture, alternate host, or guessed artifact path substituted for a live child artifact.

### Enlil — drill 1 evidence

- Result: **BLOCKED before scratch copy or drill**. No live Enlil manifest, `checkpoint.pt`, `episodes.jsonl`, or per-child control inputs were present in the inspected roots.
- Proving inventory: the live directory and filename searches above returned no Enlil-named path, no checkpoint, no episode store, and no `womb-viability` root.
- Restore before/after hashes, model probe, unique episode count, export row comparison, jam refusal/clear, stale 27-hour refusal / 26-hour acceptance, and modified-artifact refusal: **not run; no child source artifact exists to copy**.
- Evidence record: `S46-T7-ENLIL-2026-12-08`, blocked with cause. No report was written to live memory.

### Edamu — drill 2 evidence

- Result: **BLOCKED before scratch copy or drill**. Independently, no live Edamu manifest, `checkpoint.pt`, `episodes.jsonl`, or per-child control inputs were present in the inspected roots.
- Proving inventory: the live directory and filename searches above returned no Edamu-named path, no checkpoint, no episode store, and no `womb-viability` root.
- Restore before/after hashes, model probe, unique episode count, export row comparison, jam refusal/clear, stale 27-hour refusal / 26-hour acceptance, and modified-artifact refusal: **not run; no child source artifact exists to copy**.
- Evidence record: `S46-T7-EDAMU-2026-12-08`, blocked with cause. No report was written to live memory.

No restore/export drill or live refusal/clear control was attempted for either child. No birth step ran. No live ledger or replica was written.

## Prior attempt (S42)

S42 completed at 10:57:08 PST with exit code 0. Both SSH routes worked. It measured 732 records / 239,323 bytes / SHA-256 `908dfcbc4f9958cca3ae56b9e94eb49912cac289a2514952ce366720609a8bbc`, but stopped because it had no method to prove the exact 728-record prefix and four appended hash links. S42 inspected no child artifacts, ran no drills, changed no files, committed nothing, and published nothing. S46 supplies the missing prefix and link evidence above.

## Prior attempt (S41)

**T7 remains open; retry blocked before live ledger remeasurement or artifact access.** The required first command, `ssh juno`, failed while opening the SSH channel. Exact output:

```text
channel 0: open failed: connect failed: Connection refused
stdio forwarding failed
Connection closed by UNKNOWN port 65535
```

Per the drill instructions, work stopped at this inaccessible live path. No alternate path was tried. No current ledger count/hash was measured, no per-child directory was listed, and no child artifacts were read or copied. Thus no current-snapshot scratch drill could be performed. No restore, export, mutation, live ledger write, replica write, or birth step occurred. No fixture result is presented as live proof.

## Prior attempt (S31)

S31's earlier attempt is retained here for history. At 2026-12-08 17:31 UTC, `ssh juno "pwd"` returned `/home/juno`; `/home/juno/workspace` contained `/home/juno/workspace/memory-well`, not a Womb viability root. The bounded lookup returned:

```text
find: ‘/home/hatch’: Permission denied
```

S31 stopped before live child artifact access. Its code-defined control inspection and limitations remain as recorded below; no S31 hashes, counts, or control outcomes were observed.

## Independent child outcomes

### Enlil — drill 1

- Attempt: required live-state remeasurement via `ssh juno`, before locating the manifest, checkpoint, episode store, and control inputs.
- Result: **BLOCKED before live remeasurement and child path/artifact access** by the exact SSH channel error above.
- Live artifact presence, source/copy hashes, restore probes, episode counts/hashes, jam refusal/clear, stale/fresh barrier behavior, and modified-artifact refusal: **not measured or attempted**.
- T7 disposition for Enlil: **blocked with cause**. Unblock requires restored `ssh juno` access to the live host, then a fresh read-only live measurement and independent scratch-only drill.

### Edamu — drill 2

- Attempt: separately, the required live-state remeasurement via `ssh juno`, before locating the manifest, checkpoint, episode store, and control inputs.
- Result: **BLOCKED before live remeasurement and child path/artifact access** by the exact SSH channel error above.
- Live artifact presence, source/copy hashes, restore probes, episode counts/hashes, jam refusal/clear, stale/fresh barrier behavior, and modified-artifact refusal: **not measured or attempted**.
- T7 disposition for Edamu: **blocked with cause**. Unblock requires restored `ssh juno` access to the live host, then a fresh read-only live measurement and independent scratch-only drill.

These are two separately recorded blocked outcomes. Neither is a completed drill or pass.

## Code-defined controls and scope

Inspected in the prior S31 attempt: `skills/womb-memory/scripts/womb_environment.py`, `skills/womb-memory/scripts/womb_viability.py`, and `skills/womb-memory/tests/test_womb_development.py` at branch `stream/2026-12-08-s2-e1-sync`, base `1c3c0164e11b65cd35a0fc7be9c563411ed4ddff`.

- `test_environment_refuses_jam_and_clears_with_new_census` exercises `womb_environment.sample`: jam is derived when organ cell count meets `immune_jam_cells`; `dispatch_allowed` becomes false with `immune_jam`. A new empty census makes the fixture dispatch-allowed. The module reads supplied memory files; it has no live census/clear operation.
- `test_environment_refuses_stale_barrier_and_recovers_with_fresh_probe` exercises stale refusal at 27 hours with `barrier_probe_not_fresh_and_clean` and fixture acceptance at 26 hours. `sample` reads `state.lastBarrierProbe` and environment files; it does not create a live barrier probe.
- `test_viability_executes_restore_and_detects_modified_artifact` exercises `womb_viability.execute` and `read_result`. `execute` verifies manifest SHA-256 for `checkpoint.pt` and `episodes.jsonl`, copies the checkpoint to a temporary directory, checks matching finite model probes, parses unique episode IDs, exports episodes into temporary storage, and compares parsed rows. The fixture then changes the episode file and expects `read_result` to raise `viability_report_mismatch`.
- This is fixture-defined code, not a live orchestration path. `main` writes `report.json` inside the supplied memory directory. It must not be run against Juno or any live directory.

## S41 disposition (historical)

**BLOCKED WITH CAUSE; acceptance remains open.** The retry blocker is SSH channel connection refusal before live remeasurement. Required next step: restore `ssh juno` connectivity, remeasure the live ledger read-only, locate each child's live artifacts, and run separate scratch-only restore/export/control drills. A missing-artifact finding must be supported by that child's live directory listing. Do not substitute fixture results.

## S46 publication reconciliation

Before editing either published file, branch lookup found remote branch head `7bafcd96e5d5d225cb80eab5afbb2d46f6a2bb65` (`docs: normalize T7 acceptance row`); local HEAD was `9b2a5f49b3987be56d1fd5d52f25531dbb127dd5`.

Fetched both files by that branch ref. Receipt blob SHA was `7073d83e8599e641b2dd6c3523c4235afdb7d53e`; local Git blob SHA was `701114ef98a3e4a509bb3e80e6fde0ceddedfe8a`. Acceptance-map blob SHA was `3e87980a988880fbb1760be4f102d1dd30a53a76`; local Git blob SHA was `1457f1cd3fb180045e27b855f6bc87e9dcaea842`.

The earlier SHA mismatch was reconciled by comparing fetched bytes with local Git blobs after CRLF-to-LF normalization. Both remote files contain exactly one additional terminal LF; all preceding bytes match. No substantive remote content was discarded. Remote branch history was ahead of local HEAD, so the MCP commit used the fetched remote head as parent and an expected-head guard with `force=false`.

Publication round 1 created remote commit `6740703835a86b87b0cace372f202747aea3c94b` from expected head `7bafcd96e5d5d225cb80eab5afbb2d46f6a2bb65`. Branch-ref fetch-back returned receipt blob `ea54cd6e74179e2d2d93e6d03409a2e5bb0808bf` and acceptance-map blob `0a2165f276b48958ed13063c9fadf7eb1a3d4bdd`; both match the created blob SHAs. Publication round 2 recorded that result in remote commit `e405e6c02c6ae6d6d1e785161da0c1e94559fd3f`; fetch-back returned receipt blob `e3424d2312edb53b67a86b1538370b10bb352bba` and the same acceptance-map blob `0a2165f276b48958ed13063c9fadf7eb1a3d4bdd`, again matching both created blobs. This full-workspace search result is published and verified as round 3; its final receipt blob SHA is reported in the completion record.
