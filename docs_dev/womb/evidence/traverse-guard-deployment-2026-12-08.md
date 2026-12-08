# Juno traversal guard deployment check — 2026-12-08

## Result

Deployment was **not completed**. The SSH session reaches the VM as `juno`, but cannot run the root-required guard or read the root-owned keepalive file. No remote file, ACL, ledger, or replica was changed. No backup was created because the keepalive could not be read or modified.

## Prior state, observed as `juno`

Recovery inventory: `/home/hatch/workspace/vm-recovery/inventory.json`. Its `juno-traverse-acl` item assigns repair to `helm-keepalive` and documents `u:juno:--x` on `/home/hatch` and `/home/hatch/.juno-brain`. Its `juno-workspace-recursive-acl` item describes a recursive `u:juno:rX` fallback. That broader fallback was not used.

Live probes:

```text
uid=1000(juno) gid=1000(juno) groups=1000(juno)
home_traverse=0
brain_traverse=0
state_read=0
```

Here each `0` is the exit status of `test -x /home/hatch`, `test -x /home/hatch/.juno-brain`, and `test -r /home/hatch/.juno-brain/workspace/WOMB_STATE.md`, respectively. The live state file is readable at this check.

The requested inventory path `/home/juno/workspace/vm-recovery/inventory.json` did not exist; the inventory was found at `/home/hatch/workspace/vm-recovery/inventory.json` and read successfully. `juno` could not grep the keepalive because the file is mode `-rwxrwx--- root:nogroup`:

```text
grep: /home/hatch/.juno-brain/bin/helm-keepalive.sh: Permission denied
grep_status=2
```

Thus live keepalive wiring could not be established from this SSH identity. No claim that the live file is wired or unwired is made.

## Deployment blocker

The guard exits unless uid is 0. The documented standalone attempt through noninteractive sudo failed verbatim:

```text
sudo: The "no new privileges" flag is set, which prevents sudo from running as root.
sudo: If sudo is running in a container, you may need to adjust the container configuration to disable this.
```

Exit status was 1. Therefore the guard was not run on the VM, keepalive was not run, no timestamped backup exists, and post-guard verification was not possible. Current Juno traversal/read probes passed before any change.

## Local guard regression

Ran with Git for Windows Bash:

```text
PASS: repairs only missing home traverse
PASS: fails closed without widening workspace access
PASS: healthy check is idempotent
```

The test establishes fixture behavior only, not VM deployment.

## Exact change and next dependency

No live change. This receipt and the T10/C8 acceptance-map status were updated to reflect the observed access and the blocked deployment. A root-capable authorized execution path is required to inspect the keepalive, create its timestamped backup if a change is needed, wire the guard if absent, run it, and verify the live result.
