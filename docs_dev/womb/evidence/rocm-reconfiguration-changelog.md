# ROCm reconfiguration change log

**Status snapshot:** 2026-12-07. Evidence paths are repository-relative. Hashes are SHA-256 unless explicitly labeled Git blob ID. This log does not authorize production dispatch.

## Changed rules: old to current

| ID | Former rule | Current rule | Evidence |
| --- | --- | --- | --- |
| R1 — stack of record | DirectML was the best working GPU path; ROCm was excluded. | ROCm is the operational stack. DirectML stays archived as an explicitly invoked fallback. | `evidence/rocm-stack-verification.md`, SHA-256 `93fd0ea2c71955c2872063369968c5a593329d05d1541304270af06aa11b4a64`; `evidence/rocm-stack-fingerprint.json`, SHA-256 `74b8e5840d6be8d124e09c7c1e1d2d4baaea148f3095f90ff1dc1f22533ae6db`; current envelope `../gpu-envelope-rocm.md`. |
| R2 — identity and drift | Device index / DirectML environment identified the GPU. | Every ROCm dispatch asserts exact device name and compares live fingerprint; mismatches refuse. Stack identity binds run, detached launch, block receipt, checkpoint, and resume. | Stack fingerprint SHA `a17c80d0bd5d3bdc0fe6c08437d87485edc33eac4c9081b367dac810f2e8f8ac`; guard source SHA `621210357072073393836805cb5bb4e37a1664726ec028728fb112c5fc1ba771` and regression-test SHA `99a8ba6bce0a65a25c69026e2ee3321f1b24673ae2806bb5cd84b36ad6550679` are recorded in `rocm-stack-identity-guard-2026-12-07.json`; smoke summary SHA `6c8ce9fa547073733546878fd6d55de69fdd94f2f452401f3e1ff09414ceda15`. |
| R3 — operators and methods | DirectML success/failure findings constrained training: manual loop worked, PEFT backward suspended, Trainer stayed CPU. | ROCm verdicts apply only to tested shapes. Tiny manual step, matmul, low-rank fixture, fp16 and bf16 single-step are PROVEN-SAFE at their test shapes; PEFT/Trainer/checkpointing/8-bit optimizer/Unsloth remain UNPROVEN. | `evidence/rocm-operator-classification.md`, SHA-256 `5340fe081adec4a7203a04308fa558f41d97e6d272010e6a43e5f2d6235bb44d`; probe hashes are listed in `evidence/rocm-numerics-and-timing.md`. |
| R4 — dtype and numerical claims | DirectML values and assumptions could inform same-machine training. | No cross-stack transfer. fp32 is qualification default. fp16/bf16 single-step success does not authorize production dtype. Determinism claim is limited to the exact repeated 20-step probe. | `evidence/rocm-numerics-and-timing.md`; determinism output SHA-256 `ae59e498511e5b9ed02e189de4e22044fd4c8f445f0cc408e22b5c0f916b3fc0`; dtype output hashes are recorded in that report. |
| R5 — stability gates and dispatch ceilings | DirectML S1 and prior OpenCL S0 informed the old ladder. | ROCm runs its own S0–S4 evidence. Owner-authorized two-hour S3 closes S4 standing only for the recorded fingerprint/profile; the evidence does not claim eight observed hours. Block ceilings remain gate-derived. | S3 receipt SHA-256 `15e70a622af184e0dba74f659d4f063c8cc9eba44109df612e09de0a9e0bbcf1`; combined result `evidence/rocm-s3-s4-combined-result-2026-12-07.json`; authorization SHA-256 `13d0d13a4f43f6a0ceb6fb9f0d9a1b2e649a1a8bbbcf5e42766707e2e25a70cb`. |
| R6 — throughput, timing, capacity | Historical DirectML speed / fit expectations could be read as machine-wide. | Rates and VRAM are profile-specific; no absolute throughput gate. Existing calibration math is reconciled, but the required fresh-process ≤10% repeat is unverified. F0–F3 capacity remains UNKNOWN and production dispatch remains separately gated. | `evidence/rocm-task6-receipt-audit-2026-12-07.md`; input JSON paths and exact formulas are listed there. |
| R7 — fallback | DirectML could be treated as an alternate operational backend. | Frozen DirectML archive is used only after ROCm qualification fails or stack is lost, and only with Juno or Dither's explicit instruction; no silent or automatic fallback. | `gpu-envelope-directml-archived.md`, concatenated payload SHA-256 `65ab6c331e510e5d6dac979e60fea2bb584938d93485fa40d8177b830dd1ffc3`; `evidence/rocm-fallback-decision.md`. |
| R8 — historical text and sequencing | A dated toolchain report called DirectML the best path, the MICRO_SLEEP note said Task 7 still had to rewrite ROCm rules, and the current stability preflight was described by old OpenCL-era evidence. | The dated report is now visibly historical; the current ROCm envelope supersedes the stale MICRO_SLEEP sentence; the owner-authorized S3/S4 run is recorded without waiving remaining Task 2–9 work. The canonical `gpu-stability-check.sh` remains an OpenCL-era implementation and is still open under Task 7. | `docs_dev/womb/toolchain/toolchain-install.md`; `docs_dev/womb/llm-factory-plan.md`; `docs_dev/womb/evidence/directml-rule-inventory.md`; this open item must not be represented as closed. |

