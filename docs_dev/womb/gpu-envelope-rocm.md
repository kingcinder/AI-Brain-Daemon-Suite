# ROCm GPU envelope — operational stack

**Status:** ROCm is the stack of record. Live verification and S0–S4
stability standing passed on 2026-12-07 for the fingerprint and workload
profile below. The owner-approved S3/S4 equivalence uses one observed
two-hour S3 run; it does not claim eight observed hours and does not apply
to other fingerprints or workload profiles. Production dispatch remains
gated on A5/A6, measured task-specific capacity, and remaining B2–B5
closeout evidence.

## Stack identity

- Host: `DESKTOP-D5EBT8P`, Windows 11 Enterprise build 26200.
- Compute device: `AMD Radeon RX 5700 XT`, `gfx1010:xnack-`, `cuda:0`.
- Display device: NVIDIA Quadro K600; it does not appear in PyTorch's
  compute enumeration.
- Driver: `32.0.21045.29003`.
- PyTorch: `2.11.0+rocm7.14.1`; HIP runtime `7.14.60850`; HIP SDK
  packages `7.14.1`.
- Python: `C:\Program Files\Python312\python.exe`.
- gfx1010 exposure: installed `rocm-sdk-device-gfx1010==7.14.1` and
  `amd-torch-device-gfx1010==2.11.0+rocm7.14.1` packages.
- Fingerprint:
  `a17c80d0bd5d3bdc0fe6c08437d87485edc33eac4c9081b367dac810f2e8f8ac`.

Every dispatch calls `womb_stability.rocm_stack()`, which validates the
recorded host, named device, architecture, driver, PyTorch and HIP values.
The smoke probe must also pass before a larger workload. Any fingerprint
mismatch refuses dispatch. Do not select devices by numeric index alone.

## Method and dtype policy

The exact tested fp32 matrix, tiny manual step, and rank-2 low-rank fixture
are PROVEN-SAFE only at their recorded shapes. fp16 and bf16 autocast
single-step probes passed, but neither is production-authorized until
stability and task-accuracy evidence supports a dtype change. Use fp32 for
qualification. PEFT/LoRA, HF Trainer, gradient checkpointing, 8-bit
optimizers, and Unsloth remain UNPROVEN. The active path is the manual
PyTorch loop.

No numeric value or qualification transfers from DirectML. GPU run
identities, detached-launch receipts, block receipts, and checkpoints
carry `stack_fingerprint_sha`. Resume refuses missing or changed identity;
the detached child compares its live fingerprint to its parent's value
before training preflight. CPU-only regression evidence: `evidence/rocm-stack-identity-guard-2026-12-07.json`.
Pinned-stack checkpoint read-back and bounded live dispatch remain
unverified. Production training remains gated by A5/A6.

## Stability ladder and dispatch ceilings

| Gate | ROCm evidence | Current effect |
| --- | --- | --- |
| S0 | 90 s F0-shaped synthetic manual loop; 3,863 steps; loss descended; no reset | Passed; fixture/op probes allowed |
| S1 | 600 s F0-shaped synthetic manual loop; 26,250 steps; loss descended; no reset | Passed; maximum training block 300 s |
| S2 | 1,800 s same checks | Passed; maximum training block 900 s |
| S3 | 7,200 s same checks plus stable held-out probes | Passed in 7,200.234 s at batch 64 × sequence 128; 29,192 steps, 479 stable probes, per-step sync; maximum training block 1,800 s |
| S4 | 28,800 s same checks plus stable held-out probes | Standing passed through the pinned owner equivalence from the same two-hour S3 receipt; no separate eight-hour run was performed |

The S3/S4 result is bound to the recorded synthetic configuration and stack.
The exact S3 receipt is `evidence/rocm-stability/1796648285881559900-6cc87a69.stability.json`; the combined owner authorization and result are
`evidence/rocm-s3-s4-combined-owner-authorization-2026-12-07.json` and
`evidence/rocm-s3-s4-combined-result-2026-12-07.json`. The prior OpenCL S0
and DirectML S1 are historical and earn no ROCm credit.
For F1–F3, capacity is UNKNOWN until measured at stated shapes and memory
use. A stability pass cannot override A5/A6, tier, founder, or dispatch gates.

## Stop and fallback rules

TDR, driver timeout, device removal/reset, hang, nonfinite loss, non-
descending loss, wrong device, or a post-run health/fingerprint failure
stops the ladder. Record the exact error and preserve receipts. Do not retry
until the cause is reviewed. DirectML exists only as the archived fallback
in `gpu-envelope-directml-archived.md`; invocation requires Atlas's or
Dither's explicit instruction. No watchdog, restart wrapper, or automatic
fallback is allowed.

## Evidence

Live stack: `evidence/rocm-stack-verification.md` and
`evidence/rocm-stack-fingerprint.json`. Operator classification:
`evidence/rocm-operator-classification.md`. Numerics and probe hashes:
`evidence/rocm-numerics-and-timing.md`. Ordered S0/S1 receipts:
`evidence/rocm-stability/` (S0–S3); owner-authorized S4 standing is recorded
in `evidence/rocm-s3-s4-combined-result-2026-12-07.json`.
