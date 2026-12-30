import numpy as np, pickle, sys, json
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
sys.stdout.reconfigure(encoding='utf-8')
im = np.asarray(Image.open('dlwork/tm15_0.jpeg').convert('RGB')).astype('f4'); L = im @ np.array([.3, .59, .11], 'f4'); H, W = L.shape
# filled black discs: dark inside radius 2, light ring 4..5.5
z = 3; U = ndi.zoom(L, z, order=1); yy, xx = np.mgrid[-18:19, -18:19] / z; r = np.hypot(yy, xx); inn = (r <= 1.7).astype('f4'); ring = ((r >= 3.6) & (r <= 5.2)).astype('f4'); a = ndi.convolve(U, inn / inn.sum(), mode='nearest'); mx = ndi.maximum_filter(U, footprint=r <= 1.4, mode='nearest'); b = ndi.convolve(U, ring / ring.sum(), mode='nearest'); S = b - a
pk = (S == ndi.maximum_filter(S, size=19)) & (a < 62) & (mx < 95) & (S > 45); y, x = np.nonzero(pk); P = np.c_[x, y] / z; o = np.argsort(-S[pk]); P = P[o]; keep = []
for p in P:
    if all(np.hypot(*(p - q)) > 6 for q in keep): keep.append(p)
P = np.array(keep); P = P[(P[:, 0] > 6) & (P[:, 0] < W - 6) & (P[:, 1] > 6) & (P[:, 1] < H - 6)]; print('dots', len(P)); np.save('tm/dots.npy', P)
o = Image.open('dlwork/tm15_0.jpeg').convert('RGB').resize((W * 2, H * 2), Image.LANCZOS); d = ImageDraw.Draw(o)
for p in P: d.ellipse([2 * p[0] - 9, 2 * p[1] - 9, 2 * p[0] + 9, 2 * p[1] + 9], outline=(255, 0, 0), width=2)
o.save('shots/tm_dots.jpg', quality=88)
