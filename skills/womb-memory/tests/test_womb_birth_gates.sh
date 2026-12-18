#!/bin/bash
# test_womb_birth_gates.sh — Womb plan Task 6, Step 1 (verbatim asserts
# 1-6) + the task's hard-rule additions (7-8). No test touches a GPU:
# every birth path here ends at a refusal (exit 3) or a pre-flight
# failure (exit 2) before any training could be dispatched.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
SCRIPTS="$HERE/../scripts"
BIRTH="$SCRIPTS/birth-run.sh"
EVAL="$SCRIPTS/sealed-eval-run.sh"
CERTIFY="$SCRIPTS/certify.py"
PASS=0; FAIL=0
ok()   { PASS=$((PASS+1)); echo "ok - $1"; }
bad()  { FAIL=$((FAIL+1)); echo "FAIL - $1"; }
check(){ # check <name> <condition-already-evaluated 0/1>
  if [ "$2" -eq 0 ]; then ok "$1"; else bad "$1"; fi
}

TMP="$(mktemp -d)"
TMP_MSYS="$TMP"
# Native Windows Python needs Windows paths for fixture files passed by this test.
if command -v cygpath >/dev/null 2>&1; then
  TMP="$(cygpath -am "$TMP")"
fi
trap 'case "$TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$TMP";; *) echo "REFUSING rm -rf outside /tmp: $TMP" >&2;; esac' EXIT
export WORKSPACE="$TMP/ws"
mkdir -p "$WORKSPACE/memory"

# Fixture builder: one gestation + corpus in a temp workspace.
cat > "$TMP/build_fixture.py" <<'PYEOF'
import hashlib, importlib.util, json, os, sys
from datetime import datetime, timezone
ws, gid, tier, at_term, gstate = sys.argv[1:6]
scripts = sys.argv[6]
def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(scripts, fn))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod
rc = _load("rc", "readiness-check.py")
pf = _load("pf", "placenta-filter.py")
mem = os.path.join(ws, "memory")
os.makedirs(mem, exist_ok=True)
# Real sealed screen so the readiness placenta re-screen can admit.
with open(os.path.join(mem, "womb-sealed-fingerprints.jsonl"), "w") as f:
    f.write(json.dumps({"shingles": sorted(pf.shingle_hashes(
        "a sealed passage no fixture row resembles at all"))}) + "\n")
# T3 gate signature the fresh evaluation's seventh trigger reads.
os.makedirs(os.path.join(mem, "womb-gate"), exist_ok=True)
with open(os.path.join(mem, "womb-gate", f"{gid}.t3-signed.json"), "w") as f:
    json.dump({"gestation_id": gid, "signed_by": "juno-gate",
               "at": "2026-12-01T00:00:00Z"}, f)
cdir = os.path.join(mem, "womb-corpus", gid)
os.makedirs(cdir, exist_ok=True)
source = ("transcripts/corpus/atlas-conversation.jsonl" if tier == "harness_transcript_unadjudicated"
          else "wa-appellate-rhetorical-role-v1")
rows = [{"row_id": f"r{i}", "text": f"fixture training row number {i} here",
         "source": source, "validator": "atlas", "tier": tier}
        for i in range(3)]
