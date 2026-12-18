#!/bin/bash
# check-tier.sh — Phase 5: evaluate current autonomy tier against graduation criteria.
#
# Reads the live graduation state and determines whether the system qualifies
# for tier promotion or should be demoted.  This is the machine-readable
# enforcement of the trust ladder defined in autonomy-tiers.json.
#
# Usage:
#   check-tier.sh [--workspace PATH]
#
# Output: JSON with current tier, eligibility for next tier, and reasons.
set -euo pipefail

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
TIERS_FILE="$SELF_DIR/autonomy-tiers.json"
STATE_FILE="$WORKSPACE/memory/self-mod/autonomy-tiers-state.json"
GRAD_FILE="$WORKSPACE/memory/self-mod/graduation-streak.json"
AUTO_STATE="$WORKSPACE/memory/self-mod/autonomy-state.json"

PROMOTE=0
DEMOTE=0
SIGN_STATE=0
REASON=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace) WORKSPACE="$2"; STATE_FILE="$WORKSPACE/memory/self-mod/autonomy-tiers-state.json"; GRAD_FILE="$WORKSPACE/memory/self-mod/graduation-streak.json"; AUTO_STATE="$WORKSPACE/memory/self-mod/autonomy-state.json"; shift 2 ;;
    --promote) PROMOTE=1; shift ;;
    --demote) DEMOTE=1; shift ;;
    --sign-state) SIGN_STATE=1; shift ;;
    --reason) REASON="$2"; shift 2 ;;
    *) echo "check-tier: unknown option: $1" >&2; exit 2 ;;
  esac
done

# HMAC-signed tier state (C17): memory/self-mod/.autonomy-key (0600,
# O_EXCL) keys an HMAC-SHA256 over the canonical state JSON (minus the
# "sig" field). Unsigned or badly-signed state is CLAMPED to tier 0 and
# cannot promote; --sign-state is the operator re-signing path after a
# hand edit. Kill-switch also blocks promotion.
sign_tier_state() {
  python3 - "$STATE_FILE" "$WORKSPACE/memory/self-mod/.autonomy-key" <<'PYEOF'
import hashlib, hmac, json, os, secrets, sys
state_path, key_path = sys.argv[1], sys.argv[2]
os.makedirs(os.path.dirname(key_path), exist_ok=True)
try:
    fd = os.open(key_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    key = secrets.token_hex(32)
    os.write(fd, (key + "\n").encode()); os.fsync(fd); os.close(fd)
except FileExistsError:
    if os.path.islink(key_path):
        sys.exit("check-tier: autonomy key is a symlink; refusing")
    key = open(key_path).read().strip()
    if len(key) < 32:
        sys.exit("check-tier: autonomy key empty/short; refusing")
    os.chmod(key_path, 0o600)
state = json.load(open(state_path))
state.pop("sig", None)
canonical = json.dumps(state, sort_keys=True, separators=(",", ":")).encode()
state["sig"] = hmac.new(key.encode(), canonical, hashlib.sha256).hexdigest()
tmp = state_path + ".tmp"
with open(tmp, "w") as fh:
    json.dump(state, fh, indent=2); fh.write("\n")
os.rename(tmp, state_path)
PYEOF
}

# Initialize tier state if missing (signed at birth)
if [ ! -f "$STATE_FILE" ]; then
  mkdir -p "$(dirname "$STATE_FILE")"
  jq -nc '{
    current_tier: 0,
    tier_achieved_at: null,
    consecutive_clean: 0,
    rollbacks_in_window: 0,
    last_rollback_at: null,
    verification_pass_rate: 0.0,
    daemon_healthy_days: 0,
    graduation_evaluated_at: null
  }' > "$STATE_FILE"
  sign_tier_state
fi

if [ "$SIGN_STATE" -eq 1 ]; then
  sign_tier_state
  echo "check-tier: tier state signed"
  exit 0
fi

