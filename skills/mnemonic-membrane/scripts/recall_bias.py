"""Read recent recall influence without treating it as factual conflict."""
import datetime as dt
import json
import pathlib
import sys

from membrane import load, unit


def read_bias(workspace, now):
    result = {"acc":0.0,"pfc":{}}
    if not (workspace / ".mnemonic-membrane-enabled").is_file():
        return result
    for organ in ("acc","pfc"):
        try:
            state = load(workspace/"run"/("mnemonic-"+organ+"-recall.json"),{})
            for row in state.get("recallResponses",[]):
                if row.get("origin") != "recall" or row.get("new_experience") is not False:
                    continue
                age = (now-dt.datetime.fromisoformat(row["at"])).total_seconds()
                if not 0 <= age < 3600:
                    continue
                value = unit(row["intensity"])*(1-age/3600)
                if organ == "acc" and row["label"] == "conflict":
                    result["acc"] = min(.35,result["acc"]+value)
                elif organ == "pfc" and row["label"].startswith("uncertainty:"):
                    option = row["label"].split(":",1)[1]
                    result["pfc"][option] = min(.35,result["pfc"].get(option,0)+value)
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            result[organ] = 0.0 if organ == "acc" else {}
    return result


if __name__ == "__main__":
    print(json.dumps(read_bias(pathlib.Path(sys.argv[1]),dt.datetime.now(dt.timezone.utc))))
