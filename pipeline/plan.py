import json,sys,time,requests,collections
sys.stdout.reconfigure(encoding='utf-8')
from shapely.geometry import shape
from shapely.ops import unary_union
from concurrent.futures import ThreadPoolExecutor
kz=unary_union([shape(f['geometry']) for f in json.load(open('../geo/kz_adm0.geojson',encoding='utf-8'))['features']]).buffer(0)
T=json.load(open('scan/tiles_raw.json')); sel={}
for c,t in T.items():
    g=shape(t['geom']); 
    if g.bounds[2]-g.bounds[0]>5: continue
    fr=g.intersection(kz).area/g.area; lat=g.centroid.y
    if fr>=0.12 and lat>=47.6: sel[c]=dict(lat=lat,lon=g.centroid.x,fr=round(fr,2),epsg=t['epsg'])
print('tiles',len(sel))
U='https://earth-search.aws.element84.com/v1/search'
A=['green','red','nir08','swir16','scl']; PR=['datetime','eo:cloud_cover','view:sun_elevation','view:sun_azimuth','s2:snow_ice_percentage','s2:nodata_pixel_percentage','s2:processing_baseline','earthsearch:boa_offset_applied','proj:epsg','grid:code']
def one(c):
    body={"collections":["sentinel-2-l2a"],"datetime":"2021-12-15T00:00:00Z/2026-03-31T00:00:00Z","limit":250,"query":{"grid:code":{"eq":c},"view:sun_elevation":{"gte":17,"lte":38},"eo:cloud_cover":{"lt":12},"s2:nodata_pixel_percentage":{"lt":25},"s2:snow_ice_percentage":{"gt":55}},"fields":{"include":["id"]+['properties.'+p for p in PR]+[f'assets.{a}.href' for a in A]+['assets.green.proj:transform'],"exclude":["links"]}}
    for k in range(6):
        try:
            r=requests.post(U,json=body,timeout=60)
            if r.ok: fs=r.json()['features']; break
        except Exception: pass
        time.sleep(2+3*k)
    else: return c,None
    out=[]
    for f in fs:
        p=f['properties']; m=int(p['datetime'][5:7]); 
        if m not in(1,2,3): continue
        if m==3 and int(p['datetime'][8:10])>20: continue
        out.append(dict(id=f['id'],date=p['datetime'][:10],winter=int(p['datetime'][:4]),sun=p['view:sun_elevation'],az=p.get('view:sun_azimuth'),cc=p['eo:cloud_cover'],snow=p['s2:snow_ice_percentage'],nd=p['s2:nodata_pixel_percentage'],base=p.get('s2:processing_baseline'),off=p.get('earthsearch:boa_offset_applied'),epsg=p.get('proj:epsg'),tr=f['assets']['green'].get('proj:transform'),href={a:f['assets'][a]['href'] for a in A}))
    return c,out
t=time.time()
with ThreadPoolExecutor(8) as ex: res=dict(ex.map(one,sel))
bad=[c for c,v in res.items() if v is None]; print('failed',bad,'sec',round(time.time()-t))
plan=[]
for c,v in res.items():
    if not v: continue
    by=collections.defaultdict(dict)
    for s in v:
        d=by[s['winter']]; 
        if s['date'] not in d or s['cc']<d[s['date']]['cc']: d[s['date']]=s
    pick=[]
    for w,d in by.items():
        L=sorted(d.values(),key=lambda s:s['cc']-0.05*s['snow']); ch=[]
        for s in L:
            if len(ch)<2: ch.append(s)
        pick+=ch
        by[w]=L[2:]
    rest=sorted([s for L in by.values() for s in L],key=lambda s:s['cc']-0.05*s['snow']); pick+=rest[:max(0,8-len(pick))]
    for s in pick: s['tile']=c; plan.append(s)
json.dump(dict(tiles=sel,plan=plan,avail={c:len(v or []) for c,v in res.items()}),open('scan/plan.json','w'))
n=collections.Counter(s['tile'] for s in plan); print('scenes',len(plan),'tiles with scenes',len(n),'per tile min/median/max',min(n.values()),sorted(n.values())[len(n)//2],max(n.values())); print('tiles <4 scenes',[(c,n.get(c,0),round(sel[c]['lat'],1),round(sel[c]['lon'],1)) for c in sel if n.get(c,0)<4])
print('winters',collections.Counter(s['winter'] for s in plan)); print('offset flag',collections.Counter((s['base'],s['off']) for s in plan).most_common(12))