with open(os.path.join(cdir, "corpus.jsonl"), "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
manifest = {"gestation_id": gid, "version": 1, "total_admitted": len(rows),
            "tier_mix": {tier: len(rows)}, "quarantine_unresolved": 0,
            "updated_at": "2026-12-01T00:00:00Z"}
with open(os.path.join(cdir, "manifest.json"), "w") as f:
    json.dump(manifest, f, indent=1)
digest = rc.corpus_hash(cdir)
contract = {"thing": "test capability", "class": "capability",
            "intended_duty": "test", "owning_organ_domain": "womb",
            "corpus_sources": [source], "tier_targets": {tier: 1.0},
            "readiness": {"min_corpus_rows": 1},
            "trials": {"internal_pass_rate": 0.8},
            "stillbirth": {"delta": "<=0"},
            "max_term_rounds": 10,
            "envelope": {"disk_gb": 10, "gpu_minutes": 60, "agent_turns": 100},
            "hyperparameters": {}, "eval_margin": 0,
            "protected_subscores": {"role_accuracy": 0.05},
            "gate_signature": {"signed_by": "atlas-gate", "at": "2026-12-01T00:00:00Z"}}
g = {"id": gid, "class": "capability", "contract": contract,
     "trimester": "T3", "state": gstate,
     "midwife": {"reader": "independent-fixture-reader", "at": "2026-12-01T00:00:00Z",
                 "verdict": "concur", "notes": "fixture read"},
     "corpus": {"version": 1, "hash": digest, "tier_mix": {tier: len(rows)}},
     "trials": {"measured_by": "trial-verifier-1",
                "at": "2026-12-01T00:00:00Z",
                "metrics": {"internal_pass_rate": 0.9}},
     "readiness": {},
     "envelope": {"disk_gb": 10, "gpu_minutes": 60, "agent_turns": 100,
                  "used": {"disk_gb": 0, "gpu_minutes": 0, "agent_turns": 0}},
     "baseline_eval": {"suite_version": "courtroom-v1", "score": 19,
                       "invocation": "true",
                       "protected_subscores": {"role_accuracy": 0.80}},
     "created_at": "2026-12-01T00:00:00Z", "transitions": []}
state = {"version": "1.0", "lastConsultedAt": None, "lastRound": None,
         "lastRoundAt": None, "lastUpdated": None,
         "lastBarrierProbe": {"at": datetime.now(timezone.utc).isoformat(),
                              "probed": 40, "leaked": 0},
         "totals": {"rounds": 0, "gestationsAdmitted": 1, "births": 0,
                    "stillbirths": 0, "reabsorbed": 0, "barrierProbes": 0,
                    "barrierLeaks": 0},
         "gestations": [g]}
# Stored readiness is a REAL bound evaluation (birth re-evaluates and
# refuses divergence); at_term=0 fixtures store the same record with
# at_term flipped off, which is exactly the not-at-term refusal case.
g["readiness"] = rc.evaluate_gestation(g, state, mem, round_id="round_test")
if at_term != "1":
    g["readiness"]["at_term"] = False
with open(os.path.join(mem, "womb-state.json"), "w") as f:
    json.dump(state, f, indent=1)
PYEOF

sign() { # sign <gid>
  mkdir -p "$WORKSPACE/memory/womb-gate"
  python3 - "$WORKSPACE" "$1" <<'PYEOF'
import json, os, sys
ws, gid = sys.argv[1], sys.argv[2]
rec = {"gestation_id": gid, "signed_by": "atlas-gate",
       "at": "2026-12-01T00:00:00Z", "readiness_round": "round_test"}
p = os.path.join(ws, "memory", "womb-gate", f"{gid}.birth-signed.json")
json.dump(rec, open(p, "w"), indent=1)
PYEOF
}
state_field() { # state_field <gid> <field>
  python3 - "$WORKSPACE" "$1" "$2" <<'PYEOF'
import json, os, sys
s = json.load(open(os.path.join(sys.argv[1], "memory", "womb-state.json")))
for g in s["gestations"]:
    if g["id"] == sys.argv[2]: print(g.get(sys.argv[3], ""))
PYEOF
}

REAL_TIER="ai_adjudicated_candidate_not_human_gold"
FALLBACK_TIER="harness_transcript_unadjudicated"

# 1. birth-run.sh with no signature record exits 3 and starts no process
python3 "$TMP/build_fixture.py" "$WORKSPACE" g1 "$REAL_TIER" 1 at_term "$SCRIPTS"
out="$(bash "$BIRTH" g1 2>&1)"; rc=$?
[ $rc -eq 3 ]; check "1: no signature -> exit 3" $?
[ ! -f "$WORKSPACE/memory/womb-births/g1.birth-record.json" ]; check "1: no birth record written" $?
echo "$out" | grep -qi "signature"; check "1: refusal names the signature" $?

# 2. signature but readiness.at_term != true exits 3
python3 "$TMP/build_fixture.py" "$WORKSPACE" g2 "$REAL_TIER" 0 at_term "$SCRIPTS"
sign g2
out="$(bash "$BIRTH" g2 2>&1)"; rc=$?
[ $rc -eq 3 ]; check "2: signed but not at_term -> exit 3" $?
echo "$out" | grep -qi "at_term"; check "2: refusal names at_term" $?

# 3. signature + at_term but routes down exits 2, stderr names the check
python3 "$TMP/build_fixture.py" "$WORKSPACE" g3 "$REAL_TIER" 1 at_term "$SCRIPTS"
sign g3
out="$(WOMB_CODYPX_EXEC=/bin/false bash "$BIRTH" g3 2>&1)"; rc=$?
[ $rc -eq 2 ]; check "3: routes down -> exit 2 (pre-flight)" $?
echo "$out" | grep -q "codypc_route"; check "3: stderr names codypc_route" $?
[ "$(state_field g3 state)" = "at_term" ]; check "3: gestation not transitioned" $?

# 3b. live probe (real codypc-exec, nothing stubbed): pre-flight must
# still fail closed at exit 2 — no evidence, no dispatch.
# WOMB_GPU_STABILITY_CMD is explicitly cleared: this test asserts the
# no-stability-evidence path, and must not inherit a live wired value
# from the caller's environment (which would make it nondeterministic).
python3 "$TMP/build_fixture.py" "$WORKSPACE" g3b "$REAL_TIER" 1 at_term "$SCRIPTS"
sign g3b
out="$(WOMB_GPU_STABILITY_CMD= WOMB_PROBE_TIMEOUT=20 bash "$BIRTH" g3b 2>&1)"; rc=$?
[ $rc -eq 2 ]; check "3b: live pre-flight -> exit 2, nothing faked" $?
[ ! -f "$WORKSPACE/memory/womb-births/g3b.birth-record.json" ]; check "3b: no birth record written" $?

# 4. sealed-eval-run.sh with no birth record exits 3
out="$(bash "$EVAL" g1 2>&1)"; rc=$?
[ $rc -eq 3 ]; check "4: sealed-eval with no birth record -> exit 3" $?

# 7 (hard rule). fallback-corpus gestation -> exit 3 spike_real_corpus_pending
python3 "$TMP/build_fixture.py" "$WORKSPACE" g7 "$FALLBACK_TIER" 1 at_term "$SCRIPTS"
sign g7
out="$(bash "$BIRTH" g7 2>&1)"; rc=$?
[ $rc -eq 3 ]; check "7: fallback corpus -> exit 3" $?
echo "$out" | grep -q "spike_real_corpus_pending"; check "7: reason named spike_real_corpus_pending" $?
grep -q "spike_real_corpus_pending" "$WORKSPACE/memory/womb-ledger.jsonl"; check "7: refusal ledgered with the named reason" $?

# certify fixtures: gestation in birthing state + fabricated eval records
mk_eval() { # mk_eval <gid> <birth_score> <role_birth> [provenance 1/0]
  mkdir -p "$WORKSPACE/memory/womb-births"
  python3 - "$WORKSPACE" "$1" "$2" "$3" "$4" <<'PYEOF'
import json, os, sys
ws, gid, birth, role, prov = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
rec = {"gestation_id": gid, "baseline_score": 19, "birth_score": birth,
       "suite_version": "courtroom-v1",
       "protected_subscores": {"role_accuracy": role},
       "ran_at": "2026-12-01T00:00:00Z"}
if prov == "1":
    rec["tier"] = "ai_adjudicated_candidate_not_human_gold"
    rec["validator_caveat"] = "dataset accuracy UNKNOWN — validator was the authoring agent"
p = os.path.join(ws, "memory", "womb-births", f"{gid}.eval.json")
json.dump(rec, open(p, "w"), indent=1)
PYEOF
}

# 5. certify.py on a fabricated passing eval record issues a certificate
#    containing tier and validator_caveat; gestation -> shadow
python3 "$TMP/build_fixture.py" "$WORKSPACE" g5 "$REAL_TIER" 1 birthing "$SCRIPTS"
mk_eval g5 24 0.82 1
python3 - "$WORKSPACE/memory/womb-state.json" <<'PYEOF'
import json, sys
path = sys.argv[1]
state = json.load(open(path))
next(g for g in state["gestations"] if g["id"] == "g5")["midwife"] = {
    "reader": "independent-fixture-reader", "at": "2026-12-01T00:00:00Z",
    "verdict": "dissent", "notes": "measured concern"}
json.dump(state, open(path, "w"))
PYEOF
out="$(python3 "$CERTIFY" --gestation g5 2>&1)"; rc=$?
[ $rc -eq 3 ] && [ ! -f "$WORKSPACE/memory/womb-births/g5.certificate.json" ]
check "5: independent dissent vetoes birth certificate" $?
echo "$out" | grep -q "independent_birth_veto"
check "5: veto reason named" $?
python3 - "$WORKSPACE/memory/womb-state.json" <<'PYEOF'
import json, sys
path = sys.argv[1]
state = json.load(open(path))
next(g for g in state["gestations"] if g["id"] == "g5")["midwife"]["verdict"] = "concur"
json.dump(state, open(path, "w"))
PYEOF
out="$(python3 "$CERTIFY" --gestation g5 2>&1)"; rc=$?
[ $rc -eq 0 ]; check "5: certify passing eval -> exit 0" $?
cert="$WORKSPACE/memory/womb-births/g5.certificate.json"
[ -f "$cert" ]; check "5: birth certificate written" $?
python3 -c "import json,sys; c=json.load(open('$cert')); sys.exit(0 if c.get('tier') and c.get('validator_caveat') and c.get('type')=='birth' else 1)"
check "5: certificate carries tier + validator_caveat" $?
[ "$(state_field g5 state)" = "shadow" ]; check "5: gestation birthing -> shadow" $?

# 6. certify.py on a fabricated failing eval record issues a stillbirth
#    certificate naming the failed criterion; state stillborn
python3 "$TMP/build_fixture.py" "$WORKSPACE" g6 "$REAL_TIER" 1 birthing "$SCRIPTS"
mk_eval g6 18 0.82 1
out="$(python3 "$CERTIFY" --gestation g6 2>&1)"; rc=$?
[ $rc -eq 0 ]; check "6: certify failing eval -> exit 0 (determination made)" $?
scert="$WORKSPACE/memory/womb-births/stillborn/g6/certificate.json"
[ -f "$scert" ]; check "6: stillbirth certificate in read-only archive" $?
python3 -c "import json,sys; c=json.load(open('$scert')); sys.exit(0 if c.get('type')=='stillbirth' and 'sealed_eval_delta' in c.get('failing_criteria',[]) and c.get('tier') and c.get('validator_caveat') else 1)"
check "6: stillbirth cert names sealed_eval_delta + provenance" $?
[ "$(state_field g6 state)" = "stillborn" ]; check "6: gestation -> stillborn" $?

# 8 (hard rule). certify.py rejects a provenance-less eval record:
#    nonzero exit, no certificate of either kind
python3 "$TMP/build_fixture.py" "$WORKSPACE" g8 "$REAL_TIER" 1 birthing "$SCRIPTS"
mk_eval g8 24 0.82 0
out="$(python3 "$CERTIFY" --gestation g8 2>&1)"; rc=$?
[ $rc -ne 0 ]; check "8: provenance-less eval record -> nonzero exit" $?
[ ! -f "$WORKSPACE/memory/womb-births/g8.certificate.json" ] && [ ! -f "$WORKSPACE/memory/womb-births/stillborn/g8/certificate.json" ]
check "8: no certificate written" $?
[ "$(state_field g8 state)" = "birthing" ]; check "8: gestation state untouched" $?

# --- Stubbed-transport tests (pre-flight repair, 2026-12-01) --------
# A stub codypc-exec stands in for the transport so pre-flight can be
# driven to specific checks with controlled evidence. The stub tells
# the three probes apart by their command text: the hash probe
# (contains 'Get-FileHash') answers from $STUB_HASH, the evidence
# probe (contains 'DATA_VOLUME') from $STUB_EV, the light identity
# probe (contains 'COMPUTERNAME') from $STUB_ID; anything else is the
# route echo or the stability command and succeeds.
cat > "$TMP/stub-codypc-exec" <<'STUBEOF'
#!/bin/bash
cmd="${@: -1}"
case "$cmd" in
  *Get-FileHash*) cat "$STUB_HASH";;
  *DATA_VOLUME*) cat "$STUB_EV";;
  *COMPUTERNAME*) cat "$STUB_ID";;
  *) echo "WOMB_ROUTE_OK";;
