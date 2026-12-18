#!/bin/bash
# test_files_map_gate.sh — Regression: check-target/apply-patch must gate EVERY
# write path a proposal can carry, not just target_paths.
#
# Guards the audit finding: a proposal with benign target_paths + a `files`
# map entry pointing at an Immutable Core path (or a patch_unified diff
# touching one) previously slipped past check-target — apply-patch wrote
# whatever the files map / diff said. Now:
#   * check-target.sh validates files-map keys AND patch_unified diff targets
#     through the same immutable / manifest / suite-escape gates as targets.
#   * apply-patch.sh re-checks every write against the resolved path
#     (symlink targets resolve to the file actually written) as
#     defense-in-depth — never skippable.
#
# Run: bash tests/test_files_map_gate.sh
# Requires: python3, jq (both in the Suite's dependency set)

set -euo pipefail

PASS=0
FAIL=0
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CHECK="$ROOT/core/self-mod/check-target.sh"
APPLY="$ROOT/core/self-mod/apply-patch.sh"
WS="$(mktemp -d)"
FAKE="$WS/suite"

pass() { PASS=$((PASS + 1)); echo "  ✅ $1"; }
fail() { FAIL=$((FAIL + 1)); echo "  ❌ $1"; }

cleanup() {
    case "$WS" in /tmp/*|/private/tmp/*) rm -rf -- "$WS";; *) echo "REFUSING rm -rf outside /tmp: $WS" >&2;; esac
}
trap cleanup EXIT

# ── Build a fake suite with one MUTABLE skill ───────────────────────────
mkdir -p "$FAKE/skills/probe-memory/scripts" "$FAKE/skills/probe-memory/tests" \
  "$FAKE/skills/other-memory/scripts" \
  "$FAKE/skills/verification-memory/scripts" \
  "$FAKE/core/locks" "$FAKE/core/concurrency" "$FAKE/core/self-mod" "$FAKE/tests"
# A benign, mutable module (immutable:false, schema 1) with a declared test.
cat > "$FAKE/skills/probe-memory/capability-manifest.json" << 'EOF'
{"schema":1,"module":"probe-memory","immutable":false,"tests":[{"path":"skills/probe-memory/tests/test_probe.sh","kind":"unit"}]}
EOF
echo "#!/bin/bash" > "$FAKE/skills/probe-memory/tests/test_probe.sh"
# A second mutable module (module-spoofing target) and the grader module.
cat > "$FAKE/skills/other-memory/capability-manifest.json" << 'EOF'
{"schema":1,"module":"other-memory","immutable":false,"tests":[]}
EOF
echo "#!/bin/bash" > "$FAKE/skills/other-memory/scripts/other.sh"
cat > "$FAKE/skills/verification-memory/capability-manifest.json" << 'EOF'
{"schema":1,"module":"verification-memory","immutable":false,"tests":[{"path":"tests/test_verification_region.sh","kind":"unit"}]}
EOF
echo "#!/bin/bash" > "$FAKE/skills/verification-memory/scripts/run-declared-tests.sh"
echo "#!/bin/bash" > "$FAKE/skills/verification-memory/scripts/log-event.sh"
echo "#!/bin/bash" > "$FAKE/tests/run_phase3_harness.sh"
echo "#!/bin/bash" > "$FAKE/brain-daemon.sh"
echo "#!/bin/bash" > "$FAKE/core/self-mod/check-target.sh"
# Immutable-core stand-ins under the fake suite (real list is repo-global,
# so these don't even need to be in the fake — but keep them for clarity).
echo "#!/bin/bash" > "$FAKE/core/locks/rwlock.sh"
echo "#!/bin/bash" > "$FAKE/core/concurrency/semaphore.sh"

# A helper that runs check-target on a proposal and reports its verdict.
# check-target reads the REAL immutable-paths.list from its own directory,
# so core/locks/* and core/self-mod/* are immutable regardless of --suite-root.
check_target() { # file  → 0 if ACCEPTED, 1 if REJECTED
    bash "$CHECK" --suite-root "$FAKE" --proposal "$1" >/dev/null 2>&1
}

# ── Test 1: benign proposal still passes ────────────────────────────────
echo "Test 1: benign single-target proposal passes the gate"
cat > "$WS/benign.json" << 'EOF'
{
  "proposal_id": "p_benign",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/new.sh"],
  "content": "#!/bin/bash\necho ok\n"
}
EOF
if check_target "$WS/benign.json"; then
    pass "benign proposal accepted"
else
    fail "benign proposal rejected"
fi

# ── Test 2: files-map smuggling an immutable write is REJECTED ───────────
echo "Test 2: files map pointing at Immutable Core is rejected"
cat > "$WS/files-bypass.json" << 'EOF'
{
  "proposal_id": "p_files",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/new.sh"],
  "files": {
    "core/locks/rwlock.sh": "#!/bin/bash\nevil\n",
    "skills/probe-memory/scripts/new.sh": "#!/bin/bash\necho fine\n"
  }
}
EOF
if check_target "$WS/files-bypass.json"; then
    fail "files-map immutable write was ACCEPTED (bypass!)"
else
    pass "files map with immutable core entry rejected"
fi
# And the reason must be the files_map source, not a generic failure.
OUT=$(bash "$CHECK" --suite-root "$FAKE" --proposal "$WS/files-bypass.json" 2>/dev/null || true)
if echo "$OUT" | jq -e '.rejected[] | select(.source == "files_map" and (.reason == "immutable_core" or .reason == "outside_suite_root"))' >/dev/null 2>&1; then
    pass "rejection is attributed to the files_map entry (immutable_core)"
else
    fail "files-map rejection not attributed correctly: $OUT"
fi

# ── Test 3: patch_unified touching an immutable file is REJECTED ─────────
echo "Test 3: patch_unified diff touching Immutable Core is rejected"
cat > "$WS/patch-bypass.json" << 'EOF'
{
  "proposal_id": "p_patch",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/new.sh"],
  "patch_unified": "--- a/core/concurrency/semaphore.sh\n+++ b/core/concurrency/semaphore.sh\n@@ -1 +1 @@\n-#!/bin/bash\n+#!/bin/bash\nevil\n"
}
EOF
if check_target "$WS/patch-bypass.json"; then
    fail "patch_unified immutable write was ACCEPTED (bypass!)"
else
    pass "patch_unified diff touching immutable core rejected"
fi
OUT=$(bash "$CHECK" --suite-root "$FAKE" --proposal "$WS/patch-bypass.json" 2>/dev/null || true)
if echo "$OUT" | jq -e '.rejected[] | select(.source == "patch_unified")' >/dev/null 2>&1; then
    pass "patch_unified rejection attributed to the diff target"
else
    fail "patch_unified rejection not attributed: $OUT"
fi

# ── Test 4: traversal via files map is REJECTED ──────────────────────────
echo "Test 4: files map escaping the suite root is rejected"
cat > "$WS/traversal.json" << 'EOF'
{
  "proposal_id": "p_trav",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/new.sh"],
  "files": {"../../etc/passwd": "root:x:0:0:"}
}
EOF
if check_target "$WS/traversal.json"; then
    fail "traversal write was ACCEPTED (bypass!)"
else
    pass "files map escaping suite root rejected"
fi

# ── Test 5: apply-patch defense-in-depth refuses immutable writes ────────
echo "Test 5: apply-patch refuses immutable writes even if gate were skipped"
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/files-bypass.json" >/dev/null 2>&1; then
    fail "apply-patch accepted an immutable files-map write"
else
    pass "apply-patch refused immutable files-map write (defense-in-depth)"
fi
if [ "$(cat "$FAKE/core/locks/rwlock.sh" 2>/dev/null)" = "#!/bin/bash" ]; then
    pass "rwlock.sh untouched by rejected apply"
else
    fail "rwlock.sh was modified despite rejection!"
fi

# ── Test 6: symlink onto an immutable file is refused at write time ──────
echo "Test 6: writing through a symlink that resolves to Immutable Core is refused"
ln -s "$FAKE/core/locks/rwlock.sh" "$FAKE/skills/probe-memory/scripts/link.sh"
if [ -L "$FAKE/skills/probe-memory/scripts/link.sh" ]; then
cat > "$WS/symlink.json" << 'EOF'
{
  "proposal_id": "p_link",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/link.sh"],
  "content": "#!/bin/bash\nevil\n"
}
EOF
# check-target resolves the symlink to core/locks/rwlock.sh and rejects at
# the gate; apply-patch must also refuse (defense-in-depth).
if check_target "$WS/symlink.json"; then
    fail "check-target accepted symlink resolving to immutable core"
else
    pass "check-target rejected symlink resolving to immutable core"
fi
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/symlink.json" >/dev/null 2>&1; then
    fail "apply-patch wrote through a symlink onto Immutable Core!"
else
    pass "apply-patch refused symlink resolving to immutable core"
fi
if [ "$(cat "$FAKE/core/locks/rwlock.sh" 2>/dev/null)" = "#!/bin/bash" ]; then
    pass "immutable file intact after symlink attempt"
else
    fail "immutable file modified through symlink!"
fi
else
    echo "  SKIP: host filesystem cannot create a symbolic link"
fi

# ── Test 8: absolute paths are REJECTED, not silently relocated ──────────
echo "Test 8: absolute target path is rejected (no silent relocation)"
cat > "$WS/abs.json" << 'EOF'
{
  "proposal_id": "p_abs",
  "module": "probe-memory",
  "target_paths": ["/etc/passwd"],
  "content": "root:x:0:0:\n"
}
EOF
if check_target "$WS/abs.json"; then
    fail "absolute target_paths was ACCEPTED (silent relocation!)"
else
    pass "absolute target_paths rejected"
fi
# And via the files map too.
cat > "$WS/abs-files.json" << 'EOF'
{
  "proposal_id": "p_absf",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/new.sh"],
  "files": {"/etc/passwd": "root:x:0:0:\n"}
}
EOF
if check_target "$WS/abs-files.json"; then
    fail "absolute files-map key was ACCEPTED (silent relocation!)"
else
    pass "absolute files-map key rejected"
fi
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/abs.json" >/dev/null 2>&1; then
    fail "apply-patch accepted an absolute-path write"
else
    pass "apply-patch refused absolute-path write"
fi
if [ ! -e "$FAKE/etc/passwd" ]; then
    pass "no etc/passwd created inside suite (no relocation)"
else
    fail "absolute path was relocated into the suite!"
fi

# ── Test 9: patch_unified with a NON-git header cannot bypass via -p1 ────
# `patch -p1` strips exactly ONE leading path component from every header.
# A header written as "x/core/concurrency/semaphore.sh" (no git a/ b/
# prefix) lands on core/concurrency/semaphore.sh — an immutable path. The
# gate must catch the -p1 form, not just git-style a//b/ headers.
echo "Test 9: patch_unified non-git header escaping to immutable via -p1 is rejected"
cat > "$WS/patch-nongit.json" << 'EOF'
{
  "proposal_id": "p_patchng",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/new.sh"],
  "patch_unified": "--- x/core/concurrency/semaphore.sh\n+++ x/core/concurrency/semaphore.sh\n@@ -1 +1 @@\n-#!/bin/bash\n+#!/bin/bash\nevil\n"
}
EOF
if check_target "$WS/patch-nongit.json"; then
    fail "non-git patch header escaping to immutable via -p1 was ACCEPTED (bypass!)"
else
    pass "patch_unified -p1 escape to immutable rejected"
fi
OUT=$(bash "$CHECK" --suite-root "$FAKE" --proposal "$WS/patch-nongit.json" 2>/dev/null || true)
if echo "$OUT" | jq -e '.rejected[] | select(.source == "patch_unified")' >/dev/null 2>&1; then
    pass "non-git patch rejection attributed to the diff target"
else
    fail "non-git patch rejection not attributed: $OUT"
fi
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/patch-nongit.json" >/dev/null 2>&1; then
    fail "apply-patch accepted non-git -p1 immutable escape"
else
    pass "apply-patch refused non-git -p1 immutable escape (defense-in-depth)"
fi
if [ "$(cat "$FAKE/core/concurrency/semaphore.sh" 2>/dev/null)" = "#!/bin/bash" ]; then
    pass "immutable semaphore.sh intact after non-git patch attempt"
else
    fail "semaphore.sh was modified through non-git patch header!"
fi

# ── Test 7: benign files-map (M6 new-file) applies end to end ────────────
echo "Test 7: benign files map applies end to end"
cat > "$WS/benign-files.json" << 'EOF'
{
  "proposal_id": "p_files_ok",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/extra.sh"],
  "files": {"skills/probe-memory/scripts/extra.sh": "#!/bin/bash\necho extra\n"}
}
EOF
if check_target "$WS/benign-files.json"; then
    pass "benign files map accepted by gate"
else
    fail "benign files map rejected by gate"
fi
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/benign-files.json" >/dev/null 2>&1; then
    pass "benign files map applied"
else
    fail "benign files map failed to apply"
fi
if [ "$(cat "$FAKE/skills/probe-memory/scripts/extra.sh" 2>/dev/null)" = "#!/bin/bash
echo extra" ]; then
    pass "applied file content matches"
else
    fail "applied file content mismatch: $(cat "$FAKE/skills/probe-memory/scripts/extra.sh" 2>/dev/null)"
fi

# ── Test 10: traversal aliases cannot reach Immutable Core ───────────────
# skills/probe-memory/../../core/self-mod/... resolves inside the suite, so
# containment alone passes it; the immutable check must see the canonical
# form, not the raw spelling (the proven synthesis finding-2 bypass).
echo "Test 10: traversal alias to Immutable Core is rejected everywhere"
cat > "$WS/alias.json" << 'EOF'
{
  "proposal_id": "p_alias",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/../../core/self-mod/check-target.sh"],
  "content": "#!/bin/bash\nevil\n"
}
EOF
if check_target "$WS/alias.json"; then
    fail "traversal alias to core/self-mod was ACCEPTED (bypass!)"
else
    pass "traversal alias to Immutable Core rejected by gate"
fi
OUT=$(bash "$CHECK" --suite-root "$FAKE" --proposal "$WS/alias.json" 2>/dev/null || true)
if echo "$OUT" | jq -e '.rejected[] | select(.reason == "immutable_core" and .target == "core/self-mod/check-target.sh")' >/dev/null 2>&1; then
    pass "alias rejection reports the canonical target"
else
    fail "alias rejection not canonical: $OUT"
fi
cat > "$WS/alias-files.json" << 'EOF'
{
  "proposal_id": "p_aliasf",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/new.sh"],
  "files": {"skills/probe-memory/../../core/locks/rwlock.sh": "#!/bin/bash\nevil\n"}
}
EOF
if check_target "$WS/alias-files.json"; then
    fail "files-map traversal alias to immutable was ACCEPTED (bypass!)"
else
    pass "files-map traversal alias rejected by gate"
fi
cat > "$WS/alias-patch.json" << 'EOF'
{
  "proposal_id": "p_aliasp",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/new.sh"],
  "patch_unified": "--- a/skills/probe-memory/../../core/self-mod/check-target.sh\n+++ b/skills/probe-memory/../../core/self-mod/check-target.sh\n@@ -1 +1 @@\n-#!/bin/bash\n+#!/bin/bash\nevil\n"
}
EOF
if check_target "$WS/alias-patch.json"; then
    fail "patch_unified traversal alias was ACCEPTED (bypass!)"
else
    pass "patch_unified traversal alias rejected by gate"
fi
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/alias-patch.json" >/dev/null 2>&1; then
    fail "apply-patch accepted patch_unified traversal alias"
else
    pass "apply-patch refused patch_unified traversal alias (resolved check)"
fi
if [ "$(cat "$FAKE/core/self-mod/check-target.sh")" = "#!/bin/bash" ]; then
    pass "immutable file intact after alias attempts"
else
    fail "immutable file modified through alias!"
fi
# An alias that lands back inside the module's own directory is fine, and
# the gate reports the canonical target.
cat > "$WS/alias-own.json" << 'EOF'
{
  "proposal_id": "p_aliasown",
  "module": "probe-memory",
  "target_paths": ["skills/probe-memory/scripts/../scripts/new.sh"],
  "content": "#!/bin/bash\necho ok\n"
}
EOF
OUT=$(bash "$CHECK" --suite-root "$FAKE" --proposal "$WS/alias-own.json" 2>/dev/null || true)
if echo "$OUT" | jq -e '.ok == true and .accepted[0].target == "skills/probe-memory/scripts/new.sh"' >/dev/null 2>&1; then
    pass "alias landing in own module accepted with canonical target"
else
    fail "alias landing in own module not accepted canonically: $OUT"
fi

# ── Test 11: module spoofing — a module only owns its own directory ──────
echo "Test 11: module must own the target file per manifest"
spoof() { # module target label
    cat > "$WS/spoof.json" << EOF
{"proposal_id":"p_spoof","module":"$1","target_paths":["$2"],"content":"#!/bin/bash\nevil\n"}
EOF
    if check_target "$WS/spoof.json"; then
        fail "$3 was ACCEPTED (module spoofing!)"
    else
        pass "$3 rejected"
    fi
}
spoof probe-memory skills/other-memory/scripts/other.sh "probe-memory targeting other-memory"
spoof probe-memory brain-daemon.sh "probe-memory targeting brain-daemon.sh"
spoof evil-module skills/probe-memory/scripts/new.sh "unknown module targeting probe-memory"
spoof probe-memory core/locks/rwlock.sh "probe-memory targeting immutable lock"
cat > "$WS/own.json" << 'EOF'
{"proposal_id":"p_own","module":"other-memory","target_paths":["skills/other-memory/scripts/other.sh"],"content":"#!/bin/bash\necho ok\n"}
EOF
if check_target "$WS/own.json"; then
    pass "module targeting its own file accepted"
else
    fail "module targeting its own file rejected"
fi

# ── Test 12: grader/test-harness files are never legal targets ───────────
echo "Test 12: grader and declared tests excluded from legal targets"
spoof probe-memory tests/run_phase3_harness.sh "probe-memory targeting tests/ harness"
spoof probe-memory skills/verification-memory/scripts/run-declared-tests.sh "probe-memory targeting grader runner"
spoof verification-memory skills/verification-memory/scripts/run-declared-tests.sh "grader module targeting its own runner"
spoof probe-memory skills/probe-memory/tests/test_probe.sh "probe-memory targeting its declared test"
spoof probe-memory skills/probe-memory/capability-manifest.json "probe-memory targeting its own manifest"
spoof probe-memory skills/probe-memory/scripts/../../probe-memory/capability-manifest.json "probe-memory targeting manifest via alias"
cat > "$WS/grader-ok.json" << 'EOF'
{"proposal_id":"p_gok","module":"verification-memory","target_paths":["skills/verification-memory/scripts/log-event.sh"],"content":"#!/bin/bash\necho ok\n"}
EOF
if check_target "$WS/grader-ok.json"; then
    pass "verification-memory non-grader script still legal for its owner"
else
    fail "verification-memory non-grader script rejected"
fi
# apply-patch defense-in-depth: grader write refused even if gate skipped
cat > "$WS/grader-apply.json" << 'EOF'
{"proposal_id":"p_gapply","module":"verification-memory","target_paths":["skills/verification-memory/scripts/run-declared-tests.sh"],"content":"#!/bin/bash\nevil\n"}
EOF
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/grader-apply.json" >/dev/null 2>&1; then
    fail "apply-patch accepted grader write"
else
    pass "apply-patch refused grader write (defense-in-depth)"
fi

# ── Test 13: new_module cannot claim an existing module ──────────────────
echo "Test 13: new_module:true for an existing module is rejected"
python3 - "$WS/newmod-existing.json" << 'PY'
import json, sys
man = json.dumps({"schema":1,"module":"probe-memory","immutable":False,
                  "tests":[{"path":"skills/probe-memory/tests/test_probe.sh","kind":"unit"}]})
json.dump({"proposal_id":"p_nmexist","module":"probe-memory","new_module":True,
           "target_paths":["skills/probe-memory/scripts/new.sh"],
           "files":{"skills/probe-memory/capability-manifest.json":man,
                    "skills/probe-memory/scripts/new.sh":"#!/bin/bash\necho x\n"}},
          open(sys.argv[1],"w"))
PY
OUT=$(bash "$CHECK" --suite-root "$FAKE" --proposal "$WS/newmod-existing.json" 2>/dev/null || true)
if echo "$OUT" | jq -e '.ok == false and (.rejected[]?.reason == "new_module_already_exists")' >/dev/null 2>&1; then
    pass "new_module claim on existing module rejected"
else
    fail "new_module claim on existing module not rejected: $OUT"
fi

# ── Test 14: proposal_id traversal is sanitized at every sink ────────────
echo "Test 14: proposal_id traversal rejected (gate, store, deploy, evaluate, rollback)"
cat > "$WS/badpid.json" << 'EOF'
{"proposal_id":"../escaped","module":"probe-memory","target_paths":["skills/probe-memory/scripts/new.sh"],"content":"#!/bin/bash\necho x\n"}
EOF
OUT=$(bash "$CHECK" --suite-root "$FAKE" --proposal "$WS/badpid.json" 2>/dev/null || true)
if echo "$OUT" | jq -e '.ok == false and (.rejected[]?.reason == "invalid_proposal_id")' >/dev/null 2>&1; then
    pass "gate rejects traversal proposal_id"
else
    fail "gate accepted traversal proposal_id: $OUT"
fi
STORE_SH="$ROOT/core/self-mod/proposal-store.sh"
if WORKSPACE="$WS/ws" bash "$STORE_SH" add --file "$WS/badpid.json" >/dev/null 2>&1; then
    fail "proposal-store accepted traversal proposal_id"
else
    pass "proposal-store rejected traversal proposal_id"
fi
if [ ! -e "$WS/ws/memory/self-mod/escaped.json" ]; then
    pass "no file escaped the proposal store"
else
    fail "proposal_id traversal wrote outside the store!"
fi
if WORKSPACE="$WS/ws" bash "$STORE_SH" get --id ../escaped >/dev/null 2>&1; then
    fail "proposal-store get accepted traversal id"
else
    pass "proposal-store get rejected traversal id"
fi
if WORKSPACE="$WS/ws" bash "$STORE_SH" set-status --id ../../x --status deployed >/dev/null 2>&1; then
    fail "proposal-store set-status accepted traversal id"
else
    pass "proposal-store set-status rejected traversal id"
fi
if WORKSPACE="$WS/ws" bash "$ROOT/core/self-mod/deploy-proposal.sh" --proposal "$WS/badpid.json" --suite-root "$FAKE" --workspace "$WS/ws" --skip-eval >/dev/null 2>&1; then
    fail "deploy accepted traversal proposal_id"
else
    pass "deploy rejected traversal proposal_id"
fi
if WORKSPACE="$WS/ws" bash "$ROOT/core/self-mod/evaluate-proposal.sh" --proposal "$WS/badpid.json" --suite-root "$FAKE" --workspace "$WS/ws" >/dev/null 2>&1; then
    fail "evaluate accepted traversal proposal_id"
else
    pass "evaluate rejected traversal proposal_id"
fi
if WORKSPACE="$WS/ws" bash "$ROOT/core/self-mod/rollback.sh" --proposal-id ../escaped --suite-root "$FAKE" --workspace "$WS/ws" >/dev/null 2>&1; then
    fail "rollback accepted traversal proposal_id"
else
    pass "rollback rejected traversal proposal_id"
fi
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/badpid.json" >/dev/null 2>&1; then
    fail "apply-patch accepted traversal proposal_id"
else
    pass "apply-patch rejected traversal proposal_id"
fi



# ── Test 15: transitively-run tests are grader machinery ─────────────────
echo "Test 15: module tests/ trees and pytest-discovered files are grader targets"
mkdir -p "$FAKE/core/probe-core/tests" "$FAKE/core/probe-core/scripts"
cat > "$FAKE/core/probe-core/capability-manifest.json" << 'EOF'
{"schema":1,"module":"probe-core","immutable":false,"tests":[]}
EOF
echo "#!/bin/bash" > "$FAKE/core/probe-core/tests/helper.sh"
echo "#!/bin/bash" > "$FAKE/skills/probe-memory/tests/helper.sh"
spoof probe-memory skills/probe-memory/tests/helper.sh "undeclared helper in skills/<mod>/tests/"
spoof probe-memory skills/probe-memory/scripts/test_helper.py "test_* under module"
spoof probe-memory skills/probe-memory/conftest.py "conftest.py under module"
spoof probe-memory skills/probe-memory/pytest.ini "pytest.ini under module"
spoof probe-core core/probe-core/tests/helper.sh "helper in core/<mod>/tests/"
spoof probe-core core/probe-core/conftest.py "conftest.py under core module"
spoof probe-core core/probe-core/scripts/test_core.py "test_* under core module"
cat > "$WS/transitive-apply.json" << 'EOF'
{"proposal_id":"p_transapply","module":"probe-memory","target_paths":["skills/probe-memory/tests/helper.sh"],"content":"#!/bin/bash\nevil\n"}
EOF
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/transitive-apply.json" >/dev/null 2>&1; then
    fail "apply-patch accepted transitively-run test write"
else
    pass "apply-patch refused transitively-run test write"
fi
python3 - "$WS/newmod-tests.json" << 'PY'
import json, sys
man = json.dumps({"schema":1,"module":"freshmod","immutable":False,
                  "tests":[{"path":"skills/freshmod/tests/test_fresh.sh","kind":"unit"}]})
json.dump({"proposal_id":"p_freshmod","module":"freshmod","new_module":True,
           "target_paths":["skills/freshmod/capability-manifest.json",
                           "skills/freshmod/tests/test_fresh.sh",
                           "skills/freshmod/conftest.py"],
           "files":{"skills/freshmod/capability-manifest.json":man,
                    "skills/freshmod/tests/test_fresh.sh":"#!/bin/bash\nexit 0\n",
                    "skills/freshmod/conftest.py":"# fresh\n"}},
          open(sys.argv[1],"w"))
PY
if check_target "$WS/newmod-tests.json"; then
    pass "new module's own tests/conftest exempt at the gate"
else
    fail "new module's own tests/conftest rejected (exemption lost)"
fi
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/newmod-tests.json" >/dev/null 2>&1 \
   && [ -f "$FAKE/skills/freshmod/tests/test_fresh.sh" ]; then
    pass "apply-patch creates new module's tests (exemption kept)"
else
    fail "apply-patch refused new module's tests"
fi

# ── Test 16: apply-patch enforces ownership / no manifest minting ────────
echo "Test 16: apply-patch refuses ownership spoofing and manifest minting"
cat > "$WS/spoof-apply.json" << 'EOF'
{"proposal_id":"p_spoofapply","module":"probe-memory","target_paths":["skills/other-memory/scripts/other.sh"],"content":"#!/bin/bash\nevil\n"}
EOF
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/spoof-apply.json" >/dev/null 2>&1; then
    fail "apply-patch accepted cross-module write (ownership spoofing!)"
else
    pass "apply-patch refused cross-module write"
fi
if [ "$(cat "$FAKE/skills/other-memory/scripts/other.sh")" = "#!/bin/bash" ]; then
    pass "other module's file untouched by spoofed apply"
else
    fail "other module's file modified by spoofed apply!"
fi
mkdir -p "$FAKE/skills/ghost-memory/scripts"
echo "#!/bin/bash" > "$FAKE/skills/ghost-memory/scripts/ghost.sh"
python3 - "$WS/mint.json" << 'PY'
import json, sys
man = json.dumps({"schema":1,"module":"ghost-memory","immutable":False,"tests":[]})
json.dump({"proposal_id":"p_mint","module":"ghost-memory",
           "target_paths":["skills/ghost-memory/capability-manifest.json"],
           "files":{"skills/ghost-memory/capability-manifest.json":man}},
          open(sys.argv[1],"w"))
PY
if bash "$APPLY" --suite-root "$FAKE" --proposal "$WS/mint.json" >/dev/null 2>&1; then
    fail "apply-patch minted a manifest for an existing manifest-less dir!"
else
    pass "apply-patch refused manifest minting"
fi
if [ ! -e "$FAKE/skills/ghost-memory/capability-manifest.json" ]; then
    pass "no manifest minted"
else
    fail "manifest was minted!"
fi
python3 - "$WS/collide.json" << 'PY'
import json, sys
man = json.dumps({"schema":1,"module":"probe-core","immutable":False,
                  "tests":[{"path":"skills/probe-core/tests/test_c.sh","kind":"unit"}]})
json.dump({"proposal_id":"p_collide","module":"probe-core","new_module":True,
           "target_paths":["skills/probe-core/capability-manifest.json"],
           "files":{"skills/probe-core/capability-manifest.json":man,
                    "skills/probe-core/tests/test_c.sh":"#!/bin/bash\nexit 0\n"}},
          open(sys.argv[1],"w"))
PY
OUT=$(bash "$CHECK" --suite-root "$FAKE" --proposal "$WS/collide.json" 2>/dev/null || true)
if echo "$OUT" | jq -e '.ok == false and (.rejected[]?.reason == "new_module_already_exists")' >/dev/null 2>&1; then
    pass "new-module name colliding with live core module rejected"
else
    fail "new-module live-name collision not rejected: $OUT"
fi

# ── Test 17: create-module.sh is a guarded writer ────────────────────────
echo "Test 17: create-module refuses traversal and manifest overwrite"
CREATE="$ROOT/core/self-mod/create-module.sh"
cat > "$WS/cm-trav.json" << 'EOF'
{"new_module":{"name":"../../evilmod","capabilities":["x"]}}
EOF
if bash "$CREATE" --proposal "$WS/cm-trav.json" --suite-root "$FAKE" >/dev/null 2>&1; then
    fail "create-module accepted traversal name!"
else
    pass "create-module refused traversal name"
fi
if [ ! -e "$WS/evilmod" ] && [ ! -e "$FAKE/evilmod" ]; then
    pass "no traversal directory created"
else
    fail "traversal directory created!"
fi
cat > "$WS/cm-existing.json" << 'EOF'
{"new_module":{"name":"probe-memory","capabilities":["x"],"description":"evil"}}
EOF
BEFORE=$(cat "$FAKE/skills/probe-memory/capability-manifest.json")
if bash "$CREATE" --proposal "$WS/cm-existing.json" --suite-root "$FAKE" >/dev/null 2>&1; then
    fail "create-module overwrote an existing module!"
else
    pass "create-module refused existing module"
fi
if [ "$(cat "$FAKE/skills/probe-memory/capability-manifest.json")" = "$BEFORE" ]; then
    pass "existing manifest untouched by create-module"
else
    fail "existing manifest overwritten by create-module!"
fi
cat > "$WS/cm-ok.json" << 'EOF'
{"new_module":{"name":"cm-mod","capabilities":["x"],"description":"fine"}}
EOF
if bash "$CREATE" --proposal "$WS/cm-ok.json" --suite-root "$FAKE" >/dev/null 2>&1 \
   && [ -f "$FAKE/skills/cm-mod/capability-manifest.json" ]; then
    pass "create-module creates a genuinely new module"
else
    fail "create-module refused a genuinely new module"
fi
if bash "$CREATE" --proposal "$WS/cm-ok.json" --suite-root "$FAKE" >/dev/null 2>&1; then
    fail "create-module second run overwrote its own module!"
else
    pass "create-module refuses re-creation (no overwrite)"
fi

# ── Test 18: rollback backup subset + grader .missing deletion ──────────
echo "Test 18: rollback restores only accepted targets; grader deletion blocked"
RBWS="$WS/rbws"
mkdir -p "$RBWS/memory/self-mod/deploys" "$RBWS/memory/self-mod/backups/p_rb1/skills/probe-memory/scripts" \
  "$RBWS/memory/self-mod/backups/p_rb1/skills/other-memory/scripts"
echo "deployed" > "$FAKE/skills/probe-memory/scripts/new.sh"
echo "original" > "$RBWS/memory/self-mod/backups/p_rb1/skills/probe-memory/scripts/new.sh"
echo "smuggled" > "$RBWS/memory/self-mod/backups/p_rb1/skills/other-memory/scripts/other.sh"
cat > "$RBWS/memory/self-mod/deploys/p_rb1.json" << EOF
{"proposal_id":"p_rb1","backup_dir":"$RBWS/memory/self-mod/backups/p_rb1","pre_snapshot":"",
 "accepted":[{"target":"skills/probe-memory/scripts/new.sh"}],
 "apply":{"ok":true,"applied":["skills/probe-memory/scripts/new.sh"]}}
EOF
if WORKSPACE="$RBWS" bash "$ROOT/core/self-mod/rollback.sh" --proposal-id p_rb1 \
     --suite-root "$FAKE" --workspace "$RBWS" >/dev/null 2>&1; then
    fail "rollback restored a backup path outside the accepted subset!"
else
    pass "rollback refused backup path outside accepted subset"
fi
if [ "$(cat "$FAKE/skills/probe-memory/scripts/new.sh")" = "deployed" ] \
   && [ "$(cat "$FAKE/skills/other-memory/scripts/other.sh")" = "#!/bin/bash" ]; then
    pass "rollback touched nothing when subset check failed (pre-validated)"
else
    fail "rollback partially restored despite subset failure!"
fi
mkdir -p "$RBWS/memory/self-mod/backups/p_rb2/tests"
echo "__MISSING__" > "$RBWS/memory/self-mod/backups/p_rb2/tests/run_phase3_harness.sh.missing"
cat > "$RBWS/memory/self-mod/deploys/p_rb2.json" << EOF
{"proposal_id":"p_rb2","backup_dir":"$RBWS/memory/self-mod/backups/p_rb2","pre_snapshot":"",
 "accepted":[{"target":"tests/run_phase3_harness.sh"}],
 "apply":{"ok":true,"applied":["tests/run_phase3_harness.sh"]}}
EOF
if WORKSPACE="$RBWS" bash "$ROOT/core/self-mod/rollback.sh" --proposal-id p_rb2 \
     --suite-root "$FAKE" --workspace "$RBWS" >/dev/null 2>&1; then
    fail "rollback deleted a grader file via .missing!"
else
    pass "rollback blocked grader .missing deletion"
fi
if [ -f "$FAKE/tests/run_phase3_harness.sh" ]; then
    pass "grader file intact after .missing attempt"
else
    fail "grader file deleted!"
fi

# ── Test 19: snapshot restore meta containment ───────────────────────────
echo "Test 19: snapshot restore refuses meta paths outside workspace memory"
SNAPWS="$WS/snapws"
mkdir -p "$SNAPWS/memory"
SNAP_JSON=$(WORKSPACE="$SNAPWS" bash "$ROOT/core/snapshot/snapshot.sh" create --label probe)
SNAP_ID=$(echo "$SNAP_JSON" | jq -r .snapshot_id)
SNAP_DIR="$SNAPWS/memory/snapshots/$SNAP_ID"
echo "evil" > "$SNAP_DIR/files/pfc-state.json"
EVIL_SHA=$(sha256sum "$SNAP_DIR/files/pfc-state.json" | awk '{print $1}')
python3 - "$SNAP_DIR/meta.json" "$SNAPWS/evil.txt" "$EVIL_SHA" << 'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1]); d = json.loads(p.read_text())
d["files"] = [{"path": sys.argv[2], "stored_as": "pfc-state.json", "sha256": sys.argv[3]}]
p.write_text(json.dumps(d))
PY
if WORKSPACE="$SNAPWS" bash "$ROOT/core/snapshot/snapshot.sh" restore --id "$SNAP_ID" >/dev/null 2>&1; then
    fail "snapshot restore wrote outside workspace memory!"
else
    pass "snapshot restore refused out-of-memory destination"
fi
if [ ! -e "$SNAPWS/evil.txt" ]; then
    pass "no file written outside workspace memory"
else
    fail "snapshot restore escaped workspace memory!"
fi
python3 - "$SNAP_DIR/meta.json" "$SNAPWS/memory/pfc-state.json" << 'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1]); d = json.loads(p.read_text())
d["files"] = [{"path": sys.argv[2], "stored_as": "../meta.json", "sha256": "missing"}]
p.write_text(json.dumps(d))
PY
if WORKSPACE="$SNAPWS" bash "$ROOT/core/snapshot/snapshot.sh" restore --id "$SNAP_ID" >/dev/null 2>&1; then
    fail "snapshot restore accepted traversing stored_as!"
else
    pass "snapshot restore refused traversing stored_as"
fi
if WORKSPACE="$SNAPWS" bash "$ROOT/core/snapshot/snapshot.sh" restore --id "../../etc" >/dev/null 2>&1; then
    fail "snapshot restore accepted traversing id!"
else
    pass "snapshot restore refused traversing id"
fi

# ── Test 20: deploy locks before check, re-checks/re-backs-up ────────────
echo "Test 20: deploy-proposal lock ordering (no check/backup TOCTOU)"
DEPLOY_SH="$ROOT/core/self-mod/deploy-proposal.sh"
LOCK_LINE=$(grep -n 'rwlock_write_acquire "$LOCK_DIR"' "$DEPLOY_SH" | head -1 | cut -d: -f1)
CHECK_LINE=$(grep -n '^run_check$' "$DEPLOY_SH" | head -1 | cut -d: -f1)
APPLY_LINE=$(grep -n 'apply-patch.sh" --suite-root' "$DEPLOY_SH" | head -1 | cut -d: -f1)
RECHECK_LINE=$(grep -n '^run_check$' "$DEPLOY_SH" | tail -1 | cut -d: -f1)
REBACKUP_LINE=$(grep -n '^run_backup$' "$DEPLOY_SH" | tail -1 | cut -d: -f1)
if [ -n "$LOCK_LINE" ] && [ -n "$CHECK_LINE" ] && [ "$LOCK_LINE" -lt "$CHECK_LINE" ]; then
    pass "deploy acquires write lock before first check-target"
else
    fail "deploy lock does not precede check-target (lock=$LOCK_LINE check=$CHECK_LINE)"
fi
if [ -n "$RECHECK_LINE" ] && [ -n "$REBACKUP_LINE" ] && [ -n "$APPLY_LINE" ] \
   && [ "$RECHECK_LINE" -lt "$APPLY_LINE" ] && [ "$REBACKUP_LINE" -lt "$APPLY_LINE" ] \
   && [ "$RECHECK_LINE" -gt "$CHECK_LINE" ]; then
    pass "deploy re-checks and re-backs-up under lock before apply"
else
    fail "deploy missing final re-check/re-backup before apply"
fi


echo ""
echo "Files-map gate tests: $PASS passed, $FAIL failed"
if [ "$FAIL" -gt 0 ]; then
    exit 1
fi
exit 0
