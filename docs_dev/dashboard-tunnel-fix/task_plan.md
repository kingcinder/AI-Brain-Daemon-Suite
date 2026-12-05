# Plan — dashboard tunnel repair (from the brainstorm clusters)
Stack (skill tree): brainstorming (root, done) → planning (this file)
→ LAYER: systematic-debugging (method) over fault_isolation_repair
(domain routine) over verification-before-completion; ARTIFACT: bash
owns probes/scripts (already hot). Contract: no tunnel launch until
the VM server proves 8123=200 AND codypc's 18123 holder is known.

- [x] Branch 1 server: install aibrain-dashboard.service from ~/.juno-brain/systemd/ → enable → start → curl 8123 = 200
- [x] Branch 2 codypc: identity-guarded probe — ss on 18123, loopback curl; clear a stale holder by numeric PID only if proven stale
- [x] Branch 3 tunnel: ~/workspace/bin/dashboard-tunnel-up → TUNNEL_UP
- [x] Branch 4 permanence: teach the doctor the missing rung (install dashboard unit when absent, before tunnel-up) + regression guard F16
- [x] Branch 5 verification: heartbeat-check 12/12 + full regression suite ALL GUARDS HOLD
- [x] Label the bash S.witch episode; report to Dither
