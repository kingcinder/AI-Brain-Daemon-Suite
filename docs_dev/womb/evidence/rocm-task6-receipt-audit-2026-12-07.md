# Task 6 receipt-only timing and capacity audit

**Audit date:** 2026-12-07. This is a static calculation from committed receipts. It runs no GPU workload and grants no dispatch permission.

## Existing timing receipts

| Receipt | Shape | Steps | Observed seconds | Derived steps/s | Peak allocated / reserved | Meaning |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `probes/rocm-load-calibration.json` | 32 × 128 | 487 | 60.140 | 8.098 | 2,252,467,712 / 2,768,240,640 bytes | 60-second synthetic load calibration; 6-layer, d_model 256 model. |
| `probes/rocm-load-calibration-64x128.json` | 64 × 128 | 245 | 60.375 | 4.058 | 4,335,726,080 / 5,458,886,656 bytes | Same calibration family and model shape, larger batch. |
| `rocm-s3-s4-combined-result-2026-12-07.json` | 64 × 128 | 29,192 | 7,200.234 | 4.054 | Not recorded in this result | Stability workload, same batch/sequence; receipt reports per-step sync and 479 stable held-out probes. |

Arithmetic: `steps ÷ observed_seconds`. The 64×128 calibration and two-hour stability rates differ by about 0.10%: `abs(245/60.375 - 29192/7200.234) / (29192/7200.234) × 100`. This is descriptive agreement, not the plan's ≤10% repeat acceptance: neither receipt declares itself the fresh-process repeat of the other, and the 7,200-second run is the S3 stability workload, not a repeat of the bounded 60-second calibration. Therefore Task 6's repeat condition remains **UNVERIFIED**. No additional run is requested or implied.

## Recalibration limits

- The 32×128 and 64×128 receipts report a 6-layer, `d_model=256`, `d_ff=896`, vocab 32,768 synthetic model and per-run memory. They do not establish peak memory for an evaluated F0 checkpoint or for F1–F3.
- The 64×128 calibration gives `60.375 ÷ 245 = 0.24643 s/step` for that exact synthetic profile. The S3 workload gives `7200.234 ÷ 29192 = 0.24664 s/step`. These figures are not generalized to different model, optimizer, batch, sequence, precision, or software fingerprint.
- No `MEASURED-FIT`, `ESTIMATED-FIT`, or `DOES-NOT-FIT` capacity verdict is supported for model/method pairs. Method status comes from `rocm-operator-classification.md`; capacity for each pair stays **UNKNOWN**.

| Method \\ model | F0 (~12.7M) | F1 (~30M) | F2 (~65M) | F3 (~125M) |
| --- | --- | --- | --- | --- |
| Full fine-tune | UNPROVEN / UNKNOWN | UNPROVEN / UNKNOWN | UNPROVEN / UNKNOWN | UNPROVEN / UNKNOWN |
| LoRA / PEFT | UNPROVEN / UNKNOWN | UNPROVEN / UNKNOWN | UNPROVEN / UNKNOWN | UNPROVEN / UNKNOWN |
| HF Trainer loop | UNPROVEN / UNKNOWN | UNPROVEN / UNKNOWN | UNPROVEN / UNKNOWN | UNPROVEN / UNKNOWN |
| Manual loop | PROVEN-SAFE only at the tiny tested step; F0 fit UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |

The classification label describes only the tested operation/shape. It does not change capacity status.

## Time limits and deadlines

The repository scan found no DirectML-derived operational timeout, schedule estimate, or throughput threshold carried into the active ROCm envelope. `womb_blocks.py` enforces the versioned stability registry's block caps; these are gate ceilings, not timing forecasts. The ROCm envelope currently cites 300 s after S1, 900 s after S2, and 1,800 s after S3. They remain qualification ceilings and are not recalibrated from these calibration rates. Watchdogs remain prohibited. The 600 GPU-minute growth-attempt budget is a policy cap, not a performance estimate; it remains unchanged.

## Evidence hashes

The JSON receipt byte hashes are recorded by Git at the audited revision. Current paths: `docs_dev/womb/evidence/probes/rocm-load-calibration.json`, `docs_dev/womb/evidence/probes/rocm-load-calibration-64x128.json`, and `docs_dev/womb/evidence/rocm-s3-s4-combined-result-2026-12-07.json`. Stack fingerprint for all three: `a17c80d0bd5d3bdc0fe6c08437d87485edc33eac4c9081b367dac810f2e8f8ac`.
