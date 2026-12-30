# Recovery — rebuild, backup/restore, break-glass

[Repository documentation](docs/README.md)

The operational authority for reconstructing the documented service deployment, preserving state generations and restoring a validated host. Begin with [Getting started](docs/GETTING_STARTED.md) and keep this runbook beside the [dependency reference](DEPENDENCIES.md).

Written 2026-12-18 (pen-test C12: no rebuild path existed for the live
deployment; the only installer built the superseded Hermes shape, backup
was single-generation and self-destroying, and there was no kill-switch
or escalation procedure). This is the ordered runbook for the **live
shape**. `install.sh`/`uninstall.sh` are deprecated legacy-Hermes tools
(`install.sh` now requires `--legacy-hermes`); do not use them to rebuild
the live deployment.

> Naming note: `~/.atlas-brain/`, `memory/atlas-results/`, and similar
> "atlas" paths are **historical deployment names, intentionally frozen**.
> The units, daemon, and keeper hardcode them; renaming is a migration,
> not a cleanup. A rebuild recreates them exactly as named here.

## The live shape (what you are rebuilding)

| Piece | Source in repo | Deployed location |
|---|---|---|
| Scheduler daemon | `brain-daemon.sh` | `~/workspace/harness/brain-daemon.sh` (the harness dir **is** the deployed checkout; `WORKSPACE=~/workspace/harness`) |
| Organ skills, core, bin, scripts | `skills/ core/ bin/ scripts/` | same harness checkout |
| Helm keeper | `bin/helm-keeper` | copied to `~/.atlas-brain/bin/helm-keeper` (the unit ExecStarts the copy, not the repo file) |
| openclaw shim | `bin/openclaw` | `~/.atlas-brain/bin/openclaw` (or `~/.local/bin/openclaw`; daemon checks PATH, then both) |
| Units | `systemd/*.service` | `/etc/systemd/system/` (system units as deployed today — no `User=`; hardening is tracked separately, pen-test C7). Dashboard + tunnel units included; `*-shadow` units are cutover-test only, do not enable on a rebuild |
| Runtime state | **not in git** | `~/workspace/harness/memory/` — restore from a state-backup generation (below) or start empty knowingly |
| Logs | — | `~/.atlas-brain/logs/` (units append there; create before first start) |
| Kill-switch | `scripts/kill-switch.sh` | `~/.atlas-brain/KILL_SWITCH` (canonical, outside the workspace on purpose); legacy `memory/KILL_SWITCH` also honored everywhere — either freezes, `release` clears both |
| State backups | `scripts/state-backup.sh` | `~/.atlas-brain/backups/state-*/` |
| Results drop | — | `~/bigpipe-share/results-drop/` (keeper merges Atlas answers from here) |
| Tunnel proxy creds | `systemd/proxy.env.example` (template only) | `~/.config/aibrain/proxy.env`, mode `0600`, real values never committed |

Out-of-repo pieces a rebuild cannot conjure from git — restore from host
backup or skip the dependent unit: `~/workspace/bin/herdr-tunnel-run.sh`
(herdr tunnel), `~/workspace/bin/tailscale-ssh-proxy.py` +
`~/workspace/bin/codypc-target.conf` + `~/.ssh/id_ed25519` +
`~/.ssh/known_hosts_codypc` (dashboard tunnel), the rotated proxy
credential for `proxy.env`.

## Ordered rebuild (fresh host / VM loss)

Do these in order; do not start units before step 7.

1. **Prerequisites** (see `DEPENDENCIES.md`): bash ≥ 4, python3 ≥ 3.11,
   jq ≥ 1.6, `bc`, `flock`, `sha256sum` — from the OS package manager.
   Python packages only if womb work is needed (`requirements.txt`).
2. **Checkout at a known commit.** Clone the repo to
   `~/workspace/harness`, check out the intended commit/tag, and record
   it: `git -C ~/workspace/harness rev-parse HEAD`. Verify the checkout
   is clean (`git status --porcelain` empty) and contains no symlinks in
   shipped trees: `find skills core bin scripts -type l` prints nothing.
   There is no signed-release channel yet; the commit you record here is
   the integrity anchor — compare it against the value the operator
   expects, out of band, before proceeding.
3. **Freeze first.** `bash scripts/kill-switch.sh engage "rebuild"` so
   nothing can fire mid-restore even if a unit starts early.
4. **Layout.** `mkdir -p ~/.atlas-brain/bin ~/.atlas-brain/logs
   ~/.atlas-brain/backups ~/bigpipe-share/results-drop
   ~/.config/aibrain`
5. **Keeper + shim copies** (regular files, no symlinks):
   `cp bin/helm-keeper bin/openclaw ~/.atlas-brain/bin/` and
   `chmod +x ~/.atlas-brain/bin/helm-keeper ~/.atlas-brain/bin/openclaw`.
   Also make deployed scripts executable:
   `find skills core bin scripts -type f -name '*.sh' -exec chmod +x {} +`
   and `chmod +x brain-daemon.sh`.
6. **State.** Restore the newest good generation (next section), or, for
   a genuinely fresh start, `mkdir -p memory` and accept empty organ
   state. Never restore state from an unverified copy.
