"""ERA5 daily weather (Open-Meteo archive) at tile centres for every winter that has scenes; cached, polite rate"""
import json,os,sys,time,requests; sys.stdout.reconfigure(encoding='utf-8')
from pyproj import Transformer
plans=sys.argv[1:] or ['scan/plan.json']; os.makedirs('wx',exist_ok=True); jobs={}
for f in plans:
    for s in json.load(open(f))['plan']:
        y=int(s['date'][:4]); t=s['tile']; jobs[(t,y)]=(s['epsg'],s['tr'])
V='snowfall_sum,precipitation_sum,temperature_2m_max,temperature_2m_mean,wind_speed_10m_max,wind_direction_10m_dominant'
S=requests.Session(); S.headers['User-Agent']='snow-research/1.0'; done=0; bad=0; t0=time.time(); used=0
todo=[k for k in sorted(jobs) if not os.path.exists(f"wx/{k[0]}_{k[1]}.json")]; print('jobs',len(jobs),'todo',len(todo),flush=True)
for (t,y) in todo:
    e,tr=jobs[(t,y)]; lo,la=Transformer.from_crs(e,4326,always_xy=True).transform(tr[2]+54900,tr[5]-54900)
    for k in range(6):
        try:
            r=S.get('https://archive-api.open-meteo.com/v1/archive',params=dict(latitude=round(la,3),longitude=round(lo,3),start_date=f'{y-1}-12-01',end_date=f'{y}-03-25',daily=V,timezone='UTC',wind_speed_unit='ms'),timeout=60)
            if r.status_code==200: json.dump(r.json(),open(f'wx/{t}_{y}.json','w')); done+=1; break
            if r.status_code==429: time.sleep(65 if 'inute' in r.text else 600); continue
            print(t,y,r.status_code,r.text[:120],flush=True); time.sleep(5)
        except Exception as ex: time.sleep(5*(k+1))
    else: bad+=1
    time.sleep(1.0)
    if done%100==0: print(done,'ok',bad,'bad',round((time.time()-t0)/60,1),'min',flush=True)
print('DONE',done,'ok',bad,'bad',round((time.time()-t0)/60,1),'min')
