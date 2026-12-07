#!/bin/bash
# Read-only ROCm preflight for birth-run.sh. The accepted S3/S4 receipt
# supplies the stability evidence; this command verifies its authorization,
# the live stack fingerprint, and Windows TDR/reset events since that run.
# It does not start training, repeat a benchmark, or treat DirectML/OpenCL
# results as ROCm evidence.
#
# Install gpu-rocm-stability-check.py and the three pinned JSON files under
# C:\Users\cody\womb\womb-rocm-preflight on codypc. --print-cmd emits the
# short remote command used by birth-run.sh through codypc-exec.
#
# Usage:
#   gpu-stability-check.sh             verify S4 standing and current health
#   gpu-stability-check.sh --print-cmd print WOMB_GPU_STABILITY_CMD
#   gpu-stability-check.sh --guard     verify live device identity only
# Env: WOMB_CODYPX_EXEC (default ~/workspace/bin/codypc-exec)
set -u
CODYPX="${WOMB_CODYPX_EXEC:-$HOME/workspace/bin/codypc-exec}"
REMOTE_ROOT='C:\Users\cody\womb\womb-rocm-preflight'
PYTHON='C:\Program Files\Python312\python.exe'
CHECKER='C:\Users\cody\womb\womb-rocm-preflight\gpu-rocm-stability-check.py'
CMD="powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command \"& '$PYTHON' '$CHECKER' --evidence-root '$REMOTE_ROOT'; exit \$LASTEXITCODE\""
GUARD_CMD="powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command \"& '$PYTHON' '$CHECKER' --evidence-root '$REMOTE_ROOT' --identity-only; exit \$LASTEXITCODE\""

case "${1:-}" in
  --print-cmd)
    echo "$CMD"
    exit 0
    ;;
  --guard)
    ;;
  "")
    ;;
  *)
    echo "usage: gpu-stability-check.sh [--print-cmd|--guard]" >&2
    exit 2
    ;;
esac

REMOTE_CMD="$CMD"
[ "${1:-}" = "--guard" ] && REMOTE_CMD="$GUARD_CMD"
echo "gpu-stability-check: verifying pinned ROCm S4 standing and current device health..."
"$CODYPX" --route 1 "$REMOTE_CMD"
rc=$?
if [ $rc -eq 0 ]; then
  echo "gpu-stability-check: ROCm preflight PASS (exit 0)"
else
  echo "gpu-stability-check: ROCm preflight FAIL (exit $rc)" >&2
fi
exit $rc
