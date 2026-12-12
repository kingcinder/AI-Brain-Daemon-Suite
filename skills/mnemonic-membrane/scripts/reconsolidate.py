"""Versioned interpreted-memory reconsolidation, separate from raw evidence."""
from __future__ import annotations
import argparse
import datetime as dt
import json
import pathlib
import re
import sys

from membrane import atomic, digest


def reconsolidate(workspace, request):
    if not (workspace/".mnemonic-membrane-enabled").is_file():
        raise ValueError("not enabled")
    if set(request)!={"memory_id","expected_hash","content","reason"}:
        raise ValueError("invalid request fields")
    content=request["content"]
    reason=request["reason"]
    if not isinstance(content,str) or not content.strip() or len(content)>16000:
        raise ValueError("invalid interpretation")
    if not isinstance(reason,str) or not reason.strip() or len(reason)>1000:
        raise ValueError("invalid reason")
    if not isinstance(request["expected_hash"],str) or not re.fullmatch("[0-9a-f]{64}",request["expected_hash"]):
        raise ValueError("invalid expected hash")
    # Share the established hippocampal recall lock with its entrypoint.
    # Other legacy index writers remain an explicit runtime migration gate.
    import fcntl
    lock=workspace/"run/mnemonic-hippocampus-recall.lock"
    lock.parent.mkdir(parents=True,exist_ok=True)
    with lock.open("a+b") as handle:
        fcntl.flock(handle,fcntl.LOCK_EX)
        path=workspace/"memory/index.json"
        index=json.loads(path.read_text(encoding="utf-8"))
        matches=[row for row in index["memories"] if row["id"]==request["memory_id"]]
        if len(matches)!=1:
            raise ValueError("unknown or ambiguous memory")
        row=matches[0]
        old=row["content"]
        if digest(old)!=request["expected_hash"]:
            return {"status":"stale_interpretation"}
        if old==content:
            return {"status":"unchanged"}
        versions=row.setdefault("interpretationHistory",[])
        if not isinstance(versions,list):
            raise ValueError("invalid history")
        version=row.get("interpretationVersion",1)
        if type(version) is not int or version<1:
            raise ValueError("invalid version")
        now=dt.datetime.now(dt.timezone.utc).isoformat()
        versions.append({"version":version,"content":old,"hash":digest(old),"replacement_hash":digest(content),
                         "superseded_at":now,"reason":reason})
        row["content"]=content
        row["interpretationVersion"]=version+1
        row["interpretationUpdatedAt"]=now
        # Prior evidence locators remain candidates, not proof of new wording.
        row["interpretationEvidenceStatus"]="requires_semantic_revalidation"
        index["lastUpdated"]=now
        atomic(path,index)
        return {"status":"reconsolidated","memory_id":row["id"],"version":version+1,
                "origin":"dream_reconsolidation","new_experience":False,
                "interpretation_hash":digest(content)}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workspace",type=pathlib.Path,required=True)
    a=p.parse_args()
    try:
        result=reconsolidate(a.workspace,json.load(sys.stdin))
        print(json.dumps(result,sort_keys=True))
        return 0 if result["status"] in ("reconsolidated","unchanged") else 2
    except (OSError,ValueError,TypeError,KeyError,AttributeError,ImportError):
        print(json.dumps({"status":"invalid_or_unavailable"}))
        return 2


if __name__=="__main__":
    raise SystemExit(main())
