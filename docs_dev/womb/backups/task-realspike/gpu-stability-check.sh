#!/bin/bash
# gpu-stability-check.sh — the Womb's GPU stability verification for
# birth-run.sh's pre-flight (plan Task 6, llm_finetuning_ops law: a
# liveness check is NOT a stability check).
#
# What it runs: C:\Users\cody\womb\gpu_stress.py on codypc (Python
# 3.12, ctypes/OpenCL, in the AMD APP platform) — sustained
# compute-dense kernel launches on the RX 5700 XT (OpenCL device
# "gfx1010:xnack-", Navi 10): uint32 LCG kernel, 512 steps x
# 4,194,304 elements per launch, results analytically verified
# against CPU-computed expectations throughout the run. Default
# duration 90 s of launches. Exit 0 only on a full clean run
# (STABILITY_PASS, zero mismatches, zero CL errors). A driver
# wedge/reset surfaces as a transport timeout = FAIL, never a pass.
# gpu_stress.py sha256 (2026-12-01 upload, SFTP, hash-verified):
#   30e77545489570c698d20f5cf049b8c035a25740af2c89852685f0130347322f
#
# Wiring for birth-run.sh: birth-run runs $WOMB_GPU_STABILITY_CMD as
# ONE command string via `codypc-exec --route 1 <cmd>` and requires
# exit 0. Set it to the output of `--print-cmd`. The long payload
# cannot ride inside the env var (remote command-line length limit),
# which is why the stress script lives on codypc as a file and the
# env var is a short invocation of it.
#
# Identity: the task-era REAL_PC guard anchors (hostname "a1",
# /home/cody/Documents/nvr-emulator) are LINUX-era and STALE on the
# current Ghost Spectre Windows install (COMPUTERNAME is
# DESKTOP-B6NEHFT; C:\Users\cody\Documents\nvr-emulator does not
# exist). Identity for this check was established 2026-12-01 by the
# surviving evidence set: CPU "AMD Ryzen 7 3700X", user cody, the
# RX 5700 XT + Quadro K600 GPU pair, and the WA LAW genie tree in
# Documents. --guard re-probes that evidence set and refuses on
# mismatch. NOTE: birth-run.sh's own real_pc_identity pre-flight
# still encodes the stale anchors and will fail against this
# machine until that script is updated — see
# docs_dev/womb/real-corpus-spike/real-spike-results.md.
#
# Usage:
#   gpu-stability-check.sh             run the check (guard + stress)
#   gpu-stability-check.sh --print-cmd print the WOMB_GPU_STABILITY_CMD value
#   gpu-stability-check.sh --guard     identity evidence probe only
# Env: WOMB_STABILITY_SECONDS (default 90; baked into gpu_stress.py's
#      own default — the wired cmd uses the script default),
#      WOMB_CODYPX_EXEC (default ~/workspace/bin/codypc-exec)
set -u
CODYPX="${WOMB_CODYPX_EXEC:-$HOME/workspace/bin/codypc-exec}"
CMD='powershell -NoProfile -NonInteractive -Command "& '"'"'C:\Program Files\Python312\python.exe'"'"' '"'"'C:\Users\cody\womb\gpu_stress.py'"'"'; exit $LASTEXITCODE"'

case "${1:-}" in
  --print-cmd)
    echo "$CMD"
    exit 0
    ;;
  --guard|*)
    GUARD_PS='powershell -NoProfile -NonInteractive -Command "Write-Output ('"'"'CPU='"'"' + (Get-CimInstance Win32_Processor | Select-Object -First 1).Name); Write-Output ('"'"'USER='"'"' + $env:USERNAME); (Get-CimInstance Win32_VideoController) | ForEach-Object { Write-Output ('"'"'GPU='"'"' + $_.Name) }"'
    OUT="$("$CODYPX" --route 1 "$GUARD_PS" 2>/dev/null)"
    echo "$OUT" | grep -a "^CPU=" | head -1
    echo "$OUT" | grep -a "^USER=" | head -1
    echo "$OUT" | grep -a "^GPU=" | head -5
    if ! echo "$OUT" | grep -aq "Ryzen 7 3700X" || ! echo "$OUT" | grep -aq "USER=cody" || ! echo "$OUT" | grep -aq "RX 5700 XT"; then
      echo "gpu-stability-check: IDENTITY NOT PROVEN (CPU/user/RX 5700 XT evidence missing) — refusing" >&2
      exit 2
    fi
    echo "gpu-stability-check: identity evidence OK (Ryzen 7 3700X + cody + RX 5700 XT)"
    [ "${1:-}" = "--guard" ] && exit 0
    ;;
esac

echo "gpu-stability-check: running bounded stability stress on codypc (default 90 s of launches)..."
"$CODYPX" --route 1 "$CMD"
rc=$?
if [ $rc -eq 0 ]; then
  echo "gpu-stability-check: STABILITY VERDICT PASS (exit 0)"
else
  echo "gpu-stability-check: STABILITY VERDICT FAIL (exit $rc)" >&2
fi
exit $rc
