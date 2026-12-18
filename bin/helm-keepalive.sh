#!/bin/bash
# helm-keepalive.sh — deterministic, idempotent repair for the helm REAL
# instance (Stage 3 cutover, 2026-11-10). Replaces the agent-reasoned
# helm-keepalive cron body (2026-11-12): no judgment in here — check,
# repair only what is missing/inactive, verify, log one terse line.
#
# The VM's /etc layer is wiped on every replacement (~2h); home persists.
# Canonical units: ~/.atlas-brain/systemd/. bc must be provisioned by the
# platform image or pre-extracted under ~/.atlas-brain/pkg-root/usr/bin by
# a verified out-of-band step. This script NEVER installs/extracts .deb
# packages: an unverified package from a user-writable cache must not
# become executed code (C7).
#
# Exit: 0 = healthy or repaired-and-verified. Non-zero = verification
# still failing after repair. Consecutive-failure count is kept in
# ~/.atlas-brain/logs/helm-keepalive.failcount for the cron's 3-strike
# reporting rule.

set -u

JB="${JB_HOME:-$HOME/.atlas-brain}"
[ -d "$JB" ] || JB="/home/hatch/.atlas-brain"
CANON="$JB/systemd"
INSTALLED="/etc/systemd/system"
LOGDIR="$JB/logs"
LOG="$LOGDIR/helm-keepalive.log"
FAILCOUNT_FILE="$LOGDIR/helm-keepalive.failcount"
UNITS="aibrain.service helm-keeper.service aibrain-dashboard.service aibrain-dashboard-tunnel.service aibrain-herdr-tunnel.service"
BUNDLED_BC="$JB/pkg-root/usr/bin/bc"

mkdir -p "$LOGDIR"

ts() { date -Is 2>/dev/null || date '+%Y-%m-%dT%H:%M:%S%z'; }

# Serialize overlapping runs; a second concurrent run is a no-op.
exec 9>"$LOGDIR/helm-keepalive.lock"
flock -n 9 || exit 0

bc_ok() {
    if [ -x "$BUNDLED_BC" ] && "$BUNDLED_BC" --version >/dev/null 2>&1; then
        return 0
    fi
    command -v bc >/dev/null 2>&1 && bc --version >/dev/null 2>&1
}

repairs=""

# --- bc -----------------------------------------------------------------
# No dpkg install/extract fallback (C7): missing bc fails verification
# loudly below (bc-missing) instead of trusting a cached .deb.

# --- unit files -----------------------------------------------------------
units_changed=0
for u in $UNITS; do
    if [ ! -f "$INSTALLED/$u" ] || ! cmp -s "$CANON/$u" "$INSTALLED/$u"; then
        units_changed=1
        break
    fi
done

if [ "$units_changed" = "1" ]; then
    if ( for u in $UNITS; do cp "$CANON/$u" "$INSTALLED/" || exit 1; done ) \
        && systemctl daemon-reload >/dev/null 2>&1 \
        && systemctl enable $UNITS >/dev/null 2>&1; then
        repairs="$repairs units-reinstalled"
    fi
fi

# --- enablement (A-05) --------------------------------------------------------
# A unit can be present, byte-identical, and active yet NOT enabled (a
# lost default.target.wants symlink, a stray `systemctl disable`).
# File drift used to be the only path that ran `systemctl enable`, so a
# wants-only loss read as healthy while the unit was no longer
# boot-enabled. Check enablement on its own, independent of file drift.
for u in $UNITS; do
    if ! systemctl is-enabled --quiet "$u" 2>/dev/null; then
        if systemctl enable "$u" >/dev/null 2>&1; then
            repairs="$repairs enabled:$u"
        fi
    fi
done

# --- bc /usr/local/bin symlink (A-17) -----------------------------------------
# Single owner: this script. The symlink dies with every VM replacement
# (/usr/local is wiped); the units themselves find bc via their PATH
# (bundled copy), but anything invoking plain `bc` outside that PATH
# needs the symlink. Recreate it when missing and the directory is
# writable; if it cannot be created, say so in the log — visibly, not
# silently. (Repair + log only: not a verify failure, since the bundled
# copy keeps the harness itself healthy.)
BC_LINK="/usr/local/bin/bc"
if [ ! -e "$BC_LINK" ]; then
    if [ -w /usr/local/bin ] && ln -sf "$JB/bin/bc" "$BC_LINK" 2>/dev/null; then
        repairs="$repairs bc-symlink-restored"
    else
        echo "$(ts) helm-keepalive: bc symlink $BC_LINK missing and could not be created (/usr/local/bin not writable)" >> "$LOG"
    fi
fi

