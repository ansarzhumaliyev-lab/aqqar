"""stage 4: national mosaic -> web map tiles (EPSG:3857, z4..z9, webp). layers: raw (all darkening) and ai (darkening minus the natural part predicted by the model).
Block-wise, light on memory. Runs inside the persistent worker: render(blocks, outdir)"""
import os, math, json, glob, time
import numpy as np
from scipy import ndimage as ndi
from pyproj import Transformer
from PIL import Image, ImageDraw
from core import NP, PX, tile_transform, landcover

Z = 9; TS = 256; WORLD = TS * 2 ** Z; R0 = 6378137 * math.pi
RAMP = np.array([[0,255,255,255],[3,236,235,233],[6,211,208,204],[10,170,165,159],[15,125,119,113],[22,82,77,72],[30,43,40,37],[45,18,16,15],[200,18,16,15]], 'f4')
BUILT = np.array([238,140,98],'f4'); WATER = np.array([163,193,224],'f4'); FOREST = np.array([190,203,200],'f4'); NODATA = np.array([203,212,221],'f4')

def lon2px(lon): return (np.asarray(lon) + 180) / 360 * WORLD
def lat2px(lat): s = np.sin(np.radians(lat)); return (0.5 - np.log((1 + s) / (1 - s)) / (4 * math.pi)) * WORLD
def ramp(d):
    o = np.empty(d.shape + (3,), 'f4')
    for k in range(3): o[..., k] = np.interp(d, RAMP[:, 0], RAMP[:, k + 1])
    return o

class Mosaic:
    def __init__(self, compdir='comp', prob='pred'):
        self.tiles = {}
        for f in sorted(glob.glob(compdir + '/*.npz')):
            z = np.load(f)
            if 'D' not in z.files: continue
            t = os.path.basename(f)[:-4]; epsg = int(z['epsg']); tr = z['tr']; T = Transformer.from_crs(epsg, 4326, always_xy=True)
            xs = tr[2] + np.array([0, .5, 1, 0, 1, 0, .5, 1]) * 109800; ys = tr[5] - np.array([0, 0, 0, .5, .5, 1, 1, 1]) * 109800; lo, la = T.transform(xs, ys)
            self.tiles[t] = dict(f=f, epsg=epsg, tr=tr, box=(lon2px(lo).min(), lat2px(la).min(), lon2px(lo).max(), lat2px(la).max()), n=sum(m['ok'] for m in json.loads(str(z['meta']))))
        self.prob = prob; self.cache = {}
    def get(self, t):
        if t in self.cache: return self.cache[t]
        if len(self.cache) > 9: self.cache.pop(next(iter(self.cache)))
        q = self.tiles[t]; z = np.load(q['f']); D = np.where((z['D'] == -32768) | (z['cnt'] < min(3, q['n'])), np.nan, z['D'].astype('f4') / 100); lc = landcover(t, q['epsg'], q['tr'])
        p = f'{self.prob}/{t}.npz'; P = np.load(p)['P'].astype('f4') / 100 if os.path.exists(p) else np.zeros((NP, NP), 'f4')
        ok = np.isfinite(D); D0 = np.where(ok, D, 0); A0 = np.where(ok, np.maximum(D - P, 0), 0); w = ok.astype('f4')
        # close small holes (roads, forest belts, farms) from neighbours within ~1 km, keep large gaps empty
        g = lambda a: ndi.gaussian_filter(a, 3.0, truncate=2.5); gw = g(w); near = gw > 0.10; fillD = g(D0) / np.maximum(gw, 1e-3); fillA = g(A0) / np.maximum(gw, 1e-3)
        Df = np.where(ok, D0, np.where(near, fillD, 0)); Af = np.where(ok, A0, np.where(near, fillA, 0)); W = np.where(ok | near, 1., 0.).astype('f4')
        yy, xx = np.mgrid[0:NP, 0:NP]; edge = np.minimum(np.minimum(yy, xx), np.minimum(NP - 1 - yy, NP - 1 - xx)); feather = np.clip(edge / 40, 0.02, 1).astype('f4') * min(q['n'], 8)
        r = dict(D=Df.astype('f4'), A=Af.astype('f4'), W=W * feather, F=feather, built=lc['built'], water=lc['water'], tree=lc['tree'], T=Transformer.from_crs(4326, q['epsg'], always_xy=True)); self.cache[t] = r; return r
    def block(self, x0, y0, n):
        """RGB float images raw, ai and alpha for pixel window [x0,x0+n) x [y0,y0+n) at zoom Z"""
        hit = [t for t, q in self.tiles.items() if q['box'][0] < x0 + n and q['box'][2] > x0 and q['box'][1] < y0 + n and q['box'][3] > y0]
        S = {k: np.zeros((n, n), 'f4') for k in ('D', 'A', 'W', 'F', 'built', 'water', 'tree')}
        if hit:
            G = 17; gx = x0 + np.linspace(0, n, G); gy = y0 + np.linspace(0, n, G); lon = gx / WORLD * 360 - 180; lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * gy / WORLD)))); LO, LA = np.meshgrid(lon, lat); c = (np.arange(n) + .5) / n * (G - 1); cy, cx = np.meshgrid(c, c, indexing='ij')
            for t in hit:
                q = self.tiles[t]; r = self.get(t); X, Y = r['T'].transform(LO, LA); co = ndi.map_coordinates((X - q['tr'][2]) / PX - .5, [cy, cx], order=1); ro = ndi.map_coordinates((q['tr'][5] - Y) / PX - .5, [cy, cx], order=1)
                m = (co > 0) & (co < NP - 1) & (ro > 0) & (ro < NP - 1)
                if not m.any(): continue
                p = [ro[m], co[m]]; f = lambda a, o=1: ndi.map_coordinates(a, p, order=o); w = f(r['W']); F = f(r['F'])
                S['D'][m] += f(r['D']) * w; S['A'][m] += f(r['A']) * w; S['W'][m] += w; S['F'][m] += F
                for k in ('built', 'water', 'tree'): S[k][m] += f(r[k]) * F
        F = np.maximum(S['F'], 1e-6); W = np.maximum(S['W'], 1e-6); cover = np.clip(S['W'] / F, 0, 1)[..., None]; out = {}
        b, wa, tr = [(S[k] / F)[..., None] for k in ('built', 'water', 'tree')]; base = NODATA + (FOREST - NODATA) * np.clip(tr * 1.6, 0, 1)
        for k in ('D', 'A'):
            rgb = ramp(np.clip(S[k] / W, 0, 60)); rgb = base + (rgb - base) * cover; rgb = rgb + (WATER - rgb) * np.clip(wa * 1.7 - .2, 0, 1); rgb = rgb + (BUILT - rgb) * np.clip(b * 1.7 - .15, 0, 1) * .92; out[k] = np.where(S['F'][..., None] > 1e-5, rgb, NODATA)
        return out

