#!/bin/bash
# generate-dashboard.sh — Immune body map: anatomical SVG, all 23 organs,
# live status from dashboard fragments + immune stations. 2026-12-14 redo.
set -e
export PATH="$HOME/.atlas-brain/bin:$HOME/.local/bin:/usr/local/bin:$PATH"
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
export WORKSPACE BRAIN_WORKSPACE="$WORKSPACE" OPENCLAW_WORKSPACE="$WORKSPACE"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
mkdir -p "$FRAGMENTS_DIR"

DATA_JSON=$(python3 - "$WORKSPACE" << 'PYEOF'
import json, sys, os, time
ws=sys.argv[1]; now=time.time()
stations=[]
try: stations=json.load(open(os.path.join(ws,'memory','immune-stations.json'))).get('stations',[])
except Exception: pass
verdict='patrol verdicts recorded: 0'
plog=os.path.join(ws,'memory','immune-patrol.log')
if os.path.exists(plog):
    for line in open(plog):
        if line.startswith('VERDICT:'): verdict=line.strip()
pulse='pulse records: 0'
hlog=os.path.join(ws,'memory','heartbeat-pulse.log')
if os.path.exists(hlog):
    lines=[l.strip() for l in open(hlog) if l.strip()]
    if lines: pulse=lines[-1]
organ_cells={}
try: organ_cells=json.load(open(os.path.join(ws,'memory','immune-stations.json'))).get('organCells',{})
except Exception: pass
esc_max=max([int(v) for v in organ_cells.values()],default=0)
_esc_lv=min(esc_max,3)
escalation={'level':_esc_lv,'name':['clear','yellow-green','orange','red'][_esc_lv],
 'color':['#10b981','#a3e635','#f97316','#ef4444'][_esc_lv],'maxCells':esc_max,
 'blocked':_esc_lv>=3,'annoying':_esc_lv==2,'organCells':organ_cells}
status={}
for s in stations:
    if isinstance(s,dict) and s.get('aspect'):
        status[s['aspect']]={'state':s.get('repairState','stationed'),'cells':s.get('cellsAccumulated',1),'threshold':s.get('repairThreshold',3),'lastReport':s.get('lastReport','')}
health={}
try: health=json.load(open(os.path.join(ws,'memory','helm-health.json')))
except Exception: pass
def _lines(name):
    try:
        return sum(1 for l in open(os.path.join(ws,'memory',name)) if l.strip())
    except Exception:
        return None
# Drain measured from the queue files themselves when helm-health is stale.
# Measured-none, never null: an empty queue's oldest-unacked age is a counted
# 0, and no drain result yet is reported with its result count (0).
_spawn_q=_lines('spawn-queue.jsonl'); _spawn_r=_lines('spawn-results.jsonl')
_gate=_lines('brain-signals.jsonl'); _receipts=_lines('gate-receipts.jsonl')
_queue_depth=health.get('queue_depth')
if not isinstance(_queue_depth,(int,float)) or isinstance(_queue_depth,bool):
    _queue_depth=_spawn_q or 0
_oldest=health.get('oldest_unacked_age_s')
if not isinstance(_oldest,(int,float)) or isinstance(_oldest,bool):
    _oldest=0 if _queue_depth==0 else 'unmeasured \u00b7 %s unacked' % _queue_depth
_epoch=health.get('epoch')
_epoch_ok=isinstance(_epoch,(int,float)) and not isinstance(_epoch,bool)
drain={'queueDepth':_queue_depth,'unacked':_queue_depth,
 'oldestUnacked':_oldest,
 'lastDrain':health.get('last_result_ts') or ('none recorded \u00b7 %s result(s)' % (_spawn_r or 0)),
 'resultsRecorded':_spawn_r or 0,
 'keeperEpoch':_epoch if _epoch_ok else {'samples':0,'value':'unmeasured \u00b7 0 health records'},
 'healthAgeSec': int(now-_epoch) if _epoch_ok else {'samples':0,'value':'unmeasured \u00b7 0 health records'},
 'ledgerFilesPresent':sum(1 for _x in (_spawn_q,_spawn_r,_gate,_receipts) if _x is not None),
 'spawnQueue':_spawn_q or 0,'spawnResults':_spawn_r or 0,
 'gateSignals':_gate or 0,'gateReceipts':_receipts or 0}
# id,label,fragment,x,y,side  (viewBox 720x660, body centre x=360)
ORGANS=[
 ('prefrontal-cortex-memory','Prefrontal Cortex','prefrontal',360,58,'L'),
 ('anterior-cingulate-memory','Anterior Cingulate','acc_conflict',338,82,'L'),
 ('acc-error-memory','ACC Error','acc_error',382,82,'R'),
 ('amygdala-memory','Amygdala','amygdala',330,108,'L'),
 ('hippocampus-memory','Hippocampus','hippocampus',392,108,'R'),
 ('thalamus-memory','Thalamus','thalamus',360,122,'R'),
 ('hypothalamus-memory','Hypothalamus','hypothalamus',346,140,'L'),
 ('insula-memory','Insula','insula',318,132,'L'),
 ('basal-ganglia-memory','Basal Ganglia','basal',402,132,'R'),
 ('vta-memory','VTA Drive','vta',374,152,'R'),
 ('cerebellum-memory','Cerebellum','cerebellum',360,172,'L'),
 ('mnemonic-membrane','Mnemonic Membrane','mnemonic',316,62,'L'),
 ('glymphatic-memory','Glymphatic','glymphatic',360,196,'R'),
 ('verification-memory','Verification','verification',398,58,'R'),
 ('social-memory','Social','social',360,214,'L'),
 ('heartbeat-memory','Heartbeat','heartbeat',338,268,'L'),
 ('immune-system-memory','Immune System','immuneSystem',386,262,'R'),
 ('executive-function','Executive Function','executive',360,300,'R'),
 ('self-mod-runner','Self-Mod Runner','self_mod',316,330,'L'),
 ('memory-well','Memory Well','memory_well',360,368,'L'),
 ('womb-memory','Womb','womb',360,428,'R'),
 ('claustrum-memory','Claustrum','claustrum',404,96,'R'),
 ('subconscious','The Subconscious','subconscious',404,238,'R'),
]
organs=[]
for oid,label,frag,x,y,side in ORGANS:
    fp=os.path.join(ws,'memory','dashboard-fragments',frag+'.json')
    if os.path.exists(fp):
        age=int(now-os.path.getmtime(fp))
        st='ok' if age<86400 else 'stale'
        detail=f'fragment {frag}.json · updated {age//60}m ago'
    else:
        st='missing'; detail=f'fragment {frag}.json missing'
    cells=0
    for k,v in organ_cells.items():
        if k in oid or oid.replace('-memory','')==k: cells=max(cells,int(v))
    if cells>=3: st='red'
    elif cells==2: st='orange'
    elif cells==1: st='yellowgreen'
    if cells: detail+=f' · {cells} immune cell(s)'
    for asp,v in status.items():
        import re
        if re.search(r'(?<![a-z-])'+re.escape(oid.replace('-memory',''))+r'(?![a-z])', asp):
            detail+=f" · station {v['cells']}/{v['threshold']} cells"
    organs.append({'id':oid,'label':label,'x':x,'y':y,'side':side,'status':st,'detail':detail})
from datetime import datetime, timezone
print(json.dumps({'installed':True,'measuredAt':datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
 'source':'memory/immune-stations.json + memory/immune-patrol.log + memory/helm-health.json + spawn/gate ledgers',
 'stations':stations,'status':status,'verdict':verdict,'pulse':pulse,'openWarnings':len(stations),
 'drain':drain,'organs':organs,'escalation':escalation}))
PYEOF
)

