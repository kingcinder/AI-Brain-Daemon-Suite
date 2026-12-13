# Config Notes — verification-memory

- Workspace: `$BRAIN_WORKSPACE` / `$WORKSPACE`, default
  `~/workspace/harness` (the scripts' canonical default; the
  kernel-era legacy-home default was retired at port time,
  2026-11-08, and is read only as a fallback where noted).
- Scheduling: brain-daemon.sh job table, Pacific basis. This organ's
  jobs and cadences are listed in BRAIN_DAEMON_SCHEDULE.md (2026-11-08
  addendum).
- No per-organ config file is required; state initializes on first run
  under $WORKSPACE/memory/.
