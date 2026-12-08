# A5 EXE-CYCLE flock follow-up — 2026-12-08

## Scope and result

Resolved the EXE-CYCLE host-tool absence for the scratch owner driver. A5 remains unmeasured for all 20 organs. No checkpoint, score, certificate, eligibility manifest, or gate approval was created.

The installed lock binary is the MSYS2 util-linux executable:

- Path: `C:\msys64\usr\bin\flock.exe`
- Version: `flock from util-linux 2.42.4`
- SHA-256: `bdc21f9365c5640a381fb9b0b122062294ecf0f53bf1d7c4cef868c69c020cd1`

The file was found at the usual MSYS2 location before any installation was considered. It was not installed or replaced. `flock.exe --version` returned the version above.

## Driver wiring

`skills/womb-memory/scripts/a5-drivers/driver_support.py` now selects `C:\msys64\usr\bin\bash.exe` for EXE-CYCLE on Windows. That Bash is paired with the same MSYS2 runtime as `flock.exe`. The EXE-CYCLE child PATH is POSIX-formatted and includes `/c/msys64/usr/bin`; the command uses non-login `bash -c` so the temporary scratch `python3.exe` shim stays first on PATH. Other drivers retain their previous Bash selection and login-shell route. No lock shim was written.

The first mixed-runtime attempt used Git Bash with MSYS2 `flock.exe` and failed with `flock: 200: Bad file descriptor`. The matching MSYS2 Bash route fixed descriptor compatibility.

## Replay evidence

Direct replay command: `python skills/womb-memory/scripts/a5-drivers/driver_exe_cycle.py`, with `PYTHONIOENCODING=utf-8` and `PYTHONUTF8=1`, matching the scorer's UTF-8 environment.

- Wrapper exit: `0`
- Instrument exit: `0`
- Completed cycle: observed (`executive-cycle: complete`); the driver confirmed scratch `memory/executive/last-cycle.json` exists before cleanup.
- Lock operation: `core/executive/propose-goals.sh` opened the scratch PFC lock on descriptor 200 and ran `flock 200`. The compatible real binary returned successfully; execution continued to the proposal result and completed-cycle output.
- Fresh canonical driver evidence SHA-256: `f2421bcffdf51d1789cdeaad94400f8938dc120eb22d9dc09a9ab950e1cd91e5`
- Scratch workspace: removed by the driver's temporary-directory cleanup.

The full `python skills/womb-memory/scripts/a5-drivers/test_drivers.py` replay exited 0. The five previously established bars remain established. VTA-LOG remains 0: its scratch append is multiline and the owner rejection fixture is still absent. EXE-CYCLE is now 1. Updated owner-driver tally: **6/7**.

## Limits

No VTA-LOG fixture was added or changed. No seed was loaded or scored. No live state, service, or checkpoint was touched. No network action occurred in this work.
