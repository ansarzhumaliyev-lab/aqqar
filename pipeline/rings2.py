"""stage 3: snow darkening around every settlement and around placebo points.
For each ring: n, median M and lower-envelope quantile Q (25 %) of D, minus the same statistic of remote open fields of the same tile.
_r = after subtracting the AI prediction of natural darkness (pred/<tile>.npz). Per-scene values are kept for the time / wind tests.
run(tiles, compdir, predir) is called from the persistent worker."""
import os, json, math, time
import numpy as np, pandas as pd
from scipy import ndimage as ndi
from core import *
RG = [(0.3, 1), (1, 2), (2, 3), (3, 5), (5, 8), (8, 12), (12, 16), (16, 20)]; MINPX = 15
f2 = lambda a: np.where(a == -32768, np.nan, a.astype('f4') / 100)
def q25m(v): p = np.percentile(v, [25, 50]); return float(p[0]), float(p[1])

def tile_run(t, pl, cd, pd_, rng, nplacebo=14):
    z = np.load(f'{cd}/{t}.npz')
    if 'D' not in z.files: return [], [], None
    D, Dn, cnt = f2(z['D']), f2(z['Dn']), z['cnt']; stk = f2(z['stack']); epsg = int(z['epsg']); tr = tile_transform(z['tr']); meta = [m for m in json.loads(str(z['meta'])) if m['ok']]; ns = len(meta)
    lc = landcover(t, epsg, z['tr']); M = masks(lc); lab, area = M['lab'], M['area']; D[cnt < min(3, ns)] = np.nan; fin = np.isfinite(D); p = f'{pd_}/{t}.npz'; P = np.load(p)['P'].astype('f4') / 100 if pd_ and os.path.exists(p) else None
    R = D - P if P is not None else D; rem = M['remote'] & fin
    if rem.sum() < 1500: return [], [], None
    b25, b50 = q25m(D[rem]); r25, r50 = q25m(R[rem]); Pz = 0 if P is None else np.nan_to_num(P)
    sb = []                                                              # per-scene background
    for i in range(ns):
        v = (stk[i] - Pz)[rem]; v = v[np.isfinite(v)]; sb.append(q25m(v) if len(v) > 800 else (np.nan, np.nan))
    def ring(s, m, rec, k):
        q = int(m.sum()); rec[f'n{k}'] = q
        if q < MINPX: return
        a, b = q25m(D[s][m]); c, d = q25m(R[s][m]); rec[f'M{k}'] = round(b - b50, 2); rec[f'Q{k}'] = round(a - b25, 2); rec[f'Mr{k}'] = round(d - r50, 2); rec[f'Qr{k}'] = round(c - r25, 2); rec[f'N{k}'] = round(float(np.nanmedian(Dn[s][m])), 2)
    def scenes(s, m, need=MINPX):
        o = []
        for i in range(ns):
            v = (stk[i][s] - (Pz[s] if P is not None else 0))[m]; v = v[np.isfinite(v)]
            if len(v) < need or not np.isfinite(sb[i][0]): o.append(None); continue
            a, b = q25m(v); o.append((round(a - sb[i][0], 2), round(b - sb[i][1], 2)))
        return o
    cl = np.isin(lab, np.where(area >= 0.05)[0]); out = []; pb = []; info = dict(tile=t, ns=ns, rem=int(rem.sum()), dates=[m['date'] for m in meta], ref=[m['ref'] for m in meta], sun=[m['sun'] for m in meta], b25=b25, b50=b50, sb=sb)
    if cl.any():
        dist, (iy, ix) = ndi.distance_transform_edt(~cl, return_indices=True); dist = (dist * KM).astype('f4'); near = lab[iy, ix]; x, y = Transformer.from_crs(4326, epsg, always_xy=True).transform(pl.lon.values, pl.lat.values); c = (x - tr.c) / PX; r = (tr.f - y) / PX; ins = (c >= 2) & (c < NP - 2) & (r >= 2) & (r < NP - 2); done = {}
        com = ndi.center_of_mass(cl, lab, np.arange(len(area)))
        for i in np.flatnonzero(ins):
            ci, ri = int(c[i]), int(r[i])
            if dist[ri, ci] > 1.0: continue
            L = int(near[ri, ci]); edge = min(ri, ci, NP - 1 - ri, NP - 1 - ci) * KM
            if L not in done:
                big = area[L] >= 12; w = int(((21 if big else 13) + math.sqrt(area[L]) * .9) / KM) + 2; s = np.s_[max(0, ri - w):min(NP, ri + w), max(0, ci - w):min(NP, ci + w)]; own = (near[s] == L) & fin[s]; ds = dist[s]; rec = {}
                for a, b in RG[:8 if big else 6]: ring(s, own & (ds >= a) & (ds < b), rec, a)
                core = own & (ds >= .3) & (ds < 3); ring(s, core, rec, 'c'); far = fin[s] & (ds >= 8) & (ds < 13); ring(s, far, rec, 'f')
                if core.sum() >= MINPX:
                    rec['sc'] = scenes(s, core); rec['sf'] = scenes(s, far, 60) if far.sum() >= 60 else None
                    if area[L] >= .6:
                        yy, xx = np.mgrid[s[0], s[1]]; an = (np.degrees(np.arctan2(xx - com[L][1], com[L][0] - yy)) + 360) % 360; sec = ((an + 22.5) // 45).astype(int) % 8; zone = own & (ds >= .5) & (ds < (8 if big else 5)); rec['sec'] = [scenes(s, zone & (sec == q), 25) if (zone & (sec == q)).sum() >= 25 else None for q in range(8)]
                done[L] = rec
            out.append(dict(osm=int(pl.osm[i]), tile=t, edge=round(edge, 1), lab=L, area=round(float(area[L]), 2), dtown=round(float(M['dt'][ri, ci]), 1), **done[L]))
        fr = np.argwhere((dist >= 9) & M['field'] & fin); fr = fr[(fr.min(1) > 45) & (fr.max(1) < NP - 45)] if len(fr) else fr
        for ri, ci in (fr[rng.choice(len(fr), min(nplacebo, len(fr)), replace=False)] if len(fr) else []):
            w = int(13 / KM); s = np.s_[max(0, ri - w):min(NP, ri + w), max(0, ci - w):min(NP, ci + w)]; yy, xx = np.mgrid[s[0], s[1]]; d = np.hypot(yy - ri, xx - ci) * KM; ok = fin[s] & (dist[s] > 4); rec = dict(tile=t, row=int(ri), col=int(ci), clear=round(float(dist[ri, ci]), 1))
            for a, b in RG[:6]: ring(s, ok & (d >= a) & (d < b), rec, a)
            core = ok & (d < 3); ring(s, core, rec, 'c'); far = ok & (d >= 8) & (d < 13); ring(s, far, rec, 'f')
            if core.sum() >= MINPX: rec['sc'] = scenes(s, core); rec['sf'] = scenes(s, far, 60) if far.sum() >= 60 else None
            pb.append(rec)
    return out, pb, info

def run(tiles, cd='comp', pd_='pred', out='out/rings2.pkl', seed=5, budget=1e9):
    import pickle
    pl = pd.read_csv('places.csv'); t0 = time.time(); res = pickle.load(open(out, 'rb')) if os.path.exists(out) else {}
    for j, t in enumerate(tiles):
        sig = os.path.getmtime(f'{cd}/{t}.npz') + (os.path.getmtime(f'{pd_}/{t}.npz') if pd_ and os.path.exists(f'{pd_}/{t}.npz') else 0)
        if t in res and res[t][3] == sig: continue
        a, b, c = tile_run(t, pl, cd, pd_, np.random.default_rng(seed + sum(map(ord, t)))); res[t] = (a, b, c, sig)
        if time.time() - t0 > budget: break
    pickle.dump(res, open(out, 'wb')); print('tiles', len(res), 'settlement rows', sum(len(v[0]) for v in res.values()), 'placebo', sum(len(v[1]) for v in res.values()), 'sec', round(time.time() - t0)); return res