esac
exit 0
STUBEOF
chmod +x "$TMP/stub-codypc-exec"

write_ev() { # write_ev <hostname> <genie> <base 1/0>
  if [ "$3" = "1" ]; then
    BASE_LINES="BASE_PATH=I:\\Downloads
BASE_SHARDS=4
BASE_BYTES=16060556376"
    echo "BASE_HASH_OK=YES" > "$TMP/hash.txt"
  else
    BASE_LINES=""
    : > "$TMP/hash.txt"
  fi
  cat > "$TMP/ev.txt" <<EOF
HOSTNAME=$1
USER_NAME=cody
CPU_NAME=AMD Ryzen 7 3700X 8-Core Processor
GPU_5700XT=OK
GPU_K600=OK
GENIE_TREE=$2
DATA_VOLUME=C
DATA_FREE_GB=159.9
SERVING_PROCS=0
GPU_JOBS=0
$BASE_LINES
EOF
  cat > "$TMP/id.txt" <<EOF
HOSTNAME=$1
USER_NAME=cody
CPU_NAME=AMD Ryzen 7 3700X 8-Core Processor
GPU_5700XT=OK
GPU_K600=OK
GENIE_TREE=$2
EOF
}
export STUB_EV="$TMP/ev.txt" STUB_ID="$TMP/id.txt" STUB_HASH="$TMP/hash.txt"
run_stubbed() { # run_stubbed <gid>
  WOMB_CODYPX_EXEC="$TMP_MSYS/stub-codypc-exec" WOMB_GPU_STABILITY_CMD="STAB_OK" \
    WOMB_EVIDENCE_TIMEOUT=10 bash "$BIRTH" "$1" 2>&1
}

