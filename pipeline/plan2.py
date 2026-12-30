import json,sys,time,requests,collections; sys.stdout.reconfigure(encoding='utf-8')
from concurrent.futures import ThreadPoolExecutor
U='https://earth-search.aws.element84.com/v1/search'
A=['green','red','nir08','swir16','scl']; PR=['datetime','eo:cloud_cover','view:sun_elevation','view:sun_azimuth','s2:snow_ice_percentage','s2:nodata_pixel_percentage','s2:processing_baseline','earthsearch:boa_offset_applied','proj:epsg','grid:code']
def q(flt,d0,d1):
    body={"collections":["sentinel-2-l2a"],"datetime":f"{d0}T00:00:00Z/{d1}T00:00:00Z","limit":250,"fields":{"include":["id","geometry"]+['properties.'+p for p in PR]+[f'assets.{a}.href' for a in A]+['assets.green.proj:transform'],"exclude":["links"]},**flt}
    for k in range(6):
        try:
            r=requests.post(U,json=body,timeout=60)
            if r.ok: return r.json()['features']
        except Exception: pass
        time.sleep(2+3*k)
    return []
def row(f):
    p=f['properties']; return dict(id=f['id'],tile=p['grid:code'],date=p['datetime'][:10],winter=int(p['datetime'][:4]),sun=p['view:sun_elevation'],az=p.get('view:sun_azimuth'),cc=p['eo:cloud_cover'],snow=p.get('s2:snow_ice_percentage',0),nd=p['s2:nodata_pixel_percentage'],base=p.get('s2:processing_baseline'),off=p.get('earthsearch:boa_offset_applied'),epsg=p.get('proj:epsg'),tr=f['assets']['green'].get('proj:transform'),href={a:f['assets'][a]['href'] for a in A})
def choose(L,per,tot):
    by=collections.defaultdict(dict)
    for s in L:
        m=int(s['date'][5:7]); 
        if m>3 or (m==3 and int(s['date'][8:])>20): continue
        d=by[s['winter']]; 
        if s['date'] not in d or s['cc']<d[s['date']]['cc']: d[s['date']]=s
    out=[]; rest=[]
    for w,d in by.items(): o=sorted(d.values(),key=lambda s:s['cc']-.05*s['snow']); out+=o[:per]; rest+=o[per:]
    return out+sorted(rest,key=lambda s:s['cc']-.05*s['snow'])[:max(0,tot-len(out))]
mode=sys.argv[1]; P1=json.load(open('scan/plan.json')); have={s['id'] for s in P1['plan']}
if mode=='south':
    pts={'Almaty':(76.92,43.30),'Konaev':(77.07,43.87),'Shelek':(78.25,43.60),'Taldykorgan':(78.37,45.02),'Ushtobe':(77.98,45.25),'Sarkand':(79.92,45.41),'Zharkent':(80.0,44.17),'Balkhash':(74.98,46.85),'Ushsharal':(80.93,46.17),'Makanshy':(82.0,46.78),'Zaysan':(84.87,47.47),'Kapal':(79.05,45.13),'Uzynagash':(76.31,43.22),'Sholak':(79.0,46.2)}
    q0=lambda kv:[row(f) for f in q({"intersects":{"type":"Point","coordinates":list(kv[1])},"query":{"eo:cloud_cover":{"lt":15},"view:sun_elevation":{"gte":17,"lte":46},"s2:nodata_pixel_percentage":{"lt":35},"s2:snow_ice_percentage":{"gt":35}}},"2021-12-15","2026-03-20")]
    with ThreadPoolExecutor(6) as ex: R=dict(zip(pts,ex.map(q0,pts.items())))
    T=collections.defaultdict(dict)
    for n,L in R.items():
        c=collections.Counter(s['tile'] for s in L); print(n,dict(c))
        for s in L: T[s['tile']][s['id']]=s
    plan=[s for t,d in T.items() for s in choose(list(d.values()),2,8)]
else:
    tiles={'Astana':['42UXB','42UXC'],'Karaganda':['43UCQ','43UCR'],'Pavlodar':['43UFT','43UFU'],'Ekibastuz':['43UET'],'Petropavl':['42UWF','42UXF','42UWG'],'Kostanay':['41UNU','41UNV'],'Aktobe':['40UFB','40UFA'],'Oskemen':['44UPA','44UNA'],'Semey':['44UMA','44ULA','44UMB']}
    al=[t for L in tiles.values() for t in L]; q0=lambda t:[row(f) for f in q({"query":{"grid:code":{"eq":"MGRS-"+t},"eo:cloud_cover":{"lt":12},"view:sun_elevation":{"gte":17,"lte":38},"s2:nodata_pixel_percentage":{"lt":25},"s2:snow_ice_percentage":{"gt":55}}},"2016-12-15","2021-03-20")]
    with ThreadPoolExecutor(6) as ex: R=dict(zip(al,ex.map(q0,al)))
    plan=[]
    for t,L in R.items(): c=collections.Counter(s['winter'] for s in L); ch=choose(L,3,0); plan+=ch; print(t,dict(sorted(c.items())),'->',len(ch))
plan=[s for s in plan if s['id'] not in have]; json.dump(dict(plan=plan),open(f'scan/plan_{mode}.json','w')); print(mode,'scenes',len(plan),'baselines',collections.Counter((s['base'],s['off']) for s in plan).most_common(8))
