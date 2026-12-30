import numpy as np, sys, pickle
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')
z = np.load('tm/soot_px.npz'); P2, m, bg = z['P2'], z['matched'], z['bg']; lab = np.load('tm/soot_lab.npy'); C = pickle.load(open('tm/soot_iso.pkl', 'rb')); C[1268] = 10; C.pop(1265, None); H, W = lab.shape; lut = np.zeros(lab.max() + 1); 
for i, g in C.items(): lut[i] = g
iso = lut[lab]; A = [(.6, (137, 198, 174)), (1.2, (125, 189, 152)), (2, (110, 179, 129)), (3.3, (92, 172, 84)), (5, (104, 174, 62)), (7, (150, 192, 59)), (8.5, (205, 215, 56)), (10, (234, 228, 54)), (12, (247, 236, 46)), (15, (248, 222, 46)), (20, (244, 192, 46)), (25, (237, 158, 50)), (30, (239, 118, 46)), (32, (230, 103, 42))]
vs = np.array([a[0] for a in A], 'f8'); cs = np.array([a[1] for a in A], 'f8'); t = np.linspace(0, len(A) - 1, 200); rc = np.stack([np.interp(t, np.arange(len(A)), cs[:, k]) for k in range(3)], 1).astype('f4'); rv = np.interp(t, np.arange(len(A)), np.log(vs)); flat = bg.reshape(-1, 3); idx = np.zeros(H * W, int)
for a in range(0, H * W, 40000): idx[a:a + 40000] = ((flat[a:a + 40000, None, :] - rc[None]) ** 2).sum(2).argmin(1)
Vc = rv[idx].reshape(H, W); fix = iso > 0; F = np.where(fix, np.log(np.maximum(iso, .5)), Vc); yel = (np.exp(Vc) > 9.5) & (np.exp(Vc) < 15.5); w = np.where(yel, .002, .05)
def relax(F, T, w, fix, n):
    F0 = F.copy()
    for it in range(n): a = np.pad(F, 1, mode='edge'); G = ((a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]) / 4 + w * T) / (1 + w); G[fix] = F0[fix]; F = G
    return F
prev = None
for k in (8, 4, 2, 1):
    h, wd = H // k, W // k; cut = lambda a: a[:h * k, :wd * k].reshape(h, k, wd, k); fx = cut(fix).any((1, 3)); sm = cut(np.where(fix, F, 0.)).sum((1, 3)); ct = cut(fix.astype('f4')).sum((1, 3)); Fk = np.where(fx, sm / np.maximum(ct, 1), 0.); Tk = cut(Vc).mean((1, 3)); wk = np.minimum(cut(w).mean((1, 3)) * k * k, 4.); st = Tk if prev is None else np.pad(np.kron(prev, np.ones((2, 2))), ((0, 2), (0, 2)), mode='edge')[:h, :wd]; prev = relax(np.where(fx, Fk, st), Tk, wk, fx, {8: 600, 4: 400, 2: 200, 1: 60}[k])
val = np.exp(prev); s = np.array([val[min(H - 1, int(round(y))), min(W - 1, int(round(x)))] for x, y in P2]); print('soot pct', np.percentile(s[m], [0, 10, 25, 50, 75, 90, 100]).round(1)); b = 'sci/out/tm_points.npz'; q = dict(np.load(b)); q['soot'] = s; q['real'] = m; np.savez(b, **q); print('real sample points', int(m.sum()), 'false dots', [tuple(np.round(p)) for p in q['px'][~m]])
o = Image.fromarray(np.full((H * 2, W * 2, 3), 255, 'u1')); a_ = np.asarray(o).copy(); up = np.kron(iso, np.ones((2, 2)))
for g_, c_ in {2: (0, 0, 220), 5: (0, 140, 140), 10: (200, 0, 200), 15: (230, 0, 0), 20: (0, 0, 0), 25: (120, 60, 0), 30: (255, 140, 0)}.items(): a_[up == g_] = c_
o = Image.fromarray(a_); d_ = ImageDraw.Draw(o); ft = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 21)
for (x, y), v in zip(P2, s): d_.ellipse([2 * x - 3, 2 * y - 3, 2 * x + 3, 2 * y + 3], fill=(0, 0, 0)); d_.text((2 * x, 2 * y - 25), f'{v:.1f}', fill=(0, 0, 0), font=ft, anchor='ma')
o.save('shots/tm_soot_vals.png')
from scipy.stats import spearmanr; print('soot vs suspended matter', spearmanr(q['v'][m], s[m]))
