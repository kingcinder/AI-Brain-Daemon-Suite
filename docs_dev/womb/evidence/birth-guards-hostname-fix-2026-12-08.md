# Birth-run hostname guard fix — 2026-12-08

## Scope

Updated live references to the old hostname `DESKTOP-B6NEHFT` / `desktop-b6nehft` to the observed current hostname `DESKTOP-D5EBT8P`, preserving guard behavior and case style. No birth step was run, staged, or authorized.

## Files changed

- `skills/womb-memory/scripts/birth-run.sh` — updated identity comments, live `HOSTNAME` comparison, and failure message.
- `skills/womb-memory/tests/test_womb_birth_gates.sh` — updated three Windows identity fixtures.
- `skills/womb-memory/tests/test_womb_stability_identity.py` — current-host fixture remains `DESKTOP-D5EBT8P`; rejection fixture is `DESKTOP-X1UNKNOWN` so it still tests an unexpected host.
- `bin/helm-telemetry-deliver.py` — updated guard documentation and PowerShell `COMPUTERNAME` check.
- `scripts/dashboard-tunnel-run.sh` — updated guard documentation.
- `docs_dev/womb/evidence/t1-t21-acceptance-map.md` — T3 records the current-host identity fixture and this branch's stale-host fix.

## Verification

- `python skills/womb-memory/tests/test_womb_stability_identity.py` — PASS (exit 0).
- `git diff --check` — PASS (exit 0).
- `bash skills/womb-memory/tests/test_womb_birth_gates.sh` — UNRUN: Windows `bash.exe` forwarded to WSL, which reported that no Linux distribution is installed. No test assertions ran.
- `birth-run.sh` guard path — UNRUN: the script's `--check` mode was not invoked because its preflight may access birth state; the changed comparison and message were reviewed statically. No birth was staged or run.
- Full checkout search found no other live stale hostname guards. The remaining old-host match is the intentionally preserved sealed-suite provenance below; other archived/historical records were reviewed and left unchanged.

## Historical files reviewed and left unchanged

- Everything under `docs_dev/womb/backups/` and `docs_dev/womb/evidence/`, except this newly added receipt and the acceptance-map T3 update.
- `docs_dev/womb/llm-factory-*`.
- `docs_dev/womb/real-corpus-spike/`.
- `docs_dev/womb/rocm-womb-rules-reconfiguration-plan.md`.
- `docs_dev/womb/toolchain/`.
- `docs_dev/womb/finish-out-checkpoint-2026-12-06.md`.
- `docs_dev/womb/gpu-envelope-directml-archived.md`.
- `brain-dashboard.html`.
- `skills/verification-memory/sealed-suite/suite-manifest.json` provenance: `machine: codypc (DESKTOP-B6NEHFT, identity anchor enforced by hub_pull.py host-key check)`.

## Sweep notes

Other live hostname references already use `DESKTOP-D5EBT8P`: `skills/womb-memory/scripts/womb_stability.py` and `skills/womb-memory/scripts/gpu-rocm-stability-check.py`. The `a1` strings in the birth guard comments and negative fixture describe/refuse the retired Linux-era anchor; they are not current hostnames and were retained.
