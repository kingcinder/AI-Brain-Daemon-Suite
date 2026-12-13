#!/bin/bash
# dashboard-tunnel-run.sh — foreground owner of the Brain Dashboard
# reverse tunnel, run under aibrain-dashboard-tunnel.service
# (Restart=always). One start does, in order:
#   0. A tunnel ssh already alive on THIS machine is the tunnel —
#      monitor its PID (no route needed) and never launch a second one
#   1. REAL_PC identity probe over route 1, retried 3x inside the run
#      (fail = exit; systemd retries)
#   2. codypc 127.0.0.1:18123 already serving 200 -> monitor it; exit
#      when it stops, so systemd relaunches us as the tunnel's owner
#   3. 18123 bound but not serving -> stale-listener clearing is
#      skipped on the Windows remote (sshd teardown frees the port)
#   4. exec ssh -N -R — this process BECOMES the tunnel; systemd owns it
# History: 2026-11-25→27 the tunnel was an unsupervised setsid+nohup ssh;
# every route-1 flap killed it and nothing relaunched it until the
# 30-minute heartbeat card noticed, and the doctor's re-open could be
# vetoed by a stale codypc listener or its own broken server rung.
# 2026-11-27 fix: the route-dependent checks in steps 1–2 cannot tell a
# live tunnel from a dead one during a flap, so the runner kept trying
# to launch into an already-bound port while the doctor's fallback held
# the real tunnel — step 0 (local PID) and the probe retries close it.
set -u
# Target IP: single source ~/workspace/bin/codypc-target.conf (E-16);
# the literal below is only a fallback if the conf is unreadable.
CODYPc_IP="100.72.92.81"
if [ -r "$HOME/workspace/bin/codypc-target.conf" ]; then
  _ip="$(tr -d '[:space:]' < "$HOME/workspace/bin/codypc-target.conf")"
  [ -n "$_ip" ] && CODYPc_IP="$_ip"
fi
SSH_PC="$HOME/workspace/bin/ssh-codypc"
# Identity guard + serving probe, Windows form (codypc runs Ghost
# Spectre Windows since 2026-12-01): PowerShell EncodedCommands.
# GUARD prints REAL_PC only when COMPUTERNAME DESKTOP-B6NEHFT +
# USERNAME cody + Ryzen 7 3700X + Windows_NT all match (exit 1
# otherwise); CODE_CMD prints the HTTP code codypc's own loopback
# answers for :18123 ('000' = not serving).
GUARD='powershell -NoProfile -EncodedCommand JABQAHIAbwBnAHIAZQBzAHMAUAByAGUAZgBlAHIAZQBuAGMAZQA9ACcAUwBpAGwAZQBuAHQAbAB5AEMAbwBuAHQAaQBuAHUAZQAnADsAIABpAGYAIAAoACQAZQBuAHYAOgBDAE8ATQBQAFUAVABFAFIATgBBAE0ARQAgAC0AZQBxACAAJwBEAEUAUwBLAFQATwBQAC0AQgA2AE4ARQBIAEYAVAAnACAALQBhAG4AZAAgACQAZQBuAHYAOgBVAFMARQBSAE4AQQBNAEUAIAAtAGUAcQAgACcAYwBvAGQAeQAnACAALQBhAG4AZAAgACgARwBlAHQALQBDAGkAbQBJAG4AcwB0AGEAbgBjAGUAIABXAGkAbgAzADIAXwBQAHIAbwBjAGUAcwBzAG8AcgApAC4ATgBhAG0AZQAgAC0AbQBhAHQAYwBoACAAJwBSAHkAegBlAG4AIAA3ACAAMwA3ADAAMABYACcAIAAtAGEAbgBkACAAJABlAG4AdgA6AE8AUwAgAC0AZQBxACAAJwBXAGkAbgBkAG8AdwBzAF8ATgBUACcAKQAgAHsAIABbAEMAbwBuAHMAbwBsAGUAXQA6ADoAVwByAGkAdABlACgAJwBSAEUAQQBMAF8AUABDACcAKQAgAH0AIABlAGwAcwBlACAAewAgAGUAeABpAHQAIAAxACAAfQA='
CODE_CMD='powershell -NoProfile -EncodedCommand JABQAHIAbwBnAHIAZQBzAHMAUAByAGUAZgBlAHIAZQBuAGMAZQA9ACcAUwBpAGwAZQBuAHQAbAB5AEMAbwBuAHQAaQBuAHUAZQAnADsAIAB0AHIAeQAgAHsAIABbAEMAbwBuAHMAbwBsAGUAXQA6ADoAVwByAGkAdABlACgAWwBzAHQAcgBpAG4AZwBdACgASQBuAHYAbwBrAGUALQBXAGUAYgBSAGUAcQB1AGUAcwB0ACAALQBVAHMAZQBCAGEAcwBpAGMAUABhAHIAcwBpAG4AZwAgAC0AVABpAG0AZQBvAHUAdABTAGUAYwAgADUAIAAnAGgAdAB0AHAAOgAvAC8AMQAyADcALgAwAC4AMAAuADEAOgAxADgAMQAyADMALwAnACkALgBTAHQAYQB0AHUAcwBDAG8AZABlACkAIAB9ACAAYwBhAHQAYwBoACAAewAgAGkAZgAgACgAJABfAC4ARQB4AGMAZQBwAHQAaQBvAG4ALgBSAGUAcwBwAG8AbgBzAGUAKQAgAHsAIABbAEMAbwBuAHMAbwBsAGUAXQA6ADoAVwByAGkAdABlACgAWwBzAHQAcgBpAG4AZwBdAFsAaQBuAHQAXQAkAF8ALgBFAHgAYwBlAHAAdABpAG8AbgAuAFIAZQBzAHAAbwBuAHMAZQAuAFMAdABhAHQAdQBzAEMAbwBkAGUAKQAgAH0AIABlAGwAcwBlACAAewAgAFsAQwBvAG4AcwBvAGwAZQBdADoAOgBXAHIAaQB0AGUAKAAnADAAMAAwACcAKQAgAH0AIAB9AA=='

