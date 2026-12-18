# Windows failure diagnosis, December 5

The local build was run with Git Bash and the existing fixture Python. `tests/run_skill_unit_tests.sh` returned `32 passed, 26 failed`. The raw run is in `%TEMP%/biometronic-skill-unit-debug-2026-12-05.log`. Its exit count increased by one since the prior 33/25 report: `test_hippocampus_load_core.sh` also failed in this replay. This report records observed causes only. A silent exit is not treated as a proven platform defect.

| Tests | Observed first cause |
| --- | --- |
| cerebellum calibration and prediction, heartbeat state, PFC state, social SPE, semaphore recovery, chaos injection | `flock: command not found` in Git Bash. The host has no `flock` executable on its path. |
| closed-loop ranking, proposal arbitration | The scripts use `bc -l` for numeric assertions. `bc` is absent. Both suites completed with failed numeric checks. |
| glymphatic clearance | `/proc/sys/kernel/random/boot_id` is absent on Windows. The expected state and ledger were then missing. |
| files map gate | Git Bash and native file output differed at the content boundary: actual `#!/bin/bash\r\necho extra`, expected LF. |
| thalamus gate | An arithmetic assertion received `0\n0` where it expected one number. |
| claustrum binding, hippocampus load core, hypothalamus regulation | Expected state files were absent. Claustrum's producer output lacked `binding`. Hypothalamus attempted to copy a file onto itself. These need producer-level traces. |
| dashboard fragments and learning signals | Expected dashboard HTML and state fragments were absent. The builder failed before the tests could inspect content. |
| dashboard serve | Server did not start in the Windows fixture. Curl returned HTTP code `000`. |
| thalamus relay, gate neuromod, neuromod state, workspace broadcast, learning signal routes | A nested thalamus or PFC script exited 127. Its precise missing command still needs a nested trace. |
| hippocampus replay | The second consolidation left theme weight at `0.1`, so the expected increase failed. |
| Atlas proposal modes, M5 proposal linkage, closed-loop ranking, files map gate, thalamus gate | The suites reported failed assertions. Exact producing operations need deeper trace where listed above. |

The declared manifest sweep's 26 failures include the same unit scripts plus phase harnesses. Phase 1, 2, and 3 independently reproduced missing `flock`. No `flock` or `bc` executable is installed in Git Bash. The current run has identified shared causes and has not made the full Windows gate green.
