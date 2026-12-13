#!/usr/bin/env python3
"""certify.py — apply spec §7d/§7e to a gestation's sealed-eval record
(Womb plan Task 6).

Reads memory/womb-births/<id>.eval.json and the corpus manifest, and
renders the certificate FROM those records — never hand-written
(anti-I3: the announcement cannot launder the tier because it is
rendered from the same fields the placenta stamped).

Exit codes:
  0 = a determination was made (birth certificate OR stillbirth
      certificate — both are outcomes, both are written and ledgered).
  2 = the eval record fails validation — above all, a record missing
      its provenance fields (tier, validator_caveat) certifies
      NOTHING (§7d.4). No certificate is written, state untouched.
  3 = refused (no eval record, unknown gestation, or the gestation
      is not in `birthing` state).

Pass (§7d, all required): birth_score beats baseline_score by at
least the contract margin (default margin 0 = any true improvement)
AND no protected sub-score regresses beyond its contract tolerance
AND the frozen corpus hash still verifies. Pass -> birth certificate
at memory/womb-births/<id>.certificate.json, gestation birthing ->
shadow (registered alive in shadow/nurture ONLY; weaning to live is
a separate later gate-signed step, §7d.5).

Fail (any §7e criterion) -> stillbirth certificate naming the failing
criteria, the eval/birth records archived read-only under
memory/womb-births/stillborn/<id>/, a diagnosis ledgered, gestation
-> stillborn awaiting Atlas-as-gate's fate choice (re-gestate as a
NEW gestation / reabsorb / archive — never automatic). Two
stillbirths on one contract hypothesis escalate to Cody via the
ledger + stderr (§7e.4).

CLI: certify.py --gestation <id> [--workspace <path>]
"""
import argparse, hashlib, importlib.util, json, os, shutil, sys
from datetime import datetime, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CERT_REQUIRED = ("gestation_id", "type", "corpus_hash", "tier",
                 "validator_caveat", "suite_version", "baseline_score",
                 "birth_score", "certified_at")
EVAL_REQUIRED = ("gestation_id", "baseline_score", "birth_score",
                 "suite_version", "tier", "validator_caveat",
                 "protected_subscores")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def corpus_hash(corpus_dir):
    h = hashlib.sha256()
    for name in ("corpus.jsonl", "manifest.json"):
        p = os.path.join(corpus_dir, name)
        if os.path.exists(p):
            h.update(name.encode())
            h.update(b"\0")
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()


def validate_certificate(cert):
    """validate_certificate(cert: dict) -> list[str]

    A certificate that cannot prove its own provenance is not a
    certificate. Stillbirth certificates additionally must name at
    least one failing criterion."""
    errors = []
    for field in CERT_REQUIRED:
        v = cert.get(field)
        if v is None or v == "" or v == {}:
            errors.append(f"certificate.{field}: missing or empty")
    if cert.get("type") == "stillbirth" and not cert.get("failing_criteria"):
        errors.append("certificate.failing_criteria: a stillbirth "
                      "certificate must name its failing criteria")
    if cert.get("type") not in ("birth", "stillbirth"):
        errors.append(f"certificate.type: {cert.get('type')!r} is not "
                      "birth or stillbirth")
    return errors


