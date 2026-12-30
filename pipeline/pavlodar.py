"""check against published snow samples inside Pavlodar (Faurat et al. 2025, January 2023): 10 m windows of five clear dates, 12 settings -> out/pavlodar.json
Input: fr/*.npz (made by fr_get.py), scan/pavlodar_jan23.json, ../research/ground/pavlodar_snow_dust_2023.csv (coordinates digitised from the figure, error about 300 m)"""
import sys; sys.stdout.reconfigure(encoding='utf-8')
from core import *
import pandas as pd
from scipy.stats import spearmanr
def main():
    PL = {s['id']: s for s in json.load(open('scan/pavlodar_jan23.json'))}; Pv = pd.read_csv('../research/ground/pavlodar_snow_dust_2023.csv')
    Pv['x'], Pv['y'] = Transformer.from_crs(4326, 32643, always_xy=True).transform(Pv.lon.values, Pv.lat.values); FR = {}
    for f in sorted(glob.glob('fr/*.npz')):
        if os.path.basename(f)[:-4] not in PL: continue
        sid = os.path.basename(f)[:-4]; s = PL[sid]; r = darkening(s, masks(landcover(s['tile'], s['epsg'], s['tr'])))
        if r is None: continue
        z = np.load(f); g, rr, n = [z[k].astype('f4') / 1e4 for k in 'grn']; up = lambda a, t: np.kron(a, np.ones((2, 2), t))[:g.shape[0], :g.shape[1]]; FR[sid] = dict(g=g, r=rr, n=n, s=up(z['s'], 'u2').astype('f4') / 1e4, c=up(z['c'], 'u1'), box=z['box'], ref=r, s_=s)
    def pt(sid, px, py, R, qv):
        """darkening of open snow inside a circle of R metres, by a given percentile of brightness"""
        F = FR[sid]; b = F['box']; ci, ri = (px - b[0]) / 10, (b[3] - py) / 10; w = int(R / 10); h_, w_ = F['g'].shape
        if not (w <= ci < w_ - w and w <= ri < h_ - w): return np.nan
        s = np.s_[int(ri) - w:int(ri) + w + 1, int(ci) - w:int(ci) + w + 1]; yy, xx = np.mgrid[-w:w + 1, -w:w + 1]; circ = np.hypot(yy, xx) <= w; g, r, n, sw, c = [F[k][s] for k in ('g', 'r', 'n', 's', 'c')]
        nd = (g - sw) / np.maximum(g + sw, 1e-3); cl = np.isin(c, [8, 9, 10, 3]) if F['ref']['snow'] < .9 else np.zeros_like(circ)
        if cl[circ].mean() > .3: return np.nan
        ok = circ & (nd > .55) & (g > .12) & ((n - r) / np.maximum(n + r, .01) < .12)
        if ok.sum() < .08 * circ.sum(): return np.nan
        tr = F['s_']['tr']; ref = F['ref']['refmap'][min(NP - 1, max(0, int((tr[5] - py) / PX))), min(NP - 1, max(0, int((px - tr[2]) / PX)))]; return 100 * (1 - np.percentile(((g + r) / 2)[ok], qv) / ref)
    out = []
    for R in (100, 150, 250, 400):
        for qv in (50, 75, 90):
            T = pd.DataFrame({sid: [pt(sid, a, b, R, qv) if np.isfinite(a) else np.nan for a, b in zip(Pv.x, Pv.y)] for sid in FR}); v = T.T.groupby(lambda s: s[10:18]).mean().T.mean(axis=1); m = np.isfinite(v) & Pv.lat.notna(); r = spearmanr(v[m], Pv.dust_load_mg_m2_day[m]); out.append(dict(radius_m=R, percentile=qv, n=int(m.sum()), rho=round(float(r[0]), 2), p=round(float(r[1]), 3)))
    o = dict(settings=out, n=max(x['n'] for x in out), rho_min=min(x['rho'] for x in out), rho_max=max(x['rho'] for x in out)); json.dump(o, open('out/pavlodar.json', 'w'), indent=1); return o
if __name__ == '__main__': print(main())
