> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Points at `~/.atlas-brain/…` paths that do not exist on this host 2026-12-13 (`~/.atlas-brain/workspace/` holds only `memory/`). Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Plan — unflappable dashboard tunnel (2026-11-27)

1. Runner: ~/.atlas-brain/workspace/scripts/dashboard-tunnel-run.sh
   (REAL_PC probe -> monitor/clear/launch -> exec ssh -N -R).
2. Unit: ~/.atlas-brain/systemd/aibrain-dashboard-tunnel.service
   (Restart=always, RestartSec=20, logs to dashboard-tunnel.log).
3. Doctor: server rung verifies by HTTP 200 on :8123 (drop the
   serve-dashboard.sh needle); tunnel repair ensures the tunnel unit
   (install from home source if missing, start if inactive), with
   dashboard-tunnel-up kept as fallback. Header remit updated.
4. Install + enable + start the tunnel unit now; verify codypc
   loopback 200 via route 1 and heartbeat-check 12/12.
5. Drills: (a) kill the tunnel ssh -> systemd relaunches -> 200 again;
   (b) stop the dashboard server -> doctor repairs via the fixed rung.
6. Guards: F17 in heartbeat-regression-test (needle gone, HTTP verify
   present, tunnel unit source + doctor ensure function present);
   full suite green. HEARTBEAT.md remit paragraph updated.
7. Label the bash S.witch episode; report to Dither.
