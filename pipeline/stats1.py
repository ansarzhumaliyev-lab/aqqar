"""stage 5: noise, index choice and tests of the six predictions. Every function returns a plain dict that goes to facts.json"""
from agg import *
from scipy import stats as st
GR = [(0, 500, '<500'), (500, 2000, '500-2 тыс.'), (2000, 10000, '2-10 тыс.'), (10000, 50000, '10-50 тыс.'), (50000, 200000, '50-200 тыс.'), (200000, 1e9, '>200 тыс.')]
rsd = lambda v: float(1.4826 * np.median(np.abs(np.asarray(v) - np.median(v))))
nb = lambda n: 0 if n <= 1 else 1 if n == 2 else 2 if n <= 4 else 3 if n <= 7 else 4        # scene-count classes
NBL = ['1', '2', '3-4', '5-7', '8-10']

def noise(p, ix):
    """false signal of the method on empty steppe, by number of clear scenes"""
    v = p[ix + 'c'].dropna(); o = dict(n=len(v), tiles=int(p.loc[v.index, 'tile'].nunique()), med=round(float(v.median()), 2), sd=round(float(v.std()), 2), rsd=round(rsd(v), 2), p95=round(float(v.quantile(.95)), 2), p99=round(float(v.quantile(.99)), 2), by={})
    k = p.loc[v.index, 'ns'].map(nb)
    for i, l in enumerate(NBL):
        q = v[k == i]
        if len(q) >= 20: o['by'][l] = dict(n=len(q), sd=round(float(q.std()), 2), p95=round(float(q.quantile(.95)), 2))
    return o

def halves(d, ix):
    """split-half reliability: the same place measured by odd and even scenes"""
    j = IX[ix[0]]; a, b = [], []
    for s in d.sc:
        if not isinstance(s, list): continue
        v = [x[j] for x in s if x is not None]
        if len(v) >= 6: a.append(np.median(v[::2])); b.append(np.median(v[1::2]))
    r = st.spearmanr(a, b); return dict(n=len(a), rho=round(float(r[0]), 3), full=round(float(2 * r[0] / (1 + r[0])), 3), mad=round(float(np.median(np.abs(np.array(a) - np.array(b)))), 2))

def choose(d, p):
    """signal to noise for the four candidate indices"""
    o = {}
    for ix in ('M', 'Q', 'Mr', 'Qr'):
        nz = noise(p, ix); t = d[d.main & (d['pop'] >= 10000)][ix + 'c'].dropna(); v = d[d.main & (d['pop'] < 2000)][ix + 'c'].dropna(); q = d[d.main & d['pop'].notna()]
        o[ix] = dict(sd=nz['sd'], rsd=nz['rsd'], p95=nz['p95'], town=round(float(t.median()), 2), village=round(float(v.median()), 2), snr=round(float(t.median() / nz['sd']), 2), over=round(float((t > nz['p95']).mean()), 3), rho_pop=round(float(st.spearmanr(np.log10(q['pop'].clip(lower=10)), q[ix + 'c'], nan_policy='omit')[0]), 3))
    return o

def bypop(d, p, ix, thr):
    o = []
    for a, b, l in GR:
        q = d[d.main & (d['pop'] >= a) & (d['pop'] < b)].dropna(subset=[ix + 'c'])
        if len(q) >= 5: m = boot(q[ix + 'c'], n=800); o.append(dict(g=l, n=len(q), med=round(m[0], 2), lo=round(m[1], 2), hi=round(m[2], 2), q25=round(float(q[ix + 'c'].quantile(.25)), 2), q75=round(float(q[ix + 'c'].quantile(.75)), 2), det=round(float((q[ix + 'c'] > q.ns.map(thr)).mean()), 3)))
    v = p[ix + 'c'].dropna(); q = d[d.main & (d['pop'] > 0)].dropna(subset=[ix + 'c']); r = st.spearmanr(q['pop'], q[ix + 'c']); return dict(groups=o, placebo=round(float(v.median()), 2), fp=round(float((v > p.loc[v.index, 'ns'].map(thr)).mean()), 3), rho=round(float(r[0]), 3), p=float(r[1]), n=len(q))

def curve(q, ix, nr=5):
    """medians by ring up to 8 km for one and the same set of places: only those where all rings are measured; paired test of the first ring against the last"""
    c = [ix + k for k in RK[:nr]]; n0 = len(q); q = q.dropna(subset=c); a, b = q[c[0]], q[c[-1]]; L = [[round(v, 2) for v in boot(q[k], n=500)] + [len(q)] for k in c]
    return dict(n=len(q), of=n0, rings=L, down=int((a > b).sum()), p=float(st.wilcoxon(a, b).pvalue))
