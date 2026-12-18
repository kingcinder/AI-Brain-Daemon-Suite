"""Immune escalation (Cody 2026-12-14): 1 cell yellow-green visible,
2 orange very annoying to ignore, 3+ red hard stop until fixed."""
import json, os
LEVELS={0:("clear","#10b981"),1:("yellow-green","#a3e635"),2:("orange","#f97316"),3:("red","#ef4444")}
def level_for(cells):
    c=max(0,int(cells or 0)); return min(c,3)
def describe(cells):
    lv=level_for(cells); name,color=LEVELS[lv]
    return {"level":lv,"name":name,"color":color,"maxCells":int(cells or 0),
            "blocked":lv>=3,"annoying":lv==2}
def state(ws):
    cells={}
    for fn,key in (("immune-stations.json","organCells"),):
        try:
            d=json.load(open(os.path.join(ws,"memory",fn)))
            cells.update({k:int(v) for k,v in (d.get(key) or {}).items()})
        except Exception: pass
    try:
        jam=json.load(open(os.path.join(ws,"memory","immune-jam.json")))
        for o in jam.get("organs",[]) or []:
            cells[o["organ"]]=max(cells.get(o["organ"],0),int(o.get("cells",0)))
        if jam.get("escalation",{}).get("maxCells"):
            m=int(jam["escalation"]["maxCells"])
            if m>max(cells.values(),default=0): cells["__max__"]=m
    except Exception: pass
    mx=max(cells.values(),default=0)
    out=describe(mx); out["organCells"]=cells
    out["organs"]=[{"organ":k,"cells":v,**describe(v)} for k,v in sorted(cells.items(),key=lambda x:-x[1]) if v>0 and k!="__max__"]
    return out
def is_immune_fix(env):
    text=" ".join(str(env.get(k,"")) for k in ("source_id","type","payload_ref")).lower()
    return "immune" in text or "repair" in text or "jam" in text
