"""Explicitly orchestrate one interpreted recall, never an external event."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

from membrane import atomic, digest, load, memories, sync_directory, unit
from recall_response import DELTAS, INSULA_DELTAS, REWARDS

ORDER = ("thalamus","hippocampus","amygdala","insula","vta","basal_ganglia",
         "social","cerebellum","acc","pfc","claustrum")
SCRIPTS = {
    "thalamus":"thalamus-memory/scripts/attention-filter.sh",
    "hippocampus":"hippocampus-memory/scripts/load-core.sh",
    "amygdala":"amygdala-memory/scripts/update-state.sh",
    "insula":"insula-memory/scripts/update-state.sh",
    "vta":"vta-memory/scripts/log-reward.sh",
    "basal_ganglia":"basal-ganglia-memory/reinforce-habit.sh",
    "social":"social-memory/scripts/log-interaction.sh",
    "cerebellum":"cerebellum-memory/scripts/log-execution.sh",
    "acc":"anterior-cingulate-memory/scripts/flag-attention.sh",
    "pfc":"prefrontal-cortex-memory/scripts/note-uncertainty.sh",
    "claustrum":"claustrum-memory/scripts/note-recall.sh",
}
SKILLS = pathlib.Path(__file__).resolve().parents[2]


def validate(workspace, request):
    if not (workspace/".mnemonic-membrane-enabled").is_file():
        raise ValueError("not enabled")
    if set(request) != {"cycle_id","memory_id","interpretation_hash","salience","relevance","arousal","responses"}:
        raise ValueError("invalid request fields")
    for field in ("cycle_id","memory_id"):
        if not isinstance(request[field],str) or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}",request[field]):
            raise ValueError("invalid identifier")
    for field in ("salience","relevance","arousal"):
        unit(request[field])
    row = memories(workspace)[request["memory_id"]]
    if digest(row["content"]) != request["interpretation_hash"]:
        raise ValueError("interpretation changed")
    responses = request["responses"]
    if not isinstance(responses,dict) or not responses or set(responses)-set(ORDER):
        raise ValueError("invalid response set")
    for organ, spec in responses.items():
        if not isinstance(spec,dict) or set(spec)!={"label","intensity"}:
            raise ValueError("invalid response")
        unit(spec["intensity"])
        label = spec["label"]
        if not isinstance(label,str) or not label or len(label)>180:
            raise ValueError("invalid label")
        if organ=="amygdala" and label not in DELTAS or organ=="insula" and label not in INSULA_DELTAS or organ=="vta" and label not in REWARDS:
            raise ValueError("invalid affective label")
        allowed={"thalamus":"attention","hippocampus":"reinforce|weaken","acc":"conflict",
                 "claustrum":"coherence|discord","pfc":r"uncertainty:[A-Za-z0-9_.-]{1,128}",
                 "social":r"(trust_up|trust_down|affinity_up|affinity_down):[A-Za-z0-9_.-]{1,128}",
                 "cerebellum":r"(ready|caution):[A-Za-z0-9_.-]{1,128}",
                 "basal_ganglia":r"(reinforce|weaken):(habit|procedure|suppression):[A-Za-z0-9_.-]{1,128}"}
        if organ in allowed and not re.fullmatch(allowed[organ],label):
            raise ValueError("invalid organ label")
        if not (SKILLS/SCRIPTS[organ]).is_file():
            raise ValueError("organ interface unavailable")
    return row


def dispatch(workspace, organ, request, spec):
    command=["bash",str(SKILLS/SCRIPTS[organ])]
    if organ!="claustrum":
        command.append("--recall")
    command.extend([request["memory_id"],spec["label"],"--intensity",str(spec["intensity"])])
    command.extend(["--cycle-id="+request["cycle_id"],
                    "--interpretation-hash="+request["interpretation_hash"]])
    for field in ("salience","relevance","arousal"):
        command.extend(["--"+field,str(request[field])])
    try:
        completed=subprocess.run(command,env={**os.environ,"WORKSPACE":str(workspace),
                                 "OPENCLAW_WORKSPACE":str(workspace)},capture_output=True,text=True,timeout=30)
        value=json.loads(completed.stdout)
        if completed.returncode or value.get("origin")!="recall" or value.get("status") not in ("applied","cooldown","window_budget"):
            return {"status":"failed_or_unconfirmed"}
        if (value.get("organ") != organ or value.get("memory_id") != request["memory_id"]
                or value.get("cycle_id") != request["cycle_id"] or value.get("new_experience") is not False):
            return {"status":"failed_or_unconfirmed"}
        if value["status"]=="applied":
            gain=unit(value["gain"])
            if (not .05 <= gain <= .35 or value.get("label") != spec["label"]
                    or unit(value["intensity"]) != gain * spec["intensity"]):
                return {"status":"failed_or_unconfirmed"}
            return {"status":"applied","gain":gain,"intensity":unit(value["intensity"])}
        return {"status":value["status"]}
    except (OSError,subprocess.TimeoutExpired,ValueError,TypeError,KeyError,AttributeError):
        return {"status":"failed_or_unconfirmed"}


def cycle_status(workspace, key):
    """Return only whitelisted receipt metadata. Never dispatch or infer a retry."""
    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}", key):
        raise ValueError("invalid cycle id")
    directory = workspace / "run/mnemonic-recall-cycles" / key
    path = directory / "receipt.json"
    if directory.parent.is_symlink() or directory.is_symlink() or path.is_symlink():
        raise ValueError("unexpected link")
    if not directory.exists():
        return {"cycle_id": key, "status": "not_found"}
    if not path.exists():
        return {"cycle_id": key, "status": "claimed_unconfirmed", "requires_reconciliation": True}
    receipt = load(path, None)
    status = receipt["status"]
    organs = receipt["organs"]
    if (receipt["cycle_id"] != key or receipt["origin"] != "recall"
            or receipt["new_experience"] is not False or not isinstance(organs, dict)
            or set(organs) - set(ORDER) or not re.fullmatch("[0-9a-f]{64}", receipt["request_hash"])
            or status not in ("completed", "in_progress", "partial_failure", "partial_interpretation_changed")):
        raise ValueError("invalid receipt")
    states = {organ: organs[organ]["status"] for organ in ORDER if organ in organs}
    final = {"applied", "cooldown", "window_budget", "not_relevant"}
    if set(states.values()) - (final | {"failed_or_unconfirmed", "dispatching"}):
        raise ValueError("invalid organ status")
    if status == "completed" and (len(states) != len(ORDER) or set(states.values()) - final
                                  or all(value == "not_relevant" for value in states.values())):
        raise ValueError("incomplete receipt")
    return {"cycle_id": key, "status": status, "organs": states,
            "requires_reconciliation": status != "completed"}


def run_cycle(workspace, request, sender=dispatch):
    # A durable exclusive claim precedes all side effects. Never automatically
    # replay an interrupted cycle: an organ might have committed before failure.
    if not (workspace/".mnemonic-membrane-enabled").is_file():
        raise ValueError("not enabled")
    key=request["cycle_id"]
    if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}",key):
        raise ValueError("invalid cycle id")
    fingerprint=hashlib.sha256(json.dumps(request,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    directory=workspace/"run/mnemonic-recall-cycles"/key
    path=directory/"receipt.json"
    if directory.parent.is_symlink() or directory.is_symlink() or path.is_symlink():
        raise ValueError("unexpected link")
    if directory.exists():
        existing=load(path,None)
        if existing is None:
            return {"status":"claimed_unconfirmed","cycle_id":key}
        cycle_status(workspace, key)
        if existing["request_hash"]!=fingerprint:
            raise ValueError("cycle id reused for different request")
        return {**existing,"replayed":False,"existing_receipt":True}
    validate(workspace,request)
    directory.parent.mkdir(parents=True,exist_ok=True)
    try:
        directory.mkdir(mode=0o700)
    except FileExistsError:
        return {"status":"claimed_unconfirmed","cycle_id":key}
    sync_directory(directory.parent)
    sync_directory(directory.parent.parent)
    receipt={"status":"in_progress","cycle_id":key,"request_hash":fingerprint,
             "origin":"recall","new_experience":False,"organs":{}}
    atomic(path,receipt)
    for organ in ORDER:
        if organ not in request["responses"]:
            receipt["organs"][organ]={"status":"not_relevant"}
            continue
        if digest(memories(workspace)[request["memory_id"]]["content"])!=request["interpretation_hash"]:
            receipt["status"]="partial_interpretation_changed"
            atomic(path,receipt)
            return receipt
        receipt["organs"][organ]={"status":"dispatching"}
        atomic(path,receipt)
        result=sender(workspace,organ,request,request["responses"][organ])
        receipt["organs"][organ]=result
        if result["status"]=="failed_or_unconfirmed":
            receipt["status"]="partial_failure"
            atomic(path,receipt)
            return receipt
        atomic(path,receipt)
    receipt["status"]="completed"
    atomic(path,receipt)
    return receipt


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workspace",type=pathlib.Path,required=True)
    p.add_argument("--status", metavar="CYCLE_ID")
    a=p.parse_args()
    try:
        if a.status is not None:
            result = cycle_status(a.workspace, a.status)
            print(json.dumps(result, sort_keys=True))
            return 0 if result["status"] == "completed" else 2
        result=run_cycle(a.workspace,json.load(sys.stdin))
        print(json.dumps(result,sort_keys=True))
        return 0 if result["status"]=="completed" else 2
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        print(json.dumps({"status":"invalid_or_unavailable"}))
        return 2


if __name__=="__main__":
    raise SystemExit(main())
