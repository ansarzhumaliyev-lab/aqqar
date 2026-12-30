import numpy as np, pickle, sys, json
from scipy import ndimage as ndi, optimize as op
from PIL import Image, ImageDraw
sys.stdout.reconfigure(encoding='utf-8')
K = np.load('tm/lines.npy'); H, W = K.shape; WAY = pickle.load(open('tm/ways.pkl', 'rb')); g = pickle.load(open('tm/reg0.pkl', 'rb')); c0 = g['c0']; use = [w for k, w, _ in WAY if k in ('water', 'rail', 'river', 'hw_motorway', 'hw_trunk', 'hw_primary', 'hw_secondary', 'hw_tertiary', 'hw_unclassified', 'hw_residential')]
def dens(w, st=20.):
    o = []
    for a, b in zip(w[:-1], w[1:]): n = max(1, int(np.hypot(*(b - a)) / st)); t = np.arange(n)[:, None] / n; o.append(a + (b - a) * t)
    return np.concatenate(o) if o else np.zeros((0, 2))
P = np.concatenate([dens(w) for w in use]) - c0; P = P[(np.abs(P) < 16000).all(1)]; print('init', g, len(P))
A = np.array([[g['s'], 0, g['dx']], [0, -g['s'], g['dy']]])                      # px = A @ (x, y, 1)
to = lambda A, P: P @ A[:, :2].T + A[:, 2]
# robust ICP: nearest OSM point for every picture line pixel
from scipy.spatial import cKDTree
yy, xx = np.nonzero(K); L = np.c_[xx, yy].astype(float); rng = np.random.default_rng(1); L = L[rng.permutation(len(L))[:30000]]
for it in range(40):
    Q = to(A, P); T = cKDTree(Q); dd, i = T.query(L, distance_upper_bound=max(3., 14 * .88 ** it)); m = np.isfinite(dd); print(it, int(m.sum()), A.round(4).tolist()) if it < 3 else None; X = np.c_[P[i[m]], np.ones(m.sum())]; w = 1 / (1 + (dd[m] / 2.) ** 2); Aw = np.linalg.lstsq(X * w[:, None], L[m] * w[:, None], rcond=None)[0].T; A = Aw
print('A', A.round(6).tolist()); print('share of line pixels within 3 px', round(float(m.mean()), 3), 'rms px', round(float(np.sqrt((dd[m] ** 2).mean())), 2), 'm per px', round(1 / A[0, 0], 2), round(-1 / A[1, 1], 2))
Ai = np.linalg.inv(np.r_[A, [[0, 0, 1]]]); pickle.dump(dict(A=A, Ai=Ai, c0=c0), open('tm/reg.pkl', 'wb')); cor = np.array([[0, 0, 1], [W, 0, 1], [0, H, 1], [W, H, 1]]) @ Ai.T; print('corners', (cor[:, :2] + c0).round(0).tolist())
im = Image.open('dlwork/tm15_0.jpeg').convert('RGB').resize((W * 2, H * 2)); d = ImageDraw.Draw(im); col = dict(water=(0, 60, 255), river=(0, 60, 255), rail=(180, 0, 180))
for k, w, _ in WAY:
    if k in ('hw_service', 'land', 'hw_living_street'): continue
    q = to(A, w - c0) * 2; d.line([tuple(v) for v in q], fill=col.get(k, (220, 0, 0)), width=1)
im.save('shots/tm_over.jpg', quality=88)
