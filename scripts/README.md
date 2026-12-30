# Operational and verification tools

[Repository home](../README.md) · [Getting started](../docs/GETTING_STARTED.md) · [Security](../SECURITY.md)

This directory combines operational controls with explicit development verification.

| Tool | Purpose |
|---|---|
| [ci-gate.sh](ci-gate.sh) | Local manifest and declared-check gate |
| [deep-verify.sh](deep-verify.sh) | Drives the proposal evaluator's verification path as a dedicated probe |
| [run-runtime-tests.sh](run-runtime-tests.sh) | Runtime unit-test runner |
| [serve-dashboard.sh](serve-dashboard.sh) / [dashboard-server.py](dashboard-server.py) | Dashboard service and authenticated live-state endpoints |
| [dashboard-tunnel-run.sh](dashboard-tunnel-run.sh) | Documented supervised dashboard access transport |
| [kill-switch.sh](kill-switch.sh) | Explicit freeze/release mechanism |
| [state-backup.sh](state-backup.sh) / [state-restore.sh](state-restore.sh) | Generation-based state custody with validation |

Use the ordered [Recovery runbook](../RECOVERY.md) for actual freeze, backup and restore operations. Development fixtures belong in a separate workspace.
