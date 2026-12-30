"""independent check: printed map of suspended matter in snow melt water, Temirtau, winter 2018/19 (about 300 samples) against Sentinel-2 darkening of the same winter
Scenes: every one that meets the rules of the national map (1 Jan - 20 March 2019, sun >= 17, cloud < 12 %). Field pixels: the same rules as for Karaganda (20 m).
Main setting fixed before the first run: circle of 250 m around a sample point, at least 20 % of it open snow, at least 3 scenes, median over scenes, Spearman rank correlation."""
import sys; sys.stdout.reconfigure(encoding='utf-8')
from facts import *
from core import *
from scipy.stats import spearmanr, rankdata
def lc_box(epsg, box, W, H):
    T = Affine(20, 0, box[0], 0, -20, box[3]); lo, la = Transformer.from_crs(epsg, 4326, always_xy=True).transform([box[0], box[2], box[0], box[2]], [box[1], box[1], box[3], box[3]]); full = np.zeros((H * 2, W * 2), 'u1')
    for c in {(math.floor(b / 3) * 3, math.floor(a / 3) * 3) for a, b in zip(lo, la)}:
        with rasterio.open(f'wc/N{c[0]:02d}E{c[1]:03d}.tif') as s, WarpedVRT(s, crs=f'EPSG:{epsg}', transform=T * Affine.scale(.5), width=W * 2, height=H * 2, resampling=Resampling.nearest, nodata=0) as v: a = v.read(1); full = np.where(full == 0, a, full)
    f = lambda m: m.reshape(H, 2, W, 2).mean((1, 3)); return dict(open=f((full == 30) | (full == 40) | (full == 60)), built=f(full == 50), tree=f((full == 10) | (full == 20)), water=f(full == 80))
def stack():
    L = json.load(open('scan/tm_used.json')); epsg = 32643; tr = L[0]['tr']; M = masks(landcover('MGRS-43UCR', epsg, tr)); A = []; ids = []
    for S in L:
        w = np.load(f"fr/tm_{S['id']}.npz"); box = w['box']; r = darkening(S, M)
        if r is None: print(S['id'], 'no clean level'); continue
        off = offset_dn(S, np.load(f"scan/npz/{S['id']}.npz")); g, rr, n, sw = [(w[k].astype('f4') - off) / 1e4 for k in 'grns']; ok = (w['g'] > 0) & np.isin(w['c'], [5, 7, 11]); vis = (g + rr) / 2; nd = (g - sw) / np.maximum(g + sw, 1e-3); H, W = vis.shape
        X = (box[0] + (np.arange(W) + .5) * 20 - tr[2]) / PX - .5; Y = (tr[5] - (box[3] - (np.arange(H) + .5) * 20)) / PX - .5; yy, xx = np.meshgrid(Y, X, indexing='ij'); R = ndi.map_coordinates(r['refmap'], [yy, xx], order=1, mode='nearest'); D = 1 - vis / R - r['bias']; A.append(np.where(ok & (nd > .45) & (g > .2), 100 * D, np.nan).astype('f4')); ids.append(S['id']); print(S['id'][10:18], 'clean level', round(r['ref'], 3), 'snow share', round(r['snow'], 2), 'valid', round(float(np.isfinite(A[-1]).mean()), 2), 'mad %', round(100 * r['mad'], 1))
    lc = lc_box(epsg, box, W, H); u = lambda a: ndi.uniform_filter(a, 3); fld = (lc['open'] >= .95) & (u(lc['built']) < .01) & (u(lc['tree']) < .05) & (u(lc['water']) < .02); return np.stack(A), ids, box, lc, fld
def at_points(A, fld, box, x, y, R=250, share=.2):
    """median darkening of open snow inside R metres of every point: scenes x points"""
    w = int(math.ceil(R / 20)); yy, xx = np.mgrid[-w:w + 1, -w:w + 1]; circ = np.hypot(yy, xx) * 20 <= R; n0 = circ.sum(); H, W = fld.shape; out = np.full((len(A), len(x)), np.nan, 'f4')
    for j, (a, b) in enumerate(zip(x, y)):
        c, r = int((a - box[0]) / 20), int((box[3] - b) / 20)
        if not (w <= c < W - w and w <= r < H - w): continue
        s = np.s_[r - w:r + w + 1, c - w:c + w + 1]; m = circ & fld[s]
        if m.sum() < share * n0: continue
        for i in range(len(A)):
            v = A[i][s][m]; v = v[np.isfinite(v)]
            if len(v) >= .5 * m.sum(): out[i, j] = np.median(v)
    return out
