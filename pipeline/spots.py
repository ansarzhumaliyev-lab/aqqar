"""stage 6: dark spots far from settlements + snow around big plants. One pass over the tiles. args: k n  -> out/spots_k.pkl"""
import sys, time, pickle; sys.stdout.reconfigure(encoding='utf-8')
from core import *
import glob
f2 = lambda a: np.where(a == -32768, np.nan, a.astype('f4') / 100)

def plants():
    """OSM plants and factories: centre from the element or its bounding box"""
    o = []
    for e in json.load(open('../geo/osm/plants.json', encoding='utf-8'))['elements']:
        b = e.get('bounds'); la, lo = ((b['minlat'] + b['maxlat']) / 2, (b['minlon'] + b['maxlon']) / 2) if b else (e.get('lat'), e.get('lon'))
        if la: o.append((e['type'][0] + str(e['id']), la, lo))
    return o

def tile(t, PL, thr=10., amin=3., far=10.):
    z = np.load(f'comp/{t}.npz')
    if 'D' not in z.files: return [], []
    ns = sum(m['ok'] for m in json.loads(str(z['meta']))); D = f2(z['D']); D[z['cnt'] < min(3, ns)] = np.nan; epsg = int(z['epsg']); lc = landcover(t, epsg, z['tr']); M = masks(lc); p = f'pred/{t}.npz'; P = np.load(p)['P'].astype('f4') / 100 if os.path.exists(p) else np.zeros((NP, NP), 'f4'); R = D - P; ok = np.isfinite(R); rem = M['remote'] & ok; tr = tile_transform(z['tr'])
    if rem.sum() < 1500: return [], []
    r50 = float(np.median(R[rem])); R = R - r50; sm = ndi.gaussian_filter(np.where(ok, R, 0), 1.2) / np.maximum(ndi.gaussian_filter(ok.astype('f4'), 1.2), .2); hot = ok & (sm > thr); hot = ndi.binary_closing(np.pad(hot, 2), iterations=1)[2:-2, 2:-2]; lab, n = ndi.label(hot, structure=np.ones((3, 3))); inv = Transformer.from_crs(epsg, 4326, always_xy=True); S = []; Q = []
    if n:
        ar = ndi.sum(hot, lab, np.arange(1, n + 1)) * KM * KM
        for k in np.flatnonzero(ar >= amin) + 1:
            m = lab == k; yy, xx = np.nonzero(m); w = np.maximum(np.nan_to_num(R[m]), .1); cy, cx = (yy * w).sum() / w.sum(), (xx * w).sum() / w.sum(); i = int(np.argmin((yy - cy) ** 2 + (xx - cx) ** 2)); d = float(M['dt'][m].min())
            if d < far: continue
            v = R[m & ok]; mm = m & ok; stk = f2(z['stack']); per = [float(np.nanmedian(s[mm])) for s in stk if np.isfinite(s[mm]).sum() > 20]; lo, la = inv.transform(*(tr * (xx[i] + .5, yy[i] + .5))); S.append(dict(tile=t, lat=la, lon=lo, area=float(ar[k - 1]), d=float(np.median(v)), raw=float(np.median(D[mm])), nat=float(np.median(P[mm])), top=float(np.percentile(v, 95)), dtown=d, dvil=float(M['dv'][m].min()), ns=ns, seen=len(per), agree=float(np.mean(np.array(per) > thr * .6)) if per else 0., elong=float(np.sqrt(np.linalg.eigvalsh(np.cov(np.vstack([yy, xx])) + np.eye(2) * .1)).max() / max(1e-3, np.sqrt(np.linalg.eigvalsh(np.cov(np.vstack([yy, xx])) + np.eye(2) * .1)).min())), dn=float(np.nanmedian(f2(z['Dn'])[mm])), tree=float(ndi.uniform_filter(lc['tree'], 5)[m].mean()), wat=float(ndi.uniform_filter(lc['water'], 9)[m].mean()), wet=float(ndi.uniform_filter(lc['wet'], 5)[m].mean())))
    x, y = Transformer.from_crs(4326, epsg, always_xy=True).transform([p[2] for p in PL], [p[1] for p in PL]); c, r = (np.array(x) - tr.c) / PX, (tr.f - np.array(y)) / PX
    for i in np.flatnonzero((c > 8) & (c < NP - 8) & (r > 8) & (r < NP - 8)):
        a, b = int(r[i]), int(c[i]); w = int(6 / KM) + 1; s = np.s_[max(0, a - w):a + w, max(0, b - w):b + w]; yy, xx = np.mgrid[s[0], s[1]]; dd = np.hypot(yy - r[i], xx - c[i]) * KM; yy = None; o = dict(id=PL[i][0], tile=t, ns=ns, edge=min(a, b, NP - a, NP - b) * KM)
        for q, (u, v) in dict(d3=(0, 3), d1=(0, 1.5), d6=(3, 6)).items(): m = ok[s] & (dd[:ok[s].shape[0], :ok[s].shape[1]] >= u) & (dd[:ok[s].shape[0], :ok[s].shape[1]] < v); o[q] = round(float(np.median(R[s][m])), 2) if m.sum() >= 25 else None; o['n' + q[1]] = int(m.sum())
        Q.append(o)
    return S, Q

if __name__ == '__main__':
    k, n = int(sys.argv[1]), int(sys.argv[2]); T = sorted(os.path.basename(f)[:-4] for f in glob.glob('comp/MGRS-*.npz') if 'tmp' not in f)[k::n]; PL = plants(); A, B = [], []; t0 = time.time()
    for j, t in enumerate(T):
        a, b = tile(t, PL); A += a; B += b
        if j % 20 == 0: print(j + 1, len(T), 'spots', len(A), 'sec', round(time.time() - t0), flush=True)
    pickle.dump((A, B), open(f'out/spots_{k}.pkl', 'wb')); print('DONE spots', len(A), 'plants', len(B), 'sec', round(time.time() - t0))
