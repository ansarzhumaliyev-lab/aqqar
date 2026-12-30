"""stage 1: tile composites (median over clear scenes) + per-scene stacks. args: k n outdir plan1,plan2 [only]"""
import sys,time; sys.stdout.reconfigure(encoding='utf-8')
from core import *
k,n,od,plans=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],sys.argv[4].split(','); only=sys.argv[5].split(',') if len(sys.argv)>5 else None
by={}; seen=set()
for f in plans:
    for s in json.load(open(f'scan/{f}.json'))['plan']:
        if s['id'] not in seen and os.path.exists(f"scan/npz/{s['id']}.npz"): seen.add(s['id']); by.setdefault(s['tile'],[]).append(s)
T=[t for t in sorted(by) if (only is None or t.split('-')[1] in only)][k::n]; os.makedirs(od,exist_ok=True); t0=time.time(); off=0; nb=0
for j,t in enumerate(T):
    L=by[t]; out=f'{od}/{t}.npz'; sig=len(L)
    if os.path.exists(out):
        try:
            if int(np.load(out)['nsc_in'])==sig: continue
        except Exception: pass
    lc=landcover(t,L[0]['epsg'],L[0]['tr']); M=masks(lc); Ds=[];Dn=[];Sw=[];meta=[]
    for s in L:
        try: r=darkening(s,M)
        except Exception as e: print('ERR',s['id'],repr(e)[:100],flush=True); nb+=1; continue
        q=None if r is None else (r['ref']>=0.68 and r['mad']<=0.07 and r['snow']>=0.45)
        meta.append(dict(id=s['id'],date=s['date'],sun=s['sun'],ok=bool(q),**({} if r is None else {a:round(r[a],4) for a in('ref','mad','bias','snow','swir')})))
        if not q: continue
        Ds.append(np.where(r['f'],r['D']-r['bias'],np.nan).astype('f4')); Dn.append(np.where(r['f'],r['Dn'],np.nan).astype('f4')); Sw.append(np.where(r['f'],r['w'],np.nan).astype('f4'))
    i2=lambda x:np.where(np.isfinite(x),np.clip(np.round(x*1e4),-32000,32000),-32768).astype('i2'); base=dict(meta=json.dumps(meta),epsg=L[0]['epsg'],tr=np.array(L[0]['tr'][:6],'f8'),nsc_in=sig)
    if Ds:
        A=np.stack(Ds); c=np.isfinite(A).sum(0); med=np.nanmedian(A,0); mad=1.4826*np.nanmedian(np.abs(A-med),0)
        np.savez_compressed(out+'.tmp.npz',D=i2(med),Dn=i2(np.nanmedian(np.stack(Dn),0)),sw=i2(np.nanmedian(np.stack(Sw),0)),mad=i2(mad),cnt=c.astype('u1'),stack=np.stack([i2(x) for x in Ds]),stackn=np.stack([i2(x) for x in Dn]),**base)
    else: np.savez_compressed(out+'.tmp.npz',**base)
    os.replace(out+'.tmp.npz',out); print(f"{j+1}/{len(T)} {t} scenes {len(L)} used {len(Ds)} t={time.time()-t0:.0f}s",flush=True)
print('DONE',k,'tiles',len(T),'errors',nb,'min',round((time.time()-t0)/60,1))
