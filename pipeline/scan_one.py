"""One Sentinel-2 L2A scene -> 160 m stack (green, red, nir08, swir16, scl) read from COG overviews."""
import os,sys,json,time,warnings; warnings.filterwarnings('ignore')
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MULTIRANGE='YES',GDAL_HTTP_MERGE_CONSECUTIVE_RANGES='YES',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_CONNECTTIMEOUT='20',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='2',GDAL_CACHEMAX='128',CPL_VSIL_CURL_CHUNK_SIZE='131072')
import numpy as np, rasterio
from concurrent.futures import ThreadPoolExecutor
B={'g':'green','r':'red','n':'nir08','s':'swir16','c':'scl'}
def band(href,factor):
    for k in range(4):
        try:
            with rasterio.open(href) as d: ov=d.overviews(1); lev=ov.index(factor); full=(d.height,d.width)
            with rasterio.open(href,OVERVIEW_LEVEL=lev) as o: return o.read(1)
        except Exception as e: err=e; time.sleep(1.5*(k+1))
    raise err
def fetch(assets,out):
    if os.path.exists(out): return 'cached'
    f={'g':16,'r':16,'n':8,'s':8,'c':8}
    with ThreadPoolExecutor(5) as ex: a=dict(zip(B,ex.map(lambda k:band(assets[B[k]],f[k]),B)))
    h=min(v.shape[0] for v in a.values()); w=min(v.shape[1] for v in a.values())
    np.savez_compressed(out+'.tmp.npz',**{k:v[:h,:w].astype('u1' if k=='c' else 'u2') for k,v in a.items()}); os.replace(out+'.tmp.npz',out); return a['g'].shape
