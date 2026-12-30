"""stage 6: every number that the site, the paper, the slides and the poster use -> facts.json (nothing is typed by hand later)"""
from stats1 import *
import ext, datetime
hav = ext.hav

def geo(p):
    """lat / lon of placebo points"""
    o = np.zeros((len(p), 2))
    for t, q in p.groupby('tile'):
        z = np.load(f'comp/{t}.npz'); tr = z['tr']; lo, la = Transformer.from_crs(int(z['epsg']), 4326, always_xy=True).transform(tr[2] + (q.col.values + .5) * PX, tr[5] - (q.row.values + .5) * PX); o[p.index.get_indexer(q.index)] = np.c_[la, lo]; z.close()
    p['lat'], p['lon'] = o[:, 0], o[:, 1]; return p

def local_err(d, p, ix, k=60, q=.95):
    """error of a place = 95 % quantile of |false signal| at the 60 nearest control points with a similar or smaller number of scenes"""
    v = p[ix + 'c'].values; ok = np.isfinite(v); P = p[ok]; v = np.abs(v[ok]); out = {}
    for name, X in (('d', d), ('p', P)):
        e = np.zeros(len(X)); ns = X.ns.values
        for i, (a, b) in enumerate(zip(X.lat.values, X.lon.values)):
            r = hav(a, b, P.lat.values, P.lon.values) + 60 * np.abs(np.log2(P.ns.values / ns[i]))        # far or differently observed points count as farther
            if name == 'p': r[i] = 1e9
            e[i] = np.quantile(v[np.argpartition(r, k)[:k]], q)
        out[name] = np.maximum(e, 1.0).round(2)
    d['err'] = out['d']; p['err'] = np.nan; p.loc[P.index, 'err'] = out['p']; return d, p

wint = lambda x: int(x[:4]) + (1 if int(x[5:7]) > 6 else 0)
def winters(d, I, ix):
    j = IX[ix[0]]; o = []
    for s, t in zip(d.sc, d.tile):
        a = collections.defaultdict(list)
        if isinstance(s, list):
            for x, dt in zip(s, I[t]['dates']):
                if x is not None: a[wint(dt)].append(x[j])
        o.append({y: (round(float(np.median(v)), 1), len(v)) for y, v in sorted(a.items())})
    d['w'] = o; return d
def footprint(d, ix):
    """outer radius (km) up to which the darkening stays above the error"""
    R = [1, 2, 3, 5, 8, 12]; o = []
    for _, r in d.iterrows():
        f = 0
        for k, b in zip(RK, R):
            v = r.get(ix + k, np.nan)
            if not np.isfinite(v): 
                if b == 1: f = max(f, 0); continue
                break
            if v > r.err: f = b
            else: break
        o.append(f)
    d['foot'] = o; return d