HTML=$(cat << 'HTMLEOF'
<div id="immuneEscalation"></div>
<div class="card"><div class="card-title">Body Map — all 23 organs, live</div>
<div id="immuneMap" style="text-align:center"></div>
<div class="list-sub" style="text-align:center"><span style="color:#10b981">●</span> live fragment &nbsp;<span style="color:#a3e635">●</span> 1 cell yellow-green &nbsp;<span style="color:#f97316">●</span> 2 cells ORANGE &nbsp;<span style="color:#ef4444">●</span> 3+ RED/blocked &nbsp;<span style="color:#f59e0b">●</span> stale &nbsp;·&nbsp; hover any organ for detail. The Subconscious patrolled like every organ.</div></div>
<div class="card"><div class="stats">
<div class="stat"><div class="stat-val" id="immuneOpen">—</div><div class="stat-label">Open Stations</div></div>
<div class="stat"><div class="stat-val" id="immuneVerdict" style="font-size:14px">—</div><div class="stat-label">Latest Patrol Verdict</div></div>
</div></div>
<div class="card"><div class="card-title">Stations &amp; Repairs</div><div id="immuneStations"></div></div>
<div class="card"><div class="card-title">Latest Pulse</div><div id="immunePulse" class="list-sub"></div></div>
<div class="card"><div class="card-title">The Drain — the queue Haxx answers</div><div class="stats">
<div class="stat"><div class="stat-val" id="drainDepth">?</div><div class="stat-label">Queue Depth (unacked)</div></div>
<div class="stat"><div class="stat-val" id="drainOldest" style="font-size:14px">—</div><div class="stat-label">Oldest Unacked</div></div>
<div class="stat"><div class="stat-val" id="drainLast" style="font-size:14px">—</div><div class="stat-label">Last Drain</div></div>
</div></div>
HTMLEOF
)

