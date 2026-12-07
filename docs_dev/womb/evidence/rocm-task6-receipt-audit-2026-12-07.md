# Task 6 receipt-only timing and capacity audit

**Audit date:** 2026-12-07. This is a static calculation from committed receipts. It runs no GPU workload and grants no dispatch permission.

## Existing timing receipts

| Receipt | Shape | Steps | Observed seconds | Derived steps/s | Peak allocated / reserved | Meaning |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `probes/rocm-load-calibration.json` | 32 × 128 | 487 | 60.140 | 8.098 | 2,252,467,712 / 2,768,240,640 bytes | 60-second synthetic load calibration; 6-layer, d_model 256 model. |
| `probes/rocm-load-calibration-64x128.json` | 64 × 128 | 245 | 60.375 | 4.058 | 4,335,726,080 / 5,458,886,656 bytes | Same calibration family and model shape, larger batch. |
| `probes/rocm-load-calibration-repeat-2026-12-07.json` | 64 × 128 | 95 | 60.921 | 1.559 | 4,335,726,080 / 5,458,886,656 bytes | Fresh process; same pinned fingerprint and shape. Repeat failed reproducibility by 61.57%. |
| `rocm-s3-s4-combined-result-2026-12-07.json` | 64 × 128 | 29,192 | 7,200.234 | 4.054 | Not recorded in this result | Stability workload, same batch/sequence; receipt reports per-step sync and 479 stable held-out probes. |

Arithmetic: `steps ÷ observed_seconds`. The explicit fresh-process 64×128 repeat measured 1.559 steps/s versus 4.058 steps/s in the baseline, a −61.57% change; Task 6's ≤10% reproducibility condition **FAILED**. The S3 rate is 4.054 steps/s, but the 7,200-second qualification workload is not substituted for the repeat because it did not declare the calibration procedure as its measurement. The repeat process exited 0 and reported no driver/device error. No crash occurred.

The repeat receipt did not collect concurrent CPU or GPU-clock telemetry. A background Python worker was visible after the run, but no before/during sample proves it caused the slowdown. Cause remains **UNDETERMINED**. Do not cite the calibration as reproducible or infer capacity from the timing. No further benchmark is included here.

## Recalibration limits

- The 32×128 and 64×128 receipts report a 6-layer, `d_model=256`, `d_ff=896`, vocab 32,768 synthetic model and per-run memory. They do not establish peak memory for an evaluated F0 checkpoint or for F1–F3.
- The baseline 64×128 calibration gives `60.375 ÷ 245 = 0.24643 s/step`; the failed repeat gives `60.921 ÷ 95 = 0.64127 s/step`. The separate S3 workload gives `7200.234 ÷ 29192 = 0.24664 s/step`. None is generalized to different model, optimizer, batch, sequence, precision, or software fingerprint.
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

| Artifact | SHA-256 |
| --- | --- |
| `probes/rocm-load-calibration.py` | `3ac2854e0bc0907047c9cc307c4fa0d22ff25d1b4c95550628f6f51461ba2551` |
| `probes/rocm-load-calibration-64x128.json` baseline | `61bfcc70ae8091cbd96a9994fa68021a556b0e88bca326cb97088c68c6f0c61f` |
| `probes/rocm-load-calibration-repeat-2026-12-07.json` | `0b828ef94cdbce78795c13bc3d0d269440c164c4429a1e08aeedb4b23d0131dc` |
| `rocm-s3-s4-combined-result-2026-12-07.json` | `a8897e331e510e7c618514ea8fefca713a5d54c6512b0f9c621c6fc7f9f577d` |

Stack fingerprint for the calibration and S3 receipts: `a17c80d0bd5d3bdc0fe6c08437d87485edc33eac4c9081b367dac810f2e8f8ac`.
