#!/bin/bash
# sealed-eval-run.sh — run the sealed eval on a newborn, the same way
# the T1 baseline was run (plan Task 6, spec §7d). FAIL CLOSED:
#   exit 3 = REFUSED (no completed birth record for the gestation, or
#     no baseline_eval record to copy the invocation from — "same way"
#     is mechanical, read from the baseline record, never remembered).
#   exit 2 = the eval invocation itself failed.
#   exit 0 = eval record written to memory/womb-births/<id>.eval.json
#     with tier + validator_caveat copied from the corpus the placenta
#     stamped (§7d.4: a result without provenance registers nothing;
#     certify.py enforces it). No score is computed or reported
#     anywhere except inside the eval record.
# Usage: sealed-eval-run.sh <gestation-id>
set -u
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
WORKSPACE="${BRAIN_WORKSPACE:-${WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE WOMB_SCRIPT_DIR="$SCRIPT_DIR"
WOMB_SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
export WOMB_SCRIPT_DIR
exec python3 - "$@" <<'PYEOF'
import json, os, subprocess, sys
from datetime import datetime, timezone

WS = os.environ["WORKSPACE"]
MEM = os.path.join(WS, "memory")
STATE = os.path.join(MEM, "womb-state.json")
LEDGER = os.path.join(MEM, "womb-ledger.jsonl")
AUTHOR_CAVEAT = "dataset accuracy UNKNOWN — validator was the authoring agent"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


sys.path.insert(0, os.environ["WOMB_SCRIPT_DIR"])
import womb_identity
import womb_ledger


def ledger(event, **fields):
    rec = {"ts": now(), "action": event, "event": event}
    rec.update(fields)
    womb_ledger.append(LEDGER, [rec])


def refuse(gid, reason, detail):
    ledger("sealed_eval_refused", gestation_id=gid, reason=reason, detail=detail)
    print(f"sealed-eval-run: REFUSED {reason}: {detail}", file=sys.stderr)
    sys.exit(3)


def main():
    if len(sys.argv) < 2:
        print("sealed-eval-run: usage: sealed-eval-run.sh <gestation-id>", file=sys.stderr)
        return 3
    gid = sys.argv[1]
    births = os.path.join(MEM, "womb-births")
    rec_path = os.path.join(births, f"{gid}.birth-record.json")
    if not os.path.exists(rec_path):
        refuse(gid, "birth_record_missing",
               f"no birth record at memory/womb-births/{gid}.birth-record.json")
    try:
        record = json.load(open(rec_path))
    except Exception as e:
        refuse(gid, "birth_record_missing", f"birth record unreadable: {e}")
    if record.get("status") != "completed" or not record.get("artifact"):
        refuse(gid, "birth_not_completed",
               f"birth record status is {record.get('status')!r} with "
               f"artifact {record.get('artifact')!r} — a dispatched or "
               "unfinished birth has nothing to evaluate")
    try:
        state = json.load(open(STATE))
    except Exception as e:
        print(f"sealed-eval-run: state unreadable: {e}", file=sys.stderr)
        return 2
    g = next((x for x in state.get("gestations", []) if x.get("id") == gid), None)
    if g is None:
        refuse(gid, "gestation_not_found", f"no gestation {gid} in womb-state.json")
    baseline = g.get("baseline_eval") or {}
    invocation = baseline.get("invocation")
    if not baseline or not invocation or baseline.get("score") is None:
        refuse(gid, "baseline_eval_missing",
               "no baseline_eval record with score + invocation — the "
               "sealed suite must run the same way the T1 baseline ran, "
               "and that way is read from the record, not remembered")

    # Dual-read recorded invocations: a baseline recorded under the
    # legacy home (or the short-lived atlas-brain alias) replays
    # against the current workspace; new baselines record Atlas paths.
    for _old_home in ("$HOME/." + womb_identity.LEGACY_AUTHOR + "-brain/workspace",
                      "$HOME/.atlas-brain/workspace",
                      "~/.atlas-brain/workspace"):
        invocation = invocation.replace(_old_home, WS)
    env = dict(os.environ, WOMB_GESTATION_ID=gid,
               WOMB_BIRTH_RECORD=rec_path, WOMB_ARTIFACT=str(record["artifact"]))
    try:
        r = subprocess.run(["bash", "-c", invocation], cwd=MEM, env=env,
                           capture_output=True, text=True, timeout=1200)
    except Exception as e:
        print(f"sealed-eval-run: EVAL FAILURE invocation error: {e}", file=sys.stderr)
        return 2
    if r.returncode != 0:
        print(f"sealed-eval-run: EVAL FAILURE invocation exited "
              f"{r.returncode}: {(r.stderr or '')[-500:]}", file=sys.stderr)
        return 2
    result = None
    for line in reversed((r.stdout or "").splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                result = json.loads(line)
                break
            except Exception:
                continue
    if not result or not isinstance(result.get("score"), (int, float)):
        print("sealed-eval-run: EVAL FAILURE invocation produced no "
              "JSON score on stdout", file=sys.stderr)
        return 2

    # Provenance from the corpus manifest + rows, exactly as the
    # placenta stamped them (anti-I3: rendered, never re-typed).
    cdir = os.path.join(MEM, "womb-corpus", gid)
    manifest = {}
    try:
        manifest = json.load(open(os.path.join(cdir, "manifest.json")))
    except Exception:
        pass
    tier_mix = manifest.get("tier_mix") or {}
    tier = next(iter(tier_mix)) if len(tier_mix) == 1 else tier_mix
    caveat = ""
    corpus_file = os.path.join(cdir, "corpus.jsonl")
    if os.path.exists(corpus_file):
        with open(corpus_file) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except Exception:
                    continue
                if row.get("validator_caveat"):
                    caveat = row["validator_caveat"]
                    break
                v = row.get("validator")
                if v:
                    caveat = AUTHOR_CAVEAT if v in womb_identity.AUTHOR_IDENTITIES else \
                        f"validator {v} — independent of the authoring agent"
                    break
    eval_rec = {"gestation_id": gid,
                "baseline_score": baseline["score"],
                "birth_score": result["score"],
                "suite_version": baseline.get("suite_version"),
                "tier": tier,
                "tier_mix": tier_mix,
                "validator_caveat": caveat,
                "protected_subscores": result.get("protected_subscores") or {},
                "per_organ_scores": result.get("per_organ_scores") or {},
                "ran_at": now()}
    if g.get("occupancy_id"):
        import hashlib

        try:
            with open(record["artifact"], "rb") as source:
                eval_rec["artifact_sha256"] = hashlib.file_digest(source, "sha256").hexdigest()
        except (OSError, TypeError) as exc:
            refuse(gid, "founder_evaluation_artifact_unavailable", str(exc))
    out_path = os.path.join(births, f"{gid}.eval.json")
    with open(out_path, "w") as f:
        json.dump(eval_rec, f, indent=1)
    ledger("sealed_eval_completed", gestation_id=gid,
           suite_version=eval_rec["suite_version"])
    print(f"sealed-eval-run: eval record written for {gid} "
          f"(scores live only in memory/womb-births/{gid}.eval.json)")
    return 0


sys.exit(main())
PYEOF