# --- log rotation (A-13/D-10) ---------------------------------------------------
# Bounded copy-truncate rotation. Script ships in-repo
# (bin/helm-log-rotate.sh); deployed copy at $JB/bin/ preferred, else
# beside this script. Targets: real $LOGDIR + daemon workspace memory.
# Missing script = verification failure, never silent no-op (C13).
ROTATE=""
for cand in "$JB/bin/helm-log-rotate.sh" "$(dirname "$0")/helm-log-rotate.sh"; do
    [ -x "$cand" ] && { ROTATE="$cand"; break; }
done
rotate_problem=""
if [ -n "$ROTATE" ]; then
    rotated="$(timeout 120 "$ROTATE" "$LOGDIR" "/home/hatch/workspace/harness/memory" 2>/dev/null || true)"
    if [ -n "$rotated" ]; then
        nrot="$(printf '%s\n' "$rotated" | grep -c '^rotated ' || true)"
        repairs="$repairs log-rotated:$nrot"
    fi
else
    rotate_problem="helm-log-rotate-missing"
    echo "$(ts) helm-keepalive: log rotation script missing (looked in $JB/bin and beside $0)" >> "$LOG"
fi

# --- keeper replacement ledger (F-B4) ---------------------------------------
# Standing, append-only record of platform environment replacements: one
# JSON line per keeper restart under a new boot id, appended to
# ~/workspace/memory-backups/keeper-replacements.jsonl. Derived from the
# keeper's own log (SIGTERM -> starting boot pairs). Hygiene/observability
# only: this section must NEVER affect the exit code, print to stdout, or
# add to $fail/$repairs — it is fully guarded and always swallowed.
mkdir -p "/home/hatch/workspace/memory-backups" 2>/dev/null || true
LEDGER_LOG="$JB/logs/helm-keeper.log" python3 - <<'PYEOF' >/dev/null 2>&1 || true
import json, os, re
from datetime import datetime

LEDGER = "/home/hatch/workspace/memory-backups/keeper-replacements.jsonl"
LOG = os.environ.get("LEDGER_LOG", "")

try:
    recorded = set()
    last_new = None
    if os.path.exists(LEDGER):
        with open(LEDGER, "rb") as fh:
            fh.seek(0, 2); _sz = fh.tell(); fh.seek(max(0, _sz - 1048576))
            _lines = fh.read().decode("utf-8", "replace").splitlines()
        if True:
            for line in _lines:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                nb = rec.get("new_boot")
                if nb:
                    recorded.add(nb)
                    last_new = nb

    sig_re = re.compile(r"\[([^\]]+)\].*SIGTERM.*boot=([0-9a-f]{8})")
    start_re = re.compile(r"\[([^\]]+)\].*starting.*boot=([0-9a-f]{8})")

    pending_sig = None  # (ts_str, boot) most recent unpaired SIGTERM
    pairs = []          # (sig_ts, sig_boot, start_ts, start_boot)
    last_start = None   # (ts_str, boot) of last starting line seen
    if LOG and os.path.exists(LOG):
        with open(LOG, "rb") as fh:
            fh.seek(0, 2); _sz = fh.tell(); fh.seek(max(0, _sz - 4194304))
            _lines = fh.read().decode("utf-8", "replace").splitlines()
        if True:
            for line in _lines:
                m = sig_re.search(line)
                if m:
                    pending_sig = (m.group(1), m.group(2))
                    continue
                m = start_re.search(line)
                if m:
                    last_start = (m.group(1), m.group(2))
                    if pending_sig is not None:
                        pairs.append((pending_sig[0], pending_sig[1],
                                      m.group(1), m.group(2)))
                        pending_sig = None

    out = []
    for sig_ts, sig_boot, start_ts, start_boot in pairs:
        if start_boot in recorded:
            continue
        try:
            dt = int((datetime.fromisoformat(start_ts)
                      - datetime.fromisoformat(sig_ts)).total_seconds())
        except Exception:
            dt = None
        out.append({"ts": start_ts, "old_boot": sig_boot,
                    "new_boot": start_boot, "downtime_s": dt})
        recorded.add(start_boot)
        last_new = start_boot

    # Fallback: current kernel boot is the keeper's last start but never
    # got a SIGTERM pair (e.g. the SIGTERM line rotated away).
    try:
        with open("/proc/sys/kernel/random/boot_id") as f:
            cur_boot = f.read().strip().split("-")[0]
    except Exception:
        cur_boot = None
    if (cur_boot and cur_boot != last_new and cur_boot not in recorded
            and last_start is not None and last_start[1] == cur_boot):
        out.append({"ts": last_start[0], "old_boot": last_new,
                    "new_boot": cur_boot, "downtime_s": None})
        recorded.add(cur_boot)
        last_new = cur_boot

    if out:
        with open(LEDGER, "a") as f:
            for rec in out:
                f.write(json.dumps(rec) + "\n")
