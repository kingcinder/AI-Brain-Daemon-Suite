# DirectML-era rule inventory

**Audit date:** 2026-12-07
**Repository revision audited:** `843c617fbe54cde8946b26ce4d3823007d48137b` (main).
**Purpose:** bounded inventory for ROCm reconfiguration Tasks 2, 3, and 7. This inventory distinguishes operational rules from archived facts, historical build records, and compatibility code.

## Search scope and method

Searched `docs_dev/womb/` and `skills/womb-memory/` in the repository, including source, tests, plans, and evidence; excluded the historical `backups/` subtree from the primary current-rule pass, then checked it separately for legacy rule copies. Searched `C:\Users\cody\womb\` directly. That workspace exists, but is not a Git checkout; its venvs, probe outputs, and installation scripts are machine-local historical evidence, not versioned operational rules. Excluded `dml-venv`, `toolchain-venv`, `trainer-out`, `carve-m6`, `rocm-probe*`, `hip`, `scratch`, encoded `.b64`, logs, and binary outputs from text-source search to avoid dependency/generated-file noise.

Primary spellings: `torch_directml`, `torch-directml`, `DirectML`, `device(1)`, `ROCm`, `no ROCm`, manual loop, PEFT, HF Trainer/Trainer prohibition, GPU qualification, timeout, throughput, watchdog. Independent variant pass: lowercase `directml`, `dml`, `DML`, device index literals, and stack/backend strings in source and test files. The variant pass added one previously unlisted active-path compatibility surface: `womb_mode.py` and its tests carry a generic `directml` mode label; they encode gate-state semantics, not a device dispatch rule. It also exposed the DirectML-era T4 design note and the dated toolchain report as stale if read without their historical labels.

The owner-supplied December 5 finish-out prompt was checked at `C:\Users\cody\Downloads\finish-out-codex-prompt-2026-12-05.md`; it is accessible on this host. Its Phase 3 is superseded by the ROCm reconfiguration plan. Search results below record the stack-sensitive rules that affect current policy; routine explanatory mentions in unrelated evidence are not each separate mandates.

## Inventory

| Surface and location | Existing statement or behavior | Classification | Required disposition / evidence |
| --- | --- | --- | --- |
| `docs_dev/womb/toolchain/toolchain-install.md:1,9,32-69` | DirectML called best working path; device 1 and paired `dml-venv`; manual loop preferred; PEFT suspension, Trainer CPU-only, Unsloth CPU-only; ROCm excluded by then-current instruction. | Dated 2026-12-02 machine report; now superseded, still useful historical evidence. | Exact pre-banner source is retained in archive. A historical/superseded banner now precedes its dated body; do not treat its “best path” or “No ROCm” statements as current policy. |
| `docs_dev/womb/llm-factory-plan.md:526-660` | ROCm stability ladder, fingerprint gate, synthetic input dispatch, manual PyTorch loop; DirectML retained as manually selected fallback; no-watchdog and failure rules. | Current operational policy, with completion/evidence state in `gpu-envelope-rocm.md` and current S3/S4 receipt. | Keep ROCm-first. Ensure B2 standing, explicit owner-approved equivalence, and A5/A6 dispatch gates match current receipts. |
| `docs_dev/womb/llm-factory-plan.md:1318-1355` | T4/T5 historical acceptance text still names DirectML-era implementation and prohibits using it as fallback absent Juno/Dither instruction. | Historical acceptance scope plus still-valid invocation constraint; not production dispatch authorization. | Preserve historical T1–T21 meaning. Cross-reference the frozen archive and fallback decision so this does not read as live DirectML priority. |
| `docs_dev/womb/llm-factory-plan.md:1751-1765` | Legacy MICRO_SLEEP recipe states Task 7 “must rewrite” device/method/dtype/capacity before ROCm use. | Stale procedural instruction; Task 7 has already produced the ROCm envelope. | Replace with a non-operative historical note pointing to current envelope, archive, and explicit fallback decision. Never dispatch on the historical recipe alone. |
| `docs_dev/womb/foundation-architecture.md:87-98` | F0–F3 envelope estimates explicitly labeled pre-ROCm design estimates, with ROCm limits unproven. | Current conservative capacity statement. | Preserve `UNKNOWN` capacity and no-fit claims until task-specific measurement; see receipt-only timing audit. |
| `docs_dev/womb/gpu-envelope-directml-archived.md` | Historical DirectML identity, S1, method/failure policy and dispatch notes. Earlier version was a curated summary. | Frozen fallback lane, but old version lacked reconstruction detail and byte-faithful source. | Replaced by byte-preserved pre-switch plan sections and the complete dated toolchain record. Hashes are in archive footer. |
| `docs_dev/womb/gpu-envelope-rocm.md` | Current stack identity, tested operator allowlist, dtype restrictions, fingerprint check, S0–S4 standing and fallback condition. | Current operational envelope. | Keep as source of ROCm authority; historical numbers do not transfer. |
| `skills/womb-memory/scripts/womb_stability.py:53-94,320-326` | `directml_stack()` checks host/device identity, pinned DML version/venv, and mode selection; `rocm_stack()` is default for stability CLI. | Compatibility/fallback implementation. | Preserve only behind explicit caller-selected DirectML and operator instruction. Do not change default from ROCm. DirectML qualification remains stack-specific. |
| `skills/womb-memory/scripts/womb_blocks.py:56-68,122-146,217,245,370-446,537,584-610` | Run identities, mode choices, preflight and block dispatch support ROCm and DirectML; CPU degraded mode explicitly refuses DirectML. | Compatibility path; implementation itself does not supply owner authorization. | Keep ROCm default. Manual DirectML selection requires the separate fallback decision and owner instruction; no automatic selection. |
| `skills/womb-memory/tests/test_womb_stability_identity.py:22-30` | Unit tests retain historical DirectML host identity matching. | Historical compatibility regression coverage. | Retain as parser/identity compatibility test; it does not certify the stack or authorize dispatch. |
| `skills/womb-memory/tests/test_womb_blocks.py` | Tests stack identity for ROCm and the supported backend interface. | Current behavior regression tests. | Keep fingerprint refusal coverage; add no DirectML dispatch claim. |
| `skills/womb-memory/tests/test_womb_contact.py:113,123` and `skills/womb-memory/scripts/womb_mode.py` | Gate-state fixture and mode decision use the string `directml`. | Gate ledger compatibility semantics, not GPU selection. | Preserve schema compatibility; do not interpret a recorded label as active stack status. |
| `skills/womb-memory/scripts/gpu-stability-check.sh` | Calls the old OpenCL `gpu_stress.py` via codypc-exec; its comments and guard identify the 2026-12-01 OpenCL-era procedure, not the current ROCm fingerprinted S0–S4 runner. | **Unresolved Task 7 integration gap.** The ROCm envelope and actual S0–S4 receipts exist, but this canonical birth preflight script has not been converted. | Update the existing caller path to enforce the ROCm identity/failure checks, preserve its exit contract, and test without starting a GPU workload; do not treat OpenCL output as ROCm evidence. |
| `C:\Users\cody\womb\verify*.py`, `train-dml.py`, `train-retry.py`, `install-dml.ps1`, `install-toolchain.ps1`, `runner.ps1`, `ort-test.py`, associated `.out`/`.log` files | Machine-local DirectML checks/install/training records and old pip ROCm probe. | Unversioned historical evidence and scripts, not current repo execution path. | Do not sweep into active policy or run. Summary and recoverable detail are preserved by archive and Dec 2 report. |
| `docs_dev/womb/backups/task-realspike/*` and historical task backup directories | Older stability scripts and DirectML/OpenCL assumptions. | Superseded snapshots. | Keep under backup/history; do not modify as canonical runner. |

## Search reconciliation

The primary pass found the dated toolchain report, DirectML compatibility code/tests, pre-ROCm acceptance notes, archived plan references, and current ROCm policy. The independent variant pass added the generic gate-mode fixture, obsolete “Task 7 must rewrite” instruction, and the still-OpenCL canonical preflight script. Generated environments and encoded probe payloads were excluded because they are not policy sources. `docs_dev/womb/backups/task-realspike/gpu-stability-check.sh` remains a historical backup; `skills/womb-memory/scripts/gpu-stability-check.sh` is the live caller and its OpenCL implementation is an unresolved Task 7 code gap.

## Governing sources

- `docs_dev/womb/rocm-womb-rules-reconfiguration-plan.md` Tasks 2–9.
- `docs_dev/womb/gpu-envelope-rocm.md` and `docs_dev/womb/evidence/rocm-stack-verification.md`.
- `docs_dev/womb/evidence/rocm-operator-classification.md`.
- `docs_dev/womb/evidence/rocm-numerics-and-timing.md`.
- `docs_dev/womb/gpu-envelope-directml-archived.md`.
- `docs_dev/womb/evidence/rocm-fallback-decision.md`.
