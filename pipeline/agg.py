"""stage 4: per-tile rings -> one row per settlement, placebo table, long per-scene table with weather.
idx = 'Mr' (median) or 'Qr' (lower quartile), both after the AI subtraction; the per-scene tuples are (Q, M)."""
import pickle, glob, json, math, os
import numpy as np, pandas as pd
RK = ['0.3', '1', '2', '3', '5', '8']; IX = {'Q': 0, 'M': 1}

def load(files):
    R = {}
    for f in files: R.update(pickle.load(open(f, 'rb')))
    S, P, I = [], [], {}
    for t, v in R.items():
        if v[2] is None: continue
        S += [dict(r, ns=v[2]['ns']) for r in v[0]]; P += [dict(r, ns=v[2]['ns']) for r in v[1]]; I[t] = v[2]
    return S, P, I

def settlements(S, places='places.csv', heat=None):
    """best tile for every settlement: whole rings inside the tile first, then the number of clear scenes"""
    best = {}
    for r in S:
        if not np.isfinite(r.get('Mrc', np.nan)): continue
        q = min(r['edge'], 13) / 13 * math.sqrt(r['ns'])
        if r['osm'] not in best or q > best[r['osm']][0]: best[r['osm']] = (q, r)
    pl = pd.read_csv(places); d = pd.DataFrame([dict(b[1], q=b[0]) for b in best.values()]); d = d.merge(pl, on='osm'); d['pop'] = d['pop'].astype(float)
    d['own'] = d.groupby(['tile', 'lab'])['pop'].transform(lambda s: s.fillna(-1).max()); d['main'] = d['pop'].fillna(-1) == d['own']; d.loc[d.duplicated(['tile', 'lab', 'main']) & d.main, 'main'] = False
    return d.reset_index(drop=True)

class WX:
    """daily ERA5 weather of a tile: days since snowfall, wind that blew since then, thaw"""
    def __init__(s): s.c = {}
    def day(s, t, date, need=1.0):
        y = int(date[:4]); k = (t, y)
        if k not in s.c:
            f = f'wx/{t}_{y}.json'; s.c[k] = json.load(open(f))['daily'] if os.path.exists(f) else None
        d = s.c[k]
        if d is None or date not in d['time']: return None
        i = d['time'].index(date); sn = np.array([v or 0 for v in d['snowfall_sum']], float); L = [j for j in range(i, -1, -1) if sn[j] >= need]; j = L[0] if L else 0; n = i - j; a = max(j, i - 20); w = np.array([v or 0 for v in d['wind_speed_10m_max'][a:i + 1]], float); q = np.radians([v or 0 for v in d['wind_direction_10m_dominant'][a:i + 1]]); u, v = (-w * np.sin(q)).sum(), (-w * np.cos(q)).sum(); tm = [x for x in d['temperature_2m_max'][a:i + 1] if x is not None]
        return dict(dss=n, s3=float(sn[max(0, i - 2):i + 1].sum()), s14=float(sn[max(0, i - 13):i + 1].sum()), to=(math.degrees(math.atan2(u, v)) + 360) % 360, steady=float(math.hypot(u, v) / max(w.sum(), 1e-6)), wind=float(w.mean()), tmax=max(tm) if tm else np.nan)

def scenes(rows, I, wx, key='sc'):
    """one line per settlement and scene"""
    o = []
    for r in rows:
        L = r.get(key); inf = I[r['tile']]
        if not L: continue
        for i, v in enumerate(L):
            if v is None: continue
            w = wx.day(r['tile'], inf['dates'][i])
            o.append(dict(id=r.get('osm', f"{r['tile']}_{r.get('row')}_{r.get('col')}"), tile=r['tile'], i=i, date=inf['dates'][i], sun=inf['sun'][i], Q=v[0], M=v[1], **(w or {})))
    return pd.DataFrame(o)

def within(df, x, y, w=None):
    """slope of y on x inside every id (fixed effects), cluster-robust by tile"""
    d = df[[x, y, 'id', 'tile']].dropna(); d = d[d.groupby('id')[y].transform('size') >= 3]; dx = d[x] - d.groupby('id')[x].transform('mean'); dy = d[y] - d.groupby('id')[y].transform('mean'); sxx = (dx ** 2).sum(); b = (dx * dy).sum() / sxx; e = dy - b * dx; se = math.sqrt(sum(v ** 2 for v in (dx * e).groupby(d.tile).sum()) / sxx ** 2); return dict(slope=float(b), se=se, t=float(b / se), n=len(d), ids=int(d.id.nunique()), tiles=int(d.tile.nunique()))

def boot(v, f=np.median, n=2000, seed=1, g=None):
    """bootstrap 95 % interval; g = groups (tiles) resampled as blocks"""
    rng = np.random.default_rng(seed); v = np.asarray(v, float)
    if g is None: s = [f(v[rng.integers(0, len(v), len(v))]) for _ in range(n)]
    else:
        g = np.asarray(g); u, inv = np.unique(g, return_inverse=True); ix = [np.flatnonzero(inv == k) for k in range(len(u))]; s = [f(v[np.concatenate([ix[k] for k in rng.integers(0, len(u), len(u))])]) for _ in range(n)]
    return float(f(v)), float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))
