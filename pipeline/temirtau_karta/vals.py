"""value of suspended matter (mg/l) at every numbered sample point of the printed map: isolines (exact) + colour (between them)"""
import numpy as np, sys, pickle, json
from scipy import ndimage as ndi
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
im = np.asarray(Image.open('dlwork/tm15_0.jpeg').convert('RGB')).astype('f4'); L = im @ np.array([.3, .59, .11], 'f4'); H, W = L.shape; dots = np.load('tm/dots.npy'); C = pickle.load(open('tm/comps.pkl', 'rb')); z = np.load('tm/bg.npz'); lab, bg = z['lab'], z['bg']
# extra dots seen on the map but missed by the detector (dark ring too close), picture coordinates of the 2x view
extra = np.array([(1589, 731), (1697, 729), (1910, 868), (1746, 912), (1785, 934), (175, 1238)]) * 1.1474 / 2; P = np.r_[dots, [e for e in extra if np.hypot(*(dots - e).T).min() > 5]]; print('points', len(P))
iso = np.zeros((H, W)); 
for c, v in C.items():
    if c == 1: continue
    iso[lab == c] = v[3]
# at sample 169 the 250 and 500 lines touch each other and form one component: its northern loop is the 250 line
k_ = 1.1474 / 2; loop = np.zeros((H, W), bool); loop[int(630 * k_):int(806 * k_), int(860 * k_):int(1180 * k_)] = True; iso[loop & (iso == 500)] = 250
# the frame component (1) also holds the isolines that touch the border: give them values by the colour next to them (work inside bounding boxes, not on the whole picture)
m1 = lab == 1; m1[:4] = m1[-4:] = False; m1[:, :4] = m1[:, -4:] = False; s1, n1 = ndi.label(m1, np.ones((3, 3))); clean = ~ndi.binary_dilation(L < 120, iterations=3); print('border components', n1, flush=True)
def grade(q): return 250 if q[0] < 115 else 500 if q[0] < 205 else 1000 if q[1] > 226 else 2000 if q[1] > 203 else 3000 if q[1] > 178 else 4000 if q[1] > 160 else 5000 if q[1] > 142 else 6000
for i, o in enumerate(ndi.find_objects(s1), 1):
    o2 = np.s_[max(0, o[0].start - 8):o[0].stop + 8, max(0, o[1].start - 8):o[1].stop + 8]; m = s1[o2] == i
    if m.sum() < 25: continue
    ring = ndi.binary_dilation(m, iterations=6) & clean[o2]
    if ring.sum() < 20: continue
    q = np.median(im[o2][ring], 0); iso[o2][m] = grade(q); print('border line', i, grade(q), q.round(0).tolist(), int(m.sum()), [int(v * 1.743) for v in (o[1].start, o[0].start, o[1].stop, o[0].stop)], flush=True)
# shorter pieces of isolines (a line is cut where its label stands): elongated dark components away from the point numbers
near = np.zeros((H, W), bool)
for x, y in P: near[max(0, int(y) - 13):int(y) + 5, max(0, int(x) - 13):int(x) + 14] = True
have = iso > 0; add = 0
for i, o in enumerate(ndi.find_objects(lab), 1):
    if i == 1 or i in C: continue
    h_, w_ = o[0].stop - o[0].start, o[1].stop - o[1].start
    if max(h_, w_) < 9: continue
    o2 = np.s_[max(0, o[0].start - 8):o[0].stop + 8, max(0, o[1].start - 8):o[1].stop + 8]; m = lab[o2] == i
    if m.sum() < 9 or near[o2][m].mean() > .4 or m.sum() > 3.2 * max(h_, w_): continue
    ring = ndi.binary_dilation(m, iterations=6) & clean[o2]
    if ring.sum() < 15: continue
    q = np.median(im[o2][ring], 0); iso[o2][m] = grade(q); add += 1