except Exception:
    pass
PYEOF


# --- herdr endpoint (added 2026-12-04) ---------------------------------------
# The Herdr SSH endpoint (atlas account + loopback sshd) lives in /etc and
# the package layer, which a VM replacement wipes; the tunnel unit alone
# cannot restore it. When any cheap probe fails, run the home-resident
# reinstall script (idempotent; assets in ~/.atlas-brain/herdr/).
if ! id atlas >/dev/null 2>&1 || ! dpkg -s openssh-server >/dev/null 2>&1 \
   || [ ! -f /home/atlas/.ssh/authorized_keys ] \
   || ! ss -tln 2>/dev/null | grep -q '127.0.0.1:22 '; then
    if [ -x "$JB/bin/herdr-reinstall.sh" ]; then
        if "$JB/bin/herdr-reinstall.sh" >/dev/null 2>&1; then
            repairs="$repairs herdr-reinstalled"
        else
            echo "$(ts) helm-keepalive: herdr-reinstall.sh failed" >> "$LOG"
        fi
    fi
fi

# --- approved Atlas read-path ACL ----------------------------------------------
# VM replacement can recreate /home/hatch and drop its named traverse ACL while
# leaving workspace file ACLs intact. Restore only traverse on the two ancestors;
# never widen the workspace read-only grant. Verify the exact state file as Atlas.
atlas_access_problem=""
if [ -x "$JB/bin/atlas-home-traverse-guard.sh" ]; then
    if access_result="$(JB_ROOT="$JB" "$JB/bin/atlas-home-traverse-guard.sh" 2>&1)"; then
        case "$access_result" in
            restored-traverse-only:*) repairs="$repairs atlas-acl-restored" ;;
        esac
    else
        atlas_access_problem="$access_result"
        echo "$(ts) helm-keepalive: Atlas read-path repair failed:$atlas_access_problem" >> "$LOG"
    fi
else
    atlas_access_problem="atlas-home-traverse-guard-missing"
    echo "$(ts) helm-keepalive: Atlas read-path repair failed:$atlas_access_problem" >> "$LOG"
fi

# --- services ---------------------------------------------------------------
for u in $UNITS; do
    if ! systemctl is-active --quiet "$u"; then
        systemctl start "$u" >/dev/null 2>&1
        repairs="$repairs started:$u"
    fi
done

# --- verify -------------------------------------------------------------------
fail=""
systemctl is-active --quiet aibrain.service    || fail="$fail aibrain-inactive"
systemctl is-active --quiet helm-keeper.service || fail="$fail helm-keeper-inactive"
systemctl is-active --quiet aibrain-dashboard.service        || fail="$fail aibrain-dashboard-inactive"
systemctl is-active --quiet aibrain-dashboard-tunnel.service || fail="$fail aibrain-dashboard-tunnel-inactive"
systemctl is-active --quiet aibrain-herdr-tunnel.service || fail="$fail herdr-tunnel-inactive"
id atlas >/dev/null 2>&1 || fail="$fail herdr-atlas-user-missing"
ss -tln 2>/dev/null | grep -q '127.0.0.1:22 ' || fail="$fail herdr-sshd-down"
for u in $UNITS; do
    cmp -s "$CANON/$u" "$INSTALLED/$u" || fail="$fail unit-drift:$u"
    systemctl is-enabled --quiet "$u" 2>/dev/null || fail="$fail not-enabled:$u"
done
bc_ok || fail="$fail bc-missing"
[ -z "$rotate_problem" ] || fail="$fail $rotate_problem"
[ -z "$atlas_access_problem" ] || fail="$fail atlas-workspace-read-path"

if [ -z "$fail" ]; then
    echo 0 > "$FAILCOUNT_FILE"
    if [ -n "$repairs" ]; then
        echo "$(ts) helm-keepalive: repaired:$repairs; aibrain=active helm-keeper=active dashboard=active tunnel=active bc=ok" >> "$LOG"
    else
        echo "$(ts) helm-keepalive: ok healthy" >> "$LOG"
    fi
    exit 0
fi

n=0
[ -f "$FAILCOUNT_FILE" ] && n="$(cat "$FAILCOUNT_FILE" 2>/dev/null || echo 0)"
case "$n" in ''|*[!0-9]*) n=0 ;; esac
n=$((n + 1))
echo "$n" > "$FAILCOUNT_FILE"
echo "$(ts) helm-keepalive: FAIL after repair:$repairs; failures:$fail; consecutive=$n" >> "$LOG"
echo "helm-keepalive: verification failed:$fail (consecutive=$n)" >&2
exit 1
