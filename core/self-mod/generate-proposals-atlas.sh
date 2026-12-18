#!/bin/bash
# generate-proposals-atlas.sh — Atlas-authored self-mod proposal generator.
#
# Atlas herself authors the proposal: this script gathers the suite's health
# context, builds the generation prompt, and asks Atlas through the helm
# queue (atlas-ask.sh, --json). There is no model server and no other
# provider — Atlas is the only author this generator has ever needed.
#
# Emits a pipeline-consumable proposal JSON after check-target validation.
# On parse failure: exits non-zero and leaves Atlas's raw output under
# memory/self-mod/atlas-raw/ — does NOT hand-construct proposal content.
#
# Usage:
#   generate-proposals-atlas.sh [--suite-root PATH] [--workspace PATH]
#     [--module NAME] [--target RELPATH]
#     [--store] [--dry-run] [--emit-target] [--full-patch]
#
# Env: WORKSPACE, ATLAS_PROPOSAL_TIMEOUT, ATLAS_FULL_PATCH

set -euo pipefail

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SELF_DIR/../.." && pwd)"
SUITE_ROOT="$ROOT"
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
MODULE=""
TARGET_FORCE=""
DRY=0
STORE=1
EMIT=0
TIMEOUT="${ATLAS_PROPOSAL_TIMEOUT:-300}"
# Feature flag: when ATLAS_FULL_PATCH=1, the prompt asks Atlas for actual
# code patches instead of comment-only annotations. Default OFF.
FULL_PATCH="${ATLAS_FULL_PATCH:-0}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --suite-root) SUITE_ROOT="$2"; shift 2 ;;
    --workspace) WORKSPACE="$2"; shift 2 ;;
    --module) MODULE="$2"; shift 2 ;;
    --target) TARGET_FORCE="$2"; shift 2 ;;
    --dry-run) DRY=1; STORE=0; shift ;;
    --no-store) STORE=0; shift ;;
    --store) STORE=1; shift ;;
    --emit-target) EMIT=1; STORE=0; shift ;;
    --full-patch) FULL_PATCH=1; shift ;;
    -h|--help) sed -n '2,35p' "$0"; exit 0 ;;
    *) shift ;;
  esac
done

export WORKSPACE
SUITE_ROOT_NATIVE="$SUITE_ROOT"
if command -v cygpath >/dev/null 2>&1; then
  SUITE_ROOT_NATIVE="$(cygpath -aw "$SUITE_ROOT" | tr -d '\r')"
fi
CHECK="$SELF_DIR/check-target.sh"
STORE_SH="$SELF_DIR/proposal-store.sh"

