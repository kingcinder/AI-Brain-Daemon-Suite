# Getting started — inspect, verify, operate

[Documentation home](README.md) · [Architecture](ARCHITECTURE.md)

There are three useful ways to explore the suite: read and validate the source, run an isolated development check, or configure the documented service deployment. The first two let a reader work with deterministic checks before introducing a reasoning provider or a live state workspace.

## 1. Get the source

```bash
git clone https://github.com/kingcinder/AI-Brain-Daemon-Suite.git
cd AI-Brain-Daemon-Suite
git rev-parse HEAD
```

Keep the revision recorded with any experiment. The [module manifests](../core/capability-registry.schema.json) are the directory map for runtime responsibilities; [the organ atlas](ORGAN_ATLAS.md) is the human-readable counterpart.

## 2. Prerequisites

The shell/runtime checks use Bash 4+, Python 3.11+, jq 1.6+, bc, flock and sha256sum. Consult [Dependencies](../DEPENDENCIES.md) for version pins, the optional Womb numerical dependencies including CPU PyTorch for fixtures, the development test environment and the separate Windows DirectML dependency profile.

Use an isolated virtual environment for Python dependency installation. The core daemon, keeper, gate and self-modification path use the in-tree implementation and standard tooling.

## 3. Inspect the checkout before running the daemon

From the repository root on a compatible host:

```bash
bash core/schema/validate-manifest.sh --all
WORKSPACE="$PWD" bash brain-daemon.sh --check
WORKSPACE="$PWD" DEEP_BRAIN_KERNEL_SKIP_JUNO_CHECK=1 python3 deep-brain-kernel.py --check
```

These checks validate module declarations and job-table paths without starting the scheduler. Where a particular checkout or filesystem requires executable mode for job scripts, follow the mode and workspace setup in the version-pinned runbook and CI definitions.

The workflow files show the exact isolated scheduler/check setup used in CI: [CI](../.github/workflows/ci.yml), [Verification Gate](../.github/workflows/verification.yml).

## 4. Development verification

Use a dedicated disposable checkout or fixture workspace; never run experimental checks against an existing live agent's state.

```bash
bash scripts/run-runtime-tests.sh
bash tests/run_skill_unit_tests.sh
bash scripts/ci-gate.sh
```

Install the required development and Womb fixture packages when invoking their respective suites. Follow [Dependencies](../DEPENDENCIES.md) and the workflow definitions for the pinned test environment. For the turn-boundary Python fixtures:

```bash
python3 -m pytest -q skills/turn-boundary/tests
```

Explore the [declared-test implementation](../skills/verification-memory/scripts/run-declared-tests.sh) and [organ test declarations](ORGAN_ATLAS.md) before adapting the suite.

## 5. Configure a deployment

The published service layout is supervised by the `aibrain.service` scheduler and `helm-keeper.service` keeper, with a dedicated dashboard service and optional tunnel. Use the ordered [Recovery runbook](../RECOVERY.md) for a fresh host or a reconstruction of the documented deployment. It specifies the expected paths, freeze-before-restore sequence, state backup integrity, agent transport inputs, service activation and post-setup checks.

The historical deployment paths remain named as recorded in the runbook. A separately configured deployment needs its own workspace, provider and service paths; changing those identifiers is a deliberate configuration/migration operation. Preserve the one-daemon/one-keeper ownership rule for live state. The [systemd definitions](../systemd/) are the source for service behavior.

The `install.sh` / `uninstall.sh` commands are the intentionally designated legacy Hermes path, and the installer requires its explicit legacy option. For the documented Bash daemon + keeper deployment, follow [Recovery](../RECOVERY.md) instead of treating that legacy installer as the service setup.

## 6. Inspect an already configured deployment

Once the deployment has been created through the runbook, inspect supervision and scheduling:

```bash
systemctl status aibrain.service
systemctl status helm-keeper.service
systemctl status aibrain-dashboard.service
bash brain-daemon.sh --check
bash scripts/serve-dashboard.sh status
```

The dashboard's documented service binds to loopback and uses authenticated read/administrative operations. Use the configured local deployment access route. Where a dashboard tunnel is intentionally configured, its service definition and setup requirements are part of the [Recovery runbook](../RECOVERY.md).

## 7. Explore safely and systematically

1. Read the [Architecture](ARCHITECTURE.md).
2. Choose a subsystem in the [Organ atlas](ORGAN_ATLAS.md) and inspect its manifest and SKILL contract.
3. Run a relevant declared fixture in a disposable workspace.
4. Trace the corresponding event, state and receipt interfaces.
5. Follow [Project rules](../AGENTS.md), [Security](../SECURITY.md), the immutable-core specification and the operational runbook before adapting anything.

For a tour of the most interesting systems, read [Advanced features](ADVANCED_SYSTEMS.md). For a more complete engineering analysis, read [Technical analysis](TECHNICAL_ANALYSIS.md).
