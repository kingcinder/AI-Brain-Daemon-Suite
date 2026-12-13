# Keepalive ACL restore — 2026-12-08

## Change

Compared the live `/home/hatch/.juno-brain/bin/helm-keepalive.sh` with `/home/hatch/.juno-brain/bin/helm-keepalive.sh.bak-traverse-guard-20261208T154934+0000`. The backup had a guarded `juno traverse ACL` block that the live file lacked. It probed `juno` read access to `womb-ledger.jsonl`; when needed, it installed `acl` from `$JB/bin/debs/acl_*.deb`, restored `u:juno:--x` on `/home/hatch` and `/home/hatch/.juno-brain`, and, only if the probe still failed, applied `u:juno:rX` recursively to `/home/hatch/.juno-brain/workspace` and `/home/hatch/workspace`.

Restored that block verbatim in its original location, immediately before S5's `juno traverse-only guard` block. The guard wiring and every other live-script line remain intact. `sh -n` passed. Diff against the timestamped pre-edit copy showed only the restored block.

## Backup

`/home/hatch/.juno-brain/bin/helm-keepalive.sh.bak-s9-acl-restore-20261208T160455+0000`

## Verification

Ran `bash /home/hatch/.juno-brain/bin/helm-keepalive.sh`: exit 0. Its log recorded `juno traverse guard: healthy:traverse-only-and-state-readable` and `ok healthy`.

Ran as root with hatch's home context:

```sh
HOME=/home/hatch python3 /home/hatch/workspace/bin/recovery-guard --settle 0
```

Relevant output:

```text
PASS acl-package: ok
PASS juno-traverse-acl: ok
PASS juno-workspace-recursive-acl: ok
UNGUARDED herdr-core-juno-home: restore_owner is "none" — no healer restores this layer; live_check failed (rc=1): find /home/juno -maxdepth 4 -name 'hc*' 2>/dev/null | grep -q .
DRIFT: none
RECOVERY-GUARD: FAIL (0 failures, 1 unguarded, 0 drift)
```

The three ACL checks pass. `herdr-core-juno-home` remains the known standing unguarded gap; it was not changed. Separately ran `su -s /bin/bash juno -c "test -x /home/hatch && test -x /home/hatch/.juno-brain && test -r /home/hatch/.juno-brain/workspace/WOMB_STATE.md"`: exit 0.

## Completion log

2026-12-08: Restored only the deleted ACL restore block on htch-runtime. Keepalive syntax and run passed; Juno traversal and `WOMB_STATE.md` read passed; recovery guard ACL items passed. Receipt committed locally, then published through authenticated GitHub MCP tooling. No shell push attempted.
