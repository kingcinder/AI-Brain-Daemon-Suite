# T7 per-child restore and episode-transfer drills — 2026-12-08

## Result

**T7 remains open. Both independent child drills are blocked before artifact access.** No restore, export, mutation, live ledger write, replica write, or birth step occurred. No fixture result is presented as live proof.

## Code-defined controls

Inspected `skills/womb-memory/scripts/womb_environment.py`, `skills/womb-memory/scripts/womb_viability.py`, and `skills/womb-memory/tests/test_womb_development.py` at branch `stream/2026-12-08-s2-e1-sync`, base `1c3c0164e11b65cd35a0fc7be9c563411ed4ddff`.

- `test_environment_refuses_jam_and_clears_with_new_census` exercises `womb_environment.sample`: jam is derived when organ cell count meets `immune_jam_cells`; `dispatch_allowed` becomes false with `immune_jam`. A new empty census makes the fixture dispatch-allowed. The module reads supplied memory files; it has no live census/clear operation.
- `test_environment_refuses_stale_barrier_and_recovers_with_fresh_probe` exercises stale refusal at 27 hours with `barrier_probe_not_fresh_and_clean` and fixture acceptance at 26 hours. `sample` reads `state.lastBarrierProbe` and environment files; it does not create a live barrier probe.
- `test_viability_executes_restore_and_detects_modified_artifact` exercises `womb_viability.execute` and `read_result`. `execute` verifies manifest SHA-256 for `checkpoint.pt` and `episodes.jsonl`, copies the checkpoint to a temporary directory, checks matching finite model probes, parses unique episode IDs, exports episodes into temporary storage, and compares parsed rows. The fixture then changes the episode file and expects `read_result` to raise `viability_report_mismatch`.
- This is fixture-defined code, not a live orchestration path. `main` writes `report.json` inside the supplied memory directory, so it was not run against Juno or any live directory. No live attempt was substituted.

## Read-only live access measurement

At 2026-12-08 17:31 UTC, `ssh juno "pwd"` returned `/home/juno`. Listing `/home/juno/workspace` found `/home/juno/workspace/memory-well`, not a Womb viability root. Its read-only file inventory contained `ledger.lock`, `inventory.md`, staging manifests, and `gaps.jsonl`; no Womb child artifacts were present there.

The bounded lookup `ssh juno "find /home/hatch /home/juno -type d -name womb-viability -print 2>&1"` returned the exact error:

```text
find: ‘/home/hatch’: Permission denied
```

The authorized SSH identity cannot inspect the live Womb root under `/home/hatch`. Lookup stopped there. No alternate path was guessed. Child artifact hashes/counts and live control responses are therefore **not measured**.

## Independent child evidence

### Enlil — drill 1

- Attempt: locate/read the live child manifest, checkpoint, episode store, and control inputs before any scratch copy.
- Outcome: **BLOCKED** before child path/artifact access by `find: ‘/home/hatch’: Permission denied`.
- Checkpoint source/copy hashes, restore probe results, episode counts/hashes, jam refusal/clear, stale/fresh barrier response, and modified-artifact refusal: **not attempted; no evidence observed**.
- Unblock: grant the Juno SSH identity read/traverse access to the authoritative live Womb root, or run this same scratch-only drill from an authorized host. Do not run `womb_viability.py` against live memory because its CLI writes `report.json` there.

### Edamu — drill 2

- Attempt: independently locate/read the live child manifest, checkpoint, episode store, and control inputs before any scratch copy.
- Outcome: **BLOCKED** before child path/artifact access by `find: ‘/home/hatch’: Permission denied`.
- Checkpoint source/copy hashes, restore probe results, episode counts/hashes, jam refusal/clear, stale/fresh barrier response, and modified-artifact refusal: **not attempted; no evidence observed**.
- Unblock: same access requirement as Enlil; run as a separate drill and preserve a separate child evidence record. Do not combine results.

## T7 disposition

**BLOCKED WITH CAUSE; acceptance remains open.** This receipt records two distinct blocked attempts, not two passes. No live hashes, counts, refusals, or acceptances are claimed. Completion requires authorized read access and separate scratch-only restore/export/control evidence for both children.

