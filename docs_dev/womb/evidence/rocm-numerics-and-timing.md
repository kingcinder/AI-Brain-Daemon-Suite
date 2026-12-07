# ROCm numerics and timing evidence

Stack fingerprint:
`a17c80d0bd5d3bdc0fe6c08437d87485edc33eac4c9081b367dac810f2e8f8ac`.
GPU: AMD Radeon RX 5700 XT, `gfx1010:xnack-`; PyTorch
`2.11.0+rocm7.14.1`; HIP `7.14.60850`.

## Numerics

`rocm-determinism-probe.py` ran twice in fresh processes with seed
`20261207`, same synthetic tensors, 20 manual SGD steps, and deterministic
algorithms disabled. Both losses descended `1.2089871` → `0.7636376`.
Both parameter hashes matched:
`d2d74468b9dc686d847dcb9ae572c66c26c2ad1ad69f6e275b9c70d712bfcc72`.
This proves repeatability for this exact probe only, not global backend
determinism. Artifacts: `probes/rocm-determinism-1.json` and
`probes/rocm-determinism-2.json`.

fp32 smoke matmul max absolute error was `4.76837158203125e-06` against
the CPU reference (threshold `1e-4`). fp16 and bf16 autocast each completed
one finite-loss, nonzero-update step. This single-step evidence does not
qualify either reduced precision for production training; fp32 remains the
factory default pending stability and task-level accuracy evidence.

`womb_blocks.py` now records `stack_fingerprint_sha` in GPU run identities,
detached-launch records, block receipts, and checkpoints. Its resume path
refuses a missing or changed fingerprint, and detached execution refuses
stack drift between parent and child. CPU-only regression proof and the
full Womb suite result are in
`rocm-stack-identity-guard-2026-12-07.json`. Live ROCm checkpoint read-back
and bounded dispatch remain unverified; production training remains gated
by A5/A6.

## Performance and capacity

The 60-second 64×128 calibration repeat measured 95 steps / 60.921 s
(1.559 steps/s) against the earlier 245 steps / 60.375 s (4.058 steps/s),
a −61.57% change. The ≤10% repeat criterion failed. The repeat exited 0
with no device/driver error; concurrent CPU/GPU telemetry was not captured,
so the cause is undetermined. Receipt:
`probes/rocm-load-calibration-repeat-2026-12-07.json`.

No F0-scale timing or memory benchmark was run. No absolute throughput
threshold exists. F0–F3 capacity remains `UNKNOWN` for ROCm pending
measured peak memory at stated batch and sequence shapes. No stability
gate or production capacity permission follows from the tiny probes.

Probe artifact hashes:

| File | SHA-256 |
| --- | --- |
| `probes/rocm_smoke.py` | `e9e5ccb1805b08860a493cf95a1333a3f2ca1cf72278bc5e3daf293859d5cb06` |
| `probes/rocm_dtype_probe.py` | `0ca6353b7f6e0c1c84bc7092f0fd65c8203e6931007c30a19b510010ba8c8955` |
| `evidence/rocm-determinism-probe.py` | `cca8e021df4a7b3a158b1a481cf4679dfc181bff5294e7b627f6e15d0b0868e3` |
| `probes/rocm-factor-op-coverage.json` | `8c20016750c00dc9867b901fba6910dcc5467f160ae5fc056a4572804ba94a88` |
| `probes/rocm-fp16.json` | `0666c503dcd0c49fe3357c8af8d73e5ff286b2a5582b5acdbc45976bcebee112` |
| `probes/rocm-bf16.json` | `33efd11fdafbca57206d36310e5304864b95c5a9e77ad35af584402cdec70a19` |
| `probes/rocm-determinism-1.json` | `ae59e498511e5b9ed02e189de4e22044fd4c8f445f0cc408e22b5c0f916b3fc0` |
| `probes/rocm-determinism-2.json` | `ae59e498511e5b9ed02e189de4e22044fd4c8f445f0cc408e22b5c0f916b3fc0` |
