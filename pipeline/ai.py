"""stage 2: AI counterfactual. A gradient-boosting model learns, only on land far from people, how dark snow is by itself
(reeds, shrubs, young forest belts, stubble, shaded slopes). Near towns we subtract this natural part.
Predictors never include distance to settlements, built-up land, coordinates or winter imagery."""
import os, json, math, time, glob
import numpy as np
from scipy import ndimage as ndi
from core import *
import rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling

FE = ['ndvi8', 'red8', 'nir8', 'swir8', 'ndwi8', 'ndvi6', 'red6', 'swir6', 'dndvi', 'ndvi8_m', 'ndvi8_sd', 'red8_sd', 'tree_m', 'water_m', 'wet_m', 'crop', 'crop_m', 'dwater', 'shade', 'shade_m', 'slope', 'relief', 'tpi',
      'r_ndvi8', 'r_red8', 'r_nir8', 'r_swir8', 'r_ndvi6', 'r_red6', 'r_swir6', 'r_ndvi8_m', 'r_red8_m', 'r_swir8_m', 'ndvi8_L', 'r_z', 'snowcum', 'sun']   # r_ = minus the smooth level of remote fields, the same way D itself is defined

def summer(t, m):
    f = f'summer/{t}_{m}.npz'
    if not os.path.exists(f): return None
    z = np.load(f); a = {k: z[k].astype('f4') for k in 'rns'}; h = min(v.shape[0] for v in a.values()); w = min(v.shape[1] for v in a.values())
    if h < NP or w < NP: a = {k: np.pad(v, ((0, max(0, NP - v.shape[0])), (0, max(0, NP - v.shape[1]))), mode='edge') for k, v in a.items()}
    a = {k: v[:NP, :NP] for k, v in a.items()}; ok = (a['r'] > 0) & (a['n'] > 0); b = float(str(z['base']) or 0); dark = np.percentile(a['r'][ok][::7], 1) if ok.sum() > 5000 else 0
    off = 0 if b < 4 else (1000 if (not bool(z['off']) and b < 5 and dark > 1000) else 0)
    return {k: np.where(ok, np.clip((v - off) / 1e4, 0, 1.2), np.nan).astype('f4') for k, v in a.items()}

def dem_tile(t, epsg, tr10):
    f = f'tile/{t}_dem.npz'
    if os.path.exists(f): return np.load(f)['z'].astype('f4') / 10
    T = tile_transform(tr10); F = 2; n = NP * F; t2 = T * Affine.scale(1 / F); from pyproj import Transformer; tf = Transformer.from_crs(epsg, 4326, always_xy=True); g = np.linspace(0, 109800, 9); X, Y = np.meshgrid(tr10[2] + g, tr10[5] - g); lo, la = tf.transform(X.ravel(), Y.ravel()); Z = np.full((n, n), np.nan, 'f4'); miss = 0
    for c in {(math.floor(b), math.floor(a)) for a, b in zip(lo, la)}:
        p = f'dem/N{c[0]:02d}E{c[1]:03d}.tif'
        if not os.path.exists(p): miss += 1; continue
        with rasterio.open(p) as s, WarpedVRT(s, crs=f'EPSG:{epsg}', transform=t2, width=n, height=n, resampling=Resampling.bilinear, src_nodata=-9999, nodata=-9999, dtype='float32') as v: a = v.read(1); m = np.isnan(Z) & (a > -900); Z[m] = a[m]
    if np.isnan(Z).mean() > .02: return None
    Z = np.where(np.isnan(Z), np.nanmedian(Z), Z); np.savez_compressed(f, z=np.clip(Z * 10, -32000, 32000).astype('i2') if np.nanmax(Z) < 3200 else (Z * 10).astype('i4')); return Z.astype('f4')

def relief(t, epsg, tr10, az, el):
    Z = dem_tile(t, epsg, tr10)
    if Z is None: z0 = np.zeros((NP, NP), 'f4'); return z0 + 1, z0, z0, z0
    Z = ndi.gaussian_filter(Z, .7); gy, gx = np.gradient(Z, PX / 2); a, e = math.radians(az), math.radians(el); ill = (math.sin(e) - math.cos(e) * (math.sin(a) * gx - math.cos(a) * gy)) / (math.sin(e) * np.sqrt(1 + gx ** 2 + gy ** 2)); bl = lambda v: v.reshape(NP, 2, NP, 2).mean((1, 3)).astype('f4'); s = bl(np.clip(ill, 0, 3)); z = bl(Z)
    return s, bl(np.hypot(gx, gy)) * 100, ndi.maximum_filter(z, 9) - ndi.minimum_filter(z, 9), z - ndi.uniform_filter(z, 21)

def snowcum(t, me):
    """median snowfall (cm) accumulated from 1 December to the scene date, ERA5"""
    o = []
    for m in me:
        f = f"wx/{t}_{m['date'][:4]}.json"
        if not os.path.exists(f): continue
        d = json.load(open(f))['daily']
        if m['date'] in d['time']: o.append(sum(v or 0 for v in d['snowfall_sum'][:d['time'].index(m['date']) + 1]))
    return float(np.median(o)) if o else 40.

