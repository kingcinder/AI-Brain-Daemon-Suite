# T7 per-child bundle build — 2026-12-08

## Disposition

**Declared fixture bundles built; child drills unrun.** Enlil and Edamu each have a separate checkpoint, episode store, manifest, and control-input record under this worktree. Checkpoints, episodes, and lot rows are declared test fixtures, not live child state or lineage. The control-input files are explicit blocker records; they are not complete runnable control bundles because authorized observations do not supply a live environment bar or a jammed-station count.

No birth step, live-memory write, live-ledger write, birth staging, or per-child live-artifact drill occurred. Scratch validation used temporary memory roots only. `womb_viability.execute` returned a successful fixture restore result in scratch; this is validation of the declared fixture bundle, not a result for either child's live state. No viability report was persisted.

## Source inspection and lot binding

Read `skills/womb-memory/scripts/womb_viability.py`, `womb_environment.py`, `womb_blocks.py`, and `skills/womb-memory/tests/test_womb_development.py`. The test fixture constructs `tiny_config(d_model=16, n_layers=1, n_heads=2, d_ff=32, vocab_size=128)`, calls `womb_blocks.build_model(config, None)`, saves its state dict, and uses probe `[[1, 2, 3]]`. This is a construction reference only; it is not a live artifact. Fixture source SHA-256: `22429c3d126691416acf4d27072ab580df53b8628df31a2e3f808f990c7e5b8c`.

Read-only `ssh juno` reached `htch-runtime`. The live lot inventory had 86 `manifest.json` files. Search for Enlil and Edamu in those manifests returned zero matches. No live lot has either child as `admitting_contract`. Therefore each manifest uses one explicitly declared fixture lot. Each fixture lot's canonical row data, source, revision, intake date, lot hash, and admitting contract are in that child's `manifest.json`; a scratch runner can materialize it under scratch `womb-lots`. Fixture lots are not live lot bindings.

## Control observations and blockers

Capture time: `2026-12-08T20:14:57Z`. Pinned registry identity: version `2`, SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Live registry file: `/home/hatch/.juno-brain/workspace/skills/womb-memory/bar-registry.json`, file SHA-256 `2881c11af476f725a4036a2084d154929a040a76c260ad04110c7db70bc7a4de`.

Read-only observations on `htch-runtime`:

- `/home/hatch/.juno-brain/workspace/memory/immune-stations.json`, SHA-256 `48c9d653815435b3ea2639ef147e69aa923c56e2082dd437c9965310cd9612e5`; observed `organCells` was `{}` at `2026-12-08T19:37:11+00:00`.
- `/home/hatch/.juno-brain/workspace/memory/helm-health.json`, SHA-256 `b05e521f16b715797c3e8b819d3629051033c5e078d84e15b88391eb742b4e79`; observed `merge_latency_p90_s` was `17.941` at `2026-12-08T20:13:07Z`.
- `/home/hatch/.juno-brain/workspace/memory/womb-state.json`, SHA-256 `bc89897773d0bf8cad3e5e54b955f1257238af5ef098de9f1078aa9301f5d2e7`; observed `lastBarrierProbe` was `{"at":"2026-12-08T19:29:09Z","probed":40,"leaked":0}`.
- Required `/home/hatch/.juno-brain/workspace/memory/womb-gate/environment-bar.json` was absent. A read-only workspace search found no `environment-bar.json` alternate.

Both `control-inputs.json` files preserve these source paths, hashes, values, registry identity, and capture time. They clearly mark the shared live observations as not child-bound. The 27-hour and 26-hour probe timestamps are labeled scenario variants derived from the observed probe; they are not observed probes. The observed empty cell census can serve as a clear-census candidate, but no authorized observation provides a jammed cell count. No fixture jam value was borrowed. Missing environment-bar and jam observations block complete control inputs and full environment scenario validation for both children.

## Files and hashes

Byte counts and SHA-256 values below refer to exact local worktree bytes.

### Enlil