# 10. fully-stubbed happy path: healthy measured evidence for every
#     check -> dispatch (exit 0), birth record filed, -> birthing
python3 "$TMP/build_fixture.py" "$WORKSPACE" g10 "$REAL_TIER" 1 at_term "$SCRIPTS"
sign g10
write_ev "DESKTOP-D5EBT8P" "OK" 1
out="$(run_stubbed g10)"; rc=$?
[ $rc -eq 0 ]; check "10: stubbed happy path -> exit 0 (dispatched)" $?
[ -f "$WORKSPACE/memory/womb-births/g10.birth-record.json" ]; check "10: birth record written" $?
[ "$(state_field g10 state)" = "birthing" ]; check "10: gestation at_term -> birthing" $?

# 11. wrong-identity evidence -> exit 2 naming real_pc_identity.
#     The stub machine has every other fact healthy but the wrong
#     hostname and no genie tree: identity must fail on the NEW
#     Windows evidence set (and the old 'a1' anchor must not pass).
python3 "$TMP/build_fixture.py" "$WORKSPACE" g11 "$REAL_TIER" 1 at_term "$SCRIPTS"
sign g11
write_ev "a1" "MISSING" 1
out="$(run_stubbed g11)"; rc=$?
[ $rc -eq 2 ]; check "11: wrong identity -> exit 2 (pre-flight)" $?
echo "$out" | grep -q "real_pc_identity"; check "11: stderr names real_pc_identity" $?
[ ! -f "$WORKSPACE/memory/womb-births/g11.birth-record.json" ]; check "11: no birth record written" $?
[ "$(state_field g11 state)" = "at_term" ]; check "11: gestation not transitioned" $?