RESULT_JSON=$(python3 - "$TIERS_FILE" "$STATE_FILE" "$GRAD_FILE" "$AUTO_STATE" "$WORKSPACE" <<'PYEOF'
import hashlib, hmac, json, os, sys
from pathlib import Path

tiers_file = Path(sys.argv[1])
state_file = Path(sys.argv[2])
grad_file = Path(sys.argv[3])
auto_file = Path(sys.argv[4])

tiers = json.loads(tiers_file.read_text())["tiers"]
state = json.loads(state_file.read_text()) if state_file.exists() else {
    "current_tier": 0, "consecutive_clean": 0, "rollbacks_in_window": 0,
    "verification_pass_rate": 0.0, "daemon_healthy_days": 0
}

# Enrich state from graduation-tracker
grad = {}
if grad_file.exists():
    try:
        grad = json.loads(grad_file.read_text())
    except Exception:
        pass
# Graduation tracker is authoritative when present: a max() high-water
# mark would never decrease after a streak reset.
if "clean_streak" in grad:
    state["consecutive_clean"] = grad.get("clean_streak", 0)

# Enrich from autonomy-state
auto = {}
if auto_file.exists():
    try:
        auto = json.loads(auto_file.read_text())
    except Exception:
        pass

# Verify HMAC; unsigned/forged tier state clamps to tier 0 (supervised).
state_signed = False
try:
    _key = open(os.path.join(sys.argv[5], "memory", "self-mod",
                             ".autonomy-key")).read().strip()
    _unsigned = {k: v for k, v in state.items() if k != "sig"}
    _canonical = json.dumps(_unsigned, sort_keys=True,
                            separators=(",", ":")).encode()
    _expected = hmac.new(_key.encode(), _canonical,
                         hashlib.sha256).hexdigest()
    state_signed = len(_key) >= 32 and hmac.compare_digest(
        str(state.get("sig", "")), _expected)
except Exception:
    state_signed = False
# Both kill-switch locations honored (docs/helm-queue-auth.md).
kill_switch = os.path.exists(
    os.environ.get("BRAIN_KILL_SWITCH_FILE")
    or os.path.join(sys.argv[5], "memory", "KILL_SWITCH")) or os.path.exists(
    os.environ.get("AIBRAIN_KILL_SWITCH_FILE")
    or os.path.expanduser("~/.atlas-brain/KILL_SWITCH"))
current_tier = state.get("current_tier", 0)
if not isinstance(current_tier, int) or isinstance(current_tier, bool) \
        or current_tier < 0:
    current_tier = 0
    state_signed = False
if not state_signed and current_tier > 0:
    current_tier = 0
current_tier_str = str(current_tier)

def check_criteria(state, criteria):
    """Check if state meets graduation criteria. Returns (met, reasons)."""
    reasons = []
    met = True

    if "consecutive_clean_proposals" in criteria:
        required = criteria["consecutive_clean_proposals"]
        actual = state.get("consecutive_clean", 0)
        if actual < required:
            met = False
            reasons.append(f"consecutive_clean: {actual}/{required}")

    if criteria.get("zero_critical_rollbacks"):
        # No separate critical counter in state; any rollback in the
        # window fails closed until one exists.
        if state.get("rollbacks_in_window", 0) > 0:
            met = False
            reasons.append(
                f"zero_critical_rollbacks: rollbacks_in_window="
                f"{state.get('rollbacks_in_window', 0)}")

    if "zero_rollbacks_in_days" in criteria:
        # Simplified: check rollbacks_in_window
        max_rollbacks = criteria.get("auto_rollbacks_in_window", 0)
        actual = state.get("rollbacks_in_window", 0)
        if actual > max_rollbacks:
            met = False
            reasons.append(f"rollbacks_in_window: {actual}/{max_rollbacks}")

    if "verification_sweep_pass_rate" in criteria:
        required = criteria["verification_sweep_pass_rate"]
        actual = state.get("verification_pass_rate", 0.0)
        if actual < required:
            met = False
            reasons.append(f"verification_pass_rate: {actual:.2f}/{required:.2f}")

    if "daemon_healthy_days" in criteria:
        required = criteria["daemon_healthy_days"]
        actual = state.get("daemon_healthy_days", 0)
        if actual < required:
            met = False
            reasons.append(f"daemon_healthy_days: {actual}/{required}")

    if "unhealthy_jobs_max" in criteria:
        required = criteria["unhealthy_jobs_max"]
        unhealthy = auto.get("evidence", {}).get("unhealthy_jobs", 0)
        if unhealthy > required:
            met = False
            reasons.append(f"unhealthy_jobs: {unhealthy}/{required}")

    return met, reasons

# Check eligibility for next tier
next_tier = str(current_tier + 1)
promotion_eligible = False
promotion_reasons = []

if next_tier in tiers and current_tier_str in tiers:
    # autonomy-tiers.json defines graduation_criteria on the tier being
    # LEFT (tier 0: basic health before any autonomous action), so
    # promotion checks the CURRENT tier's criteria, not the next tier's.
    criteria = tiers[current_tier_str]["graduation_criteria"]
    promotion_eligible, promotion_reasons = check_criteria(state, criteria)
    if promotion_eligible and not state_signed:
        promotion_eligible = False
        promotion_reasons = promotion_reasons + ["unsigned_tier_state"]
    if kill_switch:
        promotion_eligible = False
        promotion_reasons = promotion_reasons + ["kill_switch_active"]

# Check if current tier should be demoted (criteria no longer met)
demotion_needed = False
demotion_reasons = []
if current_tier_str in tiers:
    # Current tier's requirements are the previous tier's graduation criteria
    prev_tier = str(current_tier - 1)
    if prev_tier in tiers:
        prev_criteria = tiers[prev_tier]["graduation_criteria"]
        # For demotion, check the minimum bar (not graduation, but maintenance)
        maintenance = {
            "consecutive_clean_proposals": max(1, prev_criteria.get("consecutive_clean_proposals", 1) // 2),
            "verification_sweep_pass_rate": prev_criteria.get("verification_sweep_pass_rate", 0.5) * 0.9,
        }
        _met, demotion_reasons = check_criteria(state, maintenance)
        demotion_needed = not _met
        if not demotion_needed:
            demotion_reasons = []

result = {
    "current_tier": current_tier,
    "current_tier_name": tiers.get(current_tier_str, {}).get("name", "unknown"),
    "next_tier": int(next_tier) if next_tier in tiers else None,
    "next_tier_name": tiers.get(next_tier, {}).get("name"),
    "promotion_eligible": promotion_eligible,
    "promotion_reasons": promotion_reasons,
    "demotion_needed": demotion_needed,
    "demotion_reasons": demotion_reasons,
    "state": {
        "consecutive_clean": state.get("consecutive_clean", 0),
        "rollbacks_in_window": state.get("rollbacks_in_window", 0),
        "verification_pass_rate": state.get("verification_pass_rate", 0.0),
        "daemon_healthy_days": state.get("daemon_healthy_days", 0)
    },
    "state_signed": state_signed,
    "kill_switch": kill_switch,
    "allowed_actions": tiers.get(current_tier_str, {}).get("allowed_actions", []),
    "blocked_actions": tiers.get(current_tier_str, {}).get("blocked_actions", [])
}

print(json.dumps(result, indent=2))
PYEOF
)

# ── Tier change audit trail ────────────────────────────────────────────────
# When --promote or --demote is passed, update the tier state and write a
# provenance event so the live tier history becomes an auditable record.
PROVENANCE_SH="$SELF_DIR/../provenance/log-provenance.sh"
if [ "$PROMOTE" -eq 1 ] && { [ -e "${BRAIN_KILL_SWITCH_FILE:-$WORKSPACE/memory/KILL_SWITCH}" ] || [ -e "${AIBRAIN_KILL_SWITCH_FILE:-$HOME/.atlas-brain/KILL_SWITCH}" ]; }; then
  printf '%s\n' "$RESULT_JSON"
  echo "check-tier: KILL_SWITCH active; promotion refused" >&2
  exit 1
fi
if [ "$PROMOTE" -eq 1 ]; then
  # --promote is gated on computed eligibility; it was previously
  # unconditional (promoted with 0 clean / 99 rollbacks / 0.0 pass).
  # --demote stays an operator override: demoting is the safe direction.
  ELIGIBLE=$(printf '%s' "$RESULT_JSON" | jq -r '.promotion_eligible')
  if [ "$ELIGIBLE" != "true" ]; then
    printf '%s\n' "$RESULT_JSON"
    echo "check-tier: promotion not eligible: $(printf '%s' "$RESULT_JSON" | jq -c '.promotion_reasons')" >&2
    exit 1
  fi
fi
if [ "$PROMOTE" -eq 1 ] || [ "$DEMOTE" -eq 1 ]; then
  # Base the change on the verified/clamped tier in RESULT_JSON, never
  # the raw state file (unsigned/forged state clamps to 0 there).
  CURRENT=$(printf '%s' "$RESULT_JSON" | jq -r 'if (.current_tier | type) == "number" then (.current_tier | floor) else empty end' 2>/dev/null || true)
  # Tier reaches bash arithmetic below: bounded uint or refuse.
  if ! [[ "$CURRENT" =~ ^[0-9]{1,9}$ ]]; then
    echo "check-tier: corrupt current_tier in state; refusing tier change" >&2
    exit 1
  fi
  if [ "$PROMOTE" -eq 1 ]; then
    NEW_TIER=$((10#$CURRENT + 1))
    ACTION="promote"
  else
    NEW_TIER=$((10#$CURRENT - 1))
    [ "$NEW_TIER" -lt 0 ] && NEW_TIER=0
    ACTION="demote"
  fi

  # Validate new tier exists in autonomy-tiers.json
  TIER_NAME=$(jq -r --arg t "$NEW_TIER" '.tiers[$t].name // empty' "$TIERS_FILE" 2>/dev/null)
  if [ -z "$TIER_NAME" ]; then
    echo "check-tier: cannot $ACTION to tier $NEW_TIER — not defined in autonomy-tiers.json" >&2
    exit 1
  fi

  # Update state file
  NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  jq --argjson tier "$NEW_TIER" --arg ts "$NOW" \
    '.current_tier = $tier | .tier_achieved_at = $ts | .graduation_evaluated_at = $ts' \
    "$STATE_FILE" > "${STATE_FILE}.tmp" && mv "${STATE_FILE}.tmp" "$STATE_FILE"
  sign_tier_state

  # Write provenance event if log-provenance.sh is available
  if [ -x "$PROVENANCE_SH" ]; then
    NOTE="Tier $CURRENT ($ACTION to $NEW_TIER): ${REASON:-no reason specified}"
    WORKSPACE="$WORKSPACE" bash "$PROVENANCE_SH" \
      --event "autonomy.tier.$ACTION" \
      --detail "$NOTE" \
      --source "check-tier.sh" \
      2>/dev/null || true
  fi

  # Report the post-change tier, not the stale pre-change snapshot.
  printf '%s' "$RESULT_JSON" | jq --argjson tier "$NEW_TIER" \
    --arg name "$TIER_NAME" \
    '.current_tier = $tier | .current_tier_name = $name'
  echo "Tier $ACTION: $CURRENT → $NEW_TIER ($TIER_NAME)"
else
  printf '%s\n' "$RESULT_JSON"
fi
