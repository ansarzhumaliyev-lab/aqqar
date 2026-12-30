"""summer scenes (vegetation covariates): one clear scene in June and one in August for every tile -> summer/<tile>_{6,8}.npz with r,n,s at 160 m"""
import sys,json,os,time,collections; sys.stdout.reconfigure(encoding='utf-8'); src=open('plan2.py',encoding='utf-8').read().split("mode=sys.argv[1]")[0]; exec(src)
from scan_one import *
import numpy as np, rasterio
T=sorted({s['tile'] for f in('plan','plan_south','plan_old') for s in json.load(open(f'scan/{f}.json'))['plan']}); os.makedirs('summer',exist_ok=True); t0=time.time(); pf='scan/plan_summer.json'
WIN={6:('-06-05','-06-30'),8:('-07-28','-08-31')}
def find(a):
    t,m=a; L=[]
    for y in(2024,2023,2025,2022):
        L+=[row(f) for f in q({"query":{"grid:code":{"eq":t},"eo:cloud_cover":{"lt":6},"s2:nodata_pixel_percentage":{"lt":12}}},f'{y}{WIN[m][0]}',f'{y}{WIN[m][1]}')]
        if L and min(s['cc'] for s in L)<1: break
    return min(L,key=lambda s:s['cc']+.3*s['nd']) if L else None
J=[(t,m) for t in T for m in(8,6)]
if os.path.exists(pf): R=json.load(open(pf))
else:
    with ThreadPoolExecutor(5) as ex: R={f'{t}_{m}':r for (t,m),r in zip(J,ex.map(find,J))}
    json.dump(R,open(pf,'w'))
print('tiles',len(T),'found',sum(r is not None for r in R.values()),'min',round((time.time()-t0)/60,1),flush=True)
def one(k):
    s=R[k]; out=f'summer/{k}.npz'
    if s is None or os.path.exists(out): return 0
    for i in range(4):
        try: d={c:band(s['href'][a],f) for c,a,f in(('r','red',16),('n','nir08',8),('s','swir16',8))}; np.savez_compressed(out+'.tmp.npz',**d,base=str(s['base']),off=bool(s['off']),date=s['date'],cc=s['cc']); os.replace(out+'.tmp.npz',out); return 1
        except Exception as e: err=e; time.sleep(3*(i+1))
    print('FAIL',k,repr(err)[:120],flush=True); return -1
K=sorted(R,key=lambda k:(k.endswith('_6'),k)); n=0
with ThreadPoolExecutor(2) as ex:
    for i,r in enumerate(ex.map(one,K)):
        n+=r==1
        if i%25==24: print(i+1,len(K),'min',round((time.time()-t0)/60,1),flush=True)
print('DONE',n,'min',round((time.time()-t0)/60,1))
