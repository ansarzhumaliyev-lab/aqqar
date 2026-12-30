import numpy as np, sys, pickle
from scipy import ndimage as ndi
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
im = np.asarray(Image.open('dlwork/tm15_0.jpeg').convert('RGB')).astype('f4'); L = im @ np.array([.3, .59, .11], 'f4'); H, W = L.shape
blk = L < 105; soft = ndi.binary_dilation(blk, iterations=2)                       # everything dark plus its JPEG halo
# background colour without lines, dots and digits: normalised blur over clean pixels
w = (~soft).astype('f4'); bg = np.stack([ndi.gaussian_filter(im[..., k] * w, 2.2) for k in range(3)], -1) / np.maximum(ndi.gaussian_filter(w, 2.2), 1e-3)[..., None]; far = ndi.gaussian_filter(w, 2.2) < .02
if far.any(): j = ndi.distance_transform_edt(far, return_indices=True)[1]; bg = bg[j[0], j[1]]
lab, n = ndi.label(blk, np.ones((3, 3))); ob = ndi.find_objects(lab); sz = ndi.sum(blk, lab, range(1, n + 1)); big = [i + 1 for i, s in enumerate(ob) if max(s[0].stop - s[0].start, s[1].stop - s[1].start) >= 24 and sz[i] >= 40]
print('long dark components', len(big)); LB = {250: [(112, 18), (43, 737), (55, 1499), (209, 1580), (320, 1043), (233, 1325), (1015, 865), (2010, 1065), (2133, 1335), (1395, 1540), (1772, 173)], 500: [(617, 52), (683, 377), (796, 523), (39, 815), (466, 1140), (1025, 74), (1522, 490), (1960, 617), (1312, 1577), (1977, 1035)], 1000: [(501, 768), (504, 879), (1104, 1120), (168, 1298), (1403, 1160), (1649, 625), (1947, 1012), (1044, 1595)], 2000: [(1757, 720), (1399, 1112), (148, 1284), (1909, 979)], 3000: [(1142, 1000), (1391, 1082), (130, 1278)], 4000: [(1142, 981), (1387, 1050), (117, 1270)], 5000: [(1141, 960), (103, 1262)], 6000: [(88, 1254)]}
f = 1.1474 / 2; T = {}
for v, Q in LB.items():
    c = []
    for x, y in Q:
        x, y = x * f, y * f; a, b = int(y), int(x); s = np.s_[max(0, a - 9):a + 10, max(0, b - 14):b + 15]; c.append(np.median(bg[s].reshape(-1, 3), 0))
    T[v] = np.median(c, 0); print(v, T[v].round(0), 'spread', np.std(c, 0).round(0))
np.savez('tm/bg.npz', bg=bg.astype('f4'), lab=lab, big=np.array(big)); pickle.dump(T, open('tm/ctab.pkl', 'wb'))
lo = bg.reshape(-1, 3); i = np.argsort(-lo[:, 2])[:3000]; print('bluest', np.median(lo[i], 0).round(0)); print('reddest', np.median(lo[np.argsort(lo[:, 1] - lo[:, 0])[:2000]], 0).round(0))
for name, (x0, y0, x1, y1) in dict(p171=(1147, 942, 1147, 1300), p12=(75, 1225, 330, 1225), p4=(54, 324, 700, 330)).items():
    t = np.linspace(0, 1, 26); X, Y = (x0 + (x1 - x0) * t) * f, (y0 + (y1 - y0) * t) * f; print(name, [tuple(int(v) for v in bg[int(b), int(a)]) for a, b in zip(X, Y)])