import collections
from core import PX, Transformer
F_IND = ['PM10_mean', 'PM2.5_mean', 'TSP_mean', 'SO2_mean', 'СИ', 'НП']
def kaz(d, ix):
    A = pd.read_csv('../research/ground/air_indicators_extended.csv', encoding='utf-8-sig', low_memory=False); A = A[~A.note.fillna('').str.contains('ИСКЛ')]; A['v'] = pd.to_numeric(A.value, errors='coerce'); W = A[A.period.isin(['month_11', 'month_12', 'month_01', 'month_02', 'month_03']) & A.v.notna()].copy(); W['win'] = W.year.astype(int) + W.period.isin(['month_11', 'month_12']).astype(int); W = W[W.win.between(2022, 2026)]; C = ext.posts().set_index('city'); T = W.groupby(['city', 'indicator']).v.agg(['mean', 'count']).reset_index(); m = d[d.main | (d['pop'] > 5000)]; R = {}
    for c in T.city.unique():
        if c not in C.index: continue
        k = hav(m.lat.values, m.lon.values, C.lat[c], C.lon[c]); own = (m.ru.str.replace('Екибастуз', 'Экибастуз').values == c.split(' (')[0].replace('Екибастуз', 'Экибастуз')) & (k < 12); i = int(np.argmin(np.where(own if own.any() else k < 6, -m['pop'].fillna(0).values, 1e9)))  # the settlement with the same name, otherwise the largest one nearby
        if (own[i] or k[i] < 6) and np.isfinite(m[ix + 'c'].iloc[i]): 
            r = m.iloc[i]; o = R.setdefault(int(r.osm), dict(ru=r.ru, kk=r.kk, en=r.en, pop=r['pop'], v=r[ix + 'c'], ns=int(r.ns)))
            for _, q in T[(T.city == c) & (T['count'] >= 6)].iterrows(): o.setdefault(q.indicator, float(q['mean']))
    K = pd.DataFrame(R.values()); o = {}
    for a in F_IND:
        if a not in K: continue
        q = K[['v', a, 'pop']].dropna()
        if len(q) >= 8: r = st.spearmanr(q.v, q[a]); o[a] = dict(n=len(q), rho=round(float(r[0]), 2), p=round(float(r[1]), 4))
    return K, o

# ---- extra tests -------------------------------------------------------------------------------------------------
KAR = (49.91675, 73.23784, 'MGRS-43UCR')                                     # Karaganda CHP-3
# published dust load by distance north-east of the station, mg/m2 per day (Adilbayeva, Talovskaya et al. 2023, doi 10.24057/2071-9388-2023-2829)
KARD = [(0.5, 1035), (0.7, 1203), (1.6, 294), (2.2, 191), (3.2, 142), (4.5, 117)]
def point_profile(la, lo, t, pd_='pred', cd='comp', rings=((0.4, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 7), (7, 10), (10, 13)), sector=None):
    """median and spread of darkening in rings around a point source (open fields only)"""
    from core import landcover, masks, tile_transform, NP, KM
    z = np.load(f'{cd}/{t}.npz'); ep = int(z['epsg']); tr = z['tr']; D = np.where(z['D'] == -32768, np.nan, z['D'].astype('f4') / 100); f = f'{pd_}/{t}.npz'
    if pd_ and os.path.exists(f): D = D - np.load(f)['P'].astype('f4') / 100
    M = masks(landcover(t, ep, tr)); D = D - np.nanmedian(D[M['remote']]); x, y = Transformer.from_crs(4326, ep, always_xy=True).transform(lo, la); c, r = (x - tr[2]) / PX, (tr[5] - y) / PX; yy, xx = np.mgrid[0:NP, 0:NP]; dx, dy = xx + .5 - c, r - yy - .5; dist = np.hypot(dx, dy) * KM; az = (np.degrees(np.arctan2(dx, dy)) + 360) % 360; ok = np.isfinite(D)
    if sector: ok &= np.abs((az - sector[0] + 180) % 360 - 180) <= sector[1]
    o = []
    for a, b in rings:
        v = D[ok & (dist >= a) & (dist < b)]; o.append(dict(r=[a, b], n=len(v), med=round(float(np.median(v)), 1) if len(v) >= 5 else None, q25=round(float(np.percentile(v, 25)), 1) if len(v) >= 5 else None, q75=round(float(np.percentile(v, 75)), 1) if len(v) >= 5 else None))
    return o

