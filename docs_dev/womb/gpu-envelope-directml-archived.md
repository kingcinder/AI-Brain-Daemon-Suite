# ARCHIVED / FALLBACK — NOT THE STACK OF RECORD

This file preserves source bytes from the pre-ROCm plan revision 9f8f51b^ and the dated toolchain record. Header labels below are archive metadata; each payload is copied byte-for-byte. This archive is not current operational policy.

<!-- Source: llm-factory-plan.md §0.2; payload-sha256: f8aad99e4f0d3a40e369ca4eea25d9d64027290f20cadffc637f15e50ec19cf1; bytes: 2012 -->
### 0.2 Software stack: historical baseline and current transition

- **DirectML is the only stack with recorded qualification evidence.** Its
  historical environment is `dml-venv` = torch 2.4.1 +
  torch-directml 0.2.5, with `torch_directml.device(1)`. Preserve its
  envelope and S1 evidence as stack-bound history and frozen fallback;
  none transfers to ROCm. The fallback receives no maintenance and is
  invoked only if ROCm fails qualification or is lost, and only at Atlas's
  or Dither's direction.
- DirectML-era method findings remain historical: Unsloth used a CPU-only
  toolchain environment; PEFT/LoRA backward suspended the device; HF
  Trainer did not dispatch. Re-probe each method under ROCm before any
  verdict.
- The user reports ROCm compiled and working on Windows for the RX 5700
  XT, to the fullest extent Windows allows. This is owner-reported
  readiness only; no live fingerprint, smoke receipt, operator
  classification, or ROCm qualification is established yet.
- The authorized transition is
  `docs_dev/womb/rocm-womb-rules-reconfiguration-plan.md`. Until its
  evidence-led rule rewrite completes, ROCm may be used only for the
  plan's bounded smoke, classification, determinism, and disposable
  calibration probes. No production training,
  qualification credit, checkpoint transfer, or gate advancement follows
  from runtime availability.
- Existing GPU stability evidence is OpenCL LCG stress: 214,183 launches,
  0 mismatches, 103 s. It proves only that recorded ~90 s stress run; it
  does not qualify ROCm or establish hour-long stability.
