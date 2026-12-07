# ROCm stack verification — live Windows host

Task 1 of `rocm-womb-rules-reconfiguration-plan.md`. This proves a small
matmul and optimizer step on the current stack. It does not qualify B2.

| Field | Live observation |
| --- | --- |
| Host | `DESKTOP-D5EBT8P` (`hostname`) |
| OS | Windows 11 Enterprise, build `26200` |
| Compute GPU | AMD Radeon RX 5700 XT, HIP agent `gfx1010:xnack-`, `hipInfo.exe` device 0, 7.98 GB reported |
| Display GPU | NVIDIA Quadro K600 present in WMI; absent from PyTorch compute enumeration |
| AMD driver | `32.0.21045.29003` (`Win32_VideoController`) |
| Python | `C:\Program Files\Python312\python.exe`; installed global Python, no Womb venv used |
| PyTorch | `2.11.0+rocm7.14.1`; `torch.version.hip = 7.14.60850`; one compute device, `cuda:0` |
| HIP SDK | `rocm-sdk-core`, `rocm-sdk-devel`, `rocm-sdk-device-gfx1010`, and `rocm-sdk-libraries` wheels at `7.14.1`; `HIP_PATH` and `ROCM_PATH` point to the `_rocm_sdk_devel` package |
| gfx1010 exposure | Installed `rocm-sdk-device-gfx1010==7.14.1` and `amd-torch-device-gfx1010==2.11.0+rocm7.14.1` packages. No `HSA_OVERRIDE_GFX_VERSION` variable was set in the current process. |

The device identity assertion for every later probe is exact name
`AMD Radeon RX 5700 XT`; numeric index alone is insufficient.

The smoke script `probes/rocm_smoke.py` ran in two fresh Python processes,
each with a 30-second launch bound. Both exited 0 on the asserted device.
It checked one fp32 64×64 matmul against a CPU reference with a declared
maximum absolute error `1e-4`, and one synthetic fp32 SGD step with finite
loss and a nonzero weight update. Both runs reported max matmul error
`4.76837158203125e-06`, loss `1.6203246116638184` before and
`1.5741541385650635` after, and max weight change
`0.005679398775100708`. These values are observations, not general
numeric or training guarantees.

| Artifact | SHA-256 |
| --- | --- |
| `probes/rocm_smoke.py` | `e9e5ccb1805b08860a493cf95a1333a3f2ca1cf72278bc5e3daf293859d5cb06` |
| `probes/rocm-smoke-run1.json` | `15cb5bb59ce2b178ddcd6c8e049a60760bed36e2859714925ff89b320853751b` |
| `probes/rocm-smoke-run2.json` | `15cb5bb59ce2b178ddcd6c8e049a60760bed36e2859714925ff89b320853751b` |
| Canonical summary | `6c8ce9fa547073733546878fd6d55de69fdd94f2f452401f3e1ff09414ceda15` |
| Canonical stack fingerprint | `a17c80d0bd5d3bdc0fe6c08437d87485edc33eac4c9081b367dac810f2e8f8ac` |

The canonical summary contains script hash, fixed thresholds, and pass
flags. `rocm-stack-fingerprint.json` contains exactly the eight specified
fields and is hashed as sorted-key compact UTF-8 JSON without a trailing
newline. The raw results are retained separately. Stack drift requires
reverification before larger device work.