def heat_test(d, ix, lo=1000):
    """coal against gas at the same size: rank test inside population classes and a regression with log population"""
    q = d[d.main & (d['pop'] >= lo) & d.heat.isin(['coal', 'gas'])].dropna(subset=[ix + 'c']).copy(); q['b'] = pd.cut(q['pop'], [lo - 1, 3000, 10000, 50000, 1e9], labels=['1-3', '3-10', '10-50', '>50']); o = dict(by=[])
    for b, g in q.groupby('b', observed=True):
        a, c = g[g.heat == 'coal'][ix + 'c'], g[g.heat == 'gas'][ix + 'c']
        if min(len(a), len(c)) >= 5: o['by'].append(dict(b=str(b), coal=round(float(a.median()), 2), gas=round(float(c.median()), 2), nc=len(a), ng=len(c), p=round(float(st.mannwhitneyu(a, c).pvalue), 4)))
    y = np.arcsinh(q[ix + 'c'].values / 2); X = np.c_[np.ones(len(q)), np.log10(q['pop'].values), (q.heat == 'coal').astype(float)]; b, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ b; XX = np.linalg.inv(X.T @ X); g = q.tile.values; S = np.zeros((3, 3))
    for t in np.unique(g): v = X[g == t].T @ e[g == t]; S += np.outer(v, v)
    V = XX @ S @ XX; o['reg'] = dict(n=len(q), tiles=len(np.unique(g)), logpop=round(float(b[1]), 3), t_logpop=round(float(b[1] / V[1, 1] ** .5), 2), coal=round(float(b[2]), 3), t_coal=round(float(b[2] / V[2, 2] ** .5), 2)); return o

def region_test(d, ix, lo=300, hi=10000):
    """dose test: household coal of a region (thousand tonnes per 1000 km2 of measured land is not known, so tonnes per household) against its villages"""
    F = ext.rd('household_fuel_by_region_2022.csv'); q = d[d.main & (d['pop'] >= lo) & (d['pop'] < hi)].dropna(subset=[ix + 'c']); g = q.groupby('reg_ru')[ix + 'c'].agg(['median', 'mean', 'count']).reset_index(); g['det'] = [float(q[q.reg_ru == r].ok.mean()) for r in g.reg_ru]; key = lambda s: str(s).replace(' область', '').replace('область ', '').replace('г. ', '').strip().lower(); g['k'] = g.reg_ru.map(key); F['k'] = F.region_ru.map(key); m = g.merge(F, on='k', how='left'); return m

def oldnew(new, old, ix):
    """winters 2017-2021 against 2022-2026 in the 19 tiles that have both"""
    a = old[old.main][['osm', ix + 'c', 'ns']].rename(columns={ix + 'c': 'o', 'ns': 'ns_o'}); m = new[new.main][['osm', 'ru', 'kk', 'en', 'pop', 'tile', ix + 'c', 'ns', 'err', 'iso']].rename(columns={ix + 'c': 'n', 'ns': 'ns_n'}).merge(a, on='osm').dropna(subset=['o', 'n']); r = st.spearmanr(m.o, m.n); return m, dict(n=len(m), rho=round(float(r[0]), 3), med_o=round(float(m.o.median()), 2), med_n=round(float(m.n.median()), 2))

def blind(d, ix, far=15, lo=3000, mins=5):
    """dark snow and no official air post nearby"""
    q = d[d.main & (d['pop'] >= lo) & (d.pk > far) & d.ok & (d.ns >= mins)].sort_values(ix + 'c', ascending=False); a = d[d.main & (d.pk > far) & d.ok]; return q, dict(n=len(q), people=int(q['pop'].sum()), n_all=len(a), people_all=int(a['pop'].fillna(0).sum()), far=far, lo=lo, mins=mins, few=int((d.main & (d['pop'] >= lo) & (d.pk > far) & d.ok & (d.ns < mins)).sum()), sens={str(f): [int(len(z)), int(z['pop'].sum())] for f in (10, 20) for z in [d[d.main & (d['pop'] >= lo) & (d.pk > f) & d.ok & (d.ns >= mins)]]})

MINS = 3
def two_errors(d, p, ix):
    """double rule: a trace is found only if the snow is darker than clean snow (raw index above its error) AND nature does not explain it (index after the AI above its own error); at least three clear scenes are needed"""
    d, p = local_err(d, p, 'M'); d['errM'], p['errM'] = d.err, p.err; d, p = local_err(d, p, ix)
    for q in (d, p): q['okM'] = q.Mc > q.errM; q['okA'] = q[ix + 'c'] > q.err; q['ok'] = q.okM & q.okA & (q.ns >= MINS)
    return d, p