def decay(d, p, ix):
    G = (('big', d[d.main & (d['pop'] >= 50000)]), ('town', d[d.main & (d['pop'] >= 5000) & (d['pop'] < 50000)]), ('village', d[d.main & (d['pop'] >= 500) & (d['pop'] < 5000)]), ('small', d[d.main & (d['pop'] < 500)]), ('placebo', p))
    return {l: curve(q, ix) for l, q in G}

def age(S, P, I, d, ix, cap=15):
    """prediction 3: the same place gets darker the longer there was no snowfall"""
    wx = WX(); ch = {(r.osm, r.tile): r['pop'] for _, r in d[d.main].iterrows()}; L = scenes([r for r in S if (r['osm'], r['tile']) in ch], I, wx); L['pop'] = [ch[(a, b)] for a, b in zip(L.id, L.tile)]; Z = scenes(P, I, wx); y = ix[0]; o = {}
    for l, q in (('towns', L[L['pop'] >= 5000]), ('villages', L[(L['pop'] < 5000)]), ('placebo', Z)):
        q = q.dropna(subset=['dss']).copy(); q['x'] = q.dss.clip(upper=cap); w = within(q, 'x', y); g = q.groupby('id')[y].transform('size') >= 3; q = q[g]; q['dy'] = q[y] - q.groupby('id')[y].transform('mean'); bins = [(0, 1), (2, 4), (5, 8), (9, 14), (15, 99)]; w['bins'] = [[f'{a}-{b}' if b < 99 else '15+', round(float(q[(q.dss >= a) & (q.dss <= b)].dy.mean()), 2), int(((q.dss >= a) & (q.dss <= b)).sum())] for a, b in bins]; o[l] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in w.items()}
    return o, L, Z

def wind(d, I, ix, minpop=2000, steady=.5):
    """prediction 4: downwind sector minus upwind sector; sector means over scenes are removed first, so static objects cancel"""
    wx = WX(); j = IX[ix[0]]; A, G = [], []; raw = []
    for _, r in d[d.main & (d['pop'] >= minpop)].iterrows():
        if not isinstance(r.get('sec'), list): continue
        inf = I[r.tile]; ns = len(inf['dates']); V = np.full((8, ns), np.nan)
        for q in range(8):
            if r.sec[q]:
                for i, v in enumerate(r.sec[q]): V[q, i] = np.nan if v is None else v[j]
        W = [wx.day(r.tile, x) for x in inf['dates']]; E = V - np.nanmean(V, 1, keepdims=True) if ns >= 3 else V * np.nan
        for i, w in enumerate(W):
            if not w or w['steady'] < steady or w['dss'] < 1: continue
            k = int(round(w['to'] / 45)) % 8; rel = [(q - k) % 8 for q in range(8)]; a, b = np.full(8, np.nan), np.full(8, np.nan)
            for q in range(8): a[rel[q]] = V[q, i]; b[rel[q]] = E[q, i]
            raw.append(a); A.append(b); G.append(r.tile)
    A, raw, G = np.array(A), np.array(raw), np.array(G); f = lambda X: np.nanmean(X[:, [7, 0, 1]], 1) - np.nanmean(X[:, [3, 4, 5]], 1); o = dict(cases=len(A))
    for l, X in (('demeaned', A), ('raw', raw)): v = f(X); k = np.isfinite(v); m = boot(v[k], np.mean, 800, g=G[k]); o[l] = dict(n=int(k.sum()), diff=round(m[0], 2), lo=round(m[1], 2), hi=round(m[2], 2), share=round(float((v[k] > 0).mean()), 3), rel=[round(float(x), 2) for x in np.nanmean(X, 0)])
    return o

def sun(d, I, ix, cut=20.):
    """limit check: only scenes with the sun higher than 20 degrees"""
    j = IX[ix[0]]; a, b = [], []
    for _, r in d[d.main].iterrows():
        if not isinstance(r.sc, list): continue
        s = I[r.tile]['sun']; v = [(x[j], s[i]) for i, x in enumerate(r.sc) if x is not None]; h = [x for x, q in v if q >= cut]
        if len(h) >= 3 and len(v) > len(h): a.append(np.median([x for x, _ in v])); b.append(np.median(h))
    a, b = np.array(a), np.array(b); return dict(n=len(a), rho=round(float(st.spearmanr(a, b)[0]), 3), shift=round(float(np.median(b - a)), 2), mad=round(float(np.median(np.abs(b - a))), 2))
