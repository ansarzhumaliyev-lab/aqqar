"""control by abandoned villages. Rules fixed before looking at the result:
place type hamlet/village/town/isolated_dwelling/yes, not flooded, at most 10 residents left; no built cluster >= 0.05 km2 within 4 km and no living settlement within 5 km;
index = median of open-field pixels within 3 km minus the median of remote fields of the tile, exactly as for the random control points."""
import json, math, glob, os, time
import numpy as np, pandas as pd
from rings2 import *

def table():
    E = json.load(open('../geo/osm/ghost.json', encoding='utf-8'))['elements']; o = []
    for e in E:
        g = e['tags']; c = e if 'lat' in e else e.get('center', {}); v = g.get('abandoned:place') or g.get('was:place') or g.get('disused:place') or g.get('historic:place') or g.get('place') or ''; n = g.get('name:ru') or g.get('name') or g.get('was:name') or g.get('old_name') or ''; pop = g.get('population')
        try: pop = float(pop) if pop is not None else 0.
        except ValueError: pop = 0.
        if c.get('lat') is None or v not in ('hamlet', 'village', 'town', 'isolated_dwelling', 'yes') or 'затоп' in n.lower() or pop > 10: continue
        o.append(dict(id=e['type'][0] + str(e['id']), num=int(e['id']), kind=v, ru=n, lat=c['lat'], lon=c['lon'], pop=pop))
    return pd.DataFrame(o).drop_duplicates(['lat', 'lon']).reset_index(drop=True)

def measure(G, cd='comp', pd_='pred', near=4., live=5., rad=3., alive=False):
    """alive=True: the same disc around living villages (distance to the nearest OTHER settlement)"""
    pl = pd.read_csv('places.csv'); pl = pl[~(pl['pop'] <= 10)] if alive else pl[~pl.osm.isin(G.num) & ~(pl['pop'] <= 10)]; R = 6371.; out = []
    dl = lambda la, lo: float((lambda v: np.sort(v)[1] if alive else np.min(v))(np.hypot((pl.lat.values - la) * math.pi / 180 * R, (pl.lon.values - lo) * math.pi / 180 * R * math.cos(math.radians(la))))); G = G.assign(dl=[dl(a, b) for a, b in zip(G.lat, G.lon)])
    for f in sorted(glob.glob(cd + '/MGRS-*.npz')):
        if 'tmp' in f: continue
        z = np.load(f)
        if 'D' not in z.files: continue
        t = os.path.basename(f)[:-4]; tr = tile_transform(z['tr']); x, y = Transformer.from_crs(4326, int(z['epsg']), always_xy=True).transform(G.lon.values, G.lat.values); c, r = (x - tr.c) / PX, (tr.f - y) / PX; ins = np.flatnonzero((c > 20) & (c < NP - 20) & (r > 20) & (r < NP - 20))
        if not len(ins): continue
        lc = landcover(t, int(z['epsg']), z['tr']); M = masks(lc); D = f2(z['D']); ns = sum(m['ok'] for m in json.loads(str(z['meta']))); D[z['cnt'] < min(3, ns)] = np.nan; p = f'{pd_}/{t}.npz'; P = np.load(p)['P'].astype('f4') / 100 if os.path.exists(p) else np.zeros((NP, NP), 'f4'); fin = np.isfinite(D); rem = M['remote'] & fin
        if rem.sum() < 1500: continue
        RR = D - P; b25, b50 = q25m(D[rem]); r25, r50 = q25m(RR[rem]); cl = np.isin(M['lab'], np.where(M['area'] >= .05)[0]); dist = ndi.distance_transform_edt(~cl) * KM if cl.any() else np.full((NP, NP), 99.)
        for i in ins:
            a, b = int(r[i]), int(c[i]); w = int(12 / KM) + 2; s = np.s_[max(0, a - w):a + w, max(0, b - w):b + w]; yy, xx = np.mgrid[s[0], s[1]]; yy, xx = yy[:fin[s].shape[0], :fin[s].shape[1]], xx[:fin[s].shape[0], :fin[s].shape[1]]; dd = np.hypot(yy + .5 - r[i], xx + .5 - c[i]) * KM; m = fin[s] & (dd < rad); q = int(m.sum()); rg = {}
            for lo, hi in RG[:6]:
                k = fin[s] & (dd >= lo) & (dd < hi); rg[f'Mr{lo}'] = float(np.median(RR[s][k]) - r50) if k.sum() >= MINPX else np.nan; rg[f'M{lo}'] = float(np.median(D[s][k]) - b50) if k.sum() >= MINPX else np.nan
            if q < MINPX: continue
            u, v = q25m(D[s][m]); e, g = q25m(RR[s][m]); out.append(dict(id=G.id[i], ru=G.ru[i], kind=G.kind[i], lat=G.lat[i], lon=G.lon[i], dl=G.dl[i], tile=t, edge=min(a, b, NP - a, NP - b) * KM, clear=float(dist[a, b]), ns=ns, n=q, Mc=v - b50, Qc=u - b25, Mrc=g - r50, Qrc=e - r25, **rg))
    o = pd.DataFrame(out); o['w'] = o.ns.clip(upper=8) * 10 + o.edge.clip(upper=20); o = o.sort_values('w', ascending=False).drop_duplicates('id'); return o, o[(alive | (o.clear >= near)) & (o.dl >= live)].reset_index(drop=True)
