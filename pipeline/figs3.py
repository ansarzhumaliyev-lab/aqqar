"""pictures for slides, poster and video: real satellite photos and dark-background maps"""
from figs2 import *
from PIL import Image, ImageDraw, ImageFont
from rasterio.windows import from_bounds
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', AWS_NO_SIGN_REQUEST='YES', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')

def crop(sid, lat, lon, w, h, res=20, plan='scan/plan.json'):
    """true-colour window w x h km around a point at 20 m (or 10 m) from the public scene files"""
    P = next(q for q in json.load(open(plan, encoding='utf-8'))['plan'] if q['id'] == sid); fn = f'fr/rgb_{sid}_{lat:.3f}_{lon:.3f}_{w:g}x{h:g}_{res}.npz'
    if not os.path.exists(fn):
        x, y = Transformer.from_crs(4326, P['epsg'], always_xy=True).transform(lon, lat); box = (x - w * 500, y - h * 500, x + w * 500, y + h * 500); n = (int(h * 1000 / res), int(w * 1000 / res))
        def rd(b):
            with rasterio.open(P['href']['green'].replace('B03.tif', b + '.tif')) as s: return s.read(1, window=from_bounds(*box, transform=s.transform), out_shape=n, boundless=True, fill_value=0, resampling=Resampling.average)
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(3) as ex: r, g, b = ex.map(rd, ('B04', 'B03', 'B02'))
        np.savez_compressed(fn, r=r, g=g, b=b)
    z = np.load(fn); off = offset_dn(P, np.load(f'scan/npz/{sid}.npz')); return np.dstack([(z[k].astype('f4') - off) / 1e4 for k in 'rgb'])

def tone(I, lo=.12, hi=.95, g=.95): return (np.clip((I - lo) / (hi - lo), 0, 1) ** g * 255).astype('u1')

def dots(S, n=6215, k=70, dark=True):
    """one dot = one settlement of the country, blue dots = those with an official air post"""
    W = 133; H = 47; rng = np.random.default_rng(7); f, a = plt.subplots(figsize=(13.3, 4.66)); f.patch.set_alpha(0); i = np.arange(n); x, y = i % W, i // W; on = np.zeros(n, bool); on[rng.choice(n, k, replace=False)] = True; a.scatter(x[~on], -y[~on], s=9, color='#5a6b7d' if dark else '#c3cbd3', lw=0); a.scatter(x[on], -y[on], s=52, color='#ffffff' if dark else BLUE, lw=0); a.set_xlim(-1, W); a.set_ylim(-H - .5, 1); a.axis('off'); f.subplots_adjust(0, 0, 1, 1); p = f"fig/dots_{'dark' if dark else 'light'}.png"; f.savefig(p, dpi=200, transparent=True); plt.close(f); return p

OUT = '../office/img/'
def _field(w, h, src, noise=.35, seed=3):
    """drawn darkness field (percent) from a list of sources (x, y, strength, radius, stretch, shift)"""
    yy, xx = np.mgrid[0:h, 0:w].astype('f4'); D = np.zeros((h, w), 'f4')
    for x, y, a, r, k, sh in src:
        dx = xx - x; q = np.where(dx > 0, dx / k, dx / (2 - 1 / k) if k > 1 else dx); D += a * np.exp(-np.hypot(q - 0 * sh, yy - y) / r)
    n = ndi.gaussian_filter(np.random.default_rng(seed).normal(size=(h, w)), 5); n = n / n.std() * noise; return np.clip(D + n + .5, 0, 45)