## Deliberately unchanged

| Rule or boundary | Why unchanged |
| --- | --- |
| Production tokenizer pin (`848196f8…`) | Reconfiguration did not authorize tokenizer retraining or repinning. |
| Corpus tier law and D3 ruling | Data authority is independent of the compute backend. ROCm does not promote candidate or quarantined rows. |
| A5 organ measurement, A6 freeze, founding and birth gates | GPU standing is only one prerequisite. No score or certificate was fabricated by this change. |
| D-1 veto-only second reader | Reserved governance decision; no stack evidence changes its authority. |
| LLM-serving moratorium | ROCm installation and qualification do not reopen serving or authorize Ollama/llama-server. |
| No watchdog, restart wrapper, or automatic fallback | Existing safety constraint remains binding. |
| B2 workload/profile scope | S3/S4 equivalence covers only the receipt's fingerprint and shape; production capacity and other profiles remain gated. |
| Courtroom-genie / Unsloth toolchain | ROCm raises an integration question. It remains open for separate decision; no import, training, or compatibility claim is added. |
| DirectML-era T1–T21 historical receipts | Preserve old result and task provenance. No old pass is transferred to ROCm. |

## Adversarial citation sample

Sampling seed: `20261207`. Method: Python `random.Random(20261207).sample` without replacement from ordered IDs `R1` through `R8`. Selected order: **R3, R7, R1, R2, R5**.

| Sample | Check | Verdict |
| --- | --- | --- |
| R3 | Operator table labels each method by tested shape and leaves unavailable/unprobed integrations UNPROVEN. | Supported. |
| R7 | Archive identifies itself as fallback, contains preserved DirectML history, and the fallback decision requires explicit instruction. | Supported; archive is historical configuration, not executable environment. |
| R1 | Stack verification records live two-process smoke; current ROCm envelope names ROCm as stack of record and DirectML as archive. | Supported. |
| R2 | Stack verification names the RX 5700 XT, driver/HIP/PyTorch versions and fingerprint. The CPU-only identity guard records fingerprint checks for run/resume and explicitly says live dispatch remains unverified. | Supported within those limits. |
| R5 | Combined result is a passed 7,200.234-second S3 with 29,192 steps and 479 probes; owner record explicitly says two-hour run, not eight observed hours. | Supported; equivalence is scoped to fingerprint/profile. |

The sampling is repeatable with the documented seed and ordered population. The citations were checked against the referenced records on 2026-12-07. This documentation audit did not run GPU work.

## Closeout state

Tasks 2–5 and 8–9 have documentary artifacts. Task 6's receipt-only calculations are documented; its fresh-process repeat remains **UNVERIFIED**, and method/model capacity remains **UNKNOWN**. Task 7 is **PARTIAL**: the ROCm envelope and policy sweep exist, but the canonical `gpu-stability-check.sh` still runs the old OpenCL stress and needs CPU-safe integration work plus regression proof. Task 9's five-rule citation sample is complete. No additional GPU run is authorized or required for this documentary closeout. Project-level A5/A6 measurements, remaining B3–B5 evidence, and production qualification remain separate open gates where the current checkpoint records them.
