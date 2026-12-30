"""ground check: 20 m darkening profile around Karaganda CHP-3 against published dust load (samples of 2014-2022)"""
from facts import *
from core import *
def lc20(epsg, box, n=1400):
    T = Affine(20, 0, box[0], 0, -20, box[3]); lo, la = Transformer.from_crs(epsg, 4326, always_xy=True).transform([box[0], box[2], box[0], box[2]], [box[1], box[1], box[3], box[3]]); full = np.zeros((n * 2, n * 2), 'u1')
    for c in {(math.floor(b / 3) * 3, math.floor(a / 3) * 3) for a, b in zip(lo, la)}:
        with rasterio.open(f'wc/N{c[0]:02d}E{c[1]:03d}.tif') as s, WarpedVRT(s, crs=f'EPSG:{epsg}', transform=T * Affine.scale(.5), width=n * 2, height=n * 2, resampling=Resampling.nearest, nodata=0) as v: a = v.read(1); full = np.where(full == 0, a, full)
    f = lambda m: m.reshape(n, 2, n, 2).mean((1, 3)); return dict(open=f((full == 30) | (full == 40) | (full == 60)), built=f(full == 50), tree=f((full == 10) | (full == 20)), water=f(full == 80))
def stack(t='MGRS-43UCR', pre='kar'):
    z = np.load(f'comp/{t}.npz'); epsg = int(z['epsg']); tr = z['tr']; M = masks(landcover(t, epsg, tr)); out = []; ids = []; box = None
    for f in sorted(glob.glob(f'fr/{pre}_*.npz')):
        i = os.path.basename(f)[len(pre) + 1:-4]; w = np.load(f); box = w['box']; s = dict(id=i, base=next((q['base'] for q in json.load(open('scan/plan.json', encoding='utf-8')) if q.get('id') == i), None)) if False else None
        S = PLAN[i]; r = darkening(S, M)
        if r is None: continue
        off = offset_dn(S, np.load(f"scan/npz/{i}.npz")); g, rr, n, sw = [(w[k].astype('f4') - off) / 1e4 for k in 'grns']; ok = (w['g'] > 0) & np.isin(w['c'], [5, 7, 11]); vis = (g + rr) / 2; nd = (g - sw) / np.maximum(g + sw, 1e-3); N = vis.shape[0]
        X = (box[0] + (np.arange(N) + .5) * 20 - tr[2]) / PX - .5; Y = (tr[5] - (box[3] - (np.arange(N) + .5) * 20)) / PX - .5; yy, xx = np.meshgrid(Y, X, indexing='ij'); R = ndi.map_coordinates(r['refmap'], [yy, xx], order=1, mode='nearest'); D = 1 - vis / R - r['bias']; out.append(np.where(ok & (nd > .45) & (g > .2), D, np.nan).astype('f4')); ids.append(i)
    return np.stack(out), ids, box, epsg
PLAN = {}
def _plan():
    L = json.load(open('scan/plan.json', encoding='utf-8')); it = L.values() if isinstance(L, dict) else L
    for q in it:
        for s in (q if isinstance(q, list) else [q]):
            if isinstance(s, dict) and 'id' in s: PLAN[s['id']] = s
_plan()
