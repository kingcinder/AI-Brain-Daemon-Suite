"""Offline, read-only suggestions for an explicit interpreted recall turn."""
import json
import re

from membrane import digest, memories, unit
from recall_cycle import ORDER, validate
from recall_response import DELTAS

# Only known options from the existing arbitration reader.
OPTIONS = {"project_work", "own_projects", "social_interaction", "idle", "dreaming", "social_media"}
RULESET = "literal-v1"


def supported(workspace, organ, label):
    def state(name):
        return json.loads((workspace / "memory" / (name + ".json")).read_bytes())

    if organ == "amygdala":
        dimensions = state("emotional-state")["dimensions"]
        affected = DELTAS[label].keys() & dimensions.keys()
        return bool(affected) and all(unit(dimensions[key]) >= 0 for key in affected)
    if organ == "social":
        target = label.split(":")[1]
        unit(state("social-state")["relationships"][target]["trust"])
    if organ == "cerebellum":
        target = label.split(":")[1]
        skill = state("cerebellum-state")["skills"][target]
        unit(skill["precision"])
        unit(skill.get("rehearsalReadiness", skill["precision"]))
    if organ == "pfc":
        return label.split(":")[1] in OPTIONS
    return organ in {"social", "cerebellum", "acc"}


def classify(sentence):
    # Consume the entire clause. Never scan substrings of quoted instructions.
    if sentence == "I experienced a conflict":
        return "acc", "conflict"
    match = re.fullmatch(r"I felt ([a-z-]+)", sentence)
    if match and match[1] in DELTAS:
        return "amygdala", match[1]
    match = re.fullmatch(r"I felt (?:unsure|uncertain) about ([A-Za-z0-9_-]{1,128})", sentence)
    if match:
        return "pfc", "uncertainty:" + match[1]
    match = re.fullmatch(r"I felt ready to practice ([A-Za-z0-9_-]{1,128})", sentence)
    if match:
        return "cerebellum", "ready:" + match[1]
    match = re.fullmatch(r"My trust in ([A-Za-z0-9_-]{1,128}) (increased|decreased)", sentence)
    if match:
        return "social", ("trust_up:" if match[2] == "increased" else "trust_down:") + match[1]
    raise ValueError("unsupported evidence")


def propose(workspace, envelope, cycle_id, salience, relevance, arousal):
    """Return only a candidate for separate human review. No dispatch or persistence."""
    for marker in (".mnemonic-membrane-enabled", ".mnemonic-proposals-enabled"):
        path = workspace / marker
        if path.is_symlink() or not path.is_file():
            return {"status": "disabled"}
    try:
        key = envelope["memory_id"]
        row = memories(workspace)[key]
        content = row["content"]
        if (envelope.get("origin") != "recall" or envelope.get("new_experience") is not False
                or content != envelope.get("interpretation") or not content.endswith(".")
                or len(content) > 512 or row.get("origin") in {"recall", "proposal"}
                or row.get("new_experience") is False or not unit(relevance)
                or row.get("interpretationEvidenceStatus") == "requires_semantic_revalidation"):
            raise ValueError("unsupported interpretation")
        clauses = content[:-1].split(". ")
        if len(clauses) > 3:
            raise ValueError("too many clauses")
        responses = {}
        for clause in clauses:
            organ, label = classify(clause)
            if organ in responses or not supported(workspace, organ, label):
                raise ValueError("ambiguous or unavailable target")
            # Explicit context determines the intensity ceiling, never the text.
            responses[organ] = {"label": label, "intensity": relevance}
        request = {"cycle_id": cycle_id, "memory_id": key, "interpretation_hash": digest(content),
                   "salience": salience, "relevance": relevance, "arousal": arousal,
                   "responses": {k: responses[k] for k in ORDER if k in responses}}
        validate(workspace, request)
        return {"status": "proposal", "ruleset": RULESET, "request": request}
    except (OSError, TypeError, KeyError, AttributeError, ValueError):
        return {"status": "abstain", "ruleset": RULESET}
