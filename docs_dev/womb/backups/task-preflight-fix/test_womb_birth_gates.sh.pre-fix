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
trap 'rm -rf "$TMP"' EXIT
export WORKSPACE="$TMP/ws"
mkdir -p "$WORKSPACE/memory"

# Fixture builder: one gestation + corpus in a temp workspace.
cat > "$TMP/build_fixture.py" <<'PYEOF'
import hashlib, importlib.util, json, os, sys
ws, gid, tier, at_term, gstate = sys.argv[1:6]
scripts = sys.argv[6]
spec = importlib.util.spec_from_file_location("rc", os.path.join(scripts, "readiness-check.py"))
rc = importlib.util.module_from_spec(spec); spec.loader.exec_module(rc)
mem = os.path.join(ws, "memory")
cdir = os.path.join(mem, "womb-corpus", gid)
os.makedirs(cdir, exist_ok=True)
source = ("transcripts/corpus/atlas-conversation.jsonl" if tier == "harness_transcript_unadjudicated"
          else "wa-appellate-rhetorical-role-v1")
rows = [{"row_id": f"r{i}", "text": f"row {i}", "source": source,
         "validator": "atlas", "tier": tier} for i in range(3)]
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
            "corpus_sources": [source], "tier_targets": {},
            "readiness": {"min_corpus_rows": 1}, "stillbirth": {"delta": "<=0"},
            "max_term_rounds": 10,
            "envelope": {"disk_gb": 10, "gpu_minutes": 60, "agent_turns": 100},
            "hyperparameters": {}, "eval_margin": 0,
            "protected_subscores": {"role_accuracy": 0.05},
            "gate_signature": {"signed_by": "atlas-gate", "at": "2026-12-01T00:00:00Z"}}
g = {"id": gid, "class": "capability", "contract": contract,
     "trimester": "T3", "state": gstate,
     "corpus": {"version": 1, "hash": digest, "tier_mix": {tier: len(rows)}},
     "readiness": {"gestation_id": gid, "at_term": at_term == "1",
                   "triggers": {}, "evaluated_at": "2026-12-01T00:00:00Z"},
     "envelope": {"disk_gb": 10, "gpu_minutes": 60, "agent_turns": 100,
                  "used": {"disk_gb": 0, "gpu_minutes": 0, "agent_turns": 0}},
     "baseline_eval": {"suite_version": "courtroom-v1", "score": 19,
                       "invocation": "true",
                       "protected_subscores": {"role_accuracy": 0.80}},
     "created_at": "2026-12-01T00:00:00Z", "transitions": []}
state = {"version": "1.0", "lastConsultedAt": None, "lastRound": None,
         "lastRoundAt": None, "lastUpdated": None,
         "totals": {"rounds": 0, "gestationsAdmitted": 1, "births": 0,
                    "stillbirths": 0, "reabsorbed": 0, "barrierProbes": 0,
                    "barrierLeaks": 0},
         "gestations": [g]}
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
python3 "$TMP/build_fixture.py" "$WORKSPACE" g3b "$REAL_TIER" 1 at_term "$SCRIPTS"
sign g3b
out="$(WOMB_PROBE_TIMEOUT=20 bash "$BIRTH" g3b 2>&1)"; rc=$?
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

# 9. zero GPU/training processes were started by anything above
pgrep -f "unsloth|train-foundation" >/dev/null 2>&1; [ $? -ne 0 ]
check "9: no training process exists" $?

echo "---"
echo "PASS=$PASS FAIL=$FAIL"
[ $FAIL -eq 0 ]
