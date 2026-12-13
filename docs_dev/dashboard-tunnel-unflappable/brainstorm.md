> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Historical brainstorm for the superseded dashboard-tunnel-unflappable plan; paths therein are capture-time, not current. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Brainstorm — the unflappable dashboard tunnel (2026-11-27, Dither-ordered: run the skill tree on it)

Symptom: dashboard_tunnel flaps all day (fails 00:39, 01:09, 02:09, 02:39,
03:28-03:42, 09:09, 10:09; passes between). Daemon/keeper deaths ride along
but the doctor heals those; the tunnel is the repeat offender.

## Clusters (diverged, then measured against live code/state)

A. TUNNEL HAS NO OWNER. dashboard-tunnel-up launches setsid+nohup ssh and
   walks away. Route 1 flaps (known: proxy wedge, VM replacements);
   ServerAlive 3x15s kills the ssh; nothing relaunches it until the
   30-min card notices. CONFIRMED in the launcher source.
B. CODYPc-SIDE STALE LISTENER. A dead tunnel's sshd child can hold
   127.0.0.1:18123 serving nothing; ExitOnForwardFailure then fails every
   rebind until a human kills the PID. CONFIRMED by Nov 25/26/27 manual fixes.
C. THE DOCTOR'S SERVER RUNG CANNOT PASS. ensure_and_start verifies the
   server by counting processes matching "serve-dashboard.sh" — but
   serve-dashboard.sh foreground EXECs python, so the healthy process is
   dashboard-server.py and the count is ALWAYS 0. The rung only fires
   when the server actually needed starting, and then it vetoes the
   tunnel repair it just enabled. CONFIRMED in doctor source + the 10:09
   report ("start rc=0, is-active=active, processes now 0" while the
   server was in fact up, MainPID 13548, 8123=200).
D. VM REPLACEMENT EATS /etc UNITS. Mitigated 2026-11-27: home sources +
   doctor install rung for daemon/keeper/server. The tunnel has no unit
   at all, so it has nothing to reinstall — folds into A.
E. ROUTE 1 ITSELF. Out of our control (runtime tunnel); the fix must
   treat route death as weather and heal on its return, not prevent it.

## Convergence — the unflappable shape

Every failure mode gets an owner that heals it without Atlas:
- A+D -> the tunnel becomes a systemd service (home-sourced unit,
  Restart=always), ExecStart a foreground runner that execs the ssh.
- B   -> the runner, before launching, checks codypc's 18123: serving
  200 = monitor it; bound but silent = kill the stale listener PIDs
  (identity-guarded, only those PIDs); free = launch.
- C   -> the doctor verifies the server by the thing itself: HTTP 200
  on 127.0.0.1:8123, never a process-name needle.
- E   -> systemd retries forever on RestartSec; when the route returns,
  the tunnel returns within ~a minute, unasked.

Stack (skill tree): ROOT brainstorming (this doc) -> LAYER:
systematic-debugging over fault_isolation_repair over
verification-before-completion; ARTIFACT: bash (runner + unit + doctor
edits). Leaves: bash branch -> syntax checks + live flap drill +
heartbeat-check 12/12 + F17 regression guards; layer branch -> the
drills ARE the verification (kill the tunnel, stop the server, watch
the owners heal both).
