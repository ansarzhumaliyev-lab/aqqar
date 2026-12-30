"""all L2A scenes over Temirtau in the winter of the snow survey (2018/19)"""
import sys,json; src=open('plan2.py',encoding='utf-8').read().split("mode=sys.argv[1]")[0]; exec(src)
L=[row(f) for f in q({"intersects":{"type":"Point","coordinates":[72.99,50.05]},"query":{"eo:cloud_cover":{"lt":80}}},'2018-11-15','2019-04-10')]
L=sorted(L,key=lambda s:(s['date'],s['tile'])); json.dump(L,open('scan/temirtau_2019.json','w'))
for s in L: print(s['id'],s['date'],'cc',round(s['cc'],1),'nd',round(s['nd'],1),'snow',round(s['snow'] or 0),'sun',round(s['sun'],1),s['base'],s['off'],s['tr'][:6] if s['tr'] else None)