def features(t, cd='comp'):
    z = np.load(f'{cd}/{t}.npz'); epsg, tr = int(z['epsg']), z['tr']; lc = landcover(t, epsg, tr); a, b = summer(t, 8), summer(t, 6)
    if a is None and b is None: return None
    a = a or b; b = b or a; me = [m for m in json.loads(str(z['meta'])) if m['ok']]; el = float(np.median([m['sun'] for m in me])) if me else 25.; u = lambda v, w: ndi.uniform_filter(np.nan_to_num(v), w); nd = lambda q: (q['n'] - q['r']) / np.maximum(q['n'] + q['r'], .02)
    n8, n6 = nd(a), nd(b); m5 = u(n8, 5); sd = np.sqrt(np.maximum(u(n8 ** 2, 5) - m5 ** 2, 0)); r5 = u(a['r'], 5); rsd = np.sqrt(np.maximum(u(a['r'] ** 2, 5) - r5 ** 2, 0)); wat = lc['water'] > .3; dw = np.minimum(ndi.distance_transform_edt(~wat) * KM, 10) if wat.any() else np.full((NP, NP), 10.)
    M = masks(lc); rm = M['remote'] & np.isfinite(a['r']) & np.isfinite(b['r'])
    def rl(v):
        q = reference(np.nan_to_num(v), rm) if rm.sum() > 1500 else None
        return v - (np.nanmedian(v) if q is None else q[0])
    Zt = dem_tile(t, epsg, tr); zt = np.zeros((NP, NP), 'f4') if Zt is None else Zt.reshape(NP, 2, NP, 2).mean((1, 3)); r8m, s8m = u(a['r'], 5), u(a['s'], 5); sc = snowcum(t, me)
    sh, sl, rel, tpi = relief(t, epsg, tr, 163, el); X = dict(r_ndvi8=rl(n8), r_red8=rl(a['r']), r_nir8=rl(a['n']), r_swir8=rl(a['s']), r_ndvi6=rl(n6), r_red6=rl(b['r']), r_swir6=rl(b['s']), r_ndvi8_m=rl(m5), r_red8_m=rl(r8m), r_swir8_m=rl(s8m), ndvi8_L=u(n8, 15), r_z=np.clip(rl(zt), -300, 300), snowcum=np.full((NP, NP), sc), sun=np.full((NP, NP), el)); F = dict(X, ndvi8=n8, red8=a['r'], nir8=a['n'], swir8=a['s'], ndwi8=(a['n'] - a['s']) / np.maximum(a['n'] + a['s'], .02), ndvi6=n6, red6=b['r'], swir6=b['s'], dndvi=n8 - n6, ndvi8_m=m5, ndvi8_sd=sd, red8_sd=rsd, tree_m=u(lc['tree'], 5), water_m=u(lc['water'], 9), wet_m=u(lc['wet'], 5), crop=lc['crop'], crop_m=u(lc['crop'], 7), dwater=dw, shade=sh, shade_m=u(sh, 5), slope=sl, relief=rel, tpi=tpi)
    return np.stack([F[k].astype('f4') for k in FE])

def sample(tiles, cd='comp', per=2500, seed=1, budget=1e9, out='out/train.npz'):
    """remote open-field pixels only; D is relative to the smooth regional level"""
    rng = np.random.default_rng(seed); X, y, g = [], [], []; t0 = time.time(); cache = dict(np.load(out, allow_pickle=True)) if os.path.exists(out) else None; done = set()
    if cache is not None: X, y, g = [cache['X']], [cache['y']], [cache['g']]; done = set(cache['g'])
    for t in tiles:
        if t in done: continue
        z = np.load(f'{cd}/{t}.npz')
        if 'D' not in z.files: continue
        F = features(t, cd)
        if F is None: print('no summer', t); continue
        me = [m for m in json.loads(str(z['meta'])) if m['ok']]; D = np.where((z['D'] == -32768) | (z['cnt'] < min(3, len(me))), np.nan, z['D'].astype('f4') / 100); lc = landcover(t, int(z['epsg']), z['tr']); M = masks(lc); m = np.isfinite(D) & M['field'] & (M['dt'] >= 12) & (M['dv'] >= 3) & M['remote'] & np.isfinite(F[1])
        if m.sum() < 1500: continue
        i = rng.choice(np.flatnonzero(m.ravel()), min(per, int(m.sum())), replace=False); X.append(F.reshape(len(FE), -1)[:, i].T); y.append(np.clip(D.ravel()[i], -15, 60)); g.append(np.full(len(i), t))
        if time.time() - t0 > budget: break
    X, y, g = np.concatenate(X), np.concatenate(y), np.concatenate(g); np.savez_compressed(out, X=X, y=y, g=g); print('samples', X.shape, 'tiles', len(set(g)), 'sec', round(time.time() - t0)); return X, y, g

def predict(model, tiles, cd='comp', od='pred', budget=1e9):
    os.makedirs(od, exist_ok=True); t0 = time.time(); n = 0
    for t in tiles:
        f = f'{od}/{t}.npz'
        if os.path.exists(f): continue
        F = features(t, cd)
        if F is None: continue
        X = F.reshape(len(FE), -1).T; p = np.zeros(len(X), 'f4'); ok = np.isfinite(X[:, 1]); p[ok] = model.predict(X[ok]); np.savez_compressed(f, P=np.clip(np.round(p.reshape(NP, NP) * 100), -3000, 9000).astype('i2')); n += 1
        if time.time() - t0 > budget: break
    print('predicted', n, 'sec', round(time.time() - t0))
