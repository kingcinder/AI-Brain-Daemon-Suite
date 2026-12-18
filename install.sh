#!/bin/bash
# ⚠ DEPRECATED — LEGACY HERMES SHAPE ONLY (pen-test C12, 2026-12-18).
# This installer builds the superseded September/Hermes deployment
# (~/.hermes/workspace + deep-brain-kernel.py + root aibrain.service).
# The LIVE deployment (brain-daemon.sh + helm-keeper + dashboard/tunnels
# under systemd/) is rebuilt by the ordered runbook in RECOVERY.md —
# start there. Running this script therefore requires the explicit
# --legacy-hermes flag, so a tired operator cannot rebuild the dead
# shape by reflex during an incident.
#
# AI Brain Suite — Unified Installer (legacy Hermes shape)
# Deploys deep-brain-kernel.py (the async scheduler/pressure-supervisor
# engine) + skill packages + V4 core/ (locks, executive, sandbox, …) + aibrain-kernel.service.
#
# Hardened installer:
#   - set -euo pipefail; resolves its own directory so it runs from anywhere
#   - --help; unknown args fail fast
#   - single-instance flock so concurrent installs can't corrupt the deploy
#   - backs up the current workspace + unit and restores them via an ERR trap
#     if anything fails mid-deploy
#   - replace-style deploy of the five shipped targets (skills/, core/, tests/,
#     scripts/, kernel) so stale files never survive; the daemon's runtime state
#     dirs (e.g. $WS/memory/) are never touched
#   - pre-flight --check gates the deploy; skill-file-count sanity check
#   - TTY-safe conditional pause (never hangs CI); systemd-user-session
#     detection so containers/WSL degrade gracefully instead of failing late
#   - --refresh re-deploys the five shipped targets from the repo into the
#     existing workspace and restarts the daemon — no config change, no
#     re-enable (use after pulling new code, e.g. a new daemon job)
set -Eeuo pipefail  # -E errtrace: ERR trap must fire inside functions (F7)

# ── CLI / env ──────────────────────────────────────────────────────────────
# Non-interactive install: AIBRAIN_NONINTERACTIVE=1 or --yes skips the manual
# pause and still enables the service (use for CI / verification).
NONINTERACTIVE=0
REFRESH=0
LEGACY_HERMES=0
for arg in "$@"; do
  case "$arg" in
    --yes|-y|--noninteractive) NONINTERACTIVE=1 ;;
    --refresh) REFRESH=1 ;;
    --legacy-hermes) LEGACY_HERMES=1 ;;
    --help|-h)
        cat <<'EOF'
AI Brain Suite installer

Usage: ./install.sh --legacy-hermes [--refresh] [--yes|-y|--noninteractive] [--help|-h]

  --legacy-hermes
      REQUIRED. Acknowledges this installer builds only the superseded
      Hermes shape. The live deployment is rebuilt via RECOVERY.md.

  --refresh
      Re-deploy the suite from this repo into the existing
      ~/.hermes/workspace and restart aibrain-kernel.service — without touching
      the Hermes config, the unit file, or re-enabling. Use after pulling
      new repo code (e.g. a new daemon job like neuromod_update) so the
      live daemon picks it up in one command. Requires an existing install.

  --yes | -y | --noninteractive
      Fully unattended: no interactive pause; still enables the service.
      Same as AIBRAIN_NONINTERACTIVE=1.

  --help | -h
      Show this help and exit.

Deploys deep-brain-kernel.py, skills/, core/, tests/ and scripts/ into
~/.hermes/workspace/, patches aibrain-kernel.service's Environment=PATH=, registers
the skills with Hermes (Option B), and enables the systemd --user service.
The previous install is preserved at ~/.hermes/workspace.bak-aibrain-install
and restored automatically if the install fails.

Remove the suite later with ./uninstall.sh (restores the pre-install
.bak-aibrain-install backups where they exist).
EOF
        exit 0 ;;
    *)
        echo "Unknown argument: $arg (see --help)" >&2
        exit 2 ;;
  esac
done
if [ "${AIBRAIN_NONINTERACTIVE:-0}" = "1" ]; then
  NONINTERACTIVE=1
fi
if [ "$LEGACY_HERMES" -ne 1 ]; then
    echo "install.sh is DEPRECATED: it builds the superseded Hermes shape only." >&2
    echo "Rebuild the live deployment with the ordered runbook in RECOVERY.md." >&2
    echo "To build the legacy shape anyway, re-run with --legacy-hermes." >&2
    exit 2
fi

# Run from the suite directory regardless of how/where we were invoked.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Validate the suite layout up front — fail before we touch anything.
if [ ! -f "deep-brain-kernel.py" ] || [ ! -f "systemd/user/aibrain-kernel.service" ] || [ ! -d "skills" ]; then
    echo "Error: deep-brain-kernel.py, aibrain-kernel.service, or skills/ not found in current directory."
    echo "Run this script from inside the extracted suite directory."
    exit 1