print('short pieces added', add)
# colour scale: value along the ramp; anchors are the isoline colours, the ends are extrapolated by the same log steps
A = [(60, (135, 197, 172)), (100, (112, 186, 132)), (170, (92, 172, 88)), (250, (93, 171, 66)), (350, (108, 177, 61)), (500, (135, 184, 59)), (600, (175, 205, 57)), (750, (240, 230, 55)), (1000, (243, 232, 55)), (2000, (245, 222, 49)), (3000, (243, 196, 47)), (4000, (238, 173, 47)), (5000, (233, 153, 50)), (6000, (236, 136, 47)), (7000, (233, 118, 48))]
vs = np.array([a[0] for a in A], 'f8'); cs = np.array([a[1] for a in A], 'f8'); t = np.linspace(0, len(A) - 1, 1401); rc = np.stack([np.interp(t, np.arange(len(A)), cs[:, k]) for k in range(3)], 1); rv = np.exp(np.interp(t, np.arange(len(A)), np.log(vs)))
def colour_value(q): d = ((rc - q) ** 2).sum(1); return rv[np.argmin(d)], float(np.sqrt(d.min()))
# fixed values on isolines, colour everywhere else as a weak constraint -> smooth field between the lines (Laplace with data term)
Vc = np.zeros((H, W)); flat = bg.reshape(-1, 3); idx = np.zeros(H * W, int); dm = np.zeros(H * W)
for a in range(0, H * W, 40000): d = ((flat[a:a + 40000, None, :] - rc[None, ::7, :]) ** 2).sum(2); idx[a:a + 40000] = d.argmin(1); dm[a:a + 40000] = np.sqrt(d.min(1))
Vc = np.log(rv[::7])[idx].reshape(H, W); yel = (np.exp(Vc) > 620) & (np.exp(Vc) < 2100); w = np.where(yel, .002, .05); fix = iso > 0; F = np.where(fix, np.log(np.maximum(iso, 1)), Vc); T = Vc.copy()
def relax(F, T, w, fix, n):
    F0 = F.copy()
    for it in range(n):
        a = np.pad(F, 1, mode='edge'); G = ((a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]) / 4 + w * T) / (1 + w); G[fix] = F0[fix]; F = G
    return F
lev = [8, 4, 2, 1]; prev = None
for k in lev:                                                        # coarse to fine
    h, wd = H // k, W // k; cut = lambda a: a[:h * k, :wd * k].reshape(h, k, wd, k); fx = cut(fix).any((1, 3)); sm = cut(np.where(fix, F, 0.)).sum((1, 3)); ct = cut(fix.astype('f4')).sum((1, 3)); Fk = np.where(fx, sm / np.maximum(ct, 1), 0.); Tk = cut(T).mean((1, 3)); wk = np.minimum(cut(w).mean((1, 3)) * k * k, 4.)
    st = Tk if prev is None else np.kron(prev, np.ones((2, 2)))[:h, :wd] if np.kron(prev, np.ones((2, 2))).shape[0] >= h and np.kron(prev, np.ones((2, 2))).shape[1] >= wd else np.pad(np.kron(prev, np.ones((2, 2))), ((0, 2), (0, 2)), mode='edge')[:h, :wd]
    prev = relax(np.where(fx, Fk, st), Tk, wk, fx, {8: 800, 4: 500, 2: 250, 1: 80}[k]); print('level', k, prev.shape, flush=True)
F = prev
val = np.exp(F); np.save('tm/field.npy', val.astype('f4')); v = np.array([val[int(round(y)), int(round(x))] for x, y in P]); vc = np.array([np.exp(Vc[int(round(y)), int(round(x))]) for x, y in P]); print('\nvalues pct', np.percentile(v, [0, 10, 25, 50, 75, 90, 100]).round(0)); R = pickle.load(open('tm/reg.pkl', 'rb')); xy = np.c_[P, np.ones(len(P))] @ R['Ai'].T; xy = xy[:, :2] + R['c0']; np.savez('tm/points.npz', px=P, x=xy[:, 0], y=xy[:, 1], v=v, vc=vc)
for a in [(1147, 942), (84, 1225), (54, 324), (497, 826), (1793, 747), (600, 780), (1100, 762)]: x, y = a[0] * 1.1474 / 2, a[1] * 1.1474 / 2; j = np.argmin(np.hypot(P[:, 0] - x, P[:, 1] - y)); print(a, 'dot', (P[j] / 1.1474 * 2).round(0), 'value', round(v[j]), 'by colour', round(vc[j]))

from PIL import ImageDraw, ImageFont
o = Image.fromarray(np.full((H * 2, W * 2, 3), 255, 'u1')); a_ = np.asarray(o).copy(); col = {250: (0, 0, 220), 500: (0, 140, 140), 1000: (200, 0, 200), 2000: (230, 0, 0), 3000: (0, 0, 0), 4000: (120, 60, 0), 5000: (90, 90, 90), 6000: (255, 140, 0)}; up = np.kron(iso, np.ones((2, 2)))
for g_, c_ in col.items(): a_[up == g_] = c_
o = Image.fromarray(a_); d_ = ImageDraw.Draw(o); ft = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 19)
for (x, y), q in zip(P, v): d_.ellipse([2 * x - 3, 2 * y - 3, 2 * x + 3, 2 * y + 3], fill=(0, 0, 0)); d_.text((2 * x, 2 * y - 24), str(int(round(q))), fill=(0, 0, 0), font=ft, anchor='ma')
o.save('shots/tm_vals.png')