SCRIPT=$(cat << 'SCRIPTEOF'
(function(){
 const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const s=state.immuneSystem;
 document.getElementById('immuneOpen').textContent=s.openWarnings;
 document.getElementById('immuneVerdict').textContent=(s.verdict||'').replace('VERDICT: ','');
 document.getElementById('immunePulse').textContent=s.pulse;
 if(s.drain){document.getElementById('drainDepth').textContent=s.drain.queueDepth;
  document.getElementById('drainOldest').textContent=(typeof s.drain.oldestUnacked==='number')?(s.drain.oldestUnacked+'s · '+(s.drain.unacked||0)+' unacked'):s.drain.oldestUnacked;
  document.getElementById('drainLast').textContent=s.drain.lastDrain||('none recorded · '+(s.drain.resultsRecorded||0)+' result(s)');}
 const col={ok:'#10b981',stale:'#f59e0b',stationed:'#f59e0b',missing:'#ef4444',yellowgreen:'#a3e635',orange:'#f97316',red:'#ef4444'};
 const escState=s.escalation||{};
 const eb=document.getElementById('immuneEscalation');
 if(escState.level>=3) eb.innerHTML='<div class="card" style="border:2px solid #ef4444;background:rgba(239,68,68,0.15)"><div class="card-title" style="color:#ef4444">🔴 IMMUNE RED — '+esc(escState.maxCells)+' CELLS — HAXX BLOCKED</div><div class="list-sub">Non-immune-fix work is hard-blocked at the gate; daemon jobs paused except immune/dashboard. Fix the immune stations to proceed. 🔴🔴🔴</div></div>';
 else if(escState.level===2) eb.innerHTML='<div class="card" style="border:2px solid #f97316;background:rgba(249,115,22,0.15)"><div class="card-title" style="color:#f97316">🟠 IMMUNE ORANGE — 2 CELLS — FIX IT BEFORE RED 🟠🟠🟠</div><div class="list-sub">Gate penalizes non-immune work; warnings repeat on every signal and job until cells drop. Ignoring this is meant to hurt.</div></div>';
 else if(escState.level===1) eb.innerHTML='<div class="card" style="border:1px solid #a3e635"><div class="card-title" style="color:#a3e635">🟡🟢 Immune yellow-green — 1 cell stationed</div></div>';
 const organs=s.organs||[];
 // label rows: spread evenly per side to avoid collisions
 const sides={L:organs.filter(o=>o.side==='L'),R:organs.filter(o=>o.side==='R')};
 let labels='';
 for(const side of ['L','R']){
   const list=[...sides[side]].sort((a,b)=>a.y-b.y);
   list.forEach((o,i)=>{
     const ly=44+i*56, lx=side==='L'?168:552, anchor=side==='L'?'end':'start';
     const ex=side==='L'?178:542;
     labels+=`<path d="M${o.x} ${o.y} L${ex} ${ly-4}" stroke="${col[o.status]||'#71717a'}" stroke-width="1" opacity="0.45" fill="none"/>`
       +`<circle cx="${ex}" cy="${ly-4}" r="2.5" fill="${col[o.status]}"/>`
       +`<text x="${lx}" y="${ly}" text-anchor="${anchor}" fill="#fafafa" font-size="13" font-weight="600">${esc(o.label)}</text>`
       +`<text x="${lx}" y="${ly+15}" text-anchor="${anchor}" fill="#a1a1aa" font-size="10">${esc(o.status)}</text>`;
   });
 }
 const dots=organs.map(o=>`<g class="organ-dot"><circle cx="${o.x}" cy="${o.y}" r="16" fill="${col[o.status]}" opacity="0.18"><title>${esc(o.label)} — ${esc(o.status)} · ${esc(o.detail)}</title></circle><circle cx="${o.x}" cy="${o.y}" r="7" fill="${col[o.status]}" stroke="#09090b" stroke-width="2"><title>${esc(o.label)} — ${esc(o.status)} · ${esc(o.detail)}</title></circle></g>`).join('');
 const body=`<defs>
  <linearGradient id="bodyGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a855f7" stop-opacity="0.28"/><stop offset="0.55" stop-color="#06b6d4" stop-opacity="0.14"/><stop offset="1" stop-color="#ec4899" stop-opacity="0.20"/></linearGradient>
  <radialGradient id="brainGrad"><stop offset="0" stop-color="#ec4899" stop-opacity="0.5"/><stop offset="1" stop-color="#a855f7" stop-opacity="0.12"/></radialGradient>
  <filter id="softGlow" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
 </defs>
 <path filter="url(#softGlow)" fill="url(#bodyGrad)" stroke="#a855f7" stroke-opacity="0.55" stroke-width="1.6" d="M360 18 C392 18 410 42 408 76 C406 102 396 122 384 136 L388 168 C420 178 448 196 462 228 C476 260 472 300 458 338 L438 392 C434 404 420 402 418 390 L410 322 C406 292 400 268 392 250 L396 360 C398 404 394 452 386 500 L376 606 C374 624 352 624 350 606 L360 486 L370 606 C368 624 346 624 344 606 L334 500 C326 452 322 404 324 360 L328 250 C320 268 314 292 310 322 L302 390 C300 402 286 404 282 392 L262 338 C248 300 244 260 258 228 C272 196 300 178 332 168 L336 136 C324 122 314 102 312 76 C310 42 328 18 360 18 Z"/>
 <ellipse cx="360" cy="92" rx="46" ry="58" fill="url(#brainGrad)" stroke="#ec4899" stroke-opacity="0.5"/>
 <path d="M360 190 L360 440" stroke="#06b6d4" stroke-opacity="0.35" stroke-width="3" stroke-linecap="round"/>
 <path d="M318 240 C340 222 380 222 402 240 C402 292 380 316 360 330 C340 316 318 292 318 240Z" fill="#06b6d4" fill-opacity="0.07" stroke="#06b6d4" stroke-opacity="0.3"/>
 <ellipse cx="360" cy="428" rx="34" ry="26" fill="#ec4899" fill-opacity="0.14" stroke="#ec4899" stroke-opacity="0.45"/>`;
 document.getElementById('immuneMap').innerHTML=
  `<svg viewBox="0 0 720 660" width="100%" style="max-width:720px;background:radial-gradient(ellipse at 50% 30%,rgba(168,85,247,0.12),transparent 65%);border-radius:16px" role="img" aria-label="Anatomical body map of all 23 harness organs">${body}${labels}${dots}</svg>`;
 const el=document.getElementById('immuneStations');
 if(s.stations&&s.stations.length){s.stations.forEach(x=>{el.innerHTML+=`<div class="list-item"><div class="list-text">${esc(x.aspect)} — ${esc(x.status)}</div><div class="list-sub">bar: ${esc(x.bar)} · last report: ${esc(x.lastReport)} · cells ${esc(x.cellsAccumulated)}/${esc(x.repairThreshold)} · ${esc(x.repairState)}</div></div>`;});}
 else el.innerHTML='<div class="empty">All clear — no stations open.</div>';
})();
SCRIPTEOF
)

FRAG_TMP="$(mktemp -d)"; trap 'rm -rf "$FRAG_TMP"' EXIT
printf '%s' "$HTML" > "$FRAG_TMP/html"; printf '%s' "$SCRIPT" > "$FRAG_TMP/script"
jq -n --arg id "immuneSystem" --argjson order 5 --arg label "Immune System" --arg icon "🛡️" \
  --rawfile html "$FRAG_TMP/html" --rawfile script "$FRAG_TMP/script" --argjson data "$DATA_JSON" \
  '{id:$id,order:$order,label:$label,icon:$icon,html:$html,script:$script,data:$data}' \
  > "$FRAGMENTS_DIR/immuneSystem.json"
bash "$WORKSPACE/core/dashboard/dashboard-builder.sh" --focus immuneSystem 2>/dev/null || \
  bash "$WORKSPACE/skills/heartbeat-memory/scripts/dashboard-builder.sh" --focus immuneSystem
