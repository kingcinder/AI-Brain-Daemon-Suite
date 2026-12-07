# Womb toolchain install — codypc (Ghost Spectre Windows) — 2026-12-02

> **Historical snapshot; superseded for operations.** This report records the DirectML-era environment and findings as of 2026-12-02. ROCm is now the stack of record. The DirectML details below are archived evidence only and do not authorize dispatch. See `../gpu-envelope-rocm.md` and `../evidence/rocm-fallback-decision.md`.

Machine (identity-guarded on every connection): **DESKTOP-B6NEHFT**, user **cody**, AMD Ryzen 7 3700X, Windows 11 Pro build 26200. GPUs: NVIDIA Quadro K600 (display) + AMD Radeon RX 5700 XT (compute, gfx1010). Access via `~/workspace/bin/codypc-exec`; PowerShell delivered as EncodedCommand / chunked base64 (route command-length limit), long jobs launched detached via WMI `Win32_Process.Create` (Start-Process children die with the exec session — learned live, first two launches died mid-pip-upgrade and the venv was recreated clean).

## Final device verdict

**Best working AMD GPU path on this box: DirectML (torch-directml), verified by checked compute on the RX 5700 XT itself.** ROCm is excluded by Dither's direct order ("No ROCm!"), not by failure — see §5 for what was and wasn't done there. Unsloth cannot use any device on this box (§4). The trainer that works on the winning device is **plain PyTorch (manual loop) on torch-directml**; HF Trainer does not target DirectML (§3).

## 1. Machine-level installs (winget channel, per Dither's order)

winget v1.29.380 present. Sources healthy: `msstore`, `winget`, `winget-font` all listed and responding.

| Item | Before | After | Action |
|---|---|---|---|
| RX 5700 XT driver | 32.0.21045.29003 (dated 2026-11-16, AMD Install Manager 26.20 on box) | unchanged | **No winget package exists to upgrade.** `winget search Adrenalin` → "No package found matching input criteria." The only AMD Software package in the winget source is `AMD.AMDSoftwareCloudEdition` 23.Q3 — the cloud/VM edition, wrong product for a physical card and older than the installed driver; NOT installed. Installed driver is current-era; no driver change made, **no reboot pending** (CBS_RebootPending=False, WU_RebootRequired=False at final check). |
| Git for Windows | 2.56.1 (Git.Git, winget) | unchanged | Already current; not in `winget upgrade` list. |
| Python | 3.12.10 (Python.Python.3.12, winget) | unchanged | Already current 3.12; not in upgrade list. |
| Python Launcher | 3.12.10 | **3.15.2** | The one in-scope item actually behind; `winget upgrade --id Python.Launcher` exit 0, hash verified by winget. Post-check: `py -0p` still resolves `C:\Program Files\Python312\python.exe`, `python --version` = 3.12.10. |

pip index from the venvs: works (every install below resolved from PyPI). No tooling repos were cloned.

## 2. Python environments (venvs on codypc)

