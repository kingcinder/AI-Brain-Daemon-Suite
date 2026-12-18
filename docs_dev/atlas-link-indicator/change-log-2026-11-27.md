> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Nov-27 change log against the retired Atlas deployment; paths/approver therein are historical. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Atlas link indicator — data-plane fix (2026-11-27)

Dither's order: the dashboard's link indicator must not sit green while the
path is dead — "it should not just be green all the fucking time."

## What the indicator was

There was no dedicated link fragment. A full search of
`core/dashboard/dashboard-builder.sh`, every fragment under
`memory/dashboard-fragments/`, and the dashboard server found **no**
tailscale/link indicator at all in the brain dashboard: the only
status lights were the header avatar dot (static accent color) and the
status bar's heartbeat dot (daemon lastBeat age). The "working properly"
signal Dither saw for the Atlas link was Tailscale control-plane state
(peer enrolled/connected, "active; relay nyc") — registration with the
coordination server, which stays green while `tailscale ping` times out
and TCP connects die in ~84 ms.

## The fix

**File changed:** `~/.atlas-brain/workspace/core/dashboard/dashboard-builder.sh`
(the single canonical builder; every per-skill `dashboard-builder.sh` is a
thin wrapper exec'ing this file — the one stale full copy,
heartbeat-memory's, is not used by the serve/regenerate path and was left
untouched). Backup of the pre-change builder: `/tmp/dashboard-builder.sh.bak-2026-11-27`.

**Before:** no link indicator in the status bar; nothing on the page
reported the codypc data plane at all.

**After:** a new status-bar item, `statusLink` ("🔗 Atlas link …"), baked
at build time from a **cached probe artifact only**:

- **Probe artifact:** `~/workspace/memory-backups/heartbeat-check-latest.json`
  — written by `~/workspace/bin/heartbeat-check` on every heartbeat-card
  run (30 min cron). Its `dashboard_tunnel` check verifies the path
  end-to-end *from codypc itself*: tunnel process present AND, behind the
  REAL_PC identity guard (hostname `a1` + Ryzen 7 3700X + nvr-emulator
  dir), `curl` to codypc's own `127.0.0.1:18123` returns HTTP 200.
- The builder never probes and never SSHes; it reads the artifact and its
  `ran_at` timestamp. `ATLAS_LINK_PROBE_FILE` env override exists solely
  so fixtures can be pointed at the builder in scratch builds.
- **Rendering contract:** fresh (≤35 min) pass → `UP`, dot `alive`
  (green); fresh fail → `DOWN`, dot `down` (red); probe older than
  35 min, future-dated by >5 min, missing, or unparseable → `unknown —
  last probe HH:MM`, dot `stale` (amber) — **never green**. The probe
  time (HH:MM PT) is rendered next to the label in every state.

No other dashboard element changed; tab set and fragments untouched.

## Verification (2026-11-27 ~13:17–13:20 PST)

A fresh `heartbeat-check` run at 13:17 PST reported `dashboard_tunnel`
PASS (concurrent tunnel-restoration work had brought the tunnel back up),
so the live page legitimately renders green — proven honest by fixtures
built to `/tmp` outputs, live tunnel untouched:

| Build | Artifact | Rendered |
|---|---|---|
| live | real, ran 13:17, pass | `🔗 Atlas link UP · probe 13:17`, dot alive |
| scratch | fresh (13:17), fail | `🔗 Atlas link DOWN · probe 13:17`, dot down |
| scratch | stale pass (10:17, 3 h old) | `🔗 Atlas link unknown — last probe 10:17`, dot stale |
| scratch | artifact missing | `🔗 Atlas link unknown — last probe --:--`, dot stale |

Fixture testing caught one real defect before it shipped: my first
fixtures were mislabeled (UTC clock stamped "PST"), which exposed that a
*future-dated* probe would have rendered green. The builder now treats
age < −5 min as UNKNOWN too.

## Anti-regression guard

**F19** in `~/workspace/bin/heartbeat-regression-test` (renumbered from
F18 during the run — concurrent tunnel work claimed F18 for the
tunnel-unit HTTPS_PROXY guard):

1. `core/dashboard/dashboard-builder.sh` must contain no `tailscale status`
   derivation.
2. It must stay bound to `heartbeat-check-latest.json`.
3. It must render `statusLink` with a probe timestamp and the UNKNOWN
   stale state.
4. The live `brain-dashboard.html` must carry the indicator.

## Test results (2026-11-27)

- `~/workspace/bin/heartbeat-regression-test` — **ALL GUARDS HOLD**
  (one earlier run showed transient FAILs while concurrent tunnel work
  was mid-flight; the two subsequent full runs were clean, F19 ×4 PASS).
- `tests/test_dashboard_fragments.sh` — **15 passed, 0 failed**
  (tab set unchanged: all 15 tabs, serve-mode integration intact).

## Known limits

- Freshness is bounded by the card cadence: the probe artifact refreshes
  every 30 min and the page goes UNKNOWN at >35 min, so the indicator
  can lag a real outage by up to ~35 min worst case — it can never show
  green on evidence older than that.
- The indicator reports the dashboard-tunnel data plane (route 1 +
  codypc loopback serving). It does not separately grade the direct
  codypc→VM tailnet path that the COOKIE JAR collector needs; that path
  has no existing cached probe artifact and adding a prober was out of
  scope for this fix.
