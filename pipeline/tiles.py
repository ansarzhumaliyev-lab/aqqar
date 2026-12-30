import requests,json,sys,time,collections
sys.stdout.reconfigure(encoding='utf-8')
U='https://earth-search.aws.element84.com/v1/search'
def q(body):
    for k in range(5):
        try:
            r=requests.post(U,json=body,timeout=60); r.raise_for_status(); return r.json()
        except Exception as e: err=e; time.sleep(2+3*k)
    raise err
tiles={}
for a,b in (("2026-02-01","2026-02-04"),("2026-02-05","2026-02-08")):
    body={"collections":["sentinel-2-l2a"],"bbox":[46.4,47.2,87.4,55.5],"datetime":f"{a}T00:00:00Z/{b}T00:00:00Z","limit":250,"fields":{"include":["id","properties.grid:code","properties.proj:epsg","properties.s2:nodata_pixel_percentage","geometry"],"exclude":["assets","links"]}}
    while True:
        j=q(body)
        for f in j['features']:
            c=f['properties']['grid:code']; nd=f['properties'].get('s2:nodata_pixel_percentage',100)
            if c not in tiles or nd<tiles[c]['nd']: tiles[c]=dict(nd=nd,epsg=f['properties']['proj:epsg'],geom=f['geometry'])
        nx=[l for l in j.get('links',[]) if l['rel']=='next']
        if not nx: break
        body=nx[0]['body']
    print(a,len(tiles),flush=True)
json.dump(tiles,open('scan/tiles_raw.json','w'))