| Path | Bytes | SHA-256 | Attribution |
| --- | ---: | --- | --- |
| `docs_dev/womb/womb-viability/Enlil/manifest.json` | 2802 | `a20b843d3be4526e8332e328c83842618370d6d949ede97a5c0fd21612413c59` | Enlil fixture manifest; binds only Enlil's declared fixture lot, checkpoint, probes, and episode file. |
| `docs_dev/womb/womb-viability/Enlil/checkpoint.pt` | 23669 | `07c8d91c037fee84ae912cf952939b5e1bb539e950a9f036d138708f8c90dba0` | Enlil tiny-model fixture, seed `7127`; source hash was measured before copy and matches this digest. |
| `docs_dev/womb/womb-viability/Enlil/episodes.jsonl` | 300 | `292f489c62f6248694ce5080d3f8e01664fefd37a5e06d158118bc1e0af99506` | One declared placeholder fixture row; source was 300 bytes and this hash before copy. No child experience asserted. |
| `docs_dev/womb/womb-viability/Enlil/control-inputs.json` | 4823 | `161e715a843853896c24e4fe4633576cd532e1173fdc691c4d626f568cb1ba9f` | Enlil-scoped blocker record over the same attributable shared live observations; not a complete runnable control bundle. |

### Edamu

| Path | Bytes | SHA-256 | Attribution |
| --- | ---: | --- | --- |
| `docs_dev/womb/womb-viability/Edamu/manifest.json` | 2802 | `65feb18ab37d28aa81b4e726f4cca68259f2ac4ab231f5d337e2e551786dc99b` | Edamu fixture manifest; binds only Edamu's declared fixture lot, checkpoint, probes, and episode file. |
| `docs_dev/womb/womb-viability/Edamu/checkpoint.pt` | 23669 | `842a6a641b523567946fdf330bb0465536620609abdd75f9075d60fc2d4fe27c` | Edamu tiny-model fixture, seed `7128`; source hash was measured before copy and matches this digest. |
| `docs_dev/womb/womb-viability/Edamu/episodes.jsonl` | 300 | `52663e8be54511bd4b1ba2ccf799d9418d42581ba4205beb3cd41508c41b503a` | One declared placeholder fixture row; source was 300 bytes and this hash before copy. No child experience asserted. |
| `docs_dev/womb/womb-viability/Edamu/control-inputs.json` | 4823 | `b7014aad119847a03510ab55533d40a14f275215deda97b4d3d5439bd46798e7` | Edamu-scoped blocker record over the same attributable shared live observations; not a complete runnable control bundle. |

The two checkpoint config hashes are both `39412fb1e6b2e90a94cfdf2d4c5e55dcb0679d8908a6b56c4e011ff260d0a655`, computed from canonical compact sorted-key JSON for `{"model": checkpoint.config, "factors": checkpoint.identity.factors}` with `factors: null`.

## Validation

Each child's `manifest.json`, `checkpoint.pt`, and `episodes.jsonl` were copied to a separate temporary scratch memory root. That root's `womb-lots` received only the lot materialized from that child's declared fixture data. No live memory path was read for writes.

- `womb_viability.execute(scratch_memory, "Enlil")`: passed. `weights_only=True` load, config hash, model state load, finite probe output, original/restored output equality, lot contract, episode uniqueness, and parsed episode round-trip all passed. Result: `restore_executed=true`, `probes_identical=true`, `episodes_lossless=true`, `probe_count=1`, `episode_count=1`.
- `womb_viability.execute(scratch_memory, "Edamu")`: passed with the same checks and result fields.
- `womb_environment.sample` on isolated scratch trees, using observed controls and capture time: clear-census candidate was blocked by `merge_latency_bar_unavailable`; 27-hour variant reported `merge_latency_bar_unavailable` and `barrier_probe_not_fresh_and_clean`; 26-hour boundary reported only `merge_latency_bar_unavailable`, so the barrier age boundary itself was accepted. Dispatch remained false in every case because the live signed environment bar was absent.
- Jam refusal was not validated: an observed jammed count is unavailable. No jam value was invented or copied from the test fixture.

## Remaining blockers

1. Obtain an authorized, attributable live `womb-gate/environment-bar.json` with matching pinned registry identity.
2. Obtain an authorized, attributable jammed immune-station observation, then a later clear census. Current live `organCells` is empty.
3. Rebuild complete control snapshots and run each child's later scratch-only T7 drill separately. Until then, these are fixture artifact bundles with blocked control inputs; no child drill result exists.

## Acceptance map

Updated only T7 status in `docs_dev/womb/evidence/t1-t21-acceptance-map.md`: **bundles built, drills unrun**. Other rows and the S46/S48 history remain preserved from the remote S2 map baseline.
