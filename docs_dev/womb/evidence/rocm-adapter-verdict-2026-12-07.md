# ROCm manual-loop adapter verdict — 2026-12-07

## Verdict

**PASS for the exact pinned ROCm stack and tested manual PyTorch loop.** This closes the hardware-adapter verdict for the current RX 5700 XT profile. It does not qualify untested adapters, model shapes, data, or production dispatch.

## Evidence

- B1 operator classification records the RX 5700 XT as PROVEN-SAFE for the tested fp32 matmul, small manual SGD step, and low-rank manual-loop fixture. PEFT, HF Trainer, gradient checkpointing, 8-bit optimizers, and Unsloth remain UNPROVEN: [ROCm operator classification](rocm-operator-classification.md).
- The owner-authorized real-device S3 manual-loop run passed for 7,200.234 seconds at batch 64 × sequence 128, with per-step synchronization, 29,192 steps, loss 210.4604 → 0.0329, 479 finite held-out probes, and zero recorded watchdog events: [combined S3/S4 result](rocm-s3-s4-combined-result-2026-12-07.json).
- Owner authorization grants S4 standing from that S3 run for the same fingerprint/profile only; no eight-hour observation is claimed.
- A 23:50Z read-only live check verified the pinned fingerprint and zero TDR/reset events: [live identity recheck](rocm-live-identity-recheck-2026-12-07.json).

## Limits and remaining gates

- Verdict covers the tested manual-loop adapter only. Exact-shape/dtype limits in the operator table remain binding.
- F0–F3 capacity is unknown; the Task 6 repeat failed its reproducibility criterion and its cause remains undetermined.
- B5 still needs pinned-stack checkpoint read-back, live killed-process detection, explicit resume proof, and bounded live dispatch.
- A5/A6 still gate official GPU qualification and production dispatch. This verdict creates no eligible data, evaluated checkpoint, organ score, freeze, or dispatch authorization.
