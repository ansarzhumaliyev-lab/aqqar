"""stage 2b: local tuning of the counterfactual. The national model P0 never saw this region (400 km blocks);
here it is corrected on the tile's own remote land (>= 12 km from towns), cross-fitted on 20 km blocks, so a placebo disc never meets a model trained on itself."""
from ai import *
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
BK = 125                                                                      # 20 km in pixels
def folds():
    r, c = np.mgrid[0:NP, 0:NP] // BK; return ((r + 2 * c) % 5).astype('i1')
def base(t, A, cd='comp'):
    """P0 = out-of-fold national model, D = measured darkness, m = remote field pixels"""
    f = features(t, cd)
    if f is None: return None
    z = np.load(f'{cd}/{t}.npz'); me = [q for q in json.loads(str(z['meta'])) if q['ok']]; D = np.where((z['D'] == -32768) | (z['cnt'] < min(3, len(me))), np.nan, z['D'].astype('f4') / 100); M = masks(landcover(t, int(z['epsg']), z['tr']))
    X = f.reshape(len(FE), -1).T; ok = np.isfinite(X[:, 1]); X = np.where(np.isfinite(X), X, 0); p = np.zeros(len(X), 'f4'); fo = A['F'].get(A['bl'].get(t), 0); p[ok] = A['M'][fo].predict(X[ok])
    return X, p.reshape(NP, NP), D, M['field'] & M['remote'] & (M['dt'] >= 12) & np.isfinite(D), len(me), M
def tune(X, P0, D, m, seed=1, cap=24000, it=60):
    """residual boosting on own remote land; returns cross-fitted map (for remote pixels) and the mean of 5 models elsewhere"""
    F = folds(); rng = np.random.default_rng(seed); y = np.clip(D - P0, -15, 40).ravel(); mm = m.ravel(); fo = F.ravel(); out = np.zeros((5, NP * NP), 'f4'); ok = np.isfinite(D).ravel()
    for k in range(5):
        i = np.flatnonzero(mm & (fo != k))
        if len(i) < 3000: return None
        i = rng.choice(i, min(cap, len(i)), replace=False); g = HGB(max_iter=it, learning_rate=.08, max_leaf_nodes=12, min_samples_leaf=150, l2_regularization=20., random_state=1).fit(X[i], y[i] - y[i].mean()); out[k][ok] = g.predict(X[ok])
    own = np.take_along_axis(out, fo[None].astype(int), 0)[0]; return np.where(mm, own, out.mean(0)).reshape(NP, NP)
