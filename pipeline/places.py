"""settlement table from OSM: names ru/kk/en, population, region"""
import json,sys,re,pandas as pd; sys.stdout.reconfigure(encoding='utf-8')
from shapely.geometry import shape,Point
from shapely.prepared import prep
R=[(f['properties'],prep(shape(f['geometry']))) for f in json.load(open('../geo/regions.geojson',encoding='utf-8'))['features']]
rows=[]
for e in json.load(open('../geo/osm/places.json',encoding='utf-8'))['elements']:
    t=e['tags']; n=t.get('name'); 
    if not n: continue
    pop=re.sub(r'[^\d]','',str(t.get('population','')).split('.')[0].split(';')[0]); p=Point(e['lon'],e['lat'])
    hits=[r for r,g in R if g.contains(p)]; hits.sort(key=lambda r:r['iso'] not in('KZ-71','KZ-75','KZ-79')); reg=hits[0] if hits else {}
    rows.append(dict(osm=e['id'],place=t['place'],ru=t.get('name:ru') or n,kk=t.get('name:kk') or n,en=t.get('name:en') or t.get('int_name') or '',lat=round(e['lat'],5),lon=round(e['lon'],5),pop=int(pop) if pop else None,popdate=t.get('population:date',''),iso=reg.get('iso'),reg_ru=reg.get('ru'),reg_kk=reg.get('kk')))
d=pd.DataFrame(rows); d.to_csv('places.csv',index=False,encoding='utf-8'); print(len(d),d.place.value_counts().to_dict(),'no region',d.iso.isna().sum(),'pop known',d['pop'].notna().sum(),'sum pop',int(d['pop'].sum()))
z=d[d.lat>=47.5]; print('zone >=47.5N',len(z),'pop',int(z['pop'].sum())); print(z[z.place.isin(['city','town'])].sort_values('pop',ascending=False)[['ru','pop','popdate']].head(12).to_string(index=False))
