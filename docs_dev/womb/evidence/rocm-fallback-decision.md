# ROCm fallback-lane decision

**Decision:** Keep the DirectML envelope frozen as a fallback record. Do not maintain or reclassify it. Invoke it only if the ROCm stack is lost or ROCm qualification fails, and only on Atlas's or Dither's explicit instruction. This condition matches `docs_dev/womb/gpu-envelope-rocm.md`: “Do not invoke DirectML without an explicit Atlas or Dither instruction.” DirectML is not an automatic fallback and is not current operational priority.

The DirectML lane contains the only historical DirectML S1 pass on this machine. Retaining its records avoids discarding a potentially recoverable alternate path before ROCm's gates are satisfied; its run, stack identity, and pass do not transfer to ROCm. ROCm is now the operational stack of record, with owner-approved S3/S4 standing limited to the recorded fingerprint and workload; A5/A6 and production dispatch gates remain separate.

## Reconstruction check

The archive now contains byte-preserved pre-switch plan sections (§0.2, §1.2, and §4) and the complete dated `toolchain-install.md` source. It preserves device and software identity, paired environment versions, manual-loop training description, DirectML S1 receipt and fingerprint, PEFT suspension, Trainer device behavior, and old failure/fallback rules. The December 4 checkpoint and stability receipts preserve gate history. The archive alone does **not** recreate an executable environment: wheels, installer payloads, and complete training data are not embedded, and no fresh DirectML qualification is claimed. Treat the archive as a reconstructible historical configuration record, not a ready-to-run rollback package. Any future fallback execution requires a fresh operator review and the explicit instruction above.

## Sources

- `docs_dev/womb/gpu-envelope-directml-archived.md` — verbatim payload hashes in its footer.
- `docs_dev/womb/gpu-envelope-rocm.md` — current fallback trigger.
- `docs_dev/womb/evidence/stability-2026-12-04/` — historical DirectML/OpenCL receipts and registry.
- `docs_dev/womb/evidence/rocm-s3-s4-combined-result-2026-12-07.json` — current ROCm standing scope.
