import json,sys,time,os
from scan_one import *
k,n=int(sys.argv[1]),int(sys.argv[2]); planf=sys.argv[3] if len(sys.argv)>3 else 'scan/plan.json'
P=json.load(open(planf))['plan']; seen={}
for s in P: s['rank']=seen.get(s['tile'],0); seen[s['tile']]=s['rank']+1
P.sort(key=lambda s:(s['rank'],s['tile'])); mine=P[k::n]; log=open(f'scan/log_{k}.txt','a',encoding='utf-8'); t0=time.time(); ok=bad=0
for i,s in enumerate(mine):
    out=f"scan/npz/{s['id']}.npz"
    try: r=fetch(s['href'],out); ok+=1
    except Exception as e: bad+=1; log.write(f"FAIL {s['id']} {type(e).__name__} {str(e)[:120]}\n")
    if i%10==9: log.write(f"{i+1}/{len(mine)} ok={ok} bad={bad} min={(time.time()-t0)/60:.1f}\n"); log.flush()
log.write(f"DONE ok={ok} bad={bad} min={(time.time()-t0)/60:.1f}\n"); log.close(); print(f'shard {k} DONE ok={ok} bad={bad} min={(time.time()-t0)/60:.1f}')