# 12. missing base-model evidence -> exit 2 naming base_model_integrity.
#     Identity and every earlier check are healthy; the evidence probe
#     emits NO BASE_* markers at all: absent evidence fails closed.
python3 "$TMP/build_fixture.py" "$WORKSPACE" g12 "$REAL_TIER" 1 at_term "$SCRIPTS"
sign g12
write_ev "DESKTOP-D5EBT8P" "OK" 0
out="$(run_stubbed g12)"; rc=$?
[ $rc -eq 2 ]; check "12: missing base evidence -> exit 2 (pre-flight)" $?
echo "$out" | grep -q "base_model_integrity"; check "12: stderr names base_model_integrity" $?
[ ! -f "$WORKSPACE/memory/womb-births/g12.birth-record.json" ]; check "12: no birth record written" $?
[ "$(state_field g12 state)" = "at_term" ]; check "12: gestation not transitioned" $?

# --- Foundation parent-evidence tests (PARENT_HASH wiring) ---------
# A foundation gestation's parent artifact lives on THIS side. The
# pre-flight parent-evidence probe must hash the actual file the
# growth contract names and match it against the contract's bound
# parent_ckpt_hash: real hash -> the stage passes; swapped artifact
# -> parent_hash_mismatch; deleted artifact -> parent_artifact_missing.
# Fixtures mirror tests/test_womb_growth.py's proven tiny-model shape.
TORCH_PY=""
for cand in "${WOMB_TEST_PYTHON:-}" "$HOME/.cache/womb-foundation-venv/bin/python" "$(command -v python3 || true)"; do
  [ -n "$cand" ] || continue
  # MSYS/Cygwin command shims can run Python from Bash, but cannot be passed
  # as executable to native Windows subprocess.CreateProcess. Resolve the
  # interpreter behind the shim and pass its native executable path onward.
  if command -v cygpath >/dev/null 2>&1; then
    native_python=$("$cand" -c 'import sys; print(sys.executable)' 2>/dev/null || true)
    if [ -n "$native_python" ]; then cand=$(cygpath -am "$native_python"); fi
  fi
  if "$cand" -c "import torch" 2>/dev/null; then TORCH_PY="$cand"; break; fi
