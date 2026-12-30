"""Copernicus DEM GLO-90 cells for all tiles -> dem/N##E###.tif (whole small COG files)"""
import sys,json,os,time,math,requests; sys.stdout.reconfigure(encoding='utf-8')
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer
os.makedirs('dem',exist_ok=True); cells=set(); seen=set()
for f in('plan','plan_south','plan_old'):
    for s in json.load(open(f'scan/{f}.json'))['plan']:
        if s['tile'] in seen: continue
        seen.add(s['tile']); t=Transformer.from_crs(s['epsg'],4326,always_xy=True)
        for a in range(0,109801,27450):
            for b in range(0,109801,27450): lo,la=t.transform(s['tr'][2]+a,s['tr'][5]-b); cells.add((math.floor(la),math.floor(lo)))
cells=sorted(cells); t0=time.time(); S=requests.Session(); print('cells',len(cells),flush=True); tot=[0]
def one(c):
    p=f'dem/N{c[0]:02d}E{c[1]:03d}.tif'
    if os.path.exists(p): return 1
    n=f'Copernicus_DSM_COG_30_N{c[0]:02d}_00_E{c[1]:03d}_00_DEM'
    for k in range(5):
        try:
            r=S.get(f'https://copernicus-dem-90m.s3.amazonaws.com/{n}/{n}.tif',timeout=90)
            if r.status_code in(403,404): return 0
            if r.ok and len(r.content)==int(r.headers.get('Content-Length',len(r.content))): open(p+'.tmp','wb').write(r.content); os.replace(p+'.tmp',p); tot[0]+=len(r.content); return 1
        except Exception: pass
        time.sleep(3*(k+1))
    print('FAIL',c,flush=True); return -1
with ThreadPoolExecutor(3) as ex:
    for i,r in enumerate(ex.map(one,cells)):
        if i%50==49: print(i+1,'MB',round(tot[0]/1e6),'min',round((time.time()-t0)/60,1),flush=True)
print('DONE',len(os.listdir('dem')),'MB',round(tot[0]/1e6),'min',round((time.time()-t0)/60,1))