fi

# Prerequisites (pen-test C18): fail fast with one clear message instead of
# scattered mid-run failures. Floors: bash >= 4 (associative arrays in
# brain-daemon.sh), python3 >= 3.11 (hashlib.file_digest, zoneinfo),
# jq >= 1.6. bc is required by dozens of skill scripts and was previously
# not checked at all — it arrived via an unverified cached .deb. flock
# (util-linux) guards concurrent installs. See DEPENDENCIES.md.
check_prerequisites() {
    local missing=0
    if [ "${BASH_VERSINFO[0]:-0}" -lt 4 ]; then
        echo "Error: bash >= 4 required (found ${BASH_VERSION:-unknown})." >&2
        missing=1
    fi
    for tool in jq bc flock python3 sha256sum; do
        if ! command -v "$tool" >/dev/null 2>&1; then
            echo "Error: $tool is required but not found on PATH." >&2
            echo "Install it via:  sudo apt install $tool   OR   brew install $tool" >&2
            missing=1
        fi
    done
    [ "$missing" -eq 0 ] || exit 1
    if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
        echo "Error: python3 >= 3.11 required (found $(python3 --version 2>&1))." >&2
        exit 1
    fi
    local jq_ver jq_major jq_minor
    jq_ver="$(jq --version 2>/dev/null | sed 's/^jq-//')"
    jq_major="${jq_ver%%.*}"; jq_minor="${jq_ver#*.}"; jq_minor="${jq_minor%%.*}"
    case "$jq_major$jq_minor" in *[!0-9]*|'')
        echo "Error: cannot parse jq version '$jq_ver' (need >= 1.6)." >&2; exit 1 ;;
    esac
    if [ "$jq_major" -lt 1 ] || { [ "$jq_major" -eq 1 ] && [ "$jq_minor" -lt 6 ]; }; then
        echo "Error: jq >= 1.6 required (found $jq_ver)." >&2
        exit 1
    fi
    echo "Prerequisites OK: bash $BASH_VERSION, $(python3 --version 2>&1), jq $jq_ver, bc present."
}
check_prerequisites

[ -n "${HOME:-}" ] || { echo "Error: HOME is not set." >&2; exit 1; }

# ── Paths / rollback state ──────────────────────────────────────────────────
WS="$HOME/.hermes/workspace"
BK="$HOME/.hermes/workspace.bak-aibrain-install"
UNIT_FILE="$HOME/.config/systemd/user/aibrain-kernel.service"
UNIT_BK="$UNIT_FILE.bak-aibrain-install"

ROLLED_BACK=0
BK_CREATED=0
UNIT_BK_CREATED=0
WS_PREEXISTED=0
SYSTEMD_OK=0
[ -d "$WS" ] && WS_PREEXISTED=1

# Restore the previous install if anything fails mid-deploy. Idempotent.
# Intentional `exit 1` paths that should NOT roll back (e.g. the service
# failing to activate — the deploy is valid, the environment is not) call
# `exit` directly, which does not fire the ERR trap.
rollback() {
    [ "$ROLLED_BACK" -eq 1 ] && return 0
    ROLLED_BACK=1
    echo ""
    echo "--- Rolling back to the previous install ---"
    if [ "$BK_CREATED" -eq 1 ] && [ -d "$BK" ] && [ ! -L "$BK" ] && [ ! -L "$WS" ]; then
        rm -rf "$WS"
        mv "$BK" "$WS"
        echo "  restored workspace from $BK"
    elif [ "$WS_PREEXISTED" -eq 0 ]; then
        rm -rf "$WS"
        echo "  removed partial workspace (no previous install to restore)"
    else
        echo "  existing workspace left as-is (backup was not created)"
    fi
    if [ "$UNIT_BK_CREATED" -eq 1 ] && [ -f "$UNIT_BK" ]; then
        cp "$UNIT_BK" "$UNIT_FILE"
        echo "  restored aibrain-kernel.service from $UNIT_BK"
    fi
    echo "Rollback complete."
}
trap rollback ERR