mapfile -t MODULES < <(
  for m in "$SUITE_ROOT"/skills/*/capability-manifest.json; do
    [ -f "$m" ] || continue
    imm=$(jq -r .immutable "$m")
    [ "$imm" = "false" ] || continue
    jq -r .module "$m" | tr -d '\r'
  done
)

# ROADMAP M5: brain-health context for outcome-driven proposals. Gathered
# BEFORE target-module selection so a module with real verification failures
# can steer where proposals are aimed, and injected into the PROMPT below so
# Atlas proposes fixes for what is actually breaking. Missing sources
# degrade to empty/zero inside health-context.sh — never aborts generation.
HEALTH_CTX=""
if [ -x "$SELF_DIR/health-context.sh" ]; then
  HEALTH_CTX=$(WORKSPACE="$WORKSPACE" bash "$SELF_DIR/health-context.sh" 2>/dev/null || true)
fi
HEALTH_MODULE=""
if [ -n "$HEALTH_CTX" ]; then
  # First module named in the latest sweep's failure list, e.g.
  # "acc-error-memory:tests/test_x.sh (exit 1)" → acc-error-memory.
  HEALTH_MODULE=$(printf '%s' "$HEALTH_CTX" | jq -r \
    '.verification.failures[]? | split(":")[0]' 2>/dev/null | head -1)
fi

if [ -n "$MODULE" ]; then
  ok=0
  for m in "${MODULES[@]}"; do [ "$m" = "$MODULE" ] && ok=1; done
  [ "$ok" -eq 1 ] || { echo "module not allowed: $MODULE" >&2; exit 1; }
  TARGET_MODULE="$MODULE"
else
  # M5: prefer the module with a real verification failure over the static
  # preference list — target what is breaking, not what is convenient.
  TARGET_MODULE=""
  if [ -n "$HEALTH_MODULE" ]; then
    for m in "${MODULES[@]}"; do
      if [ "$m" = "$HEALTH_MODULE" ]; then TARGET_MODULE="$m"; break; fi
    done
  fi
  if [ -z "$TARGET_MODULE" ]; then
    for pref in cerebellum-memory insula-memory social-memory heartbeat-memory; do
      for m in "${MODULES[@]}"; do
        if [ "$m" = "$pref" ]; then TARGET_MODULE="$pref"; break 2; fi
      done
    done
  fi
  TARGET_MODULE="${TARGET_MODULE:-${MODULES[0]}}"
fi

if [ -n "$TARGET_FORCE" ]; then
  TARGET_REL="$TARGET_FORCE"
else
  # Prefer get-calibration / get-state style scripts over install.sh
  TARGET_REL=$(
    {
      find "$SUITE_ROOT/skills/$TARGET_MODULE" -type f \( -name 'get-*.sh' -o -name 'load-*.sh' \) ! -name 'decide.sh'
      find "$SUITE_ROOT/skills/$TARGET_MODULE" -type f -name '*.sh' ! -name 'decide.sh' ! -name 'install.sh'
    } 2>/dev/null | sed "s|^$SUITE_ROOT/||" | head -n 1
  )
fi
[ -n "$TARGET_REL" ] && [ -f "$SUITE_ROOT/$TARGET_REL" ] || {
  echo "no target file under $TARGET_MODULE" >&2
  exit 1
}

STUB=$(mktemp)
jq -nc --arg m "$TARGET_MODULE" --arg t "$TARGET_REL" --arg c "x" \
  '{proposal_id:"stub",module:$m,target_paths:[$t],content:$c}' > "$STUB"
bash "$CHECK" --suite-root "$SUITE_ROOT" --proposal "$STUB" >/dev/null || {
  echo "check-target rejected $TARGET_REL" >&2
  rm -f "$STUB"; exit 1
}
rm -f "$STUB"

# ROADMAP M5: `--emit-target` resolves the outcome-driven target (the module
# steered by real health signals — verification failures, daemon streaks, ACC
# lessons — or the static preference fallback) and prints it as JSON, then
# exits BEFORE asking Atlas. This is the test seam for the signal → proposal
# → target linkage: a fixture with a known failing job must produce this
# module's script as the target, proving the suite aims its self-modification
# at measured weaknesses rather than a rotating convenience list.
if [ "$EMIT" -eq 1 ]; then
  # steered_by computed in shell, passed via --arg — `$HEALTH_MODULE` must
  # NOT be interpolated inside the jq program (single-quoted = literal jq
  # text, and an unbound $var would make jq error). Explicit --module wins
  # over health steering; and health only counts when the health module
  # actually WON selection (the selection loop falls back to the preference
  # list if the failing module isn't mutable / has no manifest) — the label
  # must report the truthful linkage, not merely that a signal existed.
  STEERED="preference"
  if [ -n "$MODULE" ]; then
    STEERED="override"
  elif [ -n "$HEALTH_MODULE" ] && [ "$TARGET_MODULE" = "$HEALTH_MODULE" ]; then
    STEERED="health"
  fi
  jq -nc --arg module "$TARGET_MODULE" --arg target "$TARGET_REL" --arg steered "$STEERED" \
    '{module:$module, target:$target, steered_by:$steered}'
  exit 0
fi

COMMENT_LINE="# V4-atlas-gen: Atlas-proposed annotation ($(date -u +%Y-%m-%d))"

# ROADMAP M6: rollback learning — inject past failure patterns into the
# prompt so Atlas learns from what was rolled back before.
ROLLBACK_LESSONS=""
if [ -x "$SELF_DIR/rollback-learning.sh" ]; then
  ROLLBACK_LESSONS=$(WORKSPACE="$WORKSPACE" bash "$SELF_DIR/rollback-learning.sh" --json --limit 5 2>/dev/null || true)
fi

# Phase 5 (post-production): rejection-reason feedback — collect recent
# rejection reasons from the proposal store so Atlas learns what the gate
# keeps having to correct.  Missing data degrades to null.
REJECTION_REASONS=""
if [ -d "$WORKSPACE/memory/self-mod/proposals" ]; then
  REJECTION_REASONS=$(python3 - "$WORKSPACE/memory/self-mod/proposals" <<'PYREJECT'
import json, sys
from pathlib import Path
proposals_dir = Path(sys.argv[1])
rejections = []
for f in sorted(proposals_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:20]:
    try:
        p = json.loads(f.read_text())
        if p.get("status") == "rejected" and p.get("reject_reason"):
            rejections.append({
                "module": p.get("module", "unknown"),
                "description": (p.get("description") or "")[:100],
                "reason": p["reject_reason"]
            })
    except Exception:
        continue
print(json.dumps(rejections[:10]) if rejections else "null")
PYREJECT
  )
fi

# Line-numbered excerpt (first 40 lines) for insert-based patch schema — shorter, reliable.
NUMBERED=$(python3 - "$SUITE_ROOT_NATIVE/$TARGET_REL" <<'PY'
import sys
from pathlib import Path
lines=Path(sys.argv[1]).read_text().splitlines()
for i,l in enumerate(lines[:40],1):
    print(f"{i}|{l}")
print(f"... total_lines={len(lines)}")
PY
)

if [ "$FULL_PATCH" -eq 1 ]; then
PROMPT=$(cat <<EOF
You are a JSON API. Reply with exactly one JSON object and nothing else.
No markdown fences. No tool calls. No prose before or after the JSON.

You are generating a self-modification proposal for the AI Brain Suite.
Your task: produce a real code patch (not just comments) that fixes an
observed failure or improves a measurable weakness in the target file.

Required schema (full-patch mode):
{
  "proposal_id": "prop_<8+ alnum chars>",
  "module": "${TARGET_MODULE}",
  "target_paths": ["${TARGET_REL}"],
  "description": "<1-2 sentence description of what this patch does and why>",
  "content": "<the COMPLETE new file content — not a diff, not insert lines>",
  "estimated_components": {
    "task_success": <0.0-1.0 expected improvement>,
    "resource_cost": <0.0-1.0 CPU/memory cost>,
    "error_rate": <0.0-1.0 chance of regression>,
    "regression_penalty": <0.0-1.0 severity if it breaks>
  }
}

Rules:
- module and target_paths MUST be exactly as shown.
- content: the COMPLETE replacement file content. The entire file will be
  overwritten with your content. Preserve all existing functionality; only
  add/fix the specific weakness identified in the health context.
- Never target decide.sh or core/self-mod, core/locks, core/concurrency,
  core/sandbox, core/executive-load.
- Keep changes minimal and focused — one concern per proposal.
- If health context shows a real failure, the patch must address it.
- Always preserve set -euo pipefail and the existing shebang.
- Use insert_after_line + insert_lines instead of content if the change is
  purely additive (a new function, a new code block at a known location).

CURRENT BRAIN HEALTH CONTEXT (JSON — use it to decide what deserves a fix):
${HEALTH_CTX:-null}

ROLLBACK LESSONS (JSON — learn from past failures, do NOT repeat these patterns):
${ROLLBACK_LESSONS:-null}

REJECTION REASONS (JSON — proposals the gate rejected; avoid these patterns):
${REJECTION_REASONS:-null}

NUMBERED FILE EXCERPT (${TARGET_REL}):
${NUMBERED}
EOF
)
else
PROMPT=$(cat <<EOF
You are a JSON API. Reply with exactly one JSON object and nothing else.
No markdown fences. No tool calls. No prose before or after the JSON.

Required schema (use insert mode — do NOT emit the full file body):
{
  "proposal_id": "prop_<8+ alnum chars>",
  "module": "${TARGET_MODULE}",
  "target_paths": ["${TARGET_REL}"],
  "insert_after_line": <integer 1-40>,
  "insert_lines": ["# your new comment line only"],
  "estimated_components": {
    "task_success": 0.0,
    "resource_cost": 0.0,
    "error_rate": 0.0,
    "regression_penalty": 0.0
  }
}

Rules:
- module and target_paths MUST be exactly as shown.
- insert_after_line: line number AFTER which to insert (header comment region preferred).
- insert_lines: 1-3 lines only; must be shell comments starting with # ; no code changes.
- Prefer a comment similar to: ${COMMENT_LINE}
- Never target decide.sh or core/self-mod, core/locks, core/concurrency, core/sandbox, core/executive-load.
- If the health context shows a real failure for this module, orient the comment
  toward mitigating it; otherwise keep the annotation general.

CURRENT BRAIN HEALTH CONTEXT (JSON — use it to decide what deserves a fix):
${HEALTH_CTX:-null}

ROLLBACK LESSONS (JSON — learn from past failures, do NOT repeat these patterns):
${ROLLBACK_LESSONS:-null}

REJECTION REASONS (JSON — proposals the gate rejected; avoid these patterns):
${REJECTION_REASONS:-null}

NUMBERED FILE EXCERPT (${TARGET_REL}):
${NUMBERED}
EOF
)
fi

OUT_DIR="$WORKSPACE/memory/self-mod/atlas-raw"
mkdir -p "$OUT_DIR"
TS=$(date -u +"%Y%m%dT%H%M%SZ")
RAW_FILE="$OUT_DIR/raw_${TS}.txt"
API_FILE="$OUT_DIR/api_${TS}.json"

# ── Ask Atlas ────────────────────────────────────────────────────────────────
# Atlas authors the proposal herself, in a helm-queue turn: atlas-ask.sh
# enqueues the prompt as a "atlas" task and prints her reply. The wait is
# bounded by ATLAS_PROPOSAL_TIMEOUT; on timeout or queue failure this script
# exits non-zero below and run-pipeline records the failure honestly.
ATLAS_ASK=""
for c in \
    "$ROOT/skills/prefrontal-cortex-memory/scripts/atlas-ask.sh" \
    "$ROOT/skills/anterior-cingulate-memory/scripts/atlas-ask.sh" \
    "$SUITE_ROOT/skills/prefrontal-cortex-memory/scripts/atlas-ask.sh" \
    "$SUITE_ROOT/skills/anterior-cingulate-memory/scripts/atlas-ask.sh"; do
  if [ -x "$c" ]; then ATLAS_ASK="$c"; break; fi
done

set +e
if [ -z "$ATLAS_ASK" ]; then
  echo "generate-proposals-atlas: atlas-ask.sh not found — cannot ask Atlas" >&2
  RC=1
  : > "$RAW_FILE"
  : > "$API_FILE"
else
  ATLAS_LABEL="generate-proposals-atlas" timeout "$TIMEOUT" bash "$ATLAS_ASK" \
    --json --timeout "$TIMEOUT" \
    --system "You output only valid JSON objects matching the user schema." \
    --user "$PROMPT" >"$RAW_FILE" 2>"$RAW_FILE.err"
  RC=$?
  if [ "$RC" -ne 0 ]; then
    echo "generate-proposals-atlas: atlas-ask exited $RC; retaining its raw response for diagnosis" >&2
  fi
  cp "$RAW_FILE" "$API_FILE"
fi
set -e

# Always keep raw evidence
cp -f "$API_FILE" "$OUT_DIR/latest_api.json" 2>/dev/null || true
cp -f "$RAW_FILE" "$OUT_DIR/latest_raw.txt" 2>/dev/null || true
echo "generate-proposals-atlas: raw=$RAW_FILE api=$API_FILE" >&2

PROP_FILE=$(mktemp)
set +e
python3 - "$RAW_FILE" "$API_FILE" "$PROP_FILE" "$TARGET_MODULE" "$TARGET_REL" "$SUITE_ROOT_NATIVE" <<'PY'
import json, sys, re, hashlib, base64, os
from pathlib import Path

raw_path, api_path, out_path, module, target, suite = sys.argv[1:7]
# Shared path-safety module (single source of truth for normalization and
# immutable matching — the same one check-target.sh / apply-patch.sh use, so
# this generator's pre-filter can never disagree with the gate).
sys.path.insert(0, os.path.join(suite, "core", "self-mod"))
import pathguard
raw = Path(raw_path).read_text(errors="replace") if Path(raw_path).exists() else ""
api_text = Path(api_path).read_text(errors="replace") if Path(api_path).exists() else ""

def try_load_json(s: str):
    s = s.strip()
    if not s:
        return None
    # strip fences
    if "```" in s:
        for part in s.split("```"):
            p = part.strip()
            if p.startswith("json"):
                p = p[4:].strip()
            if p.startswith("{"):
                s = p
                break
    start, end = s.find("{"), s.rfind("}")
    if start < 0 or end <= start:
        return None
    blob = s[start:end+1]
    # escape bare control chars inside strings
    out, in_s, esc = [], False, False
    for ch in blob:
        if in_s:
            if esc:
                out.append(ch); esc=False; continue
            if ch == "\\":
                out.append(ch); esc=True; continue
            if ch == '"':
                in_s=False; out.append(ch); continue
            if ch == "\n":
                out.append("\\n"); continue
            if ch == "\r":
                out.append("\\r"); continue
            if ch == "\t":
                out.append("\\t"); continue
            if ord(ch) < 32:
                continue
            out.append(ch)
        else:
            if ch == '"':
                in_s=True
            out.append(ch)
    return json.loads("".join(out))

prop = None
errs = []
for label, text in (("raw", raw), ("api_full", api_text)):
    try:
        # If api is a queue envelope, extract the reply content first
        if text.strip().startswith("{"):
            try:
                env = json.loads(text)
                if "choices" in env:
                    msg = env["choices"][0]["message"]
                    text2 = msg.get("content") or ""
                    prop = try_load_json(text2)
                    if prop:
                        break
            except Exception as e:
                errs.append(f"{label}_envelope:{e}")
        prop = try_load_json(text)
        if prop:
            break
    except Exception as e:
        errs.append(f"{label}:{e}")

if not prop:
    print("PARSE_FAIL " + "; ".join(errs), file=sys.stderr)
    sys.exit(2)

# Build content from Atlas's output:
# 1) content / content_b64 if complete, OR
# 2) insert_after_line + insert_lines applied to the live target file (Atlas-specified patch ops)
content = prop.get("content")
if prop.get("content_b64"):
    try:
        b64 = re.sub(r"\s+", "", str(prop["content_b64"]))
        pad = (-len(b64)) % 4
        if pad:
            b64 += "=" * pad
        content = base64.b64decode(b64).decode("utf-8")
    except Exception as e:
        print(f"B64_FAIL {e}", file=sys.stderr)
        content = None

if (not content) and prop.get("insert_lines") is not None:
    src_path = Path(suite) / target
    if not src_path.is_file():
        print("NO_SOURCE", src_path, file=sys.stderr)
        sys.exit(4)
    lines = src_path.read_text().splitlines(keepends=True)
    try:
        after = int(prop.get("insert_after_line") or 0)
    except (TypeError, ValueError):
        print("BAD_INSERT_LINE", prop.get("insert_after_line"), file=sys.stderr)
        sys.exit(4)
    if after < 0 or after > len(lines):
        print("INSERT_OOB", after, len(lines), file=sys.stderr)
        sys.exit(4)
    ins = prop.get("insert_lines") or []
    if isinstance(ins, str):
        ins = [ins]
    if not ins or len(ins) > 5:
        print("BAD_INSERT_LINES", ins, file=sys.stderr)
        sys.exit(4)
    # Comments only — refuse code-looking inserts
    for L in ins:
        s = str(L).lstrip()
        if not s.startswith("#"):
            print("INSERT_NOT_COMMENT", L, file=sys.stderr)
            sys.exit(4)
    new_block = []
    for L in ins:
        L = str(L)
        if not L.endswith("\n"):
            L += "\n"
        new_block.append(L)
    content = "".join(lines[:after] + new_block + lines[after:])
    prop["patch_mode"] = "insert_lines"
    prop["atlas_insert_after_line"] = after
    prop["atlas_insert_lines"] = ins

if not content or not isinstance(content, str) or not content.strip():
    print("NO_CONTENT keys=" + ",".join(prop.keys()), file=sys.stderr)
    sys.exit(4)

# Enforce module/path allowlist (reject if Atlas targeted outside)
# NOTE: normalization uses pathguard.norm (NOT str.lstrip("./"), which would
# silently rewrite "../../etc/passwd" into "etc/passwd" — same bug class the
# apply-patch rewrite fixed).
prop["module"] = module
tps = prop.get("target_paths") or [target]
if isinstance(tps, str):
    tps = [tps]
norm = []
for t in tps:
    t = pathguard.lexical_rel(str(t))
    if t.startswith(f"skills/{module}/"):
        norm.append(t)
if not norm:
    print("BAD_TARGET", tps, file=sys.stderr)
    sys.exit(5)
prop["target_paths"] = norm
# M6 files-map gating: if Atlas emitted per-file content, every key goes
# through the exact same norm + module allowlist as target_paths. (check-target
# re-validates files keys authoritatively downstream; this is the pre-filter.)
fm = prop.get("files")
if isinstance(fm, dict) and fm:
    gated = {}
    for k, v in fm.items():
        nk = pathguard.lexical_rel(str(k))
        if not nk.startswith(f"skills/{module}/"):
            print("BAD_FILES_KEY", k, file=sys.stderr)
            sys.exit(5)
        gated[nk] = v
    prop["files"] = gated
if not pathguard.valid_proposal_id(prop.get("proposal_id")):
    # LLM-supplied id is untrusted and becomes proposals/<id>.json
    # downstream; replace anything that is not a single safe component.
    prop["proposal_id"] = "prop_atlas_" + hashlib.sha256(content.encode()).hexdigest()[:12]
prop["content"] = content if content.endswith("\n") else content + "\n"
# drop b64 from stored form after decode (keep optional)
prop.pop("content_b64", None)
prop.setdefault("estimated_components", {
    "task_success": 0.8, "resource_cost": 0.15, "error_rate": 0.05, "regression_penalty": 0.0
})
prop["proposer"] = "generate-proposals-atlas"
prop["source"] = "atlas"
prop["atlas_generated"] = True
# Trust chain (C3): LLM output must never carry pipeline-owned state into
# the store. Strip approval/status/stamp-shaped fields here; proposal-store
# add independently overwrites status/created_at/origin/class and strips
# the same fields at ingress (defense in depth — either layer alone must
# be sufficient, because other producers bypass this generator).
for _owned in ("status", "created_at", "updated_at", "origin", "class",
               "proposal_class", "approval", "approvals", "approver",
               "gate", "gate_requirement", "content_hash", "verified_hash",
               "scores", "evaluation", "provenance"):
    prop.pop(_owned, None)
# immutable guard — same list + normalization as the gate (pathguard),
# not a hand-rolled prefix check that misses gate/signaling/aliases.
_imm = pathguard.load_immutable(
    os.path.join(suite, "core", "self-mod", "immutable-paths.list"))
for t in prop["target_paths"]:
    if pathguard.is_immutable(t, _imm):
        print("IMMUTABLE", t, file=sys.stderr)
        sys.exit(6)
# minimal validity: shell scripts should start with shebang if .sh
if prop["target_paths"][0].endswith(".sh") and not prop["content"].lstrip().startswith("#!"):
    print("INVALID_SHELL_CONTENT", file=sys.stderr)
    sys.exit(7)

Path(out_path).write_text(json.dumps(prop, indent=2) + "\n")
print(out_path)
PY
PARSE_RC=$?
set -e

if [ "$PARSE_RC" -ne 0 ]; then
  echo "generate-proposals-atlas: FAILED to parse Atlas's output (rc=$PARSE_RC)" >&2
  if [ -s "$RAW_FILE.err" ]; then
    echo "  atlas-ask stderr:" >&2
    tail -20 "$RAW_FILE.err" >&2
  fi
  echo "  raw: $RAW_FILE" >&2
  echo "  api: $API_FILE" >&2
  # do not invent a proposal
  exit 1
fi

# NOTE: under `set -o pipefail` the pipeline's rc is $CHECK's rc — a check
# PASS is rc 0. The historical `if ! ...` inverted that, rejecting good
# proposals and silently storing bad ones; test the positive form.
CHECK_LOG="$(mktemp)"
if bash "$CHECK" --suite-root "$SUITE_ROOT" --proposal "$PROP_FILE" >"$CHECK_LOG"; then
  cat "$CHECK_LOG"
  rm -f "$CHECK_LOG"
  : # check-target accepted the proposal — continue to store/emit
else
  cat "$CHECK_LOG" >&2
  rm -f "$CHECK_LOG"
  echo "generate-proposals-atlas: check-target rejected Atlas's proposal" >&2
  exit 1
fi

if [ "$DRY" -eq 1 ]; then
  cat "$PROP_FILE"
  exit 0
fi

if [ "$STORE" -eq 1 ]; then
  WORKSPACE="$WORKSPACE" bash "$STORE_SH" add --file "$PROP_FILE"
fi

mkdir -p "$WORKSPACE/memory/self-mod"
cp "$PROP_FILE" "$WORKSPACE/memory/self-mod/last-atlas-proposal.json"
# evidence copies
cp "$PROP_FILE" "$OUT_DIR/parsed_${TS}.json"
cat "$PROP_FILE"
exit 0
