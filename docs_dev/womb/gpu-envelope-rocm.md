# ROCm GPU envelope — operational stack

**Status:** ROCm is the stack of record. Live verification, S0, and S1
passed on 2026-12-07. S2–S4 remain unearned. Production dispatch remains
gated on A5/A6, measured task-specific capacity, and the required ordered
stability rung.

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

No numeric value or qualification transfers from DirectML. No run or
checkpoint may cross stack identity. The current checkpoint format does
not enforce a `stack_fingerprint_sha`; production training and resume
remain refused until that guard is implemented and verified.

## Stability ladder and dispatch ceilings

| Gate | ROCm evidence | Current effect |
| --- | --- | --- |
| S0 | 90 s F0-shaped synthetic manual loop; 3,863 steps; loss descended; no reset | Passed; fixture/op probes allowed |
| S1 | 600 s F0-shaped synthetic manual loop; 26,250 steps; loss descended; no reset | Passed; maximum training block 300 s |
| S2 | 1,800 s same checks | Pending; after pass max block 900 s |
| S3 | 7,200 s same checks plus stable held-out probes | Pending; after pass max block 1,800 s |
| S4 | 28,800 s same checks plus stable held-out probes | Pending; after pass max block 1,800 s |

These receipts qualify only the recorded synthetic configuration and stack.
The prior OpenCL S0 and DirectML S1 are historical and earn no ROCm credit.
For F1–F3, capacity is UNKNOWN until measured at stated shapes and memory
use. A stability pass cannot override A5/A6, tier, founder, or dispatch gates.

## Stop and fallback rules

TDR, driver timeout, device removal/reset, hang, nonfinite loss, non-
descending loss, wrong device, or a post-run health/fingerprint failure
stops the ladder. Record the exact error and preserve receipts. Do not retry
until the cause is reviewed. DirectML exists only as the archived fallback
in `gpu-envelope-directml-archived.md`; invocation requires Juno's or
Dither's explicit instruction. No watchdog, restart wrapper, or automatic
fallback is allowed.

## Evidence

Live stack: `evidence/rocm-stack-verification.md` and
`evidence/rocm-stack-fingerprint.json`. Operator classification:
`evidence/rocm-operator-classification.md`. Numerics and probe hashes:
`evidence/rocm-numerics-and-timing.md`. Ordered S0/S1 receipts:
`evidence/rocm-stability/`.
