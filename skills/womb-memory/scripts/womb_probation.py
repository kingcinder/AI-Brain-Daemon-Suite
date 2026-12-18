"""Record post-growth duty probation independently of certified headship."""
import math

import womb_bars
import womb_identity


def start(lineage, parent, child, parent_scores, suite_version):
    if (not isinstance(parent_scores, dict) or not parent_scores
            or not all(type(value) in (int, float) and math.isfinite(value)
                       for value in parent_scores.values()) or not suite_version):
        raise ValueError("probation_parent_scores_unverified")
    lineage["on_duty"] = parent
    lineage["probation"] = {"parent": parent, "child": child, "suite_version": suite_version,
                            "parent_scores": dict(parent_scores), "last_two": [],
                            "seen_evaluations": {}, "status": "pending"}


def observe(lineage, evaluation, signature):
    probation = lineage["probation"]
    member = probation["child"]
    evaluation_id = evaluation.get("evaluation_id")
    if (evaluation.get("child") != member or evaluation.get("head_hash") != lineage.get("head_hash")
            or evaluation.get("suite_version") != probation["suite_version"]
            or not evaluation.get("verified_by") \
            or womb_identity.is_gate_identity(evaluation.get("verified_by"))
            or not isinstance(evaluation_id, str) or not evaluation_id.strip()):
        raise ValueError("probation_evaluation_evidence_invalid")
    blob = probation["seen_evaluations"].get(evaluation_id)
    if blob is not None:
        if blob != evaluation:
            raise ValueError("probation_evaluation_id_conflict")
        return None
    if (not womb_identity.is_gate_signer(signature.get("signed_by")) or not signature.get("at")
            or signature.get("evaluation_id") != evaluation_id):
        raise ValueError("probation_requires_gate_act")
    scores = evaluation.get("per_organ_scores") or {}
    required = probation["parent_scores"]
    if any(type(scores.get(organ)) not in (int, float) or not math.isfinite(scores[organ])
           for organ in required):
        raise ValueError("probation_scores_incomplete")
    parity = all(scores[organ] >= floor for organ, floor in required.items())
    probation["seen_evaluations"][evaluation_id] = dict(evaluation)
    threshold = womb_bars.load_registry()["bars"]["health"]["duty_parity_evaluations"]
    probation["last_two"] = (probation["last_two"] + [parity])[-threshold:]
    event = None
    if not parity:
        lineage["on_duty"] = probation["parent"]
        probation["status"] = "regressed"
        event = "duty_reverted"
    elif probation["last_two"] == [True] * threshold and lineage.get("on_duty") != member:
        lineage["on_duty"] = member
        probation["status"] = "passed"
        event = "duty_restored"
    if event:
        return {"action": event, "child": member, "head": lineage["head"],
                "on_duty": lineage["on_duty"], "ts": signature["at"],
                "evaluation_id": evaluation_id, "signature": signature}
    return None

