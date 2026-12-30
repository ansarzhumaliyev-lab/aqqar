import numpy as np, sys, pickle
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')
im = np.asarray(Image.open('dlwork/tm17_0.jpeg').convert('RGB')).astype('f4'); L = im @ np.array([.3, .59, .11], 'f4'); H, W = L.shape; z = np.load('tm/soot_px.npz'); P2 = z['P2']
blk = L < 105; blk[:5] = blk[-5:] = False; blk[:, :5] = blk[:, -5:] = False; lab, n = ndi.label(blk, np.ones((3, 3))); clean = ~ndi.binary_dilation(L < 120, iterations=3); near = np.zeros((H, W), bool)
for x, y in P2: near[max(0, int(y) - 13):int(y) + 5, max(0, int(x) - 13):int(x) + 14] = True
out = {}; o = Image.fromarray(im.astype('u1')).resize((W * 2, H * 2), Image.LANCZOS); d = ImageDraw.Draw(o); ft = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 24)
def grade(q): return 2 if q[2] > 92 else 5 if q[0] < 165 else 10 if q[1] > 229 or q[0] < 240 and q[1] > 205 else 15 if q[1] > 205 else 20 if q[1] > 180 else 25 if q[1] > 145 else 30
for i, s in enumerate(ndi.find_objects(lab), 1):
    h_, w_ = s[0].stop - s[0].start, s[1].stop - s[1].start
    if max(h_, w_) < 9: continue
    s2 = np.s_[max(0, s[0].start - 8):s[0].stop + 8, max(0, s[1].start - 8):s[1].stop + 8]; m = lab[s2] == i
    if m.sum() < 9 or near[s2][m].mean() > .4 or m.sum() > 3.6 * max(h_, w_): continue
    ring = ndi.binary_dilation(m, iterations=6) & clean[s2]
    if ring.sum() < 15: continue
    q = np.median(im[s2][ring], 0); g = grade(q); out[i] = g; y, x = np.nonzero(m); k = len(y) // 2; X, Y = x[k] + s2[1].start, y[k] + s2[0].start; col = {2: (0, 0, 255), 5: (0, 110, 110), 10: (200, 0, 200), 15: (255, 0, 0), 20: (0, 0, 0), 25: (90, 0, 0), 30: (255, 255, 255)}[g]
    if max(h_, w_) >= 16: d.text((2 * X + 6, 2 * Y - 12), f'{i}:{g}', fill=col, font=ft)
print('components', len(out), {g: sum(v == g for v in out.values()) for g in (2, 5, 10, 15, 20, 25, 30)}); o.save('shots/tm_soot_iso.jpg', quality=85); pickle.dump(out, open('tm/soot_iso.pkl', 'wb')); np.save('tm/soot_lab.npy', lab.astype('i4'))
