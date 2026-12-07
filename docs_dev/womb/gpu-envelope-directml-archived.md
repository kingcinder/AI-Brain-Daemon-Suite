# ARCHIVED / FALLBACK — NOT THE STACK OF RECORD

This is the frozen DirectML envelope preserved for rollback reference.
It is not active operational policy. ROCm is the current stack of record.
Do not invoke DirectML without an explicit Juno or Dither instruction.

## DirectML identity and stack (historical)

- Host: DESKTOP-D5EBT8P; user cody; AMD Ryzen 7 3700X.
- Compute target: AMD Radeon RX 5700 XT, DirectML device index 1.
- Display-only adapter: NVIDIA Quadro K600.
- Environment: `C:\Users\cody\womb\dml-venv`, torch 2.4.1, torch-directml 0.2.5.dev240914.
- Device selection: `torch_directml.device(1)`.
- Prior S1 receipt: 600.031 seconds, 11,608 steps, loss 207.1623 → 0.0671075; fingerprint `f0e389834bf5fd878bd9b565aad60344555cb8e6e5118659937924a6433a9bea`.
- The later device suspension reset S1. This pass is history only.

## Historical gate contract

The former ladder began with 90-second OpenCL stress, then S1 10 minutes,
S2 30 minutes, S3 2 hours, and S4 8 hours. Limits and records belonged to
DirectML and do not transfer to ROCm. A device suspension reset the current
rung. DirectML qualification required a fresh ordered pass after stack
changes.

## Historical dispatch and failure rules

The legacy runner selected `torch_directml.device(1)`, required the
`dml-venv` package pins, and used manual-loop PyTorch training. Unsloth ran
CPU-only, PEFT/LoRA backward was associated with device suspension, and HF
Trainer did not dispatch in recorded trials. Those findings describe the
old stack only. DirectML failure could enter a signed CPU degraded mode.
There were no watchdogs, restart wrappers, or automatic fallback actions.

## Source receipts

- `docs_dev/womb/llm-factory-plan.md` §4.1–4.5 and §4.6 D-2.
- `docs_dev/womb/evidence/stability-2026-12-04/1796416235259688700-084b612a.stability.json`
- `docs_dev/womb/evidence/stability-2026-12-04/1796416279483736300-0606e3ef.stability.json`
- `skills/womb-memory/scripts/womb_stability.py` before ROCm conversion.

This archive is a curated historical summary, not a byte-for-byte copy of
the former prose. The source files and receipts above remain the full
historical record.
