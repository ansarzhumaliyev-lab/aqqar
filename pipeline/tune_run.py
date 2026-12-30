"""stage 2b driver: tune_run.py k n -> pred/<tile>.npz. National model (never saw this 400 km block) + local tuning on the tile's own remote land,
cross-fitted on 40 km blocks: a control disc is never judged by a model that was trained on it."""
import sys, pickle; sys.stdout.reconfigure(encoding='utf-8')
from local import *
r2 = lambda y, p: float(1 - ((y - p - (y - p).mean()) ** 2).sum() / ((y - y.mean()) ** 2).sum())
def disc(v, m, rad=19):
    """means over 3 km control discs"""
    w = ndi.uniform_filter(np.where(m, v, 0).astype('f4'), 2 * rad); n = ndi.uniform_filter(m.astype('f4'), 2 * rad); s = np.s_[rad::rad, rad::rad]; ok = n[s] > .25; return (w[s] / np.maximum(n[s], 1e-6))[ok]
def fold40():
    r, c = np.mgrid[0:NP, 0:NP] // 250; return ((r + 2 * c) % 5).astype('i1').ravel()
def tune(X, P0, D, m, seed=1, cap=30000, it=100):
    fo = fold40(); rng = np.random.default_rng(seed); y = np.clip(D - P0, -15, 40).ravel(); mm = m.ravel(); ok = np.isfinite(D).ravel(); out = np.zeros(NP * NP, 'f4'); free = np.flatnonzero(ok & ~mm); used = 0
    for k in range(5):
        i = np.flatnonzero(mm & (fo != k))
        if len(i) < 3000: return None
        i = rng.choice(i, min(cap, len(i)), replace=False); g = HGB(max_iter=it, learning_rate=.08, max_leaf_nodes=12, min_samples_leaf=150, l2_regularization=20., random_state=1).fit(X[i], y[i] - y[i].mean()); te = np.flatnonzero(mm & (fo == k)); a = np.concatenate([te, free]); p = g.predict(X[a]); out[te] = p[:len(te)]; out[free] += p[len(te):] / 5
    return out.reshape(NP, NP)
def one(t, A, cd='comp'):
    z = np.load(f'{cd}/{t}.npz')
    if 'D' not in z.files: return None
    b = base(t, A, cd)
    if b is None: return None
    X, P0, D, m, n, M = b; R = tune(X, P0, D, m) if m.sum() >= 6000 else None; q = dict(tile=t, ns=n, n=int(m.sum()), tuned=R is not None); P = P0 if R is None else P0 + R
    if m.sum() >= 1500:
        P = P - np.median(P[m]); y = D[m]; q.update(sd=float(y.std()), r2_nat=r2(y, P0[m]), r2=r2(y, P[m]), gt_raw=float((y - np.median(y) > 6).mean()), gt=float((y - P[m] - np.median(y - P[m]) > 6).mean())); a, c, d = disc(D, m), disc(D - P0, m), disc(D - P, m)
        if len(a) > 20: q.update(nd=len(a), d_raw=float(a.std()), d_nat=float(c.std()), d_tun=float(d.std()), d95_raw=float(np.percentile(np.abs(a - np.median(a)), 95)), d95=float(np.percentile(np.abs(d - np.median(d)), 95)))
    return P, q
if __name__ == '__main__':
    k, n = int(sys.argv[1]), int(sys.argv[2]); t0 = time.time(); A = pickle.load(open('out/ai.pkl', 'rb')); os.makedirs('pred', exist_ok=True); T = [os.path.basename(f)[:-4] for f in sorted(glob.glob('comp/MGRS-*.npz')) if 'tmp' not in f][k::n]; c = 0
    for j, t in enumerate(T):
        out = f'pred/{t}.npz'
        if os.path.exists(out): continue
        r = one(t, A)
        if r is None: print('skip', t, flush=True); continue
        np.savez_compressed(f'{out}.{k}.tmp.npz', P=np.clip(np.round(np.nan_to_num(r[0]) * 100), -3000, 9000).astype('i2'), q=json.dumps(r[1])); os.replace(f'{out}.{k}.tmp.npz', out); c += 1; print(j + 1, len(T), t, {a: (round(b, 2) if isinstance(b, float) else b) for a, b in r[1].items() if a != 'tile'}, 'sec', round(time.time() - t0), flush=True)
    print('DONE', c, 'min', round((time.time() - t0) / 60, 1))