def ghosts(p, ix):
    """abandoned villages: the same kind of place, nobody burns anything"""
    import ghost; G = ghost.measure(ghost.table())[1]; g, _ = two_errors(G.copy(), p.copy(), ix); e = g[g.ns >= MINS]; m, a = boot(g.Mc, n=2000), boot(g[ix + 'c'], n=2000); return g, dict(n=len(g), raw=[round(v, 2) for v in m], ai=[round(v, 2) for v in a], fp_raw=round(100 * float(e.okM.mean()), 1), fp_ai=round(100 * float(e.okA.mean()), 1), fp=round(100 * float(e.ok.mean()), 1), k=int(e.ok.sum()), n3=len(e))
def false_share(d, p, fp2):
    """expected share of false marks among the detected places of each size: two estimates, by the empty steppe and by the abandoned villages (fp2)"""
    fp = float(p[p.ns >= MINS].dropna(subset=['Mc']).ok.mean()); o = []
    for lo, hi, l in ((0, 500, 'до 500'), (500, 2000, '500–2000'), (2000, 10000, '2–10 тыс.'), (10000, 50000, '10–50 тыс.'), (50000, 1e9, 'от 50 тыс.')):
        m = d[d.main & (d['pop'] >= lo) & (d['pop'] < hi)]; t = m[m.ns >= MINS]; k = float(t.ok.mean()); o.append(dict(g=l, n=len(m), tested=len(t), det=int(m.ok.sum()), share=round(100 * k, 1), false=round(min(1., fp / k), 2), false2=round(min(1., fp2 / k), 2)))
    return o

def heat_ctrl(d, p, G, ix):
    """the same coal/gas contrast where nobody burns anything: control points and abandoned villages; then the difference of differences"""
    from scipy.spatial import cKDTree
    xy = lambda a: np.c_[a.lat.values * 111.2, a.lon.values * 111.2 * math.cos(math.radians(48))]; T = cKDTree(xy(d)); o = {}
    def typ(Q): g = [ext.GAS.get(s) for s in d.iso.values[T.query(xy(Q))[1]]]; return np.array(['' if v is None else 'coal' if v < 10 else 'gas' if v > 90 else 'mixed' for v in g])
    for n, Q in (('placebo', p), ('ghost', G)):
        k = typ(Q); a, c = Q[ix + 'c'][k == 'coal'].dropna(), Q[ix + 'c'][k == 'gas'].dropna(); o[n] = dict(coal=round(float(a.median()), 2), gas=round(float(c.median()), 2), nc=len(a), ng=len(c), p=round(float(st.mannwhitneyu(a, c).pvalue), 4))
    q = d[d.main & (d['pop'] >= 1000) & d.heat.isin(['coal', 'gas'])].dropna(subset=[ix + 'c']); g = G.assign(heat=typ(G)); g = g[g.heat.isin(['coal', 'gas'])]; L = np.r_[np.ones(len(q)), np.zeros(len(g))]; C = np.r_[(q.heat == 'coal').astype(float), (g.heat == 'coal').astype(float)]; lp = np.r_[np.log10(q['pop']) - 3, np.zeros(len(g))]; y = np.arcsinh(np.r_[q[ix + 'c'], g[ix + 'c']] / 2); X = np.c_[np.ones(len(y)), L, lp, C, C * L]; tl = np.r_[q.tile.values, g.tile.values]; b, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ b; XX = np.linalg.inv(X.T @ X); S = np.zeros((5, 5))
    for t in np.unique(tl): v = X[tl == t].T @ e[tl == t]; S += np.outer(v, v)
    V = XX @ S @ XX; o['did'] = dict(b=round(float(b[4]), 3), t=round(float(b[4] / V[4, 4] ** .5), 2), n=len(y)); return o