- Base model on codypc: Qwen2.5-7B-Instruct complete at
  `I:\AI\MODELS\Qwen2.5-7B-Instruct\` (4 shards, 16,060,556,376 bytes,
  copied not moved; originals pin-verified at `I:\Downloads`). Official
  config vocab_size is 152064. The adapter-birth path for this base is
  **not** built — it requires a qualified training path under §4 and the
  applicable backend reconfiguration
  before any Qwen birth can be dispatched.


<!-- Source: llm-factory-plan.md §1.2; payload-sha256: 8ba518dee4d85d97673cbd2cda4a3cf2a9f013facbf38e4f9f0e1ec3a71bcd79; bytes: 690 -->
### 1.2 The trainer stays backend-thin

Adopted from Paper B's objection O2 as a standing design rule: **the
trainer stays backend-thin, because the backend is the least survivable
component we own.** The DirectML pairing remains a pinned, stack-bound
historical artefact and frozen fallback. Backend selection, tensor
placement, training loop, operator policy, and evidence identity stay
behind a small enumerable surface. ROCm migration is governed by
`docs_dev/womb/rocm-womb-rules-reconfiguration-plan.md`; no DirectML
operator verdict or measurement transfers. Production dispatch on the
new backend requires its inventory, probe classification, ROCm envelope,
and B2 ladder to pass.


<!-- Source: llm-factory-plan.md §4; payload-sha256: 583f6ac7b0ed34403139333f1593e7d2f1cd3baa9429e4dd7be09151504ec5b4; bytes: 6964 -->
## 4. Training survival protocol

*Encodes: UC1 + Paper B §3. Governing fact: proven stability is ~90
seconds. Run length is a gated, earned quantity; training is chunked,
checkpoint-verified, and never self-restarting.*

### 4.1 The DirectML stability ladder (historical; ROCm requalification pending)

The table below records the DirectML-era gate contract and evidence. Those
passes remain valid only for that stack. ROCm runs use the new envelope and
must re-earn the ladder from S0 under B2; no DirectML gate credit transfers.
Gates are passed **in order**, on the named stack and device, each pass
recorded with the same standing as the 90 s proof.
A device suspension at any gate **resets that gate** and is ledgered with
its context. Gate evidence **expires** on any driver/venv change — expiry
must be detectable at import time (Task T3).

| Gate | Proof required | What it unlocks |
|---|---|---|
| S0 (held) | 90 s full-occupancy OpenCL stress, 0 mismatches (on record: 214,183 launches) | Fixture training, op-coverage pre-flights |
| S1 | 10 min continuous manual-loop training on the real model class, checked loss descent, no suspension | F0 block training with 5-min blocks |
| S2 | 30 min continuous, same checks | 15-min blocks |
| S3 | 2 h continuous, same checks + block-boundary probe scores stable | 30-min blocks; F1-scale runs |
| S4 | 8 h continuous (one overnight), same checks | F3-scale runs; depth-insertion runs |

**NEW WORK:** the ladder harness itself (Task T3) — S0 exists as the
one-off `gpu_stress.py` proof; S1–S4 require a gate runner that executes
the real manual-loop training shape, checks loss descent and probe
stability, and writes gate evidence the round can read.

For ROCm, B2 starts only after the reconfiguration plan completes its
rule rewrite and operator classification. Its S0–S4 records carry the
ROCm stack fingerprint and do not overwrite DirectML history.
Task 6 performance benchmarks recalibrate timing and capacity only; there
is no absolute throughput pass bar. The ≤10% repeat check validates the
measurement, not GPU qualification or a stability rung.

### 4.2 Block discipline and checkpoint protocol

Training runs are sequences of **blocks**. A block's wall-clock length is
capped at **half the currently passed stability gate** (S1 passed →
blocks ≤ 5 min — half of the 10-minute S1 gate). Inside the cap, blocks
also end on step counts, whichever comes first. Block lengths in the
§4.1 table are caps within this rule; where the table is stricter than
the rule (at S3 the rule permits 60 min — half the 2-hour gate — while
the table caps blocks at 30 min), the table governs.

Every block ends the same way, in this order:

1. probe-set scoring;
2. loss-sanity checks;
3. checkpoint write → fsync → SHA-256 hash → read-back verify → atomic
   rename;
4. progress record appended (step, loss, probe score, checkpoint hash).

A block that cannot complete this sequence has not completed; the run's
state is its last completed block. A checkpoint is a lineage citizen: it
carries weights, optimizer state, RNG state, data cursor (corpus version
+ offset), config hash, parent hash, and mix-manifest hash. A checkpoint
missing any element is a partial artefact, labelled as such, and is never
a resume target. Retention: last 3 verified block checkpoints (rolling),
every rung-boundary checkpoint (permanent), every stillbirth artefact
(permanent, read-only). Disk pressure resolves against rolling
checkpoints first and escalates before it ever touches a boundary
checkpoint.

**Duty cycle until S3:** between blocks, a short idle pause (default
60 s) — cheap insurance against thermal soak in the unproven region.
After S3, pauses become optional policy fields; the S1–S3 block records
are what justify relaxing them, not optimism.

### 4.3 Pre-flight, every dispatch, no exceptions

The host and `torch_directml.device(1)` details below are the frozen
DirectML pre-flight. The ROCm pre-flight is the fingerprint and named
device check in `gpu-envelope-rocm.md`, created by the reconfiguration
plan; until that envelope exists, ROCm use is limited to the plan's
micro-probes.

Applied to **every** training dispatch, not just births (the birth-run's
exit-2 discipline, generalised):

- identity guard (DESKTOP-B6NEHFT / Ryzen 7 3700X / cody / GPU pair);
- venv pairing verified by import **+ checked matmul on device 1**;
- op-coverage mini-run on the tiny fixture — forward + backward +
  optimizer step, the exact shape that suspended under PEFT, so it is
  the shape we prove;
- parent hash verified against the lineage head pointer (§7.1);
- data volume measured by name, free space ≥ contract envelope;
- mix-manifest floors verified (§6.2).

Pre-flight failure = exit before GPU work, with the named reason.

### 4.4 Dead runs stay dead

Long runs launch **detached** (the WMI `Win32_Process.Create` pattern —
Start-Process children die with the exec session; that lesson is on
record) as a **single plain process**. There is no supervisor, no
watchdog, no restart wrapper, no keepalive. If the process dies, it stays
dead. The womb round, on its existing cadence, observes the progress
record: a run whose progress record has not advanced and whose process is
gone is ledgered `training_run_died` with its last verified block — a
report, not a resurrection. Resumption is a **new explicit dispatch**
(by the round under policy, or by Atlas) from the last verified
checkpoint, and a resume produces a child-in-progress — it never writes
to a certified parent (§7.1).

**NEW WORK:** the DirectML training path inside the factory runner
(Task T4) — the chunked block trainer implementing §§4.2–4.4 on the
manual PyTorch loop. The same path is what the Qwen adapter-birth route
(§0.2) waits on; Unsloth and PEFT are not on any path in this plan.

### 4.5 CPU degraded mode (named, not a surprise)

If the DirectML stack breaks (driver/venv change invalidating gate
evidence, DLL failure), the factory's degraded mode is the
toolchain-venv CPU path at **reduced scale**: fixture training,
op-coverage, preservation measurement, and eval proceed; rung-scale GPU
training waits. The mode is entered by ledgered gate act with the cause
named, and exited only by re-passing the stability ladder from the gate
the change invalidates. A degraded factory is a paused factory, not a
failed one — and never a silently slower one: the face states the mode.

### 4.6 D-2 — GPU purchase closed; ROCm uses existing hardware

D-2 is closed permanently: no GPU purchase will be raised, priced,
shortlisted, or used to unlock a rung. ROCm reconfiguration targets the
existing RX 5700 XT only; the Quadro K600 remains display-only. This
decision does not qualify ROCm or lift the F4/F5 refusal. The DirectML
envelope remains frozen as a fallback, and the evidence-led transition is
defined in `docs_dev/womb/rocm-womb-rules-reconfiguration-plan.md`.

---


<!-- Source: toolchain/toolchain-install.md complete historical record; payload-sha256: 98ea656e65d129670fbb950e48be9a1fc5ffd2b5a5cbb39abd953735f2716579; bytes: 10171 -->
# Womb toolchain install — codypc (Ghost Spectre Windows) — 2026-12-02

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


## Archive integrity

- Concatenated verbatim payload SHA-256: `65ab6c331e510e5d6dac979e60fea2bb584938d93485fa40d8177b830dd1ffc3` (19837 bytes).
- `llm-factory-plan.md §0.2` payload SHA-256: `f8aad99e4f0d3a40e369ca4eea25d9d64027290f20cadffc637f15e50ec19cf1` (2012 bytes).
- `llm-factory-plan.md §1.2` payload SHA-256: `8ba518dee4d85d97673cbd2cda4a3cf2a9f013facbf38e4f9f0e1ec3a71bcd79` (690 bytes).
- `llm-factory-plan.md §4` payload SHA-256: `583f6ac7b0ed34403139333f1593e7d2f1cd3baa9429e4dd7be09151504ec5b4` (6964 bytes).
- `toolchain/toolchain-install.md complete historical record` payload SHA-256: `98ea656e65d129670fbb950e48be9a1fc5ffd2b5a5cbb39abd953735f2716579` (10171 bytes).
- Full archive file SHA-256: `5b4ae396faced219fabe2432dedbe684eae50d352c9c3f02da55ed4adbdc645a` (includes this footer except this line).
