# ROCm operator and method classification

Host: `DESKTOP-D5EBT8P`, Windows 11 build 26200. Stack fingerprint:
`a17c80d0bd5d3bdc0fe6c08437d87485edc33eac4c9081b367dac810f2e8f8ac`.
The RX 5700 XT is asserted by exact name before each GPU probe. Each probe
ran in a fresh process, bounded at 30 seconds, followed by a live
`rocm_stack()` fingerprint and device health check. No hang or reset occurred.

| Operator or method | Tested shape / dtype | Class | Result and limit |
| --- | --- | --- | --- |
| Matmul | 64×64 fp32; CPU reference | PROVEN-SAFE | max abs error `4.76837158203125e-06`; smoke repeated twice |
| Manual SGD training step | 4×16 → 8 fp32 | PROVEN-SAFE | finite loss, nonzero update; synthetic only |
| Womb low-rank factor path | tiny one-block fixture, rank 2 fp32 | PROVEN-SAFE | identity output preserved, B updated, all 15 base tensors frozen, restore exact |
| fp16 autocast | Linear(32,16), batch 4 | PROVEN-SAFE | finite loss, nonzero update; single-step shape only |
| bf16 autocast | Linear(32,16), batch 4 | PROVEN-SAFE | finite loss, nonzero update; single-step shape only; not yet permitted for factory training pending numerics policy review |
| PEFT/LoRA | Not installed | UNPROVEN | `peft` absent from active Python environment; no import or GPU probe |
| HF Trainer | Not installed | UNPROVEN | `transformers` absent; no import or GPU probe |
| Gradient checkpointing | Not evaluated | UNPROVEN | no probe run |
| 8-bit optimizer | Not installed | UNPROVEN | `bitsandbytes` absent; no import or GPU probe |
| Unsloth | Not installed | UNPROVEN | `unsloth` absent; no import or GPU probe |

The historical DirectML classifications do not transfer. `PROVEN-SAFE`
applies only to the exact tested shape and dtype. It does not qualify model
capacity, stability duration, or production dispatch.

Evidence artifacts: `evidence/probes/rocm_smoke.py`,
`rocm-smoke-run1.json`, `rocm-smoke-run2.json`,
`rocm-factor-op-coverage.json`, `rocm_dtype_probe.py`, `rocm-fp16.json`,
and `rocm-bf16.json`. Artifact SHA-256 values are recorded in the companion
numerics report and git tree.

Repeat check: fresh-process smoke and low-rank probes both pass. The
two smoke summaries match exactly. No KNOWN-BAD operator was observed;
unsupported or absent methods remain UNPROVEN.