System Python 3.12.10 + pip were already present; no conda. Two dedicated venvs created under `C:\Users\cody\womb\`:

### `toolchain-venv` (1.61 GB) — the Unsloth/CPU stack
- pip 26.3; **torch 2.14.1+cpu**, torchvision 0.29.2, **unsloth 2026.11.13** + unsloth_zoo 2026.11.13, transformers 5.17.0, trl 1.15.0, peft 0.22.0, bitsandbytes 0.50.2, triton-windows 3.9.0.post30, xformers 0.0.36, **huggingface_hub 1.33.0 — `hf` CLI verified working** (`hf --version` → 1.33.0).
- All pip steps exit 0. Install order note: torch-directml's installer downgraded torch to its paired 2.4.1 in this venv, then unsloth's resolver replaced torch with 2.14.1 — which is why torch-directml lives in its own venv (below) instead.

### `dml-venv` (1.28 GB + onnx/transformers additions) — the DirectML stack
- **torch 2.4.1+cpu + torch-directml 0.2.5.dev240914** (the paired versions — torch-directml DLL-fails against any other torch, proven in §3), torchvision 0.19.1, transformers 4.46.3, peft 0.13.2, accelerate 1.0.1, **onnxruntime-directml (onnxruntime 1.24.4)** + onnx 1.23.2.

## 3. Device evidence (all runs under live AMD driver 32.0.21045.29003)

**torch-directml enumeration:** `device_count = 2` → device 0: NVIDIA Quadro K600, **device 1: AMD Radeon RX 5700 XT**. All 5700 XT tests addressed device 1 explicitly (the default device is the K600 — display card, not used for compute tests beyond one initial 1024² default-device matmul before the enumeration was known).

**Checked matmul on the RX 5700 XT (run twice, incl. final verification):**
- 2048×2048 matmul: 0.18s (first run) / 0.07s (final run), **max_err_vs_cpu = 0.0005**; 100× loop 2.43s / 3.37s → `DML_5700XT_COMPUTE_OK`

**Real training step proof (manual PyTorch loop, 5700 XT):** MLP 64→128→10, Adam, 60 steps on-device: **loss 2.3147 → 0.0018** → `TRAIN_LOOP_OK`. Forward, backward, and optimizer all execute on the AMD GPU. One documented caveat: `aten::lerp.Scalar_out` (inside Adam) is not supported on the DML backend and falls back to CPU with a UserWarning — training still completes on-device.

**PEFT/LoRA on DirectML — FAILED, deterministically:** tiny BERT (2 layers, hidden 64) + LoRA (r=4, query/value), manual loop: backward() raises, both at batch 16×seq 32 and reduced batch 4×seq 16:
`RuntimeError: The GPU device instance has been suspended. Use GetDeviceRemovedReason to determine the appropriate action.`
The card recovered immediately after each suspension (post-crash matmul OK) — no wedge, no reboot needed. Verdict: transformer-backward through PEFT on this DirectML stack suspends the device; plain-torch training does not. PEFT-on-DirectML is therefore **not** proven training-capable for LLM fine-tuning on this box.

**HF Trainer on DirectML — does not target the device:** Trainer run on the tiny BERT: `Trainer args.device = cpu`, model on CPU before and after `train()`. HF Trainer/accelerate does not select the DirectML (privateuseone) device on its own. The working trainer on the winning path is a manual PyTorch loop (or any code that explicitly places model+tensors on `torch_directml.device(1)`).

**ONNX Runtime DirectML (inference-side proof):** onnxruntime 1.24.4, providers available `['DmlExecutionProvider', 'CPUExecutionProvider']`; session with `DmlExecutionProvider` (device_id 1 — same DXGI adapter order torch_directml reported: 0=K600, 1=5700 XT) in use; tiny MLP output **max_err_vs_cpu = 0.000000** → `ORT_DML_INFERENCE_OK`.

**torch-directml version-pairing proof (negative):** in toolchain-venv (torch 2.14.1), `import torch_directml` fails verbatim: `ImportError: DLL load failed while importing torch_directml_native: The specified procedure could not be found.` DirectML requires its paired torch 2.4.1 — the reason for the separate dml-venv.

## 4. Unsloth verdict

- `import unsloth` **works** in toolchain-venv (2026.11.13) and self-reports verbatim: *"Unsloth 2026.11.13: no GPU found, training on CPU (AMD64, 8 threads, bfloat16 = False). CPU training is much slower than GPU training; supported: text LoRA / full finetuning with SFTTrainer, and DPO / ORPO / KTO / CPO with TRL's trainers."* torch.cuda.is_available() = False.
- With the CPU fallback disabled (`UNSLOTH_DISABLE_CPU_FALLBACK=1`), import **hard-fails** verbatim:
  `NotImplementedError: Unsloth cannot find any torch accelerator? You need a GPU.` (from `unsloth_zoo/device_type.py`, `get_device_type()`)
- Unsloth does not recognize DirectML as an accelerator. On this box Unsloth = **CPU-only**, by its own device detection, proven both ways. Unsloth Studio was not installed (the pip package is the documented Windows path and is what the fine-tuning record names as the tool family; the Studio GUI adds nothing to device support).

## 5. ROCm — excluded by Dither's order (not by failure)

- Dither's order "No ROCm!" arrived mid-session and superseded the earlier push. **No ROCm or HIP component was ever installed.** Before the order, the only ROCm-directed actions were read-only pip index probes (`rocm6.3/6.4/7.0/7.1` → all `ERROR: No matching distribution found for torch` for win_amd64 — PyTorch ships no Windows ROCm wheels) and a partial **download** of the HIP SDK 7.2 installer (`AMD-Software-PRO-Edition-26.Q3-Win11-For-HIP.exe`, filename from AMD's own HIP SDK page). On the order, the download was stopped at **343,830,576 bytes** (of ~2 GB), the partial file deleted, and absence verified: no `C:\Program Files\AMD\ROCm`, no `amdhip64.dll`. The installer was never executed.
- For the record only: AMD's current HIP SDK support tables do not list the RX 5700 XT / gfx1010 at all (consumer RDNA1 absent; the nearest RDNA1 part, PRO W5500/gfx1012, is marked unsupported). This is documentation, not a tested failure — the path is closed by Dither's order regardless.

## 6. What this means for a Womb birth

- A birth CAN train on the RX 5700 XT today via **plain PyTorch on torch-directml (dml-venv)**, with checked compute and a proven training loop — but **not** via Unsloth (CPU-only here) and **not** via PEFT-transformer training on DirectML (device suspension, twice). The womb's birth-run/training scripts would need to target the manual-loop DirectML path, or accept Unsloth CPU training (real, working, slow: 8 threads).
- GPU *stability* under sustained training load is a separate gate (per llm_finetuning_ops): the earlier OpenCL stability check passed (~90 s full occupancy); the two PEFT device suspensions above are a DirectML-stack failure mode, recorded here, not a card wedge — the card passed every matmul/loop test before and after.
- Disk: C: free 157.3 GB at finish (was 102.9 GB at start; the increase is other campaigns' cleanup, not this install). Venvs consume ~2.9 GB total. No processes were killed except this session's own stopped HIP download; the concurrent Hype-Coin backfill processes were left untouched. No reboot performed or pending.
- Dataset provenance unchanged and unaffected by this install: wa-appellate-rhetorical-role-v1, 1,185 rows, tier `ai_adjudicated_candidate_not_human_gold`, validator was the authoring agent so accuracy is UNKNOWN (and per the parent stream, the resolved rows are currently not readable on codypc — corpus blocker stands separately).

## Artifacts on codypc (C:\Users\cody\womb\)
`toolchain-venv\`, `dml-venv\`, `install-toolchain.ps1`, `toolchain-install.log`, `verify.py`/`verify-out.txt`, `verify-dml.py`, `verify-dml2.py`, `train-dml.py`/`train-dml-out.txt`, `train-retry.py`/`train-retry-out.txt`, `ort-test.py`/`ort-out.txt`, `unsloth-forced.txt`, `hip-download.log` (stopped-download record), `gpu_stress.py` (pre-existing).
