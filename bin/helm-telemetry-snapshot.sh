#!/bin/bash
# helm-telemetry-snapshot.sh — thin wrapper for the telemetry page renderer.
exec /usr/bin/python3 "$HOME/.atlas-brain/bin/helm-telemetry-snapshot.py" "$@"
