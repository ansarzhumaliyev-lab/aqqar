import sys; sys.stdout.reconfigure(encoding='utf-8')
from core import *
P=json.load(open('scan/plan.json')); s=[s for s in P['plan'] if s['id']=='S2C_43UFT_20260201_0_L2A'][0]; o='../web/parity/'
z=np.load(f"scan/npz/{s['id']}.npz"); [z[k].astype('u2').tofile(o+k+'.u16') for k in 'grns']; z['c'].tofile(o+'c.u8')
lc=landcover(s['tile'],s['epsg'],s['tr']); [lc[k].astype('f4').tofile(o+k+'.f32') for k in('open','built','tree','water')]
M=masks(lc); r=darkening(s,M); D=np.where(r['f'],r['D']-r['bias'],np.nan); lon,lat=76.918,52.037    # Aksu
tr=tile_transform(s['tr']); x,y=Transformer.from_crs(4326,s['epsg'],always_xy=True).transform(lon,lat); ci,ri=int((x-tr.c)/PX),int((tr.f-y)/PX)
cl=np.isin(M['lab'],np.where(M['area']>=0.05)[0]); d0,(iy,ix)=ndi.distance_transform_edt(~cl,return_indices=True); L=M['lab'][iy,ix][ri,ci]; dist=ndi.distance_transform_edt(M['lab']!=L)*KM; dall=d0*KM
rings=[]
for a,b in [(0.3,1),(1,2),(2,3),(3,5),(5,8),(8,12),(12,16),(16,20),(20,25)]:
    m=np.isfinite(D)&(dist>=a)&(dist<b)&((dist<=dall+KM*1.5)|(b>5)); rings.append([a,int(m.sum()),round(100*float(np.median(D[m])),3)])
json.dump(dict(scene=dict(id=s['id'],tr=s['tr'],epsg=s['epsg'],offset=0 if s['off'] else 1000,col=(x-tr.c)/PX,row=(tr.f-y)/PX),rings=rings,mad=100*r['mad'],ref=r['ref'],area=float(M['area'][L])),open(o+'py.json','w')); print('py',rings,'mad',round(100*r['mad'],3),'ref',round(r['ref'],3),'area',round(float(M['area'][L]),2))
