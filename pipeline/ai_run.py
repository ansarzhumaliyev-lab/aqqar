"""AI stage driver: sample | train | predict k n"""
import sys, time, pickle, collections; sys.stdout.reconfigure(encoding='utf-8')
from ai import *
mode = sys.argv[1]; t0 = time.time(); CD = 'comp'
def tiles(): return [os.path.basename(f)[:-4] for f in sorted(glob.glob(CD + '/MGRS-*.npz')) if 'tmp' not in f]
def block(t):
    """spatial block ~400 km for honest cross-validation (neighbouring tiles overlap by 10 km)"""
    z = np.load(f'{CD}/{t}.npz'); lo, la = Transformer.from_crs(int(z['epsg']), 4326, always_xy=True).transform(z['tr'][2] + 54900, z['tr'][5] - 54900); return f'{int(lo // 5)}_{int(la // 2.5)}'
if mode == 'sample':
    X, y, g = sample(tiles(), budget=float(sys.argv[2]) if len(sys.argv) > 2 else 1e9); print('min', round((time.time() - t0) / 60, 1))
if mode == 'train':
    from sklearn.ensemble import HistGradientBoostingRegressor as HGB
    from sklearn.linear_model import RidgeCV
    from sklearn.preprocessing import StandardScaler, QuantileTransformer
    from sklearn.pipeline import make_pipeline
    z = np.load('out/train.npz'); X, y, g = z['X'], z['y'], z['g']; T = sorted(set(g)); bl = {t: block(t) for t in T}; B = sorted(set(bl.values())); cnt = collections.Counter(bl[t] for t in T); rng = np.random.default_rng(3)
    F = {b: None for b in B}; load = [0] * 5                                    # balance blocks over 5 folds
    for b, n in sorted(cnt.items(), key=lambda kv: -kv[1]): k = int(np.argmin(load)); F[b] = k; load[k] += n
    fold = np.array([F[bl[t]] for t in g]); print('X', X.shape, 'tiles', len(T), 'blocks', len(B), 'fold tiles', load, flush=True); X = np.where(np.isfinite(X), X, 0); NS = {t: sum(m['ok'] for m in json.loads(str(np.load(f'{CD}/{t}.npz')['meta']))) for t in T}; ns = np.array([NS[t] for t in g]); w = np.clip(ns, 1, 8) / 8.   # few clear scenes = noisier target
    mk = dict(const=None, ridge=lambda: make_pipeline(StandardScaler(), RidgeCV(np.logspace(0, 4, 5))), boost=lambda: HGB(max_iter=350, learning_rate=.06, max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=5., random_state=1))
    res = {}; oof = {}; M = {}
    for n, f in mk.items():
        p = np.zeros(len(y))
        for k in range(5):
            tr, te = fold != k, fold == k
            if f is None: p[te] = y[tr].mean(); continue
            m = f(); m.fit(X[tr], y[tr], **({"sample_weight": w[tr]} if n == "boost" else {})); p[te] = m.predict(X[te]); M[(n, k)] = m
        ss = 1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2); d6 = y > 6; from sklearn.metrics import roc_auc_score; res[n] = dict(R2=round(float(ss), 3), MAE=round(float(np.abs(y - p).mean()), 3), RMSE=round(float(np.sqrt(((y - p) ** 2).mean())), 3), AUC6=round(float(roc_auc_score(d6, p)), 3) if f else .5, resid_gt6=round(float((y - p > 6).mean()), 4), raw_gt6=round(float(d6.mean()), 4)); oof[n] = p; res[n]['R2_ns5'] = round(float(1 - np.sum((y - p)[ns >= 5] ** 2) / np.sum((y[ns >= 5] - y[ns >= 5].mean()) ** 2)), 3); print(n, res[n], 'sec', round(time.time() - t0), flush=True)
    pickle.dump(dict(M={k: M[('boost', k)] for k in range(5)}, F=F, bl=bl, res=res, FE=FE, load=load, n=len(y)), open('out/ai.pkl', 'wb')); np.savez_compressed('out/oof.npz', y=y, g=g, fold=fold, **oof)
    from sklearn.inspection import permutation_importance
    i = rng.choice(np.flatnonzero(fold == 0), 15000, replace=False); q = permutation_importance(M[('boost', 0)], X[i], y[i], n_repeats=2, random_state=1); print('importance', [(FE[j], round(float(q.importances_mean[j]), 3)) for j in np.argsort(-q.importances_mean)[:14]]); print('sec', round(time.time() - t0))
if mode == 'predict':
    k, n = int(sys.argv[2]), int(sys.argv[3]); A = pickle.load(open('out/ai.pkl', 'rb')); os.makedirs('pred', exist_ok=True); L = tiles()[k::n]; c = 0
    for j, t in enumerate(L):
        out = f'pred/{t}.npz'
        if os.path.exists(out): continue
        f = features(t, CD)
        if f is None: print('no features', t, flush=True); continue
        b = block(t); fo = A['F'].get(b, 0); X = f.reshape(len(FE), -1).T; ok = np.isfinite(X[:, 1]); p = np.zeros(len(X), 'f4'); p[ok] = A['M'][fo].predict(np.where(np.isfinite(X[ok]), X[ok], 0)); np.savez_compressed(out + '.tmp.npz', P=np.clip(np.round(p.reshape(NP, NP) * 100), -3000, 9000).astype('i2'), fold=fo); os.replace(out + '.tmp.npz', out); c += 1
        if j % 10 == 0: print(j + 1, len(L), t, 'min', round((time.time() - t0) / 60, 1), flush=True)
    print('DONE', c, 'min', round((time.time() - t0) / 60, 1))