done

if [ -z "$TORCH_PY" ]; then
  echo "SKIP - foundation parent-hash tests (no python with torch found)"
else
cat > "$TMP/build_foundation_fixture.py" <<'PYEOF'
import hashlib, importlib.util, json, os, sys
ws, gid, scripts, parent_path, probes_path = sys.argv[1:6]
import torch
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod
rc = _load("rc", os.path.join(scripts, "readiness-check.py"))
pf = _load("pf", os.path.join(scripts, "placenta-filter.py"))
fm = _load("foundation_model", os.path.join(scripts, "..", "foundation", "model.py"))
mem = os.path.join(ws, "memory")
os.makedirs(mem, exist_ok=True)
with open(os.path.join(mem, "womb-sealed-fingerprints.jsonl"), "w") as f:
    f.write(json.dumps({"shingles": sorted(pf.shingle_hashes(
        "a sealed passage no fixture row resembles at all"))}) + "\n")
os.makedirs(os.path.join(mem, "womb-gate"), exist_ok=True)
with open(os.path.join(mem, "womb-gate", f"{gid}.t3-signed.json"), "w") as f:
    json.dump({"gestation_id": gid, "signed_by": "juno-gate",
               "at": "2026-12-01T00:00:00Z"}, f)
cdir = os.path.join(mem, "womb-corpus", gid)
os.makedirs(cdir, exist_ok=True)
tier = "machine_judged_not_human_gold"
rows = [{"row_id": f"r{i}", "tier": tier,
         "text": f"growth corpus row number {i} here",
         "source": "open-corpus/row", "validator": "atlas"}
        for i in range(5)]
