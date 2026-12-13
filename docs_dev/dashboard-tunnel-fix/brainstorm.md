> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Historical brainstorm for the superseded dashboard-tunnel-fix plan; paths therein are capture-time, not current. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Brainstorm — dashboard tunnel down, doctor's repair failed
Date: 2026-11-27 ~09:18 PST. Method: the skill tree (brainstorming
root; clusters become branches). Domain routine: fault_isolation_repair
— triage from live evidence first; one symptom can hide several fault
classes; the check itself is a suspect.

## Symptom
heartbeat-card-check 09:09: dashboard_tunnel FAIL (process absent);
doctor ran dashboard-tunnel-up → TUNNEL_FAILED. Daemon and keeper
were also dead and the doctor DID restore those — so why not this?

## Cause clusters (diverged, then measured)
A. **VM server dead** — the dashboard's systemd unit was eaten by a
   VM replacement again, so nothing serves 8123 and tunnel-up's
   loopback verification cannot pass. MEASURED TRUE: unit not-found
   in /etc/systemd/system, inactive, 8123=000; home source copy
   present (~/.atlas-brain/systemd/, 03:42).
B. **codypc bind conflict** — a stale sshd session holds 18123 (the
   03:41 shape). PARTIALLY EVIDENCED: tunnel log carries older
   "remote port forwarding failed for listen port 18123" lines;
   must re-measure live before launching anything.
C. **Route 1 down / identity failure** — tunnel-up's REAL_PC probe
   fails. Not evidenced yet; the doctor's daemon/keeper repairs at
   09:09 were local. Measure during the codypc pass.
D. **Doctor remit gap** — the doctor reinstalls daemon/keeper units
   from home sources on absence, but its dashboard remit only runs
   tunnel-up; it never reinstalls the dashboard unit. MEASURED TRUE
   by outcome: 09:09 ledger shows daemon+keeper repaired, tunnel
   failed — the ladder has no rung for the actual root cause.
E. **Transient coincidence** — everything died in one runtime restart
   and the tunnel just needs a relaunch. Refuted as sufficient: a
   relaunch was the doctor's attempt; it failed because A holds.

## Convergence
Root cause = A, with D as the reason it stayed down. Repair order:
server first (install unit from home source, start, prove 8123 on
the VM), then codypc bind state (B/C measured live, identity-guarded),
then tunnel-up, then prove the whole card. Permanence: teach the
doctor rung D is missing, and add a regression guard that fails if
the doctor loses that rung again.
