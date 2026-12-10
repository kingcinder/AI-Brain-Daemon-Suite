# Helm pulse rider

`helm-pulse-rider.patch` is an unapplied unified diff against `skills/heartbeat-memory/scripts/helm-pulse.sh`. It adds one guarded block after the existing riders (including the immune patrol rider) and immediately before telemetry.

The block runs the adjudicator first, then the packet builder. Each command has a 30-second timeout; the block ends with `|| true` so rider failures do not fail the pulse. Both commands receive `--workspace "$WORKSPACE"` explicitly.

To apply from the repository root when deployment coordination authorizes it:

```sh
git apply skills/turn-boundary/helm-pulse-rider.patch
```

This stream does not apply the patch.