with open(os.path.join(cdir, "corpus.jsonl"), "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
with open(os.path.join(cdir, "manifest.json"), "w") as f:
    json.dump({"gestation_id": gid, "version": 1,
               "total_admitted": len(rows),
               "tier_mix": {tier: len(rows)},
               "quarantine_unresolved": 0}, f, indent=1)
frozen = rc.corpus_hash(cdir)
torch.manual_seed(7)
parent_cfg = fm.tiny_config()
parent = fm.FoundationLM.from_config(parent_cfg)
torch.save({"config": parent_cfg, "state_dict": parent.state_dict()}, parent_path)
real_hash = hashlib.sha256(open(parent_path, "rb").read()).hexdigest()
with open(probes_path, "w") as f:
    for i in range(256):
        f.write(f"probe prompt number {i} for preservation\n")
child_cfg = fm.tiny_config(fixture_vocab=True,
                           growth={"parent": "gest-parent",
                                   "event": "widen", "target_params": 0})
child_cfg.update({"d_ff": 384})
growth = {"parent_gestation": "gest-parent", "parent_ckpt_hash": real_hash,
          "child_config": child_cfg, "target_step": "F1",
          "parent_ckpt": parent_path, "parent_config": parent_cfg,
          "probes": probes_path}
contract = {"thing": "foundation growth F0 -> F1", "class": "foundation",
            "intended_duty": "grow the foundation lineage one rung",
            "owning_organ_domain": "womb",
            "corpus_sources": ["open-corpus"], "tier_targets": {tier: 1.0},
            "readiness": {"min_rows": 5},
            "trials": {"internal_pass_rate": 0.8},
            "stillbirth": {"eval_below_parent": True},
            "max_term_rounds": 40,
            "envelope": {"disk_gb": 10, "gpu_minutes": 600, "agent_turns": 50},
            "hyperparameters": {"lr": 0.001},
            "gate_signature": {"signed_by": "atlas-gate",
                               "at": "2026-12-01T00:00:00Z"},
            "growth": growth}
g = {"id": gid, "class": "foundation", "state": "at_term", "trimester": "T3",
     "contract": contract, "readiness": {},
     "midwife": {"reader": "independent-fixture-reader",
                 "at": "2026-12-01T00:00:00Z", "verdict": "concur"},
     "trials": {"measured_by": "trial-verifier-1",
                "at": "2026-12-01T00:00:00Z",
                "metrics": {"internal_pass_rate": 0.9}},
     "envelope": {"disk_gb": 10, "gpu_minutes": 600, "agent_turns": 50,
                  "used": {"disk_gb": 0, "gpu_minutes": 0, "agent_turns": 0}},
     "corpus": {"version": 1, "hash": frozen, "tier_mix": {tier: len(rows)}},
     "transitions": []}
from datetime import datetime, timezone
state = {"version": "1.0", "lastConsultedAt": None, "lastRound": None,
         "lastRoundAt": None, "lastUpdated": None,
         "lastBarrierProbe": {"at": datetime.now(timezone.utc).isoformat(),
                              "probed": 40, "leaked": 0},
         "totals": {"gestationsAdmitted": 1, "rounds": 1},
         "gestations": [g]}
g["readiness"] = rc.evaluate_gestation(g, state, mem, round_id="round_test")
assert g["readiness"]["at_term"], g["readiness"]
with open(os.path.join(mem, "womb-state.json"), "w") as f:
    json.dump(state, f, indent=1)
print(real_hash)
PYEOF

cat > "$TMP/swap_parent.py" <<'PYEOF'
import importlib.util, os, sys
scripts, parent_path = sys.argv[1], sys.argv[2]
import torch
spec = importlib.util.spec_from_file_location(
    "foundation_model", os.path.join(scripts, "..", "foundation", "model.py"))
fm = importlib.util.module_from_spec(spec); spec.loader.exec_module(fm)
torch.manual_seed(99)
parent = fm.FoundationLM.from_config(fm.tiny_config())
torch.save({"config": fm.tiny_config(), "state_dict": parent.state_dict()},
           parent_path)
PYEOF

run_found() { # run_found <gid>
  WOMB_CODYPX_EXEC="$TMP_MSYS/stub-codypc-exec" WOMB_GPU_STABILITY_CMD="STAB_OK" \
    WOMB_EVIDENCE_TIMEOUT=10 WOMB_PYTHON="$TORCH_PY" \
    WOMB_PROBES="$TMP/probes-$1.txt" bash "$BIRTH" "$1" 2>&1
}

# 13. foundation happy path: the probe measures the artifact's TRUE
#     hash (verified against sha256sum, independently of the fixture
#     builder's hashlib) -> base_model_integrity passes -> dispatch.
"$TORCH_PY" "$TMP/build_foundation_fixture.py" "$WORKSPACE" g13 "$SCRIPTS" \
  "$TMP/parent-g13.ckpt" "$TMP/probes-g13.txt" > "$TMP/hash-g13.txt" 2>"$TMP/build-g13.err"
if [ ! -s "$TMP/hash-g13.txt" ]; then cat "$TMP/build-g13.err" >&2; fi
sign g13
write_ev "DESKTOP-D5EBT8P" "OK" 1
out="$(run_found g13)"; rc=$?
[ $rc -eq 0 ]; check "13: foundation real parent hash -> exit 0 (dispatched)" $?
TRUE_HASH="$(sha256sum "$TMP/parent-g13.ckpt" | cut -d' ' -f1)"
[ "$TRUE_HASH" = "$(cat "$TMP/hash-g13.txt")" ]; check "13: fixture hash == sha256sum of artifact" $?
python3 - "$WORKSPACE/memory/womb-ledger.jsonl" "$TRUE_HASH" <<'PYEOF'
import json
import sys
with open(sys.argv[1], encoding="utf-8") as ledger:
    events = [json.loads(line) for line in ledger]
sys.exit(0 if any(event.get("event") == "parent_evidence"
                 and event.get("gestation_id") == "g13"
                 and event.get("measured_hash") == sys.argv[2] for event in events) else 1)
PYEOF
check "13: ledger parent_evidence carries the measured true hash" $?
[ -f "$WORKSPACE/memory/womb-births/g13.birth-record.json" ]; check "13: birth record written" $?
[ "$(state_field g13 state)" = "birthing" ]; check "13: gestation at_term -> birthing" $?

# 14. parent swapped after contract signing (loadable artifact, wrong
#     weights): expansion + preservation still pass, pre-flight must
#     fail at base_model_integrity naming parent_hash_mismatch.
"$TORCH_PY" "$TMP/build_foundation_fixture.py" "$WORKSPACE" g14 "$SCRIPTS" \
  "$TMP/parent-g14.ckpt" "$TMP/probes-g14.txt" > /dev/null
sign g14
"$TORCH_PY" "$TMP/swap_parent.py" "$SCRIPTS" "$TMP/parent-g14.ckpt"
out="$(run_found g14)"; rc=$?
[ $rc -eq 2 ]; check "14: swapped parent -> exit 2 (pre-flight)" $?
echo "$out" | grep -q "base_model_integrity"; check "14: stderr names base_model_integrity" $?
echo "$out" | grep -q "parent_hash_mismatch"; check "14: stderr names parent_hash_mismatch" $?
[ ! -f "$WORKSPACE/memory/womb-births/g14.birth-record.json" ]; check "14: no birth record written" $?
[ "$(state_field g14 state)" = "at_term" ]; check "14: gestation not transitioned" $?

# 15. parent artifact deleted after signing -> exit 2 naming
#     parent_artifact_missing at base_model_integrity.
"$TORCH_PY" "$TMP/build_foundation_fixture.py" "$WORKSPACE" g15 "$SCRIPTS" \
  "$TMP/parent-g15.ckpt" "$TMP/probes-g15.txt" > /dev/null
sign g15
rm "$TMP/parent-g15.ckpt"
out="$(run_found g15)"; rc=$?
[ $rc -eq 2 ]; check "15: deleted parent -> exit 2 (pre-flight)" $?
echo "$out" | grep -q "base_model_integrity"; check "15: stderr names base_model_integrity" $?
echo "$out" | grep -q "parent_artifact_missing"; check "15: stderr names parent_artifact_missing" $?
[ ! -f "$WORKSPACE/memory/womb-births/g15.birth-record.json" ]; check "15: no birth record written" $?
[ "$(state_field g15 state)" = "at_term" ]; check "15: gestation not transitioned" $?
fi

# 9. zero GPU/training processes were started by anything above
pgrep -f "unsloth|train-foundation" >/dev/null 2>&1; [ $? -ne 0 ]
check "9: no training process exists" $?

echo "---"
echo "PASS=$PASS FAIL=$FAIL"
[ $FAIL -eq 0 ]
