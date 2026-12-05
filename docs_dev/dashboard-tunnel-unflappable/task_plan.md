# Plan — unflappable dashboard tunnel (2026-11-27)

1. Runner: ~/.juno-brain/workspace/scripts/dashboard-tunnel-run.sh
   (REAL_PC probe -> monitor/clear/launch -> exec ssh -N -R).
2. Unit: ~/.juno-brain/systemd/aibrain-dashboard-tunnel.service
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