def _load_gestation_module():
    spec = importlib.util.spec_from_file_location(
        "gestation", os.path.join(SCRIPT_DIR, "gestation.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    ap = argparse.ArgumentParser(prog="certify.py")
    ap.add_argument("--gestation", required=True)
    ap.add_argument("--workspace",
                    default=os.environ.get("BRAIN_WORKSPACE") or os.environ.get("WORKSPACE") or
                    os.path.expanduser("~/workspace/harness"))
    args = ap.parse_args(argv)
    mem = os.path.join(args.workspace, "memory")
    sys.path.insert(0, SCRIPT_DIR)
    import womb_ledger

    if not os.path.isfile(os.path.join(mem, "womb-state.json")):
        return _certify(args)
    with womb_ledger.exclusive(os.path.join(mem, "womb-state.lock")):
        return _certify(args)


def _certify(args):
    mem = os.path.join(args.workspace, "memory")
    state_path = os.path.join(mem, "womb-state.json")
    ledger_path = os.path.join(mem, "womb-ledger.jsonl")
    births = os.path.join(mem, "womb-births")
    gid = args.gestation

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import womb_ledger

    def ledger(event, **fields):
        rec = {"ts": now(), "action": event, "event": event}
        rec.update(fields)
        womb_ledger.append(ledger_path, [rec])

    try:
        state = json.load(open(state_path))
    except Exception as e:
        print(f"certify: state unreadable: {e}", file=sys.stderr)
        return 2
    g = next((x for x in state.get("gestations", [])
              if x.get("id") == gid), None)
    if g is None:
        print(f"certify: REFUSED gestation_not_found: no gestation "
              f"{gid} in womb-state.json", file=sys.stderr)
        return 3
    eval_path = os.path.join(births, f"{gid}.eval.json")
    if not os.path.exists(eval_path):
        print(f"certify: REFUSED eval_record_missing: no eval record "
              f"at memory/womb-births/{gid}.eval.json", file=sys.stderr)
        return 3
    try:
        ev = json.load(open(eval_path))
    except Exception as e:
        print(f"certify: eval record INVALID: unreadable: {e}",
              file=sys.stderr)
        return 2

    # Validation before any determination: provenance is mandatory.
    problems = []
    for field in EVAL_REQUIRED:
        v = ev.get(field)
        if v is None or v == "" or v == {}:
            problems.append(f"eval.{field}: missing or empty")
    if ev.get("gestation_id") != gid:
        problems.append(f"eval.gestation_id: {ev.get('gestation_id')!r} "
                        f"!= {gid!r}")
    for field in ("baseline_score", "birth_score"):
        if not isinstance(ev.get(field), (int, float)) or \
                isinstance(ev.get(field), bool):
            problems.append(f"eval.{field}: must be numeric")
    if problems:
        print("certify: eval record INVALID — certifies nothing: "
              + "; ".join(problems), file=sys.stderr)
        return 2
    if g.get("state") != "birthing":
        print(f"certify: REFUSED gestation_not_birthing: state is "
              f"{g.get('state')!r}; only a birthing gestation can be "
              "certified", file=sys.stderr)
        return 3

    contract = g.get("contract") or {}
    cdir = os.path.join(mem, "womb-corpus", gid)
    manifest = {}
    try:
        manifest = json.load(open(os.path.join(cdir, "manifest.json")))
    except Exception:
        pass
    frozen = (g.get("corpus") or {}).get("hash")
    current = corpus_hash(cdir) if os.path.isdir(cdir) else None

    failing = []
    margin = contract.get("eval_margin",
                          (contract.get("readiness") or {}).get("birth_margin", 0))
    if not isinstance(margin, (int, float)) or isinstance(margin, bool):
        margin = 0
    delta = ev["birth_score"] - ev["baseline_score"]
    if not (ev["birth_score"] > ev["baseline_score"] and delta >= margin):
        failing.append("sealed_eval_delta")
    base_protected = (g.get("baseline_eval") or {}).get("protected_subscores") or {}
    for name, tol in (contract.get("protected_subscores") or {}).items():
        if name not in base_protected or name not in (ev.get("protected_subscores") or {}):
            failing.append(f"protected_subscore_missing:{name}")
        elif base_protected[name] - ev["protected_subscores"][name] > tol:
            failing.append(f"protected_subscore_regression:{name}")
    if not frozen or current != frozen:
        failing.append("corpus_integrity")

    if not failing:
        midwife = g.get("midwife") or {}
        reader = midwife.get("reader")
        sys.path.insert(0, SCRIPT_DIR)
        import womb_identity
        if not isinstance(reader, str) or not reader.strip() or womb_identity.is_gate_identity(reader) or midwife.get("verdict") not in ("concur", "dissent"):
            print("certify: REFUSED independent_birth_reader_missing: "
                  "an independent midwife read is required", file=sys.stderr)
            return 3
        if midwife["verdict"] == "dissent":
            ledger("birth_vetoed", gestation_id=gid, reader=reader,
                   reason=midwife.get("notes") or "independent reader dissent")
            print(f"certify: REFUSED independent_birth_veto: {reader}: "
                  f"{midwife.get('notes') or 'independent reader dissent'}", file=sys.stderr)
            return 3

    cert = {"gestation_id": gid,
            "type": "birth" if not failing else "stillbirth",
            "lineage": {"thing": contract.get("thing"),
                        "class": g.get("class")},
            "corpus_hash": frozen,
            "corpus_version": (g.get("corpus") or {}).get("version"),
            "tier": ev.get("tier"),
            "tier_mix": manifest.get("tier_mix") or ev.get("tier_mix") or {},
            "validator_caveat": ev.get("validator_caveat"),
            "suite_version": ev.get("suite_version"),
            "baseline_score": ev["baseline_score"],
            "birth_score": ev["birth_score"],
            "delta": delta,
            "contract_margin": margin,
            "protected_subscores": ev.get("protected_subscores") or {},
            "per_organ_scores": ev.get("per_organ_scores") or {},
            "certified_at": now(),
            "registered_state": "shadow" if not failing else "stillborn"}
    if failing:
        cert["failing_criteria"] = failing
        cert["diagnosis"] = (
            "stillbirth criteria met: " + ", ".join(failing) +
            f" (baseline {ev['baseline_score']}, birth "
            f"{ev['birth_score']}, margin {margin}, corpus "
            f"{'hash verified' if current == frozen else 'HASH MISMATCH'}); "
            "fate is Atlas-as-gate's choice — re-gestate as a new "
            "gestation, reabsorb, or archive — never automatic")
    errors = validate_certificate(cert)
    if errors:
        print("certify: certificate INVALID — not written: "
              + "; ".join(errors), file=sys.stderr)
        return 2

    gm = _load_gestation_module()
    growth = contract.get("growth") or {}
    parent_id = growth.get("parent_gestation")
    growth_lineage = None
    if g.get("occupancy_id") and not parent_id:
        try:
            from pathlib import Path
            from womb_founder import _file_hash

            birth_record = json.loads(Path(births, f"{gid}.birth-record.json").read_bytes())
            if birth_record.get("status") != "completed" or birth_record.get("gestation_id") != gid:
                raise ValueError("founder_birth_record_incomplete")
            artifact = Path(birth_record["artifact"])
            artifact_hash = _file_hash(artifact)
            if ev.get("artifact_sha256") != artifact_hash:
                raise ValueError("founder_eval_artifact_hash_mismatch")
            cert["birth_kind"] = "fraternal_founder"
            cert["occupancy_id"] = g["occupancy_id"]
            cert["sibling"] = g["sibling"]
            cert["child_ckpt_hash"] = artifact_hash
            cert["defects"] = g.get("inherited_defects") or {}
            if not failing:
                lineages = state.setdefault("lineages", {})
                if gid in lineages:
                    raise ValueError("founder_lineage_already_exists")
                lineages[gid] = {"head": gid, "head_hash": artifact_hash, "head_step": "F0",
                                 "on_duty": None, "member_ids": [gid], "auto_growth_paused": True,
                                 "suite_history": [cert["per_organ_scores"]],
                                 "sealed_evaluations": [{"score": cert["birth_score"],
                                                         "per_organ_scores": cert["per_organ_scores"]}]}
        except (OSError, ValueError, TypeError, KeyError) as exc:
            print(f"certify: REFUSED founder_lineage: {exc}", file=sys.stderr)
            return 3
    if g.get("class") == "foundation" and parent_id:
        try:
            g_record = json.load(open(os.path.join(births, f"{gid}.birth-record.json"), encoding="utf-8"))
            parent_cert = json.load(open(os.path.join(births, f"{parent_id}.certificate.json"), encoding="utf-8"))
            candidates = [key for key, value in (state.get("lineages") or {}).items()
                          if value.get("head") == parent_id
                          and value.get("head_hash") == growth.get("parent_ckpt_hash")]
            if len(candidates) != 1:
                raise ValueError("growth_parent_not_pinned_current_head")
            growth_lineage = candidates[0]
            child_artifact = g_record["artifact"]
            if g_record.get("status") != "completed" or not child_artifact:
                raise ValueError("growth_training_not_completed")
            with open(child_artifact, "rb") as source:
                artifact_hash = hashlib.file_digest(source, "sha256").hexdigest()
            if artifact_hash == growth["parent_ckpt_hash"]:
                raise ValueError("growth_child_cannot_be_parent")
            parent_scores = parent_cert["per_organ_scores"]
            if not parent_scores or not parent_scores.keys() <= cert["per_organ_scores"].keys():
                raise ValueError("growth_organ_evaluation_incomplete")
            if parent_cert.get("suite_version") != cert["suite_version"]:
                raise ValueError("growth_parent_suite_changed")
            cert.update(birth_kind="growth", parent_ckpt_hash=growth["parent_ckpt_hash"],
                        child_ckpt_hash=artifact_hash, parent_per_organ_scores=parent_scores,
                        preservation=g_record["growth_expansion"]["preservation"])
            gm.record_growth_outcome(state, growth_lineage, parent_id, g, not failing, cert, now())
        except (OSError, ValueError, TypeError, KeyError) as exc:
            print(f"certify: REFUSED growth_lineage: {exc}", file=sys.stderr)
            return 3
    os.makedirs(births, exist_ok=True)
    if not failing:
        with open(os.path.join(births, f"{gid}.certificate.json"), "w") as f:
            json.dump(cert, f, indent=1)
        if growth_lineage is None:
            gm.transition(g, "shadow",
                          "sealed eval passed §7d; registered alive in "
                          "shadow/nurture only (certify.py)", now())
        totals = state.setdefault("totals", {})
        totals["births"] = totals.get("births", 0) + 1
        ledger("birth_certified", gestation_id=gid,
               baseline_score=ev["baseline_score"],
               birth_score=ev["birth_score"], delta=delta,
               tier=ev.get("tier"))
        outcome = f"birth certificate issued for {gid} — registered in shadow"
    else:
        archive = os.path.join(births, "stillborn", gid)
        os.makedirs(archive, exist_ok=True)
        with open(os.path.join(archive, "certificate.json"), "w") as f:
            json.dump(cert, f, indent=1)
        with open(os.path.join(births, f"{gid}.certificate.json"), "w") as f:
            json.dump(cert, f, indent=1)
        for name in (f"{gid}.eval.json", f"{gid}.birth-record.json",
                     f"{gid}.dispatch.json"):
            src = os.path.join(births, name)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(archive, name))
        for name in os.listdir(archive):
            try:
                os.chmod(os.path.join(archive, name), 0o444)
            except OSError:
                pass
        if growth_lineage is None:
            gm.transition(g, "stillborn",
                          "sealed eval failed §7e criteria: "
                          + ", ".join(failing) + " (certify.py)", now())
        totals = state.setdefault("totals", {})
        totals["stillbirths"] = totals.get("stillbirths", 0) + 1
        ledger("stillbirth_certified", gestation_id=gid,
               failing_criteria=failing, diagnosis=cert["diagnosis"],
               baseline_score=ev["baseline_score"],
               birth_score=ev["birth_score"])
        same_hypothesis = [x for x in state.get("gestations", [])
                           if x.get("state") == "stillborn"
                           and (x.get("contract") or {}).get("thing")
                           == contract.get("thing")]
        if len(same_hypothesis) >= 2:
            ledger("stillbirth_escalation", gestation_id=gid,
                   stillbirths_on_hypothesis=len(same_hypothesis),
                   note="two stillbirths on one contract hypothesis — "
                        "escalated to Cody with the full ledger (§7e.4)")
            print("certify: ESCALATION — two stillbirths on one "
                  "contract hypothesis; see womb-ledger.jsonl "
                  "(stillbirth_escalation)", file=sys.stderr)
        outcome = (f"stillbirth certificate issued for {gid} — "
                   f"failing criteria: {', '.join(failing)}; artifact "
                   f"archived read-only under "
                   f"memory/womb-births/stillborn/{gid}/")
    state["lastUpdated"] = now()
    tmp = state_path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, state_path)
    print(f"certify: {outcome}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
