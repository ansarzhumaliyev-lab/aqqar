import numpy as np, pickle, sys
from scipy import ndimage as ndi, optimize as op
from scipy.fft import rfft2, irfft2
from PIL import Image, ImageDraw
sys.stdout.reconfigure(encoding='utf-8')
K = np.load('tm/lines.npy'); H, W = K.shape; WAY = pickle.load(open('tm/ways.pkl', 'rb')); use = [w for k, w, _ in WAY if k in ('water', 'rail', 'river', 'hw_motorway', 'hw_trunk', 'hw_primary', 'hw_secondary', 'hw_tertiary', 'hw_unclassified', 'hw_residential')]
def dens(w, st=15.):
    o = []
    for a, b in zip(w[:-1], w[1:]):
        n = max(1, int(np.hypot(*(b - a)) / st)); t = np.arange(n)[:, None] / n; o.append(a + (b - a) * t)
    return np.concatenate(o) if o else np.zeros((0, 2))
P = np.concatenate([dens(w) for w in use]); c0 = np.array([354000., 5546500.]); P = P - c0; P = P[(np.abs(P) < 16000).all(1)]; print(len(P), P.min(0), P.max(0))
N = 2048; A = ndi.gaussian_filter(K.astype('f4'), 2.0); A = A - A.mean(); FA = rfft2(A, (N, N)); best = []
for s in np.arange(.052, .0725, .0005):
    for rot in np.arange(-3, 3.01, .5):
        r = np.radians(rot); x = s * (P[:, 0] * np.cos(r) - P[:, 1] * np.sin(r)); y = -s * (P[:, 0] * np.sin(r) + P[:, 1] * np.cos(r)); xi, yi = np.round(x + N / 2).astype(int), np.round(y + N / 2).astype(int); ok = (xi >= 0) & (xi < N) & (yi >= 0) & (yi < N); B = np.zeros((N, N), 'f4'); B[yi[ok], xi[ok]] = 1; B = ndi.gaussian_filter(B, 1.5); C = irfft2(FA * np.conj(rfft2(B - B.mean())), (N, N)); k = np.unravel_index(np.argmax(C), C.shape); best.append((float(C[k]) / np.sqrt((B ** 2).sum()), s, rot, k[1], k[0], float((C[k] - C.mean()) / C.std())))
best.sort(reverse=True)
for b in best[:8]: print([round(v, 4) for v in b])
_, s, rot, dx, dy, z = best[0]; dx = dx if dx < N / 2 else dx - N; dy = dy if dy < N / 2 else dy - N; pickle.dump(dict(s=s, rot=rot, dx=dx + N / 2, dy=dy + N / 2, c0=c0), open('tm/reg0.pkl', 'wb')); print('shift', dx, dy)