def country_mask(x0, y0, n, polys, ss=2):
    im = Image.new('L', (n * ss, n * ss), 0); d = ImageDraw.Draw(im)
    for ring, hole in polys:
        p = [((x - x0) * ss, (y - y0) * ss) for x, y in ring]; d.polygon(p, fill=0 if hole else 255)
    return np.asarray(im.resize((n, n), Image.BOX))

def load_country(f='../geo/kz_adm0.geojson'):
    g = json.load(open(f, encoding='utf-8')); G = g['features'][0]['geometry'] if 'features' in g else g['geometry']; P = G['coordinates'] if G['type'] == 'MultiPolygon' else [G['coordinates']]; out = []
    for poly in P:
        for i, ring in enumerate(poly): a = np.array(ring); out.append((np.c_[lon2px(a[:, 0]), lat2px(a[:, 1])], i > 0))
    return out

def render(out='tiles', compdir='comp', prob='pred', part=(0, 1), q=78, budget=1e9, block=4):
    """writes z9 tiles block by block (block x block tiles); returns True when finished"""
    t0 = time.time(); M = Mosaic(compdir, prob); polys = load_country(); tx0, tx1 = int(lon2px(46.4) // TS), int(lon2px(87.4) // TS); ty0, ty1 = int(lat2px(55.5) // TS), int(lat2px(40.5) // TS); jobs = [(a, b) for b in range(ty0, ty1 + 1, block) for a in range(tx0, tx1 + 1, block)][part[0]::part[1]]; made = 0
    for a, b in jobs:
        flag = f'{out}/.done_{a}_{b}'
        if os.path.exists(flag): continue
        if time.time() - t0 > budget: print('budget reached, tiles', made); return False
        n = TS * block; al = country_mask(a * TS, b * TS, n, polys)
        if al.max() > 0:
            I = M.block(a * TS, b * TS, n)
            for k, name in (('D', 'raw'), ('A', 'ai')):
                im = np.dstack([np.clip(I[k], 0, 255).astype('u1'), al])
                for i in range(block):
                    for j in range(block):
                        s = im[i * TS:(i + 1) * TS, j * TS:(j + 1) * TS]
                        if s[..., 3].max() == 0: continue
                        p = f'{out}/{name}/{Z}/{a + j}'; os.makedirs(p, exist_ok=True); Image.fromarray(s, 'RGBA').save(f'{p}/{b + i}.webp', quality=q, method=4); made += 1
        os.makedirs(out, exist_ok=True); open(flag, 'w').close()
    print('z9 done, new tiles', made, 'sec', round(time.time() - t0)); return True

def pyramid(out='tiles', q=80):
    for name in ('raw', 'ai'):
        for z in range(Z - 1, 3, -1):
            src = {tuple(map(int, (os.path.basename(os.path.dirname(f)), os.path.basename(f)[:-5]))): f for f in glob.glob(f'{out}/{name}/{z + 1}/*/*.webp')}; par = {(x // 2, y // 2) for x, y in src}
            for x, y in par:
                A = np.zeros((512, 512, 4), 'f4')
                for i in (0, 1):
                    for j in (0, 1):
                        f = src.get((2 * x + j, 2 * y + i))
                        if f: A[i * 256:(i + 1) * 256, j * 256:(j + 1) * 256] = np.asarray(Image.open(f).convert('RGBA'), 'f4')
                al = A[..., 3:4]; B = (A[..., :3] * al).reshape(256, 2, 256, 2, 3).sum((1, 3)); W = al.reshape(256, 2, 256, 2, 1).sum((1, 3)); rgb = B / np.maximum(W, 1e-3); p = f'{out}/{name}/{z}/{x}'; os.makedirs(p, exist_ok=True)
                Image.fromarray(np.dstack([np.clip(rgb, 0, 255), W[..., 0] / 4]).astype('u1'), 'RGBA').save(f'{p}/{y}.webp', quality=q, method=4)
            print(name, 'z', z, len(par))
