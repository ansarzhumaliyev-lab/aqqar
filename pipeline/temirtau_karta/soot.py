"""second printed map of the same survey: carbon (soot) in snow melt water, mg/l. The sample points are the same, so the picture is tied to the first one by the points"""
import numpy as np, sys, pickle
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')
im = np.asarray(Image.open('dlwork/tm17_0.jpeg').convert('RGB')).astype('f4'); L = im @ np.array([.3, .59, .11], 'f4'); H, W = L.shape
z = 3; U = ndi.zoom(L, z, order=1); yy, xx = np.mgrid[-18:19, -18:19] / z; r = np.hypot(yy, xx); inn = (r <= 1.7).astype('f4'); ring = ((r >= 3.6) & (r <= 5.2)).astype('f4'); a = ndi.convolve(U, inn / inn.sum(), mode='nearest'); mx = ndi.maximum_filter(U, footprint=r <= 1.4, mode='nearest'); b = ndi.convolve(U, ring / ring.sum(), mode='nearest'); S = b - a
pk = (S == ndi.maximum_filter(S, size=19)) & (a < 70) & (mx < 105) & (S > 40); y, x = np.nonzero(pk); Q = np.c_[x, y] / z; print('dots', len(Q)); Z = np.load('tm/points.npz'); P = Z['px']
# similarity transform map 1 -> map 2 from the points
A = np.array([[1., 0, 3], [0, 1., 3]]); T = cKDTree(Q)
for it in range(30):
    X = np.c_[P, np.ones(len(P))]; dd, i = T.query(X @ A.T, distance_upper_bound=max(2.5, 14 * .8 ** it)); m = np.isfinite(dd); A = np.linalg.lstsq(X[m], Q[i[m]], rcond=None)[0].T
G = np.c_[P, np.ones(len(P))] @ A.T; print('matched', int(m.sum()), 'of', len(P), 'rms px', round(float(np.sqrt((dd[m] ** 2).mean())), 2), A.round(4).tolist())
P2 = np.where(m[:, None], Q[np.minimum(i, len(Q) - 1)], G)
clean = ~ndi.binary_dilation(L < 120, iterations=3); blk = L < 105; lab, n = ndi.label(blk, np.ones((3, 3))); iso = np.zeros((H, W)); near = np.zeros((H, W), bool)
w = clean.astype('f4'); bg = np.stack([ndi.gaussian_filter(im[..., k] * w, 2.2) for k in range(3)], -1) / np.maximum(ndi.gaussian_filter(w, 2.2), 1e-3)[..., None]; far = ndi.gaussian_filter(w, 2.2) < .02
if far.any(): j = ndi.distance_transform_edt(far, return_indices=True)[1]; bg = bg[j[0], j[1]]
at = lambda x, y: np.median(im[max(0, y - 7):y + 8, max(0, x - 7):x + 8][clean[max(0, y - 7):y + 8, max(0, x - 7):x + 8]], 0)
for nm, pts in {2: [(293, 24), (1030, 93), (256, 737), (533, 401), (1141, 556), (603, 845), (1161, 413)], 5: [(238, 47), (113, 202), (404, 263), (873, 178), (1137, 535), (601, 517), (455, 716), (1213, 852)], 10: [(203, 68), (882, 312), (360, 419), (607, 554), (200, 601), (393, 667), (75, 843), (781, 533)], 15: [(177, 106), (876, 444), (208, 625), (107, 819), (783, 553), (627, 622)], 20: [(221, 638), (781, 573)], 25: [(781, 587)], 30: [(790, 600)]}.items():
    c = [at(*q) for q in pts]; c = [v for v in c if np.isfinite(v).all()]; print(nm, np.median(c, 0).round(0).tolist(), 'spread', np.std(c, 0).round(0).tolist())
np.savez('tm/soot_px.npz', P2=P2, matched=m, bg=bg.astype('f4')); o = Image.fromarray(im.astype('u1')).resize((W * 2, H * 2)); d = ImageDraw.Draw(o)
for (x, y), k in zip(P2, m): d.ellipse([2 * x - 8, 2 * y - 8, 2 * x + 8, 2 * y + 8], outline=(255, 0, 0) if k else (0, 0, 255), width=2)
o.save('shots/tm_soot_dots.jpg', quality=85)
