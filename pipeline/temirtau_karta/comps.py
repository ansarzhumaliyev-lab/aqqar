import numpy as np, sys, pickle
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')
im = np.asarray(Image.open('dlwork/tm15_0.jpeg').convert('RGB')).astype('f4'); L = im @ np.array([.3, .59, .11], 'f4'); H, W = L.shape
z = np.load('tm/bg.npz'); lab, big = z['lab'], z['big']; blk = L < 120; clean = ~ndi.binary_dilation(blk, iterations=3); idx = np.arange(H * W).reshape(H, W); ob = ndi.find_objects(lab); o = Image.fromarray(im.astype('u1')).resize((W * 2, H * 2), Image.LANCZOS); d = ImageDraw.Draw(o); ft = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 26); out = {}
for c in big:
    m = lab == c; ring = ndi.binary_dilation(m, iterations=6) & clean
    if ring.sum() < 20: continue
    q = np.median(im[ring], 0); y, x = np.nonzero(m); out[int(c)] = (q, len(y), (x.min(), y.min(), x.max(), y.max())); g = 250 if q[0] < 115 else 500 if q[0] < 205 else 1000 if q[1] > 226 else 2000 if q[1] > 203 else 3000 if q[1] > 178 else 4000 if q[1] > 160 else 5000 if q[1] > 142 else 6000; out[int(c)] += (g,)
    col = {250: (0, 0, 255), 500: (0, 120, 120), 1000: (200, 0, 200), 2000: (255, 0, 0), 3000: (0, 0, 0), 4000: (90, 0, 0), 5000: (60, 60, 60), 6000: (255, 255, 255)}[g]; k = len(y) // 2; d.text((2 * x[k] + 6, 2 * y[k] - 12), f'{c}:{g}', fill=col, font=ft); print(c, g, q.round(0).tolist(), len(y), [int(v) for v in out[int(c)][2]])
o.save('shots/tm_comps.jpg', quality=86); pickle.dump(out, open('tm/comps.pkl', 'wb'))
low = im[clean & (im[..., 0] < 150) & (im[..., 2] > 66)]; h, e = np.histogram(low[:, 2], bins=np.arange(60, 185, 3)); print('B hist', list(zip(e[:-1].astype(int).tolist(), h.tolist())))
