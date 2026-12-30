"""AqQar core: per-tile land mask, clean-snow reference, relative darkening D = 1 - VIS/VIS_ref"""
import os,sys,json,math,glob,warnings; warnings.filterwarnings('ignore')
import numpy as np, rasterio
from rasterio.vrt import WarpedVRT
from rasterio.transform import Affine
from rasterio.enums import Resampling
from scipy import ndimage as ndi
from pyproj import Transformer
NP=687; PX=109800/NP; KM=PX/1000
def tile_transform(tr10): return Affine(PX,0,tr10[2],0,-PX,tr10[5])
def landcover(tile,epsg,tr10):
    f=f'tile/{tile}_lc.npz'
    if os.path.exists(f): z=np.load(f); return {k:z[k].astype('f4')/100 for k in z.files}
    T=tile_transform(tr10); F=4; n=NP*F; t4=T*Affine.scale(1/F); full=np.zeros((n,n),'u1')
    tf=Transformer.from_crs(epsg,4326,always_xy=True); xs=np.linspace(tr10[2],tr10[2]+109800,5); ys=np.linspace(tr10[5]-109800,tr10[5],5); lo,la=tf.transform(*[a.ravel() for a in np.meshgrid(xs,ys)])
    cells={(math.floor(b/3)*3,math.floor(a/3)*3) for a,b in zip(lo,la)}; miss=[]
    for c in cells:
        p=f'wc/N{c[0]:02d}E{c[1]:03d}.tif'
        if not os.path.exists(p): miss.append(p); continue
        with rasterio.open(p) as s, WarpedVRT(s,crs=f'EPSG:{epsg}',transform=t4,width=n,height=n,resampling=Resampling.nearest,nodata=0) as v: a=v.read(1); full=np.where(full==0,a,full)
    fr=lambda m:(m.reshape(NP,F,NP,F).mean((1,3))*100).round().astype('u1')
    z=dict(tree=fr((full==10)|(full==20)|(full==95)),open=fr((full==30)|(full==40)|(full==60)),crop=fr(full==40),built=fr(full==50),water=fr(full==80),wet=fr(full==90),nod=fr(full==0))
    if not miss: np.savez_compressed(f+f'.{os.getpid()}.npz',**z); os.replace(f+f'.{os.getpid()}.npz',f)
    else: print('missing WC',miss)
    return {k:v.astype('f4')/100 for k,v in z.items()}
def built_clusters(built):
    b=ndi.binary_closing(np.pad(built>0.2,3),iterations=2)[3:-3,3:-3]; lab,n=ndi.label(b,structure=np.ones((3,3))); 
    if n==0: return lab,np.array([0.])
    return lab,np.concatenate([[0],ndi.sum(built,lab,np.arange(1,n+1))*KM*KM])       # built-up km2 inside each cluster
def masks(lc):
    lab,area=built_clusters(lc['built']); town=np.isin(lab,np.where(area>=1.5)[0]); vill=np.isin(lab,np.where((area>=0.05)&(area<1.5))[0])
    big=np.isin(lab,np.where(area>=12)[0]); dt=ndi.distance_transform_edt(~town)*KM if town.any() else np.full((NP,NP),99.); db=ndi.distance_transform_edt(~big)*KM if big.any() else np.full((NP,NP),99.); dv=ndi.distance_transform_edt(~vill)*KM if vill.any() else np.full((NP,NP),99.)
    field=(lc['open']>=0.95)&(ndi.uniform_filter(lc['built'],3)<0.01)&(ndi.uniform_filter(lc['tree'],3)<0.05)&(ndi.uniform_filter(lc['water'],3)<0.02)
    return dict(field=field,dt=dt.astype('f4'),dv=dv.astype('f4'),remote=field&(dt>=12)&(db>=20)&(dv>=2.5),lab=lab,area=area)
def offset_dn(s,z):
    """+1000 DN radiometric offset (ESA baseline >= 04.00). The catalogue flag is wrong for part of the scenes, so decide physically:
    if a noticeable share of SWIR pixels lies below 900 DN, the offset is already removed (otherwise reflectance would be negative)."""
    if float(s['base'] or 0)<4: return 0
    w=z['s']; v=w[w>0]; low=float((v<900).mean()); snow=w[(z['c']==11)&(w>0)]; med=float(np.median(snow)) if snow.size>500 else float(np.median(v))
    if float(s['base'])>=5: return 1000 if (low<1e-4 and med>1600) else 0        # 05.x scenes in this catalogue already have it removed (checked against same-day neighbours)
    return 0 if (low>=0.002 or med<1250) else 1000
def load(s):
    z=np.load(f"scan/npz/{s['id']}.npz"); off=offset_dn(s,z)
    g,r,n,w=[(z[k].astype('f4')-off)/1e4 for k in 'grns']; ok=z['g']>0; return g,r,n,w,z['c'],ok
def reference(v,m,block=25,sig=5.0,minpx=20):
    """smooth regional level of clean snow from remote open fields (normalised convolution of 4 km block medians)"""
    nb=math.ceil(NP/block); num=np.zeros((nb,nb)); den=np.zeros((nb,nb))
    for i in range(nb):
        for j in range(nb):
            q=m[i*block:(i+1)*block,j*block:(j+1)*block]; c=q.sum()
            if c>=minpx: num[i,j]=np.median(v[i*block:(i+1)*block,j*block:(j+1)*block][q])*min(c,200); den[i,j]=min(c,200)
    if (den>0).sum()<8: return None
    a=ndi.gaussian_filter(num,sig,mode='constant'); b=ndi.gaussian_filter(den,sig,mode='constant'); co=(np.arange(NP)+.5)/block-.5
    R=a/np.maximum(b,1e-9); W=b; yy,xx=np.meshgrid(co,co,indexing='ij'); return ndi.map_coordinates(R,[yy,xx],order=1,mode='nearest').astype('f4'), ndi.map_coordinates(W,[yy,xx],order=1,mode='nearest').astype('f4')
def darkening(s,M):
    g,r,n,w,scl,ok=load(s); vis=(g+r)/2; nd=(g-w)/np.maximum(g+w,1e-3); good=ok&(nd>0.45)&(g>0.2)&(n>0.05)&np.isin(scl,[5,7,11])
    rem=M['remote']&good
    if rem.sum()<1500: return None
    out={}; ref=reference(vis,rem); refn=reference(n,rem)
    if ref is None or refn is None: return None
    R,W=ref; D=1-vis/R; Dn=1-n/refn[0]; f=M['field']&good; q=D[rem]; mad=float(1.4826*np.median(np.abs(q-np.median(q))))
    return dict(D=D.astype('f4'),Dn=Dn.astype('f4'),f=f,ref=float(np.median(R[rem])),refmap=R,mad=mad,bias=float(np.median(q)),snow=float(good[M['field']].mean()),swir=float(np.median(w[rem])),g=g,r=r,n=n,w=w)
