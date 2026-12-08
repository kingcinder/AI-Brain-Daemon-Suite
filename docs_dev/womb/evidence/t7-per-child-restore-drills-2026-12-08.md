# T7 per-child restore and episode-transfer drills — 2026-12-08

## Retry result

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

## T7 disposition

**BLOCKED WITH CAUSE; acceptance remains open.** The retry blocker is SSH channel connection refusal before live remeasurement. Required next step: restore `ssh juno` connectivity, remeasure the live ledger read-only, locate each child's live artifacts, and run separate scratch-only restore/export/control drills. A missing-artifact finding must be supported by that child's live directory listing. Do not substitute fixture results.