7. **Units.** Copy the non-shadow units:
   `sudo cp systemd/aibrain.service systemd/helm-keeper.service
   systemd/aibrain-dashboard.service
   systemd/aibrain-dashboard-tunnel.service /etc/systemd/system/`
   (add `aibrain-herdr-tunnel.service` only if its out-of-repo script was
   restored). If tunnels are wanted, create `~/.config/aibrain/proxy.env`
   from `systemd/proxy.env.example` with the **rotated** credential and
   `chmod 600` it. Then `sudo systemctl daemon-reload`.
8. **Pre-flight, still frozen.**
   `WORKSPACE=~/workspace/harness bash brain-daemon.sh --check`
   (job table, script paths, kill-switch state) and
   `bash scripts/kill-switch.sh status`.
9. **Start in dependency order:** keeper first (queue endpoint), then
   daemon, then dashboard, then tunnels:
   `sudo systemctl enable --now helm-keeper.service aibrain.service
   aibrain-dashboard.service` (+ tunnel units). The daemon will log
   every firing as FROZEN while the kill-switch is engaged — that is the
   proof the freeze works; watch one tick in
   `~/.atlas-brain/logs/aibrain.log`.
10. **Release and verify.** `bash scripts/kill-switch.sh release`, then
    confirm: exactly one daemon and one keeper (top-level processes
    only), heartbeat pulse advancing, dashboard answering on loopback
    `:8123`, helm health fresh in `memory/helm-health.json`. Record the
    drill (date, commit, generation restored) in `CURRENT_STATE.md`.

## State backup / restore

```bash
# Backup (multi-generation, manifest-verified; keeps newest 7):
bash scripts/state-backup.sh                 # -> ~/.atlas-brain/backups/state-<utc>-<pid>/
bash scripts/state-backup.sh --keep 14 --dest /path/to/backups

# Restore (verifies MANIFEST.sha256 before touching the workspace;
# current state is moved aside, never deleted):
bash scripts/kill-switch.sh engage "state restore"
bash scripts/state-restore.sh --from ~/.atlas-brain/backups/state-<utc>-<pid>
bash scripts/kill-switch.sh release
```

Rules: back up before any upgrade/refresh and on a schedule the operator
actually monitors; copy generations off-host (a backup on the lost VM is
not a backup); test-restore into a scratch workspace quarterly and record
the drill. Both scripts refuse symlinks and refuse dest/generation paths
inside the workspace. A generation whose manifest fails verification
restores nothing — pick an older generation, do not hand-fix hashes.

The legacy installer's workspace backup is likewise multi-generation now
(`workspace.bak-aibrain-install` plus rotated timestamped generations,
newest 3 kept) — a `--refresh` no longer destroys the pre-install
restore point.

## Break-glass freeze (incident: agent/VM is the problem)

In order, fastest first. Steps 1–2 need no cooperation from the suite.

1. **Freeze work:** `bash scripts/kill-switch.sh engage "<incident>"`.
   Daemon skips every job firing; self-mod pipeline and agent loop
   refuse to start. Already-running job children finish on their own.
2. **Stop units** if anything must not run at all (keeper/dashboard/
   tunnels are not covered by the kill-switch):
   `sudo systemctl stop aibrain.service helm-keeper.service
   aibrain-dashboard.service aibrain-dashboard-tunnel.service
   aibrain-herdr-tunnel.service`
   Add `sudo systemctl disable ...` if it must survive a reboot frozen.
3. **Preserve evidence/state:** `bash scripts/state-backup.sh` (works
   while frozen), copy `~/.atlas-brain/logs/` aside. Do not delete
   `memory/`, proposals, or ledgers during the incident.
4. **Diagnose read-only** (`brain-daemon.sh --check`, logs, helm health).
   The doctor's `NEEDS_HUMAN` is an escalation to the operator, not a
   repair loop: if the doctor has exhausted its bounded attempts, the
   operator owns the next action and records it (what failed, what was
   frozen/stopped, generation backed up, decision) in
   `CURRENT_STATE.md` before releasing anything.
5. **Recover:** fix or restore state (above), start units in the rebuild
   order (step 9), verify one frozen tick, then
   `bash scripts/kill-switch.sh release` and watch the first unfrozen
   heartbeat/helm cycle before declaring recovery.

Kill-switch honesty: everything runs as one uid, so the switch is an
operator freeze, not a security boundary against same-uid code. No
normal organ/pipeline/agent path clears it; only an operator running
`kill-switch.sh release` (or deleting both `~/.atlas-brain/KILL_SWITCH`
and `memory/KILL_SWITCH` by hand) does. A state restore does not clear
the canonical file (it lives outside the workspace).

## Updating the live deployment

There is no auto-updater and no signed channel yet (residual, pen-test
C18). Until signed tags exist: fetch, review the diff, check out the
exact intended commit, record `git rev-parse HEAD`, back up state,
engage the kill-switch, refresh the keeper/shim copies if `bin/`
changed, re-copy units if `systemd/` changed (+ `daemon-reload`),
restart in order, verify, release. The legacy
`install.sh --legacy-hermes --refresh` path stamps the deployed commit
into `~/.hermes/workspace/.aibrain-deployed-commit` and refuses to deploy
when `AIBRAIN_EXPECTED_COMMIT` is set and does not match HEAD; use the
same expected-commit discipline by hand for the live shape.
