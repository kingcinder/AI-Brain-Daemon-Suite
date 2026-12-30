# Service supervision

[Repository home](../README.md) · [Getting started](../docs/GETTING_STARTED.md) · [Recovery runbook](../RECOVERY.md)

The service definitions in this directory define the documented supervised runtime: the Bash scheduler, Helm keeper, dashboard server and dashboard tunnel. Preserve the documented single-owner daemon/keeper layout for a live workspace.

Use the [Recovery runbook](../RECOVERY.md) to align the host-specific paths, credentials, isolated state and freeze/restore sequence before enabling a unit. Shadow service definitions are retained for the documented transition/testing workflows. Keep proxy credentials and other runtime configuration outside source control.

Inspect [the scheduler](../brain-daemon.sh), [Helm keeper](../bin/helm-keeper) and [dashboard server](../scripts/dashboard-server.py) for the corresponding process-level implementations.
