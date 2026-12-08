# Juno traversal guard deployment — 2026-12-08

## Result

Deployment completed on `htch-runtime`. `ssh juno-admin "id; hostname"` returned `uid=0(root) gid=0(root) groups=0(root)` and `htch-runtime`. Before deployment, local commit `93ac425` held the guard and map updates; it was local only because shell Git had no GitHub credentials.

## Prior state

The VM inventory at `/home/hatch/workspace/vm-recovery/inventory.json` identifies `juno-traverse-acl` as `u:juno:--x` on `/home/hatch` and `/home/hatch/.juno-brain`. It also lists `juno-workspace-recursive-acl`, an escalation granting recursive `u:juno:rX` over workspaces. Keepalive had that recursive fallback active, and the guard script was absent from the VM. The keepalive had no guard wiring. The wider fallback was removed from this keepalive path; no recursive grant was made during deployment.

## Exact live change

Backed up keepalive before edit:

`/home/hatch/.juno-brain/bin/helm-keepalive.sh.bak-traverse-guard-20261208T154934+0000`

Copied `bin/juno-home-traverse-guard.sh` to `/home/hatch/.juno-brain/bin/juno-home-traverse-guard.sh` with mode `0750`. Replaced the old Juno ACL block in `/home/hatch/.juno-brain/bin/helm-keepalive.sh` with a call to the guard. Keepalive now records its output, marks guard failure as a keepalive verification failure, and applies only the guard's `u:juno:--x` repairs to the two approved ancestors. Removed the prior recursive `setfacl -R -m u:juno:rX` commands from that block. `bash -n` passed for the deployed keepalive.

## Live verification

Guard standalone, as root; internal checks run as Juno:

```text
healthy:traverse-only-and-state-readable
```

Post-checks as Juno:

```text
uid=1000(juno) gid=1000(juno) groups=1000(juno)
home_traverse=PASS
brain_traverse=PASS
state_read=PASS
```

A keepalive pass exited successfully. Its log recorded:

```text
2026-12-08T15:50:26+00:00 helm-keepalive: juno traverse guard: healthy:traverse-only-and-state-readable
2026-12-08T15:50:29+00:00 helm-keepalive: ok healthy
```

## Local verification

`bash tests/test_juno_home_traverse_guard.sh` via Git for Windows Bash passed:

```text
PASS: repairs only missing home traverse
PASS: fails closed without widening workspace access
PASS: healthy check is idempotent
```

## Publish status

Published through authenticated GitHub MCP; no `git push` used. Branch `stream/2026-12-08-s4-traverse-guard` advanced from `50b06d2443ce1d0b6401bcbebf9075624cfbcfaf` to `920c2da7beaaa742dbed3d70da4c88c48f118f27`. This final receipt status update is committed and published through the same MCP route.


