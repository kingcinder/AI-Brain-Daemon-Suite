"""Recall-only response applied to an organ's existing state.

No firsthand event, prediction-error update, or ordinary event publication.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys

from membrane import atomic, gains, memories, unit

# Match the existing Amygdala dimension cascade, but scale every delta.
DELTAS = {}
for labels, changes in [
    ("joy happiness delight excitement satisfaction", {"valence":.15,"arousal":.1}),
    ("sadness disappointment melancholy", {"valence":-.15,"arousal":-.1}),
    ("anger frustration irritation", {"valence":-.1,"arousal":.2,"frustrationTolerance":-.15}),
    ("fear anxiety worry", {"valence":-.1,"arousal":.15}),
    ("calm peace contentment", {"valence":.1,"arousal":-.1,"frustrationTolerance":.1}),
    ("curiosity interest fascination", {"curiosity":.15,"arousal":.1}),
    ("connection warmth affection", {"connection":.15,"valence":.1,"trust":.05}),
    ("loneliness disconnection", {"connection":-.15,"valence":-.1}),
    ("fatigue tiredness exhaustion", {"energy":-.2,"frustrationTolerance":-.1}),
    ("energized alert refreshed", {"energy":.2}),
    ("anticipation eagerness looking-forward", {"anticipation":.2,"arousal":.1}),
    ("disappointment-expectation letdown", {"anticipation":-.2,"valence":-.1}),
    ("trust safety secure", {"trust":.1,"connection":.05}),
    ("betrayal hurt violated", {"trust":-.25,"valence":-.2}),
    ("impatience annoyance", {"frustrationTolerance":-.1,"arousal":.1}),
    ("patience tolerance", {"frustrationTolerance":.1}),
]:
    for label in labels.split():
        DELTAS[label] = changes

REWARDS = {"accomplishment","social","curiosity","connection","creative","competence"}
COOLDOWN = 900
WINDOW = 3600
WINDOW_BUDGET = .35


def apply(workspace, organ, key, label, intensity, salience, relevance, arousal, now):
    if not (workspace / ".mnemonic-membrane-enabled").is_file():
        raise ValueError("not enabled")
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", key) or key not in memories(workspace):
        raise ValueError("invalid memory id")
    unit(intensity)
    for value in (salience, relevance, arousal):
        unit(value)
    if organ == "amygdala" and label not in DELTAS or organ == "vta" and label not in REWARDS:
        raise ValueError("unknown label")
    if organ not in ("amygdala","vta"):
        raise ValueError("unknown organ")
    path = workspace / "memory" / ("emotional-state.json" if organ == "amygdala" else "reward-state.json")
    state = json.loads(path.read_text(encoding="utf-8"))
    history = state.get("recallResponses", [])
    if not isinstance(history, list):
        raise ValueError("invalid recall history")
    recent = []
    for entry in history:
        age = (now - dt.datetime.fromisoformat(entry["at"])).total_seconds()
        if age < 0:
            raise ValueError("future recall receipt")
        if age < WINDOW:
            recent.append((age, entry))
    if any(age < COOLDOWN and e["memory_id"] == key for age,e in recent):
        return {"status":"cooldown", "origin":"recall", "new_experience":False}
    count = sum(e["memory_id"] == key for _,e in recent)
    gain = gains(salience,relevance,arousal,count)[organ]
    remaining = max(0., WINDOW_BUDGET-sum(unit(e["gain"]) for _,e in recent))
    effective = min(gain,remaining)
    if effective < .05:
        return {"status":"window_budget", "origin":"recall", "new_experience":False}
    def clamp(value):
        return round(max(0.,min(1.,value)),6)
    strength = effective*intensity
    if organ == "amygdala":
        dims = state["dimensions"]
        for dim, delta in DELTAS[label].items():
            if dim in dims:
                dims[dim] = clamp(unit(dims[dim]) + delta*strength)
    else:
        # Tonic response only: don't train expectedReward or increment
        # rewardHistory, and don't publish a new reward prediction error.
        state["drive"] = clamp(unit(state["drive"]) + .2*strength)
    receipt = {"origin":"recall","new_experience":False,"memory_id":key,
               "label":label,"gain":effective,"intensity":strength,"at":now.isoformat()}
    state["recallResponses"] = [e for _,e in recent] + [receipt]
    state["lastUpdated"] = now.isoformat()
    atomic(path,state)
    return {"status":"applied","organ":organ,**receipt}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workspace",type=pathlib.Path,required=True)
    p.add_argument("organ",choices=["amygdala","vta"])
    p.add_argument("memory_id")
    p.add_argument("label")
    for name in ("intensity","salience","relevance","arousal"):
        p.add_argument("--"+name,type=float,required=True)
    a = p.parse_args()
    try:
        result = apply(a.workspace,a.organ,a.memory_id,a.label,a.intensity,
                       a.salience,a.relevance,a.arousal,dt.datetime.now(dt.timezone.utc))
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        print(json.dumps({"status":"invalid_or_unavailable","origin":"recall"}))
        return 2
    print(json.dumps(result,sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