def picto(w=1386, h=540):
    """six small drawings for the six predictions (schemes, not data)"""
    E = tuple(int(EMB[i:i + 2], 16) for i in (1, 3, 5)); B = tuple(int(BLUE[i:i + 2], 16) for i in (1, 3, 5)); cy = h // 2
    def base(src, **k): return Image.fromarray(np.clip(ramp(_field(w, h, src, **k)), 0, 255).astype('u1'))
    def town(d, x, y, r, c=E):
        rng = np.random.default_rng(int(x)); s = max(5, r // 3)
        for a in range(-r, r, s + 3):
            for b in range(-r, r, s + 3):
                if a * a + b * b < r * r and rng.random() > .15: d.rectangle([x + a, y + b, x + a + s, y + b + s], fill=c)
    P = []
    im = base([(w * .5, cy, 34, 120, 1, 0)]); d = ImageDraw.Draw(im); [d.ellipse([w * .5 - r, cy - r, w * .5 + r, cy + r], outline=B, width=4) for r in (90, 170, 250)]; town(d, w * .5, cy, 40); P.append(im)
    im = base([(w * .17, cy, 8, 50, 1, 0), (w * .45, cy, 20, 85, 1, 0), (w * .79, cy, 36, 140, 1, 0)]); d = ImageDraw.Draw(im); [town(d, w * x, cy, r) for x, r in ((.17, 14), (.45, 34), (.79, 70))]; P.append(im)
    A = np.zeros((h, w), 'f4'); k = 4; g = 24; cw = (w - g * (k - 1)) // k; im = Image.new('RGB', (w, h), 'white')
    for i, a in enumerate((0, 6, 13, 24)): im.paste(Image.fromarray(np.clip(ramp(_field(cw, h, [(cw / 2, cy, a, 95, 1, 0)], seed=i)), 0, 255).astype('u1')), (i * (cw + g), 0)); d = ImageDraw.Draw(im); town(d, i * (cw + g) + cw // 2, cy, 28)
    P.append(im)
    im = base([(w * .3, cy, 36, 70, 3.6, 0)]); d = ImageDraw.Draw(im); town(d, w * .3, cy, 36); y = 70; d.line([w * .55, y, w * .86, y], fill=B, width=10); d.polygon([(w * .92, y), (w * .855, y - 26), (w * .855, y + 26)], fill=B); P.append(im)
    im = base([(w * .27, cy, 34, 115, 1, 0), (w * .75, cy, 7, 90, 1, 0)]); d = ImageDraw.Draw(im); town(d, w * .27, cy, 48); town(d, w * .75, cy, 48, B); P.append(im)
    im = base([]); d = ImageDraw.Draw(im); r = 170; [d.arc([w * .5 - r, cy - r, w * .5 + r, cy + r], a, a + 9, fill=B, width=6) for a in range(0, 360, 18)]; P.append(im)
    for i, q in enumerate(P): d = ImageDraw.Draw(q); d.rectangle([0, 0, w - 1, h - 1], outline=(200, 208, 216), width=3); q.save(OUT + f'p{i + 1}.png')
    return P

def layers(t, lat, lon, sid, w=22., h=22., k=7, names=('s1', 's2', 's3', 's4'), aiw=None):
    """separate pictures of the calculation steps for the slides"""
    C = city(t, lat, lon, w, h); s, lc = C['s'], C['lc']; r, c = C['rc']; a, d = C['n']; tr = C['tr']; e0 = tr[2] + c * PX; n0 = tr[5] - r * PX; P = next(q for q in json.load(open('scan/plan.json', encoding='utf-8'))['plan'] if q['id'] == sid); lo, la = Transformer.from_crs(P['epsg'], 4326, always_xy=True).transform(e0, n0)
    I = crop(sid, la, lo, 2 * a * PX / 1000, 2 * d * PX / 1000, 40); up = lambda m, f=Image.BICUBIC: Image.fromarray((np.clip(m, 0, 1) * 255).astype('u1')).resize((2 * a * k, 2 * d * k), f)
    F = np.ones((2 * d, 2 * a, 3), 'f4') * np.array([.84, .86, .88]); F = F + (FOR - F) * np.clip(lc['tree'][s] * 1.8, 0, 1)[..., None]; F = F + (WAT - F) * np.clip(lc['water'][s] * 1.8, 0, 1)[..., None]; F = F + (BLD - F) * np.clip(lc['built'][s] * 1.8, 0, 1)[..., None]; F[C['M']['field'][s]] = np.array([247, 214, 120]) / 255
    Q = np.full(C['R'].shape, np.nan); E = [0.3, 1, 2, 3, 5, 8, 12, 16, 20]; med = []
    for u, v in zip(E[:-1], E[1:]): m = (C['dist'] >= u) & (C['dist'] < v); q = C['R'][m & C['fin']]; med.append(float(np.median(q)) if len(q) >= 15 else np.nan); Q[m] = max(0, med[-1]) if len(q) >= 15 else np.nan
    G = ramp(np.clip(np.nan_to_num(Q[s]), 0, 60)) / 255; G[~np.isfinite(Q[s])] = 1; G[C['dist'][s] < .3] = BLD; im = up(G, Image.NEAREST); dr = ImageDraw.Draw(im); L = np.asarray(Image.fromarray(C['dist'][s].astype('f4')).resize(im.size, Image.BICUBIC)); arr = np.asarray(im).copy()
    for lv in (1, 3, 8, 16): e = np.abs(L - lv) < .055; arr[e] = (31, 111, 203)
    o = dict(photo=Image.fromarray(tone(I, .10, .93, .95)).resize((2 * a * k, 2 * d * k), Image.LANCZOS), fields=up(F, Image.NEAREST), dark=up(shade(C['D'], lc, s)), nat=up(shade(np.where(C['fin'], np.maximum(C['P'], 0), np.nan), lc, s)), res=up(shade(np.where(C['fin'], np.maximum(C['R'], 0), np.nan), lc, s)), rings=Image.fromarray(arr)); return o, med, C
def sheet(o, f, w=520):
    q = [v.resize((w, int(w * v.size[1] / v.size[0]))) for v in o.values()]; S = Image.new('RGB', (w * 3 + 20, q[0].size[1] * 2 + 10), 'red'); [S.paste(v, ((i % 3) * (w + 10), (i // 3) * (q[0].size[1] + 10))) for i, v in enumerate(q)]; S.save(f)

NIGHT = '#1B2531'; NIGHT2 = '#2B3A4A'; PALE = '#C6D0DA'
def _save(f, name, face, dpi=200): p = f'fig/{name}.png'; f.savefig(p, bbox_inches='tight', pad_inches=.02, facecolor=face, dpi=dpi); plt.close(f); return p
def map_dark(d, z=6, layer='ai', tiles='tiles', w=13., name='map_dark', labels=None, off={}, fs=15):
    """the national mosaic as a white country on the night background"""
    import matplotlib.patheffects as pe
    fl = glob.glob(f'{tiles}/{layer}/{z}/*/*.webp'); T = {(int(os.path.basename(os.path.dirname(q))), int(os.path.basename(q)[:-5])): q for q in fl}; xs, ys = [k[0] for k in T], [k[1] for k in T]; x0, y0, x1, y1 = min(xs), min(ys), max(xs) + 1, max(ys) + 1; A = np.zeros(((y1 - y0) * 256, (x1 - x0) * 256, 4), 'u1')
    for (x, y), q in T.items(): A[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = np.asarray(Image.open(q).convert('RGBA'))
    al = A[..., 3:4] / 255.; bg = np.array([int(NIGHT[i:i + 2], 16) for i in (1, 3, 5)]); im = (A[..., :3] * al + bg * (1 - al)).astype('u1')
    W = 256 * 2 ** z; px = lambda lo: (np.asarray(lo, float) + 180) / 360 * W - x0 * 256; py = lambda la: (0.5 - np.log((1 + np.sin(np.radians(np.asarray(la, float)))) / (1 - np.sin(np.radians(np.asarray(la, float))))) / (4 * math.pi)) * W - y0 * 256
    X0, X1, Y0, Y1 = float(px(46.2)), float(px(87.6)), float(py(55.65)), float(py(40.45)); f, a = plt.subplots(figsize=(w, w * (Y1 - Y0) / (X1 - X0)), facecolor=NIGHT); a.set_facecolor(NIGHT); a.imshow(im, interpolation='antialiased')
    for q in json.load(open('../geo/regions.geojson', encoding='utf-8'))['features']:
        for poly in (q['geometry']['coordinates'] if q['geometry']['type'] == 'MultiPolygon' else [q['geometry']['coordinates']]):
            for R in poly: R = np.array(R); a.plot(px(R[:, 0]), py(R[:, 1]), color='#8493a3', lw=.8)
    for n in labels or []:
        r = d[(d.ru == n) & (d['pop'] > 3e4)].sort_values('pop', ascending=False).iloc[0]; dx, dy, ha = off.get(n, (9, 0, 'left')); a.plot(px(r.lon), py(r.lat), 'o', ms=6, mfc='#CF4310', mec='white', mew=1); a.annotate('Экибастуз' if n == 'Екибастуз' else n, (px(r.lon), py(r.lat)), xytext=(dx, dy), textcoords='offset points', ha=ha, va='center', fontsize=fs, color='#12161b', fontweight='semibold', path_effects=[pe.withStroke(linewidth=3.2, foreground='white')])
    a.set_xlim(X0, X1); a.set_ylim(Y1, Y0); a.axis('off'); cx = f.add_axes([.145, .80, .2, .022]); cx.imshow(ramp(np.linspace(0, 30, 256)[None]) / 255, extent=(0, 30, 0, 1), aspect='auto'); cx.set_yticks([]); cx.set_xticks([0, 10, 20, 30], ['0', '10', '20', '30 %'], fontsize=fs * .9, color=PALE); cx.set_title('Потемнение снега', fontsize=fs * .9, loc='left', color=PALE, pad=4); [q.set_visible(False) for q in cx.spines.values()]; cx.tick_params(length=0, pad=4); return _save(f, name, NIGHT)
def blind_dark(d, B, ix='Mr', w=11.5, fs=15, lab=(), off={}, name='blind_dark'):
    """dark places without a post on the night background"""
    import ext, matplotlib.patheffects as pe; from matplotlib.patches import Polygon
    f, a = plt.subplots(figsize=(w, w * .615), facecolor=NIGHT); a.set_facecolor(NIGHT)
    for q in json.load(open('../geo/regions.geojson', encoding='utf-8'))['features']:
        for poly in (q['geometry']['coordinates'] if q['geometry']['type'] == 'MultiPolygon' else [q['geometry']['coordinates']]):
            for R in poly: a.add_patch(Polygon(np.array(R)[:, :2], closed=True, fc=NIGHT2, ec='#51667c', lw=.8))
    P = ext.posts(); m = d[d.main & d.ok]; u = m[m.pk > 15]; v = m[m.pk <= 15]; s = lambda q: np.sqrt(q['pop'].fillna(100).clip(100, 3e5)) / 4.2 + 8; a.scatter(v.lon, v.lat, s=s(v), color='#7f8d9b', lw=0, zorder=2, label='след есть, пост рядом'); a.scatter(u.lon, u.lat, s=s(u), color='#FF6B2C', edgecolor=NIGHT, lw=.5, zorder=3, label='след есть, поста нет'); a.scatter(P.lon, P.lat, s=46, color='#8FC1FF', marker='^', edgecolor=NIGHT, lw=.5, zorder=4, label='пост Казгидромета')
    for n in lab:
        r = B[B.ru == n].sort_values('pop', ascending=False).iloc[0]; dx, dy, ha = off.get(n, (9, 0, 'left')); a.annotate(n, (r.lon, r.lat), xytext=(dx, dy), textcoords='offset points', ha=ha, va='center', fontsize=fs * .95, color='white', path_effects=[pe.withStroke(linewidth=3, foreground=NIGHT)], zorder=6)
    a.set_xlim(46, 87.6); a.set_ylim(40.3, 55.6); a.set_aspect(1 / math.cos(math.radians(48))); a.axis('off'); l = a.legend(loc='upper left', bbox_to_anchor=(-.01, 1.02), fontsize=fs, handletextpad=.3, labelcolor=PALE); [h.set_sizes([70]) for h in l.legend_handles]; return _save(f, name, NIGHT)

# ---- second edition of the maps: every dot of the headline is on the map, the area without an estimate is named
def _mosaic(z, layer='ai', tiles='tiles'):
    fl = glob.glob(f'{tiles}/{layer}/{z}/*/*.webp'); T = {(int(os.path.basename(os.path.dirname(q))), int(os.path.basename(q)[:-5])): q for q in fl}; xs, ys = [k[0] for k in T], [k[1] for k in T]; x0, y0, x1, y1 = min(xs), min(ys), max(xs) + 1, max(ys) + 1; A = np.zeros(((y1 - y0) * 256, (x1 - x0) * 256, 4), 'u1')
    for (x, y), q in T.items(): A[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = np.asarray(Image.open(q).convert('RGBA'))
    al = A[..., 3:4] / 255.; bg = np.array([int(NIGHT[i:i + 2], 16) for i in (1, 3, 5)]); W = 256 * 2 ** z
    return (A[..., :3] * al + bg * (1 - al)).astype('u1'), (lambda lo: (np.asarray(lo, float) + 180) / 360 * W - x0 * 256), (lambda la: (0.5 - np.log((1 + np.sin(np.radians(np.asarray(la, float)))) / (1 - np.sin(np.radians(np.asarray(la, float))))) / (4 * math.pi)) * W - y0 * 256)
def country(d, B, name, z=6, w=13., fs=19, mode='trace', cities={}, zones={}, none={}, mines=(), ms=1., leg=(.0, .97)):
    """white country on the night background. mode 'trace': all places with a trace; 'blind': only the blind zones. Labels: {name: (dx, dy, ha)}"""
    import matplotlib.patheffects as pe
    im, px, py = _mosaic(z); X0, X1, Y0, Y1 = float(px(46.2)), float(px(87.6)), float(py(55.65)), float(py(40.45)); f, a = plt.subplots(figsize=(w, w * (Y1 - Y0) / (X1 - X0)), facecolor=NIGHT); f.subplots_adjust(0, 0, 1, 1); a.set_facecolor(NIGHT); a.imshow(im, interpolation='antialiased')
    for q in json.load(open('../geo/regions.geojson', encoding='utf-8'))['features']:
        for poly in (q['geometry']['coordinates'] if q['geometry']['type'] == 'MultiPolygon' else [q['geometry']['coordinates']]):
            for R in poly: R = np.array(R); a.plot(px(R[:, 0]), py(R[:, 1]), color='#8493a3', lw=.8 * ms)
    halo = [pe.withStroke(linewidth=fs * .2, foreground='white')]; hot = '#FF6B2C'
    q = (d[d.main & d.ok] if mode == 'trace' else B).sort_values('Mrc'); s = np.select([q.Mrc >= 12, q.Mrc >= 6], [95, 58], 32) if mode == 'trace' else np.full(len(q), 130); a.scatter(px(q.lon), py(q.lat), s=s * ms ** 2, color=hot, edgecolor='white', lw=1. * ms, zorder=4)
    def lab(t, lo, la, dx, dy, ha, **k): a.annotate(t, (px(lo), py(la)), xytext=(dx, dy), textcoords='offset points', ha=ha, va='center', **{**dict(fontsize=fs, color=INK, fontweight='semibold', path_effects=halo, zorder=6), **k})
    for n, (dx, dy, ha) in cities.items():
        r = d[(d.ru == n) & (d['pop'] > 3e4)].sort_values('pop', ascending=False).iloc[0]
        if mode != 'trace': a.plot(px(r.lon), py(r.lat), 'o', ms=5 * ms, mfc=INK, mec='white', mew=1 * ms, zorder=3)
        lab(n, r.lon, r.lat, dx, dy, ha)
    for n, (dx, dy, ha) in zones.items(): r = B[B.ru == n].sort_values('pop', ascending=False).iloc[0]; lab(n, r.lon, r.lat, dx, dy, ha, color='#B83808', fontweight='bold')
    for n, (lo, la, dx, dy, ha) in none.items(): a.plot(px(lo), py(la), 'o', ms=6 * ms, mfc='#cbd3de', mec='#5b6b7c', mew=1.4 * ms, zorder=4); lab(n, lo, la, dx, dy, ha, color='#4a5a6b', path_effects=[])
    for n, lo, la, dx, dy, ha in mines: a.plot(px(lo), py(la), 's', ms=8 * ms, mfc='none', mec=BLUE, mew=2 * ms, zorder=5); lab(n, lo, la, dx, dy, ha, color=BLUE, fontsize=fs * .86)
    a.set_xlim(X0, X1); a.set_ylim(Y1, Y0); a.axis('off'); lx, ly = leg; cx = f.add_axes([lx + .012, ly - .085, .215, .024]); cx.imshow(ramp(np.linspace(0, 30, 256)[None]) / 255, extent=(0, 30, 0, 1), aspect='auto'); cx.set_yticks([]); cx.set_xticks([0, 10, 20, 30], ['0', '10', '20', '30 %'], fontsize=fs * .88, color=PALE); cx.set_title('Потемнение снега', fontsize=fs * .92, loc='left', color='white', pad=5); [v.set_visible(False) for v in cx.spines.values()]; cx.tick_params(length=0, pad=4)
    L = f.add_axes([lx, ly - .235, .4, .095]); L.set_xlim(0, 1); L.set_ylim(0, 2); L.axis('off'); L.plot(.045, 1.5, 'o', ms=9 * ms, mfc=hot, mec='white', mew=1 * ms); L.text(.085, 1.5, 'след людей найден' if mode == 'trace' else 'слепая зона', color='white', fontsize=fs * .92, va='center'); L.plot(.045, .5, 's', ms=11 * ms, mfc='#cbd3de', mec='none'); L.text(.085, .5, 'оценки нет', color='white', fontsize=fs * .92, va='center')
    p = f'fig/{name}.png'; f.savefig(p, facecolor=NIGHT, dpi=200); plt.close(f); return p
def blind_queue(d, B, name='blind_dark', w=11.5, fs=20, lab={}, nlab=8):
    """25 blind zones with their place in the queue, 9 preliminary places, official posts"""
    import ext, matplotlib.patheffects as pe; from matplotlib.patches import Polygon
    f, a = plt.subplots(figsize=(w, w * .56), facecolor=NIGHT); f.subplots_adjust(0, 0, 1, 1); a.set_facecolor(NIGHT)
    for q in json.load(open('../geo/regions.geojson', encoding='utf-8'))['features']:
        for poly in (q['geometry']['coordinates'] if q['geometry']['type'] == 'MultiPolygon' else [q['geometry']['coordinates']]):
            for R in poly: a.add_patch(Polygon(np.array(R)[:, :2], closed=True, fc=NIGHT2, ec='#51667c', lw=.9))
    B = B.assign(q=(B.Mrc - B.err) * B['pop']).sort_values('q', ascending=False); P = ext.posts(); m = d[d.main & d.ok & (d['pop'] >= 3000) & (d.pk > 15) & (d.ns < 5)]; HOT = '#FF6B2C'
    a.scatter(P.lon, P.lat, s=70, color='#8FC1FF', marker='^', edgecolor=NIGHT, lw=.5, zorder=3, label='пост Казгидромета'); a.scatter(m.lon, m.lat, s=120, facecolor='none', edgecolor=HOT, lw=2, zorder=4, label=f'предварительно, мало снимков ({len(m)})'); a.scatter(B.lon[::-1], B.lat[::-1], s=125, color=HOT, edgecolor=NIGHT, lw=1, zorder=5, label=f'слепая зона ({len(B)})')
    for i, r in enumerate(B.itertuples()):
        if i >= nlab: break
        dx, dy = lab.get(i + 1, (0, 26)); a.annotate(str(i + 1), (r.lon, r.lat), xytext=(dx, dy), textcoords='offset points', ha='center', va='center', fontsize=fs * 1.05, fontweight='bold', color='white', arrowprops=dict(arrowstyle='-', color='white', lw=1.3, shrinkA=1, shrinkB=5), path_effects=[pe.withStroke(linewidth=3, foreground=NIGHT)], zorder=7)
    k = m[m.ru == 'Конаев']; len(k) and a.annotate('Конаев', (k.lon.iloc[0], k.lat.iloc[0]), xytext=(12, 10), textcoords='offset points', ha='left', va='center', fontsize=fs * .9, color='white', path_effects=[pe.withStroke(linewidth=3, foreground=NIGHT)], zorder=7)
    a.set_xlim(46, 87.6); a.set_ylim(40.3, 56.2); a.set_aspect(1 / math.cos(math.radians(48))); a.axis('off'); h, l = a.get_legend_handles_labels(); o = [2, 1, 0]; g = a.legend([h[i] for i in o], [l[i] for i in o], loc='upper left', bbox_to_anchor=(-.01, 1.0), fontsize=fs * .92, handletextpad=.3, labelcolor='white', borderpad=0, labelspacing=.45); return _save(f, name, NIGHT)

def kar_big(Q, name='kar_big', w=4.75, h=3.9, fs=18, dpi=300):
    """only the comparison with the snow samples, drawn at print size for the poster and the slide"""
    from matplotlib.ticker import FixedLocator, NullLocator
    with plt.rc_context({'font.family': 'Segoe UI', 'font.size': fs}):
        f, c = plt.subplots(figsize=(w, h)); lo, hi = np.nanpercentile(Q['T'], 25, axis=0), np.nanpercentile(Q['T'], 75, axis=0); X = np.linspace(47, 1500, 300); k = fs / 18
        c.plot(X, 100 * (1 - np.exp(-Q['k'] * (np.sqrt(X) - math.sqrt(P0)))), color=GREY, lw=3 * k, ls='--', zorder=1); c.vlines(Q['P'], lo, hi, color=EMB, lw=2.6 * k, alpha=.5); c.plot(Q['P'], Q['D'], 'o', color=EMB, ms=11 * k, mec='white', mew=1.2 * k, zorder=3); c.set_xscale('log')
        PO = {.5: (-10, 2, 'right'), .7: (10, 0, 'left'), 1.6: (10, -8, 'left'), 2.2: (8, 17, 'right'), 3.2: (-9, 7, 'right'), 4.5: (-9, -4, 'right')}
        for (km, _, p), y in zip(KP, Q['D']): ox, oy, ha = PO[km]; c.annotate(ru(km), (p, y), xytext=(ox * k, oy * k), textcoords='offset points', va='center', ha=ha, fontsize=fs * .95, zorder=2)
        c.set_xlim(52, 2400); c.set_ylim(0, 55); comma(c, True); c.xaxis.set_major_locator(FixedLocator([100, 200, 500, 1000])); c.xaxis.set_minor_locator(NullLocator()); c.set_yticks([0, 20, 40]); c.set_xlabel('Пыль в пробах, мг/м² в сутки'); c.set_ylabel('Потемнение, %'); c.yaxis.grid(True, color=GRID, lw=.8); c.set_axisbelow(True); p = f'fig/{name}.png'; f.savefig(p, bbox_inches='tight', pad_inches=.03, dpi=dpi); plt.close(f); return p
def kar_map(Q, name='kar_map', w=7., px=1100, bar=5):
    """satellite darkening around the power station without lettering except the station and the scale"""
    N = Q['M'].shape[0]; h = int(w / .02); s = np.s_[N // 2 - h:N // 2 + h, N // 2 - h:N // 2 + h]; A = np.nanmedian(np.where(np.isfinite(Q['A']), Q['A'], np.nan), 0)[s]; bu, wa = [Q['L'][k][s] / 100. for k in ('built', 'water')]; g = CM(np.clip(A, 0, 45) / 45)[..., :3]; g[~np.isfinite(A)] = (.8, .83, .87); g = g + (np.array([163, 193, 224]) / 255 - g) * np.clip(wa * 1.4, 0, 1)[..., None]; g = g + (np.array([238, 140, 98]) / 255 - g) * (np.clip(bu * 1.3, 0, 1) * .85)[..., None]
    with plt.rc_context({'font.family': 'Segoe UI', 'font.size': 18}):
        f = plt.figure(figsize=(px / 300, px / 300)); a = f.add_axes([0, 0, 1, 1]); a.imshow(np.clip(g, 0, 1), extent=(-w, w, -w, w), interpolation='antialiased'); th = np.linspace(0, math.pi / 2, 60); a.fill(np.r_[0, 5 * np.sin(th)], np.r_[0, 5 * np.cos(th)], fc=(.12, .44, .8, .16), ec=BLUE, lw=1.6); a.plot(0, 0, 'o', ms=9, mfc=EMB, mec='white', mew=1.4); bb = dict(boxstyle='round,pad=.16', fc='white', ec='none'); a.annotate('ТЭЦ-3', (0, 0), xytext=(-7, -7), textcoords='offset points', ha='right', va='top', fontweight='bold', color=INK, fontsize=15, bbox=bb); a.plot([-w + .8, -w + .8 + bar], [-w + .8] * 2, color=INK, lw=3); a.text(-w + .8 + bar / 2, -w + 1.15, f'{bar} км', ha='center', va='bottom', fontsize=14, bbox=bb); a.set_xlim(-w, w); a.set_ylim(-w, w); a.axis('off'); p = f'fig/{name}.png'; f.savefig(p, dpi=300); plt.close(f); return p