def rho(a, b): m = np.isfinite(a) & np.isfinite(b); r, p = spearmanr(a[m], b[m]); return float(r), float(p), int(m.sum())
def med(T, k=3): v = np.nanmedian(T, 0); v[np.isfinite(T).sum(0) < k] = np.nan; return v
def boot(a, b, x, y, km=3, n=4000, seed=1):
    """block bootstrap: neighbouring points are not independent, whole squares of km x km are resampled"""
    m = np.isfinite(a) & np.isfinite(b); a, b = a[m], b[m]; g = np.unique(np.c_[(x[m] // (km * 1000)), (y[m] // (km * 1000))], axis=0, return_inverse=True)[1].ravel(); K = g.max() + 1; I = [np.flatnonzero(g == k) for k in range(K)]; rng = np.random.default_rng(seed); o = []
    for _ in range(n): i = np.concatenate([I[k] for k in rng.integers(0, K, K)]); o.append(spearmanr(a[i], b[i])[0])
    return [float(v) for v in np.nanpercentile(o, [2.5, 97.5])], int(K)
def partial(a, b, c):
    m = np.isfinite(a) & np.isfinite(b) & np.isfinite(c); ra, rb, rc = [rankdata(v[m]) for v in (a, b, c)]; q = lambda u: u - np.polyval(np.polyfit(rc, u, 1), rc); return float(np.corrcoef(q(ra), q(rb))[0, 1])
CLS = [(0, 150), (150, 250), (250, 500), (500, 1000), (1000, 1e9)]; CLS_SOOT = [(0, 2), (2, 5), (5, 10), (10, 1e9)]
def summary(T, D, u, x, y, cls):
    r, p, n = rho(D, u); ci, nb = boot(D, u, x, y); cl = []
    for a, b in cls: q = D[(u >= a) & (u < b) & np.isfinite(D)]; cl.append(dict(lo=a, hi=b, n=len(q), med=float(np.median(q)), q1=float(np.percentile(q, 25)), q3=float(np.percentile(q, 75))))
    return dict(rho=r, p=p, n=n, ci=ci, blocks=nb, per=[rho(t, u)[0] for t in T], cls=cl)
def main():
    """-> out/temirtau.json, out/temirtau_points.csv. Input: out/tm_points.npz (sample points and values read from two printed maps of the survey: suspended matter and soot in melt water), fr/tm_*.npz (made by tm_get.py)"""
    if os.path.exists('out/temirtau20.npz'): z = np.load('out/temirtau20.npz'); A = np.where(z['A'] == -32768, np.nan, z['A'] / 100.).astype('f4'); ids, box, fld = [str(i) for i in z['ids']], z['box'], z['fld']
    else: A, ids, box, lc, fld = stack(); np.savez_compressed('out/temirtau20.npz', A=np.where(np.isfinite(A), np.round(A * 100), -32768).astype('i2'), box=box, ids=ids, fld=fld)
    z = np.load('out/tm_points.npz'); k = z['real']; x, y, v, s = [z[q][k] for q in ('x', 'y', 'v', 'soot')]; T = at_points(A, fld, box, x, y); D = med(T); o = dict(points=len(x), dates=[f'{i[10:14]}-{i[14:16]}-{i[16:18]}' for i in ids], dust=summary(T, D, v, x, y, CLS), soot=summary(T, D, s, x, y, CLS_SOOT)); o['n'] = o['dust']['n']; o['scenes'] = len(ids)
    o['sens'] = [dict(R=R, share=h, dust=rho(q, v)[0], soot=rho(q, s)[0], n=int(np.isfinite(q).sum())) for R in (150, 250, 400, 600) for h in (.2, .5) for q in [med(at_points(A, fld, box, x, y, R, h))]]; lo, la = Transformer.from_crs(32643, 4326, always_xy=True).transform(x, y)
    pd.DataFrame(dict(lon=np.round(lo, 5), lat=np.round(la, 5), suspended_matter_mg_l=np.round(v).astype(int), soot_mg_l=np.round(s, 1), darkening_2019_pct=np.round(D, 1))).to_csv('out/temirtau_points.csv', index=False, encoding='utf-8'); json.dump(o, open('out/temirtau.json', 'w'), indent=1); return o
if __name__ == '__main__': print(main())
