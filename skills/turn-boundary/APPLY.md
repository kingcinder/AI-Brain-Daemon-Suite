# Helm pulse rider

`helm-pulse-rider.patch` is an unapplied unified diff against `skills/heartbeat-memory/scripts/helm-pulse.sh`. It adds one guarded block after the existing riders (including the immune patrol rider) and immediately before telemetry.

The block runs the adjudicator first, then the packet builder. Each command has a 30-second timeout; the block ends with `|| true` so rider failures do not fail the pulse. Both commands receive `--workspace "$WORKSPACE"` explicitly.

To apply from the repository root when deployment coordination authorizes it:

```sh
git apply skills/turn-boundary/helm-pulse-rider.patch
```

This stream does not apply the patch.

## Verification and rollback

Keep the rider unapplied until the operator approves installation on the target. Test in a disposable checkout with synthetic turns first. From the repository root run the following checks.

```sh
python3 -m pytest -q skills/turn-boundary/tests
git apply --check skills/turn-boundary/helm-pulse-rider.patch
```

On an authorized checkout, record the current heartbeat script hash, confirm it has no local edits, then apply the patch once with the command above. Run `bash -n skills/heartbeat-memory/scripts/helm-pulse.sh`. At the next authorized pulse inspect only the timestamps and exit statuses in the local workspace. Check the packet generation time, each section's freshness, and the ledger count against completed turns. Stale sections remain unknown. A diagnostic flag alone never authorizes an action. Voice input is available only at a recorded turn boundary.

Failures append the command name and exit code to memory/turn-boundary.log. Exit 124 indicates timeout. A partial or duplicate ledger stops adjudication pending review. Preserve the ledger and watermark. Do not delete evidence or replay an uncertain turn. To remove only this rider, check the reverse patch before applying it.

```sh
git apply --reverse --check skills/turn-boundary/helm-pulse-rider.patch &&
git apply --reverse skills/turn-boundary/helm-pulse-rider.patch
```

Compare the restored heartbeat script hash with the recorded original. Leave private logs and packets in the workspace.