# ── deploy_workspace: replace-style deploy of the five shipped targets ─────
# Wipe and re-copy only the five shipped targets (deep-brain-kernel.py,
# skills/, core/, tests/, scripts/) so no stale files survive from older
# versions. Everything the daemon writes at runtime (e.g. $WS/memory/,
# $WS/state/) is never touched. Shared by the install path (Step 2+3) and
# --refresh so the shipped-target list can't drift between the two.
# Reject symlinks in anything we are about to copy (pen-test C18): cp -r
# preserves links as links and chmod follows them, so a link planted in
# the checkout would deploy into the workspace and be executed/written
# through by the daemon. There are no legitimate symlinks in the shipped
# targets; abort listing the first offender.
reject_symlinks() {
    local link
    for target in "$@"; do
        [ -e "$target" ] || continue
        if [ -L "$target" ]; then
            echo "Error: refusing to deploy symlinked target: $target" >&2
            exit 1
        fi
        link="$(find "$target" -type l -print -quit 2>/dev/null)"
        if [ -n "$link" ]; then
            echo "Error: refusing to deploy tree containing a symlink: $link" >&2
            exit 1
        fi
    done
}

# Multi-generation workspace backup (pen-test C12): the previous backup is
# rotated to a timestamped generation instead of rm -rf'd, so a --refresh
# no longer destroys the original pre-install restore point. $BK always
# holds the newest backup (rollback/uninstall semantics unchanged); older
# generations are kept, newest 3 rotated generations retained.
backup_workspace() {
    if [ -L "$WS" ] || [ -L "$BK" ]; then
        echo "Error: refusing to back up through a symlink ($WS / $BK)." >&2
        exit 1
    fi
    if [ -d "$BK" ]; then
        local gen
        gen="$BK.$(date -u +%Y%m%dT%H%M%SZ)-$$"
        mv "$BK" "$gen"
        echo "  rotated previous backup -> $gen"
        # Prune rotated generations beyond the newest 3.
        local -a gens=()
        local d
        for d in "$BK".20*; do
            [ -d "$d" ] && [ ! -L "$d" ] && gens+=("$d")
        done
        if [ "${#gens[@]}" -gt 3 ]; then
            local i prune=$((${#gens[@]} - 3))
            # gens are in glob (lexicographic = chronological) order.
            for ((i = 0; i < prune; i++)); do
                rm -rf "${gens[$i]}"
                echo "  pruned old backup generation ${gens[$i]}"
            done
        fi
    fi
    cp -a --no-preserve=ownership "$WS" "$BK"
    BK_CREATED=1
    echo "  backed up existing workspace -> $BK"
}

# Record exactly what was deployed (pen-test C18 update integrity): the
# checkout commit, or an honest "unknown". AIBRAIN_EXPECTED_COMMIT, when
# set by the operator, is verified before deploy in check_expected_commit.
check_expected_commit() {
    [ -n "${AIBRAIN_EXPECTED_COMMIT:-}" ] || return 0
    local head=""
    head="$(git rev-parse HEAD 2>/dev/null || true)"
    if [ "$head" != "$AIBRAIN_EXPECTED_COMMIT" ]; then
        echo "Error: checkout HEAD (${head:-not a git checkout}) != AIBRAIN_EXPECTED_COMMIT ($AIBRAIN_EXPECTED_COMMIT)." >&2
        echo "Refusing to deploy an unverified checkout." >&2
        exit 1
    fi
    echo "  verified checkout commit $head"
}

deploy_workspace() {
    reject_symlinks deep-brain-kernel.py skills core tests scripts
    check_expected_commit
    if [ -L "$WS" ]; then
        echo "Error: refusing to deploy into symlinked workspace: $WS" >&2
        exit 1
    fi
    rm -rf "$WS/deep-brain-kernel.py" "$WS/skills" "$WS/core" "$WS/tests" "$WS/scripts"
    cp deep-brain-kernel.py "$WS/deep-brain-kernel.py"
    cp -R skills "$WS/skills"
    # V4.0: foundation + executive function live under core/ (Phase 1–2)
    if [ -d core ]; then
        cp -R core "$WS/core"
    fi
    # Verification region: the declared-test harnesses ship with the suite so
    # verification-memory can run them in a deployed workspace, not just the repo.
    if [ -d tests ]; then
        cp -R tests "$WS/tests"
    fi
    # Dashboard + verification scripts (serve-dashboard.sh, dashboard-server.py,
    # ci-gate.sh, deep-verify.sh): the deployed tests reference $ROOT/scripts/*,
    # so shipping scripts/ keeps the deployed tree self-consistent (the dashboard
    # tests resolve ROOT relative to the test file and call serve-dashboard.sh).
    if [ -d scripts ]; then
        cp -R scripts "$WS/scripts"
        # Python bytecode cache is runtime-generated, not source — keep the
        # deployed tree pristine.
        rm -rf "$WS/scripts/__pycache__"
    fi
    # chmod regular files only (-type f): chmod follows symlinks, and a
    # link that slipped past reject_symlinks must not chmod its target.
    [ ! -L "$WS/deep-brain-kernel.py" ] && chmod +x "$WS/deep-brain-kernel.py"
    find "$WS/skills" -type f -name "*.sh" -exec chmod +x {} \;
    find "$WS/core" -type f -name "*.sh" -exec chmod +x {} \; 2>/dev/null || true
    find "$WS/tests" -type f -name "*.sh" -exec chmod +x {} \; 2>/dev/null || true
    find "$WS/scripts" -type f -name "*.sh" -exec chmod +x {} \; 2>/dev/null || true
    # Deployed-commit stamp: ties the deployed tree to a checkout revision.
    local stamp_head stamp_dirty="unknown"
    stamp_head="$(git rev-parse HEAD 2>/dev/null || echo unknown)"
    if [ "$stamp_head" != "unknown" ]; then
        if [ -n "$(git status --porcelain 2>/dev/null)" ]; then
            stamp_dirty="dirty"
        else
            stamp_dirty="clean"
        fi
    fi
    {
        echo "commit=$stamp_head"
        echo "checkout=$stamp_dirty"
        echo "deployed_utc=$(date -u +%Y%m%dT%H%M%SZ)"
        echo "shape=legacy-hermes (install.sh; live shape: RECOVERY.md)"
    } > "$WS/.aibrain-deployed-commit"
    echo "  stamped deployed commit: $stamp_head ($stamp_dirty checkout)"
}

# ── systemd --user availability ─────────────────────────────────────────────
# A live user manager is present iff the private socket exists under
# $XDG_RUNTIME_DIR. Containers, WSL, and not-yet-logged-in sessions lack it;
# there the deploy still completes and the user enables the service later.
# Defined here (not near Step 6) because --refresh below also uses it.
systemd_available() {
    command -v systemctl >/dev/null 2>&1 || return 1
    [ -n "${XDG_RUNTIME_DIR:-}" ] || return 1
    [ -S "$XDG_RUNTIME_DIR/systemd/private" ] || return 1
    return 0
}

# ── --refresh mode ──────────────────────────────────────────────────────────
# Re-deploy the five shipped targets from this repo into the existing
# workspace and restart the daemon — no Hermes config merge, no unit-file
# copy/PATH patch, no re-enable. Use after pulling new repo code (e.g. a new
# daemon job like neuromod_update) so the live daemon picks it up in one
# command. Same flock + backup/rollback discipline as install.
if [ "${REFRESH:-0}" = "1" ]; then
    if [ ! -d "$WS" ]; then
        echo "Error: no workspace at $WS — run ./install.sh first." >&2
        exit 1
    fi
    echo "--- Refresh: Re-deploying suite into $WS ---"
    # Same single-instance guard as install.
    exec 9>"$HOME/.hermes/.aibrain-install.lock"
    if ! flock -n 9; then
        echo "Error: another install/refresh is already running (lock held)." >&2
        exit 1
    fi
    # Reject a symlinked checkout before touching the existing install.
    reject_symlinks deep-brain-kernel.py skills core tests scripts
    # Back up the current workspace so a mid-deploy failure can roll back
    # (multi-generation: the prior backup is rotated, never destroyed).
    backup_workspace
    # Replace-style deploy of the five shipped targets only (shared helper —
    # the unit file and the Hermes config are deliberately untouched).
    deploy_workspace
    # Gate the refresh on the same pre-flight check the install uses.
    echo "--- Refresh: Pre-flight --check ---"
    if ! WORKSPACE="$WS" python3 "$WS/deep-brain-kernel.py" --check; then
        echo ""
        echo "Refresh pre-flight check reported problems (see above)." >&2
        echo "Rolling back to the previous workspace." >&2
        rollback
        exit 1
    fi
    # Deploy-count sanity (same as install).
    REPO_SKILL_FILES=$(find skills -type f | wc -l)
    DEPLOYED_SKILL_FILES=$(find "$WS/skills" -type f | wc -l)
    if [ "$REPO_SKILL_FILES" -eq "$DEPLOYED_SKILL_FILES" ]; then
        echo "  OK: $DEPLOYED_SKILL_FILES skill files deployed (matches repo)."
    else
        echo "  WARN: skill file count mismatch (repo $REPO_SKILL_FILES vs deployed $DEPLOYED_SKILL_FILES)."
    fi
    # Restart the running daemon onto the new code (no enable, no unit edit).
    if systemd_available; then
        echo "--- Refresh: Restarting aibrain-kernel.service ---"
        systemctl --user restart aibrain-kernel.service
        sleep 1
        if systemctl --user is-active --quiet aibrain-kernel.service; then
            echo "Refresh complete: workspace re-deployed and daemon restarted."
            systemctl --user status aibrain-kernel.service --no-pager | head -n 5 || true
            echo "Tail logs with: journalctl --user -u aibrain-kernel.service -f"
        else
            echo "Refresh error: aibrain-kernel.service failed to restart." >&2
            echo "Check: journalctl --user -u aibrain-kernel.service -e" >&2
            exit 1
        fi
    else
        echo "--- Refresh: no systemd --user session detected (container/WSL) ---"
        echo "  Workspace re-deployed. Restart the daemon manually once a user session exists:"
        echo "    systemctl --user restart aibrain-kernel.service"
    fi
    if [ -d "$BK" ]; then
        echo "Note: previous workspace preserved at $BK — remove it with: rm -rf $BK"
    fi
    exit 0
fi

echo "--- Step 1: Initializing Workspace ---"
mkdir -p "$WS/skills"
mkdir -p "$WS/core"
mkdir -p "$HOME/.config/systemd/user/"

# Single-instance guard: only one install at a time may touch the workspace.
# The lock fd stays open for the whole script and releases on exit.
exec 9>"$HOME/.hermes/.aibrain-install.lock"
if ! flock -n 9; then
    echo "Error: another install is already running (lock ~/.hermes/.aibrain-install.lock is held)." >&2
    exit 1
fi

# Back up the current state so a mid-deploy failure can be rolled back.
# Gate on WS_PREEXISTED (captured BEFORE Step 1's mkdir -p below creates the
# workspace): a fresh install must not back up its own just-created skeleton,
# or the "previous workspace preserved" note would be a lie and uninstall
# would later "restore" that skeleton (or a --refresh overwrite of it) as if
# it were pre-existing state.
reject_symlinks deep-brain-kernel.py skills core tests scripts
if [ "$WS_PREEXISTED" -eq 1 ]; then
    backup_workspace
fi
if [ -f "$UNIT_FILE" ] && [ ! -L "$UNIT_FILE" ]; then
    # Rotate a previous unit backup instead of overwriting it.
    if [ -f "$UNIT_BK" ]; then
        mv "$UNIT_BK" "$UNIT_BK.$(date -u +%Y%m%dT%H%M%SZ)-$$"
    fi
    cp "$UNIT_FILE" "$UNIT_BK"
    UNIT_BK_CREATED=1
    echo "  backed up existing unit -> $UNIT_BK"
fi

echo "--- Step 2: Deploying Artifacts ---"
# Replace-style deploy of the five shipped targets (shared deploy_workspace
# helper — also used by --refresh, so the shipped-target list can't drift)
# plus the unit file. Wiping only the shipped targets means no stale files
# survive from older versions; everything the daemon writes at runtime
# (e.g. $WS/memory/, $WS/state/) is never touched.
cp systemd/user/aibrain-kernel.service "$UNIT_FILE"
deploy_workspace

echo "--- Step 3: Configuring Permissions ---"
# Permissions are applied inside deploy_workspace (shared with --refresh).

echo "--- Step 3.5: Initializing Per-Skill State ---"
# Initiative 9: every skill's install.sh (init mode) creates its state files
# with defaults. Runs against the deployed workspace, non-interactive.
if [ -x "$WS/core/skill-init/init-all-skills.sh" ]; then
    WORKSPACE="$WS" bash "$WS/core/skill-init/init-all-skills.sh" --workspace "$WS" --yes || \
        echo "  WARN: per-skill init reported failures (state files can be re-seeded later)."
else
    echo "  WARN: core/skill-init/init-all-skills.sh not deployed — skipping per-skill init."
fi

echo "--- Step 4: Host Prerequisites (see SETUP_COMMANDS.md for detail) ---"
echo "Checking PSI (pressure-based deferral)..."
if [ -r /proc/pressure/memory ] && [ -r /proc/pressure/cpu ]; then
    echo "  OK: /proc/pressure/memory and /proc/pressure/cpu are readable."
else
    echo "  WARN: PSI unavailable — the daemon will run fine, but pressure-based"
    echo "        deferral for spawn jobs will be a passive no-op. See SETUP_COMMANDS.md §1."
fi
echo "Checking cgroup v2..."
if [ "$(stat -fc %T /sys/fs/cgroup 2>/dev/null)" = "cgroup2fs" ]; then
    echo "  OK: cgroup2fs is the active hierarchy."
else
    echo "  WARN: cgroup v2 (unified) doesn't appear active — CPU throttling under"
    echo "        pressure will be disabled, everything else still works. See SETUP_COMMANDS.md §2."
fi
echo "Checking GPU VRAM tooling..."
if command -v nvidia-smi >/dev/null 2>&1; then
    echo "  OK: nvidia-smi found."
elif command -v rocm-smi >/dev/null 2>&1; then
    echo "  OK: rocm-smi found — verify its JSON output matches what the script expects (SETUP_COMMANDS.md §3)."
elif command -v vulkaninfo >/dev/null 2>&1; then
    echo "  OK: vulkaninfo found — the kernel's primary VRAM path (heap-budget parsing, SETUP_COMMANDS.md §3)."
else
    echo "  WARN: none of nvidia-smi, rocm-smi, or vulkaninfo found — VRAM-based spawn deferral will"
    echo "        fail open (never blocks). Fine if you don't run local GPU inference."
fi

echo "Checking Python runtime..."
if [ -x /usr/bin/python3 ]; then
    echo "  OK: /usr/bin/python3 is available."
else
    echo "  ERROR: /usr/bin/python3 is missing, but aibrain-kernel.service ExecStart is hardcoded"
    echo "         to use that interpreter."
    echo "         Either install python3 there or update the service file before enabling."
    exit 1
fi

echo "--- Step 5: Pre-flight Check ---"
if ! WORKSPACE="$HOME/.hermes/workspace" python3 "$WS/deep-brain-kernel.py" --check; then
    echo ""
    echo "Pre-flight check reported problems (see above)."
    echo "Fix them before enabling the service, then re-run this script."
    rollback
    exit 1
fi
# Deploy-count sanity: the deployed skill tree should mirror the repo exactly.
REPO_SKILL_FILES=$(find skills -type f | wc -l)
DEPLOYED_SKILL_FILES=$(find "$WS/skills" -type f | wc -l)
if [ "$REPO_SKILL_FILES" -eq "$DEPLOYED_SKILL_FILES" ]; then
    echo "  OK: $DEPLOYED_SKILL_FILES skill files deployed (matches repo)."
else
    echo "  WARN: skill file count mismatch (repo $REPO_SKILL_FILES vs deployed $DEPLOYED_SKILL_FILES)."
fi

echo ""
# ── resolve_tool_path: build the Environment=PATH= value for aibrain-kernel.service ─
# systemd --user services do NOT inherit your interactive shell's PATH
# (unit-file gotcha (a)), so the deployed unit's PATH must list every tool the
# daemon shells out to. This dedupe-preserving join of the base PATH onto the
# resolved dirs of each tool replaces the old manual 'edit the service file'
# install step. nvidia-smi/rocm-smi are portability fallbacks only (not
# expected on this box's RX 5700 XT / RDNA1 hardware) — included if present.
resolve_tool_path() {
    # Safe PATH (C7): system dirs first; user-writable %h/.local/bin LAST.
    local base="/usr/local/bin:/usr/bin:/bin"
    local extra=""
    for tool in hermes jq bc curl python3 vulkaninfo nvidia-smi rocm-smi; do
        if p=$(command -v "$tool" 2>/dev/null); then
            # Only absolute tool paths may be baked into the unit PATH;
            # a relative PATH hit is exactly the poisoned-PATH case.
            case "$p" in
                /*) extra="$extra:$(dirname "$p")" ;;
                *) echo "  WARN: ignoring non-absolute $tool resolution: $p" >&2 ;;
            esac
        fi
    done
    python3 - "$base" "$extra" <<'PY'
import sys
base, extra = sys.argv[1], sys.argv[2]
seen = []
for p in (base + ":" + extra).split(":"):
    if p and p not in seen:
        seen.append(p)
seen.append("%h/.local/bin")
print(":".join(seen))
PY
}

echo "--- Step 5.5: Auto-configuring aibrain-kernel.service PATH ---"
# Resolve every tool the daemon shells out to and patch the DEPLOYED unit's
# Environment=PATH= line, so no manual service-file edit is needed. The repo
# template keeps %h/.local/bin; the resolved tool dirs are appended after it.
# The `|| base` fallback guards the bare assignment under set -e: resolve_tool_path
# invokes bare `python3`, which may legitimately be absent from PATH (Step 4
# checks the absolute /usr/bin/python3; MISSING_TOOLS below lists python3) —
# without the fallback a missing PATH entry would abort and spuriously roll
# back a fully valid deploy.
AUTO_PATH=$(resolve_tool_path) || AUTO_PATH="/usr/local/bin:/usr/bin:/bin:%h/.local/bin"
# The PATH is written into the unit via sed; a resolved dir containing the
# sed delimiter, replacement metacharacter, or a newline would corrupt or
# inject into the unit. Fall back to the safe base instead.
case "$AUTO_PATH" in
    *'|'*|*'&'*|*$'\n'*)
        echo "  WARN: resolved PATH contains unsafe characters — using base PATH."
        AUTO_PATH="/usr/local/bin:/usr/bin:/bin:%h/.local/bin" ;;
esac
if [ -f "$UNIT_FILE" ]; then
    if grep -q '^Environment=PATH=' "$UNIT_FILE"; then
        sed -i "s|^Environment=PATH=.*|Environment=PATH=$AUTO_PATH|" "$UNIT_FILE"
        if grep -Fq "Environment=PATH=$AUTO_PATH" "$UNIT_FILE"; then
            echo "  OK: patched Environment=PATH= in $UNIT_FILE"
            echo "      -> $AUTO_PATH"
        else
            echo "  WARN: PATH patch did not verify — check $UNIT_FILE manually."
        fi
    else
        echo "  WARN: no Environment=PATH= line found in $UNIT_FILE — add one manually."
    fi
else
    echo "  WARN: $UNIT_FILE not deployed (did Step 2 fail?) — PATH auto-config skipped."
fi

# Convenience note (informational only — no pause for these):
#   cgroup delegation check: systemctl --user show -p DelegateControllers aibrain-kernel.service
#   Nice=-5 trade-off: reconsider that unit line if the machine feels laggy during spawn jobs

echo ""
echo "--- Step 5.6: Registering suite skills with Hermes Agent (Option B) ---"
# Zero-copy registration: point Hermes' skills.external_dirs at the workspace
# deploy (HERMES_COMPATIBILITY.md, Option B) so the 11 brain skills load as
# source=local without the scan-gated `hermes skills install <url>` path.
# Idempotent: no change when the path is already configured. Backs up the
# config before the first merge.
if command -v hermes >/dev/null 2>&1; then
    HERMES_CONFIG="$HOME/.hermes/config.yaml"
    # shellcheck disable=SC2088  # literal config-entry string; tilde must NOT expand
    EXT_DIR="~/.hermes/workspace/skills"
    if [ -f "$HERMES_CONFIG" ]; then
        # `if RESULT=$(...)` instead of a bare assignment: under set -e a
        # non-zero python exit (read-only config, write failure) would abort
        # the whole install; this routes it to the WARN case instead.
        if RESULT=$(python3 - "$HERMES_CONFIG" "$EXT_DIR" <<'PY'
import sys, pathlib, shutil, re

cfg_path, ext = sys.argv[1], sys.argv[2]
cfg = pathlib.Path(cfg_path)
lines = cfg.read_text().splitlines()

ext_found = False
skills_idx = None
ext_idx = None
for i, line in enumerate(lines):
    if not ext_found and line.strip().startswith("- ") and ext in line:
        ext_found = True
    # Block-style anchors only (Hermes writes block style, verified on this
    # host at exactly 2-space indent). Deliberately NOT relaxed to match
    # inline forms ("skills: {}", "external_dirs: [...]"): the merge inserts
    # block-style children after the matched line, which would corrupt an
    # inline map/list into invalid YAML. Missing an inline form is harmless;
    # corrupting it is not.
    if re.match(r'^skills:\s*$', line):
        skills_idx = i
    if re.match(r'^\s{2}external_dirs:\s*$', line):
        ext_idx = i

if ext_found:
    print("already")
    sys.exit(0)

bak = cfg_path + ".bak-aibrain-install"
if not pathlib.Path(bak).exists():
    shutil.copy2(cfg_path, bak)

def item_indent(line):
    m = re.match(r'^(\s*)- ', line)
    return m.group(1) if m else "  "

if ext_idx is not None:
    # Append to the existing external_dirs list, matching the indent of the
    # items Hermes itself writes (2-space: "  - path" — verified in the
    # live ~/.hermes/config.yaml). Walk past every list item after the key
    # and insert before the next non-item line.
    j = ext_idx + 1
    indent = "  "
    while j < len(lines) and re.match(r'^\s*- ', lines[j]):
        indent = item_indent(lines[j])
        j += 1
    lines.insert(j, f"{indent}- {ext}")
elif skills_idx is not None:
    lines.insert(skills_idx + 1, "  external_dirs:")
    lines.insert(skills_idx + 2, "  - " + ext)
elif any(re.match(r'^skills:', l) for l in lines):
    # A non-block "skills" form (e.g. inline "skills: {}") that the anchors
    # above didn't match. Conservative no-op: block insertion after an inline
    # map would corrupt it, and appending a duplicate skills: key would be
    # silently clobbered under last-wins YAML parsing (and for an inline
    # external_dirs: [...] it would lose the merge entirely). Hermes writes
    # block style, so this only guards a form it doesn't produce.
    print("skills-inline-skipped")
    sys.exit(0)
else:
    lines += ["", "skills:", "  external_dirs:", "  - " + ext]

cfg.write_text("\n".join(lines) + "\n")
print("merged")
PY
); then
            :
        else
            RESULT="merge-failed"
        fi
        case "$RESULT" in
            already) echo "  OK: skills.external_dirs already points at $EXT_DIR (no change)." ;;
            merged)  echo "  OK: skills.external_dirs -> $EXT_DIR written to $HERMES_CONFIG (backup: $HERMES_CONFIG.bak-aibrain-install)." ;;
            skills-inline-skipped) echo "  WARN: ~/.hermes/config.yaml has an inline 'skills:' form — not merging."
                echo "        (Hermes writes block style; add skills.external_dirs manually per HERMES_COMPATIBILITY.md Option B.)" ;;
            *)       echo "  WARN: skill registration produced an unexpected result ($RESULT) — see HERMES_COMPATIBILITY.md Option B." ;;
        esac
    else
        echo "  WARN: no $HERMES_CONFIG — Hermes has no config yet; run `hermes` once or add"
        echo "        skills.external_dirs per HERMES_COMPATIBILITY.md Option B."
    fi
else
    echo "  WARN: hermes not on PATH — skipping skill registration. The suite still runs;"
    echo "        spawn jobs use SPAWN_PROVIDER=local|agentloop instead (no harness needed)."
fi

echo ""
# The PATH gotcha is auto-handled now (Step 5.5). Only pause when a tool the
# daemon needs is genuinely missing and the user may want to fix it first.
# The pause is TTY-only: with no terminal (CI, pipes) it degrades to a note
# instead of aborting on an EOF'd `read`.
MISSING_TOOLS=""
for tool in hermes jq curl python3 vulkaninfo; do
    command -v "$tool" >/dev/null 2>&1 || MISSING_TOOLS="$MISSING_TOOLS $tool"
done
if [ -n "$MISSING_TOOLS" ]; then
    echo "NOTE: not found on PATH:$MISSING_TOOLS"
    echo "      (warnings only — the daemon degrades gracefully, but spawn jobs / VRAM"
    echo "      checks need these; add them to Environment=PATH= in $UNIT_FILE manually"
    echo "      or export PATH before starting the service.)"
    if [ "$NONINTERACTIVE" -eq 1 ] || [ ! -t 0 ]; then
        echo "(noninteractive or no TTY) continuing with warnings"
    else
        read -r -p "Press Enter to continue (or Ctrl-C to fix $UNIT_FILE first): " _ || true
    fi
else
    echo "All daemon tools found on PATH — no manual service-file edit needed."
fi

# systemd_available() is defined near the top of the script (the --refresh
# branch and the install path below both use it).

if systemd_available; then
    # shellcheck disable=SC2034  # documents the systemd-integration outcome
    SYSTEMD_OK=1
    echo "--- Step 6: Systemd Integration ---"
    systemctl --user daemon-reload
    echo "--- Step 7: Activation ---"
    systemctl --user enable --now aibrain-kernel.service
    echo "--- Step 8: Verification & Status ---"
    sleep 1
    if systemctl --user is-active --quiet aibrain-kernel.service; then
        echo "Installation Successful: Suite is active."
        systemctl --user status aibrain-kernel.service --no-pager | head -n 5 || true
        echo ""
        echo "Tail logs with: journalctl --user -u aibrain-kernel.service -f"
        systemctl --user show -p DelegateControllers aibrain-kernel.service || true
        echo "Confirm cgroup delegation: systemctl --user show -p DelegateControllers aibrain-kernel.service"
        echo "Let it run at least a full day before removing old cron entries, so every"
        echo "once-daily job gets a chance to fire and be observed succeeding — see"
        echo "BRAIN_DAEMON_SCHEDULE.md for the old-cron -> new-daemon mapping."
    else
        echo "Installation Error: Suite failed to activate."
        echo "Check: journalctl --user -u aibrain-kernel.service -e"
        exit 1
    fi
else
    echo ""
    echo "--- Step 6/7: Systemd Integration (skipped) ---"
    echo "  WARN: no systemd --user session detected (container/WSL, or not logged in)."
    echo "        The deploy is complete. Enable the service once a user session exists:"
    echo "          systemctl --user daemon-reload"
    echo "          systemctl --user enable --now aibrain-kernel.service"
    echo "--- Step 8: Deploy Complete (service not activated) ---"
    echo "  Workspace: $WS"
    echo "  Unit:      $UNIT_FILE (PATH already patched)"
fi

# Hermes skill visibility check — runs whether or not systemd was available,
# so the README quickstart's promise (install.sh verifies the registration)
# holds on containers/WSL too.
if command -v hermes >/dev/null 2>&1; then
    SKILL_COUNT=$(hermes skills list 2>/dev/null | grep -coE 'acc-error-memory|amygdala-memory|anterior-cingulate-memory|basal-ganglia-memory|cerebellum-memory|heartbeat-memory|hippocampus-memory|insula-memory|prefrontal-cortex-memory|social-memory|vta-memory' || echo "0")
    echo "Hermes skills: $SKILL_COUNT/11 brain skills visible to hermes skills list"
fi

echo ""
if [ -d "$BK" ]; then
    echo "Note: previous workspace preserved at $BK — remove it with: rm -rf $BK"
fi
