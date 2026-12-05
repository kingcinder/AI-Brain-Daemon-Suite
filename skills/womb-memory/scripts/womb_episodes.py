"""Child-local episodic recall, supervision eligibility, and outcome revision."""
from copy import deepcopy
import math


def _labels(value):
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ValueError("episode_cues_invalid")
    return set(value)


def ingest(store, episode):
    event = episode.get("event_id")
    evidence = episode.get("evidence_id")
    value = episode.get("outcome")
    if not all(isinstance(item, str) and item for item in (event, evidence, episode.get("choice"))):
        raise ValueError("episode_identity_or_provenance_missing")
    cues = _labels(episode.get("cues"))
    if not cues or type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("episode_outcome_invalid")
    existing = store.get(event)
    if existing and existing["episode"] != episode:
        raise ValueError("episode_id_conflict")
    if existing:
        return store
    result = deepcopy(store)
    result[event] = {"episode": deepcopy(episode), "accessibility": 1.0, "recalls": 0, "ordinal": len(store)}
    return result


def decay(store, factor):
    if type(factor) not in (int, float) or not math.isfinite(factor) or not 0 <= factor <= 1:
        raise ValueError("episode_decay_invalid")
    return {key: {**value, "accessibility": value["accessibility"] * factor}
            for key, value in store.items()}


def recall(store, cues, *, withheld=()):
    query = _labels(cues)
    if not query:
        return None
    candidates = []
    for key, current in store.items():
        if key in withheld:
            continue
        overlap = len(query & _labels(current["episode"]["cues"]))
        if overlap:
            candidates.append((overlap / len(query), current["accessibility"], current["ordinal"], key))
    if not candidates:
        return None
    return max(candidates)[-1]


def rehearse(store, event_id):
    result = deepcopy(store)
    event = result[event_id]
    event["accessibility"] = min(1.0, event["accessibility"] + .1)
    event["recalls"] += 1
    return result


def evidence(store, cues, choice):
    query = _labels(cues)
    independent = {}
    for current in store.values():
        episode = current["episode"]
        if episode["choice"] == choice and query <= _labels(episode["cues"]):
            independent[episode["evidence_id"]] = episode["outcome"]
    return independent


def promotable(store, event_id, minimum_sources):
    if type(minimum_sources) is not int or minimum_sources < 1:
        raise ValueError("episode_evidence_floor_invalid")
    event = store[event_id]["episode"]
    independent = evidence(store, event["cues"], event["choice"])
    outcome = event["outcome"]
    return (event.get("training_eligible") is True and bool(event.get("lot_hash"))
            and sum(value == outcome for value in independent.values()) >= minimum_sources)


def decide(store, cues, default, *, withheld=()):
    event_id = recall(store, cues, withheld=withheld)
    if event_id is None:
        return {"event_id": None, "choice": default}
    event = store[event_id]["episode"]
    return {"event_id": event_id, "choice": event["choice"] if event["outcome"] > .5 else default}