# Restart trace (fix run #3, stream 2 F-3): tunnel ssh restarts used to
# leave no trace anywhere — the 09:23 restart was visible only as a PID
# change. Every start/adoption is now one line in the tunnel log
# (timestamp, event, pid, boot id). The trace can never break a launch:
# every write is best-effort (|| true). The doctor ledger is NOT the
# place — it is the doctor's own write path with a dedupe contract;
# this log is the runner's.
TUNNEL_LOG="$HOME/.atlas-brain/logs/dashboard-tunnel.log"
BOOT_ID="$(cat /proc/sys/kernel/random/boot_id 2>/dev/null || echo unknown)"
tunnel_trace() { # $1 = event, $2 = detail (key=value text)
  mkdir -p "$(dirname "$TUNNEL_LOG")" 2>/dev/null
  printf '%s event=%s %s boot=%s\n' "$(date -Is)" "$1" "$2" "$BOOT_ID" >> "$TUNNEL_LOG" 2>/dev/null || true
}

# Step 0 — see header. A live local tunnel ssh is the tunnel; watching
# its PID needs no route and cannot be fooled by a flap.
ALIVE=$(pgrep -u "$(id -u)" -f 'ssh .* -R 127.0.0.1:18123:127.0.0.1:8123' | head -1)
if [ -n "$ALIVE" ]; then
  echo "$(date -Is) tunnel ssh $ALIVE already alive — monitoring it, not launching"
  tunnel_trace "adopt-alive" "pid=$ALIVE"
  while kill -0 "$ALIVE" 2>/dev/null; do sleep 30; done
  echo "$(date -Is) tunnel ssh $ALIVE ended — exiting for systemd retry"
  tunnel_trace "adopted-ended" "pid=$ALIVE"
  exit 0
fi

# Step 1 — identity probe, retried inside the run: route 1 flaps on a
# seconds timescale, and one blip must not cost a whole RestartSec cycle.
OUT=""
for _ in 1 2 3; do
  OUT=$("$SSH_PC" "$GUARD" 2>/dev/null)
  [ "$OUT" = "REAL_PC" ] && break
  sleep 5
done
if [ "$OUT" != "REAL_PC" ]; then
  echo "$(date -Is) identity probe failed ('$OUT') — route 1 down or wrong machine; exiting for systemd retry"
  exit 1
fi

CODE=$("$SSH_PC" "$CODE_CMD" 2>/dev/null)
if [ "$CODE" = "200" ]; then
  echo "$(date -Is) codypc 18123 already serving — monitoring the existing forward"
  tunnel_trace "monitor-remote-forward" "pid=unknown code=200"
  while [ "$CODE" = "200" ]; do
    sleep 30
    CODE=$("$SSH_PC" "$CODE_CMD" 2>/dev/null)
  done
  echo "$(date -Is) existing forward stopped serving ('$CODE') — exiting so systemd relaunches us as owner"
  tunnel_trace "remote-forward-ended" "code=$CODE"
  exit 1
fi

# Stale-listener clearing: SKIPPED for the Windows remote. The Linux
# mechanism (passwordless sudo + ss/kill aimed at codypc) does not
# exist there, and the remote session is non-elevated, so it could not
# kill sshd's listener anyway. On Windows the :18123 forward is held
# by sshd for the life of its session — when the session dies, sshd
# teardown frees the port. If the exec below fails on the bind,
# systemd retries and the heartbeat card reports the state; the port
# is never silently forced from here.
echo "$(date -Is) stale-listener clearing skipped (Windows remote — sshd teardown frees 18123)"
tunnel_trace "clear-stale-skipped" "reason=windows-remote"

echo "$(date -Is) launching tunnel (exec ssh -N -R 127.0.0.1:18123:127.0.0.1:8123)"
# $$ becomes the tunnel ssh's PID after exec — the trace names the process
# the unit will own, so a later PID change is traceable to a start.
tunnel_trace "launch" "pid=$$"
exec ssh \
  -o ProxyCommand="python3 $HOME/workspace/bin/tailscale-ssh-proxy.py %h %p" \
  -o UserKnownHostsFile="$HOME/.ssh/known_hosts_codypc" \
  -o StrictHostKeyChecking=accept-new \
  -i "$HOME/.ssh/id_ed25519" \
  -o BatchMode=yes \
  -o ConnectTimeout=30 \
  -o ServerAliveInterval=15 \
  -o ServerAliveCountMax=3 \
  -o ExitOnForwardFailure=yes \
  -N -R 127.0.0.1:18123:127.0.0.1:8123 \
  cody@"$CODYPc_IP"
