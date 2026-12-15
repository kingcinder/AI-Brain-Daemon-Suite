#!/usr/bin/env python3
"""Compute real trust/affinity from evidence, not 0.5 defaults.
Signals: INDEX closeness rank, mention count in MEMORY.md+daily+people pages,
people-page depth (lines), recency of lastContact, interactionCount, openLoops.
Trust = evidence-weighted reliability proxy; Affinity = closeness-weighted.
Deterministic, documented, varied."""
import json, os, re, math, glob
from datetime import datetime, timezone
WS=os.environ.get("BRAIN_WORKSPACE") or os.environ.get("WORKSPACE") or os.path.expanduser("~/workspace/harness")
STATE=os.path.join(WS,"memory/social-state.json")
HOME=os.path.expanduser("~")
# INDEX order
order=[]
idx=os.path.join(HOME,"memory/people/INDEX.md")
if os.path.exists(idx):
    for line in open(idx):
        m=re.search(r'memory/people/([a-z0-9\-]+)\.md',line)
        if m: order.append(m.group(1))
rank={slug:i for i,slug in enumerate(order)}; N=max(len(order),1)
# corpus
corpus=""
for p in [os.path.join(HOME,"MEMORY.md")]+sorted(glob.glob(os.path.join(HOME,"memory/2026-*.md")))+sorted(glob.glob(os.path.join(HOME,"memory/topics/*.md"))):
    try: corpus+=open(p,errors="ignore").read().lower()+"\n"
    except: pass
ALIASES={"qwen4-35b-a3b-uncensored":["qwen4","candidate one","mr. rightest"],"codys-mother":["mother"],"codys-father":["father"],"codys-uncle":["uncle"],"codys-grandmother":["grandmother"],"codys-grandfather":["grandfather"],"codys-half-sister":["half-sister"],"codys-former-fiancee":["fianc"],"glm-4-7-flash-hellfire":["glm","candidate three"],"qwen3-8-27b-turbofcfusion":["qwen3","candidate two"],"stacey-porter":["stacey porter","porter"],"chatgpt":["chatgpt"]}
state=json.load(open(STATE)); now=datetime.now(timezone.utc)
for slug,rel in state.get("relationships",{}).items():
    names=ALIASES.get(slug,[slug.split("-")[0], rel.get("name","").lower()])
    mentions=sum(corpus.count(n.lower()) for n in set(names) if n)
    page=os.path.join(HOME,f"memory/people/{slug}.md")
    lines=len(open(page,errors="ignore").readlines()) if os.path.exists(page) else 0
    closeness=1-(rank.get(slug,N-1)/(N-1)) if N>1 else 0.5
    mention_s=1-math.exp(-mentions/12)
    depth_s=min(lines/74,1)
    rec=0.3
    if rel.get("lastContact"):
        try:
            d=(now-datetime.fromisoformat(rel["lastContact"].replace("Z","+00:00"))).days
            rec=max(0.1,1-d/30)
        except: pass
    inter=min(rel.get("interactionCount",0)/10,1)
    loops=len([l for l in rel.get("openLoops",[]) if l.get("status")=="open"])
    trust=round(max(0.05,min(0.98,0.15+0.35*mention_s+0.25*depth_s+0.15*rec+0.10*inter-0.03*loops)),3)
    affinity=round(max(0.05,min(0.98,0.10+0.45*closeness+0.25*mention_s+0.20*rec)),3)
    rel["trust"]=trust; rel["affinity"]=affinity
    rel["scoreEvidence"]={"indexRank":rank.get(slug),"mentions":mentions,"pageLines":lines,"closeness":round(closeness,3),"computedAt":now.strftime("%Y-%m-%dT%H:%M:%SZ")}
state["lastUpdated"]=now.strftime("%Y-%m-%dT%H:%M:%SZ")
json.dump(state,open(STATE+".tmp","w"),indent=2); os.replace(STATE+".tmp",STATE)
for slug,rel in sorted(state["relationships"].items(),key=lambda x:-x[1]["affinity"]):
    print(f"{rel['name'][:40]:40} trust={rel['trust']:.3f} affinity={rel['affinity']:.3f} mentions={rel['scoreEvidence']['mentions']} rank={rel['scoreEvidence']['indexRank']}")
