# Windows failure close-out, December 5

## Local gate

The build tree passed the full Windows gate with the fixture Python, MSYS2 Bash, and MSYS2 utilities on `PATH`:

| Gate | Result |
| --- | --- |
| Manifest validation | Passed |
| Daemon job-table check | Passed |
| Skill unit suite | 58 passed, 0 failed |
| Manifest-driven verification sweep | 49 passed, 0 failed |
| Optional ShellCheck step | Skipped; ShellCheck is not available in the configured MSYS2 repository |

Focused phase harnesses also passed: Phase 1 27/27, Phase 2 19/19, Phase 3 21/21, Phase 4 16/16, Phase 6 15/15, Phase 7 15/15, Phase 8 15/15, Phase 9 22/22, and Phase 10 24/24. The full-gate log is `%TEMP%/biometronic-ci-gate-final-green-2026-12-05.log`.

## Causes fixed

- Installed MSYS2 `flock`, `bc`, `coreutils`, `diffutils`, and `jq`; the MSYS2 `jq` build emits POSIX LF output, unlike the native Windows `jq.exe` that supplied CRLF into shell variables.
- Removed trailing carriage returns in schema field names and set UTF-8 mode for Python during the Windows CI gate and unit suite.
- Kept the Linux pidfd path and added an asyncio child-process handle fallback on platforms without `os.pidfd_open`.
- Resolved Bash explicitly and translated Windows paths before daemon subprocess dispatch, including retry and goal-outcome paths.
- Made the Phase 6 queue test self-contained with its own local OpenClaw test fixture; changed the queue-type assertion to inspect JSON rather than formatting whitespace.
- Earlier fixes in this work also covered Windows temporary-file paths, LF-preserving writes, atomic replacement, dashboard serving, and test-host symlink capability.

## Live OpenClaw shim

The production shim remains absent and was not installed. The current SSH path reaches the VM, but only as `atlas` (`uid=1000`); the daemon process runs as root. `sudo -n` is unavailable, root SSH is rejected, `/home/hatch` is root-owned, and no shim source was present in the readable host tree. The verified local gate deliberately treats shim presence as a host concern. Installing the live shim requires an authorized root or daemon-owner deployment path and the production shim source.

The local build directory and its parents have no `.git` directory, so these changes are local and were not committed or pushed.
## Fresh full-gate replay on main checkout — December 5, 2026

The earlier 26-failure replay was not a valid invocation from the repository test context. Re-running from the repository root with MSYS2 coreutils, jq, flock, and bc, UTF-8 Python settings, and the installed Python 3.12 fixture environment passed the full gate. The initial diagnostic run also exposed a real Windows-specific issue in the Womb birth-gate fixture: it selected a Bash python3 shim and passed that shell script to subprocess.run() as an executable, causing WinError 193. The fixture now accepts WOMB_TEST_PYTHON and prioritizes that native interpreter path.

Fresh checks: birth-gate regression 54/54; skill unit suite 58/58; manifest-driven suite 49/49; manifest validation passed; daemon job table passed; ShellCheck passed. Full command: bash scripts/ci-gate.sh, from repository root with PYTHONUTF8=1, PYTHONIOENCODING=utf-8, WOMB_TEST_PYTHON set to the installed fixture venv Python, and MSYS2 tools on PATH. The CI gate isolated verification state in its disposable workspace. No live Womb state changed.
