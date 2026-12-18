"""Recall-only response applied to an organ's existing state.

No firsthand event, prediction-error update, or ordinary event publication.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import contextlib
import os
import re
import sys
import threading

from membrane import atomic, digest, gains, memories, unit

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

INSULA_DELTAS = {
    'congruence':    {'gutSignal':+.4, 'selfCoherence':+.2, 'somaticComfort':+.2},
    'discord':       {'gutSignal':-.4, 'friction':+.3, 'somaticComfort':-.2},
    'ease':          {'gutSignal':+.3, 'cognitiveLoad':-.2, 'friction':-.2, 'somaticComfort':+.2},
    'overwhelm':     {'gutSignal':-.3, 'cognitiveLoad':+.4, 'contextSaturation':+.3, 'somaticComfort':-.2},
    'resistance':    {'gutSignal':-.3, 'friction':+.4, 'selfCoherence':-.2},
    'resonance':     {'gutSignal':+.3, 'empathicResonance':+.4, 'somaticComfort':+.2},
    'depletion':     {'gutSignal':-.2, 'cognitiveLoad':+.2, 'somaticComfort':-.3, 'contextSaturation':+.2},
    'expansion':     {'gutSignal':+.4, 'selfCoherence':+.2, 'somaticComfort':+.3, 'friction':-.2},
    'vigilance':     {'cognitiveLoad':+.2, 'gutSignal':-.1, 'empathicResonance':+.2},
    'stillness':     {'gutSignal':+.3, 'cognitiveLoad':-.2, 'friction':-.2, 'somaticComfort':+.2},
    'strain':        {'cognitiveLoad':+.3, 'friction':+.2, 'somaticComfort':-.2},
    'flow':          {'gutSignal':+.3, 'cognitiveLoad':-.3, 'friction':-.3, 'selfCoherence':+.2},
    'disconnection': {'empathicResonance':-.3, 'gutSignal':-.2, 'somaticComfort':-.2},
    'fragmentation': {'selfCoherence':-.4, 'friction':+.2, 'gutSignal':-.2},
    'saturation':    {'contextSaturation':+.4, 'cognitiveLoad':+.2, 'gutSignal':-.2},
}

REWARDS = {"accomplishment","social","curiosity","connection","creative","competence"}
COOLDOWN = 900
WINDOW = 3600
WINDOW_BUDGET = .35


# MM-01: apply() itself serializes the read-modify-write per organ.
# The lock file is the one each organ's entrypoint/writers already use
# (run/mnemonic-<organ>-recall.lock, except social/cerebellum whose
# state writers lock memory/<state>.json.lock), so direct callers,
# entrypoint callers, and ordinary writers all exclude each other.
_LOCK_FILES = {"social": "memory/social-state.json.lock",
               "cerebellum": "memory/cerebellum-state.json.lock"}
_thread_locks: dict[str, threading.Lock] = {}
_thread_locks_guard = threading.Lock()


def _inherited_lock_held(lock_path):
    """True if an ancestor already holds this flock and exec'd us with it.

    Entrypoint scripts flock fd 201 then `exec python3 recall_response.py`;
    the lock survives exec on the inherited fd. Opening the same file and
    flocking again would self-deadlock, so detect the inherited fd (its
    /proc/self/fd target is the lock path) and proceed under the
    ancestor's lock. In-process callers are serialized by the threading
    lock first, so an fd found here is not another thread of ours.
    """
    try:
        target = os.path.realpath(lock_path)
        for name in os.listdir("/proc/self/fd"):
            try:
                if os.path.realpath(os.path.join("/proc/self/fd", name)) == target:
                    return True
            except OSError:
                continue
    except OSError:
        pass
    return False


@contextlib.contextmanager
def _organ_lock(workspace, organ):
    rel = _LOCK_FILES.get(organ, f"run/mnemonic-{organ}-recall.lock")
    lock_path = workspace / rel
    key = str(lock_path)
    with _thread_locks_guard:
        thread_lock = _thread_locks.setdefault(key, threading.Lock())
    with thread_lock:
        if _inherited_lock_held(lock_path):
            yield
            return
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        import fcntl
        with lock_path.open("a+b") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)


def apply(workspace, organ, key, label, intensity, salience, relevance, arousal, now,
          *, cycle_id=None, interpretation_hash=None):
    if organ not in ("amygdala", "vta", "basal_ganglia", "hippocampus", "acc",
                     "pfc", "insula", "thalamus", "social", "cerebellum",
                     "claustrum"):
        raise ValueError("unknown organ")
    with _organ_lock(workspace, organ):
        return _apply_locked(workspace, organ, key, label, intensity,
                             salience, relevance, arousal, now,
                             cycle_id=cycle_id,
                             interpretation_hash=interpretation_hash)


def _apply_locked(workspace, organ, key, label, intensity, salience, relevance, arousal, now,
          *, cycle_id=None, interpretation_hash=None):
    if not (workspace / ".mnemonic-membrane-enabled").is_file():
        raise ValueError("not enabled")
    rows = memories(workspace)
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", key) or key not in rows:
        raise ValueError("invalid memory id")
    identity = {"organ": organ, "memory_id": key, "origin": "recall", "new_experience": False}
    if cycle_id is not None or interpretation_hash is not None:
        if (not isinstance(cycle_id, str)
                or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}", cycle_id)
                or interpretation_hash != digest(rows[key]["content"])):
            raise ValueError("invalid cycle or stale interpretation")
        identity["cycle_id"] = cycle_id
    unit(intensity)
    for value in (salience, relevance, arousal):
        unit(value)
    if organ == "amygdala" and label not in DELTAS or organ == "vta" and label not in REWARDS:
        raise ValueError("unknown label")
    stores = {"amygdala":"emotional-state.json", "vta":"reward-state.json",
              "basal_ganglia":"habit-state.json", "hippocampus":"index.json"}
    stores.update({"insula":"interoceptive-state.json","social":"social-state.json",
                   "cerebellum":"cerebellum-state.json"})
    if organ not in stores and organ not in ("acc","pfc","thalamus","claustrum"):
        raise ValueError("unknown organ")
    if organ == "thalamus" and label != "attention":
        raise ValueError("invalid recall attention")
    if organ == "claustrum" and label not in ("coherence","discord"):
        raise ValueError("invalid recall binding")
    if organ == "social" and not re.fullmatch(
            r"(trust_up|trust_down|affinity_up|affinity_down):[A-Za-z0-9_.-]{1,128}",label):
        raise ValueError("invalid recalled relationship")
    if organ == "cerebellum" and not re.fullmatch(
            r"(ready|caution):[A-Za-z0-9_.-]{1,128}",label):
        raise ValueError("invalid rehearsal skill")
    if organ == "acc" and label != "conflict":
        raise ValueError("invalid recalled conflict")
    if organ == "pfc" and not re.fullmatch(r"uncertainty:[A-Za-z0-9_.-]{1,128}",label):
        raise ValueError("invalid recalled option")
    if organ == "insula" and label not in INSULA_DELTAS:
        raise ValueError("invalid interoceptive label")
    if organ == "hippocampus" and label not in ("reinforce","weaken"):
        raise ValueError("invalid importance action")
    if organ == "basal_ganglia" and not re.fullmatch(
            r"(reinforce|weaken):(habit|procedure|suppression):[A-Za-z0-9_.-]{1,128}", label):
        raise ValueError("invalid rehearsal action")
    if organ in ("acc","pfc","thalamus","claustrum"):
        path = workspace / "run" / ("mnemonic-"+organ+"-recall.json")
        from membrane import load
        state = load(path,{})
    else:
        path = workspace / "memory" / stores[organ]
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
        return {"status":"cooldown", **identity}
    count = sum(e["memory_id"] == key for _,e in recent)
    gain = gains(salience,relevance,arousal,count)[organ]
    remaining = max(0., WINDOW_BUDGET-sum(unit(e["gain"]) for _,e in recent))
    effective = min(gain,remaining)
    if effective < .05:
        return {"status":"window_budget", **identity}
    def clamp(value):
        return round(max(0.,min(1.,value)),6)
    strength = effective*intensity
    if organ == "amygdala":
        dims = state["dimensions"]
        if not dims.keys() & DELTAS[label].keys():
            raise ValueError("no matching emotion dimension")
        for dim, delta in DELTAS[label].items():
            if dim in dims:
                dims[dim] = clamp(unit(dims[dim]) + delta*strength)
    elif organ == "vta":
        # Tonic response only: don't train expectedReward or increment
        # rewardHistory, and don't publish a new reward prediction error.
        state["drive"] = clamp(unit(state["drive"]) + .2*strength)
    elif organ == "basal_ganglia":
        action, kind, item_id = label.split(":")
        collection = {"habit":"habits","procedure":"procedures","suppression":"suppressions"}[kind]
        matches = [item for item in state.get(collection, []) if item["id"] == item_id]
        if len(matches) != 1:
            raise ValueError("unknown or ambiguous rehearsal target")
        item = matches[0]
        old = unit(item["strength"])
        delta = .12 * strength * ((1-old) if action == "reinforce" else -old)
        item["strength"] = clamp(old + delta)
        if kind == "habit":
            value = item["strength"]
            item["status"] = ("chunked" if value >= .7 else "active" if value >= .4
                              else "forming" if value >= .2 else "candidate")
        # Rehearsal must not increment executions or change firing timestamps.
    elif organ == "insula":
        channels = state["channels"]
        if not channels.keys() & INSULA_DELTAS[label].keys():
            raise ValueError("no matching interoceptive channel")
        for channel, delta in INSULA_DELTAS[label].items():
            if channel in channels:
                lower = -1. if channel in ("gutSignal","somaticComfort") else 0.
                old = channels[channel]
                if isinstance(old,bool) or not isinstance(old,(float,int)) or not lower <= old <= 1:
                    raise ValueError("invalid channel value")
                channels[channel] = round(max(lower,min(1.,old+delta*strength)),6)
        # Do not update predicted channels or firsthand signal counts.
    elif organ == "social":
        action, rel_id = label.split(":")
        field, direction = action.split("_")
        rel = state["relationships"][rel_id]
        old = unit(rel[field])
        rel[field] = clamp(old + (.1 if direction=="up" else -.1)*strength)
        # A recalled interaction is not a contact or new social evidence.
    elif organ == "cerebellum":
        action, skill_id = label.split(":")
        skill = state["skills"][skill_id]
        old = unit(skill.get("rehearsalReadiness",skill["precision"]))
        target = 1. if action=="ready" else 0.
        skill["rehearsalReadiness"] = clamp(old+.3*strength*(target-old))
        # Preserve empirical precision, smoothness, reps and prediction errors.
    elif organ == "hippocampus":
        item = next(m for m in state["memories"] if m["id"] == key)
        old = unit(item["importance"])
        delta = .1 * strength * ((1-old) if label == "reinforce" else -old)
        item["importance"] = clamp(old + delta)
        # No textual rewrite, new experience count, or full reinforcement.
    receipt = {**identity,
               "label":label,"gain":effective,"intensity":strength,"at":now.isoformat()}
    state["recallResponses"] = [e for _,e in recent] + [receipt]
    state["lastUpdated"] = now.isoformat()
    atomic(path,state)
    return {"status":"applied",**receipt}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workspace",type=pathlib.Path,required=True)
    p.add_argument("organ",choices=["amygdala","vta","basal_ganglia","hippocampus","acc","pfc","insula","thalamus","social","cerebellum","claustrum"])
    p.add_argument("memory_id")
    p.add_argument("label")
    p.add_argument("--cycle-id")
    p.add_argument("--interpretation-hash")
    for name in ("intensity","salience","relevance","arousal"):
        p.add_argument("--"+name,type=float,required=True)
    a = p.parse_args()
    try:
        result = apply(a.workspace,a.organ,a.memory_id,a.label,a.intensity,
                       a.salience,a.relevance,a.arousal,dt.datetime.now(dt.timezone.utc),
                       cycle_id=a.cycle_id, interpretation_hash=a.interpretation_hash)
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        print(json.dumps({"status":"invalid_or_unavailable","origin":"recall"}))
        return 2
    print(json.dumps(result,sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
