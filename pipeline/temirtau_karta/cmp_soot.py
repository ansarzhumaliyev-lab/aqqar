import numpy as np, math, json, sys; sys.stdout.reconfigure(encoding='utf-8')
from scipy.stats import spearmanr, rankdata
b = 'sci/out/'; z = np.load(b + 'temirtau20.npz'); A = np.where(z['A'] == -32768, np.nan, z['A'] / 100.).astype('f4'); fld = z['fld']; box = z['box']; q = np.load(b + 'tm_points.npz'); x, y, v, s, real = [q[k] for k in ('x', 'y', 'v', 'soot', 'real')]; ids = z['ids']
def at_points(A, fld, box, x, y, R=250, share=.2):
    w = int(math.ceil(R / 20)); yy, xx = np.mgrid[-w:w + 1, -w:w + 1]; circ = np.hypot(yy, xx) * 20 <= R; n0 = circ.sum(); H, W = fld.shape; out = np.full((len(A), len(x)), np.nan, 'f4')
    for j, (a, c_) in enumerate(zip(x, y)):
        c, r = int((a - box[0]) / 20), int((box[3] - c_) / 20)
        if not (w <= c < W - w and w <= r < H - w): continue
        sl = np.s_[r - w:r + w + 1, c - w:c + w + 1]; m = circ & fld[sl]
        if m.sum() < share * n0: continue
        for i in range(len(A)):
            t = A[i][sl][m]; t = t[np.isfinite(t)]
            if len(t) >= .5 * m.sum(): out[i, j] = np.median(t)
    return out
def med(T, k=3): v = np.nanmedian(T, 0); v[np.isfinite(T).sum(0) < k] = np.nan; return v
def rho(a, b): m = np.isfinite(a) & np.isfinite(b); r, p = spearmanr(a[m], b[m]); return round(float(r), 3), float(p), int(m.sum())
import warnings; warnings.filterwarnings('ignore'); T = at_points(A, fld, box, x, y); T[:, ~real] = np.nan; D = med(T); print('MAIN suspended', rho(D, v), 'soot', rho(D, s))
def blocks(a, b, x, y, km=3, n=1500, seed=1):
    m = np.isfinite(a) & np.isfinite(b); a, b = a[m], b[m]; g = np.unique(np.c_[(x[m] // (km * 1000)), (y[m] // (km * 1000))], axis=0, return_inverse=True)[1].ravel(); K = g.max() + 1; I = [np.flatnonzero(g == k) for k in range(K)]; rng = np.random.default_rng(seed); o = []
    for _ in range(n): i = np.concatenate([I[k] for k in rng.integers(0, K, K)]); o.append(np.corrcoef(rankdata(a[i]), rankdata(b[i]))[0, 1])
    return np.nanpercentile(o, [2.5, 97.5]).round(2).tolist(), int(K)
print('block 95 % interval: suspended', blocks(D, v, x, y), 'soot', blocks(D, s, x, y)); m = np.isfinite(D); L = np.c_[rankdata(np.log(v[m])), rankdata(s[m]), np.ones(m.sum())]; k, *_ = np.linalg.lstsq(L, rankdata(D[m]), rcond=None); f = L @ k; print('both together (rank regression): R', round(float(np.corrcoef(f, rankdata(D[m]))[0, 1]), 2), 'weights', k[:2].round(2).tolist())
print('per scene soot', [(str(i)[10:18], rho(T[j], s)[0]) for j, i in enumerate(ids)]); print('sens soot', {(R, h): rho(med(np.where(real, at_points(A, fld, box, x, y, R, h), np.nan)), s)[0] for R in (150, 250, 400, 600) for h in (.2, .5)})
for nm, u, cl in (('suspended', v, [0, 150, 250, 500, 1000, 1e9]), ('soot', s, [0, 2, 5, 10, 99])): print(nm, [(c0, int((m & (u >= c0) & (u < c1)).sum()), [round(float(t), 1) for t in np.percentile(D[m & (u >= c0) & (u < c1)], [25, 50, 75])]) for c0, c1 in zip(cl[:-1], cl[1:])])
