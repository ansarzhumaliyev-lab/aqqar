"""figures that need rasters: method scheme for one city, national map, wind/population pair"""
from figs import *
import figs, glob
from core import *
from render import ramp, RAMP as RR
WAT, FOR, BLD, ND = [np.array(c, 'f4') / 255 for c in ((163, 193, 224), (150, 178, 160), (238, 140, 98), (203, 212, 221))]

def popwind(F, S):
    b = S['big']; f, (a, c) = plt.subplots(1, 2, figsize=(6.3 * (2.05 if b else 1), 2.55 * (1.9 if b else 1)), gridspec_kw=dict(width_ratios=[1.12, 1], wspace=.32)); fs = plt.rcParams['font.size']
    g = F['pop']['groups']; n = ['степь', '<0,5', '0,5–2', '2–10', '10–\n50', '50–\n200', '>200'][:len(g) + 1]; v = [F['pop']['placebo']] + [x['med'] for x in g]; a.bar(range(len(n)), v, color=[GREY] + [EMB] * len(g), width=.66)
    for i, x in enumerate(g): a.plot([i + 1] * 2, [x['lo'], x['hi']], color=INK, lw=2 if b else 1.1); a.text(i + 1, x['hi'] + .02 * max(q['hi'] for q in g), ru(x['med']), ha='center', va='bottom', fontsize=fs * .95)
    a.text(0, .02 * max(q['hi'] for q in g), ru(round(v[0], 1) + 0.), ha='center', va='bottom', fontsize=fs * .95); a.set_ylabel('След людей, %'); a.set_xlabel('Число жителей, тыс.'); a.set_xticks(range(len(n)), n, fontsize=fs * .92)
    r = F['wind']['demeaned']['rel']; o = [4, 5, 6, 7, 0, 1, 2, 3]; lab = ['против\nветра', '', 'сбоку', '', 'по\nветру', '', 'сбоку', '']; c.bar(range(8), [r[i] for i in o], color=[EMB if i in (7, 0, 1) else GREY for i in o], width=.7); c.axhline(0, color='#9aa5b0', lw=.8); c.set_ylabel('Отклонение, проц. пункта'); c.set_xticks(range(8), lab, fontsize=fs * .92)
    for x, t in ((a, 'а'), (c, 'б')): x.yaxis.grid(True, color=GRID, lw=.7); x.set_axisbelow(True); x.set_title(t, loc='left', fontweight='bold', fontsize=fs * 1.1); tk = x.get_xticks(); tl = [q.get_text() for q in x.get_xticklabels()]; comma(x); x.set_xticks(tk, tl)
    return save(f, 'popwind', S)

def photo(sid, plan='scan/plan.json'):
    """true-colour picture of a scene at 80 m from the overviews of the public files"""
    P = next(q for q in json.load(open(plan, encoding='utf-8'))['plan'] if q['id'] == sid); fn = f'fr/rgb80_{sid}.npz'
    if not os.path.exists(fn):
        def rd(b):
            u = P['href']['green'].replace('B03.tif', b + '.tif')
            with rasterio.open(u) as s: lv = s.overviews(1).index(8)
            with rasterio.open(u, OVERVIEW_LEVEL=lv) as s: return s.read(1)
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(3) as ex: r, g, b = ex.map(rd, ('B04', 'B03', 'B02'))
        np.savez_compressed(fn, r=r, g=g, b=b)
    z = np.load(fn); off = offset_dn(P, np.load(f'scan/npz/{sid}.npz')); return np.dstack([(z[k].astype('f4') - off) / 1e4 for k in 'rgb'])

def city(t, lat, lon, w=26., h=20., pd_='pred'):
    """window around a city: layers for the scheme and for the city figure"""
    z = np.load(f'comp/{t}.npz'); ep, tr = int(z['epsg']), z['tr']; x, y = Transformer.from_crs(4326, ep, always_xy=True).transform(lon, lat); c, r = (x - tr[2]) / PX, (tr[5] - y) / PX; a, b = int(w / KM), int(h / KM); c = int(np.clip(c, a, NP - a)); r = int(np.clip(r, b, NP - b)); s = np.s_[r - b:r + b, c - a:c + a]; lc = landcover(t, ep, tr); M = masks(lc); me = [m for m in json.loads(str(z['meta'])) if m['ok']]; D = np.where((z['D'] == -32768) | (z['cnt'] < min(3, len(me))), np.nan, z['D'] / 100.); p = f'{pd_}/{t}.npz'; P = np.load(p)['P'] / 100. if os.path.exists(p) else np.zeros((NP, NP)); rem = M['remote'] & np.isfinite(D); D = D - np.median(D[rem]); P = P - np.median(P[rem]); R = D - P; R = R - np.median(R[rem])
    lab, area = M['lab'], M['area']; x0, y0 = int((x - tr[2]) / PX), int((tr[5] - y) / PX); q = lab[max(0, y0 - 9):y0 + 10, max(0, x0 - 9):x0 + 10]; L = np.bincount(q[q > 0]).argmax(); dist = ndi.distance_transform_edt(lab != L) * KM
    return dict(s=s, lc=lc, M=M, D=D, P=P, R=R, dist=dist, L=L, scenes=me, ext=(-w, w, -h, h), tr=tr, rc=(r, c), n=(a, b), fin=np.isfinite(D))

def shade(v, lc, s, ok=None, fill=True):
    """darkness ramp with town, water and forest on top"""
    v = v[s].astype('f4'); ok = np.isfinite(v) if ok is None else ok[s] & np.isfinite(v); v0 = np.where(ok, v, 0); w = ok.astype('f4')
    if fill: g = lambda a: ndi.gaussian_filter(a, 1.6); gw = g(w); near = gw > .12; v0 = np.where(ok, v0, np.where(near, g(v0) / np.maximum(gw, 1e-3), 0)); al = np.where(ok | near, 1., 0.)
    else: al = w
    im = ramp(np.clip(v0, 0, 60)) / 255; base = ND + (FOR - ND) * np.clip(lc['tree'][s] * 1.6, 0, 1)[..., None]; im = base + (im - base) * al[..., None]; im = im + (WAT - im) * np.clip(lc['water'][s] * 1.7 - .2, 0, 1)[..., None]; return im + (BLD - im) * (np.clip(lc['built'][s] * 1.7 - .15, 0, 1) * .92)[..., None]

def scheme(S, t, lat, lon, sid, w=26., h=20., name='scheme', stretch=(.25, 1.0)):
    b = S['big']; C = city(t, lat, lon, w, h); s, lc, e = C['s'], C['lc'], C['ext']; k = 2; r, c = C['rc']; a, d = C['n']; rgb = photo(sid); g = rgb.shape[0] / NP; I = rgb[int((r - d) * g):int((r + d) * g), int((c - a) * g):int((c + a) * g)]; I = np.clip((I - stretch[0]) / (stretch[1] - stretch[0]), 0, 1) ** .9
    F = np.ones((2 * d, 2 * a, 3), 'f4') * np.array([.86, .88, .9]); F = F + (FOR - F) * np.clip(lc['tree'][s] * 1.8, 0, 1)[..., None]; F = F + (WAT - F) * np.clip(lc['water'][s] * 1.8, 0, 1)[..., None]; F = F + (BLD - F) * np.clip(lc['built'][s] * 1.8, 0, 1)[..., None]; F[C['M']['field'][s]] = np.array([247, 214, 120]) / 255
    f, ax = plt.subplots(2, 3, figsize=(6.3 * (2.05 if b else 1), 6.3 * (2.05 if b else 1) * (h / w) * 2 / 3 * 1.0), gridspec_kw=dict(wspace=.035, hspace=.05)); fs = plt.rcParams['font.size']; ims = [I, F, shade(C['D'], lc, s), shade(np.where(C['fin'], np.maximum(C['P'], 0), np.nan), lc, s), shade(np.where(C['fin'], np.maximum(C['R'], 0), np.nan), lc, s)]
    Q = np.full(C['R'].shape, np.nan); E = [0.3, 1, 2, 3, 5, 8, 12, 16, 20]; med = []
    for u, v in zip(E[:-1], E[1:]):
        m = (C['dist'] >= u) & (C['dist'] < v); q = C['R'][m & C['fin']]; med.append(float(np.median(q)) if len(q) >= 15 else np.nan); Q[m] = max(0, med[-1]) if len(q) >= 15 else np.nan
    G = ramp(np.clip(np.nan_to_num(Q[s]), 0, 60)) / 255; G[~np.isfinite(Q[s])] = (1, 1, 1); G[C['dist'][s] < .3] = BLD; ims.append(G)
    for i, (x, im) in enumerate(zip(ax.ravel(), ims)):
        x.imshow(np.clip(im, 0, 1), extent=e, interpolation='nearest' if i in (1,) else 'antialiased'); x.set_xticks([]); x.set_yticks([]); [q.set_visible(False) for q in x.spines.values()]; x.text(.025, .955, 'абвгде'[i], transform=x.transAxes, va='top', ha='left', fontweight='bold', fontsize=fs * 1.15, bbox=dict(boxstyle='circle,pad=.18', fc='white', ec='none'))
    x = ax[1, 2]; X, Y = np.meshgrid(np.linspace(e[0], e[1], 2 * a), np.linspace(e[3], e[2], 2 * d)); x.contour(X, Y, C['dist'][s], levels=[1, 3, 8, 16], colors=[BLUE], linewidths=1.5 if b else .8); x = ax[0, 0]; x.plot([e[0] + 2, e[0] + 12], [e[2] + 2] * 2, color=INK, lw=3 if b else 1.8); x.text(e[0] + 7, e[2] + 2.6, '10 км', ha='center', va='bottom', fontsize=fs * .95, bbox=dict(boxstyle='round,pad=.1', fc=(1, 1, 1, .75), ec='none')); return save(f, name, S), med, C

def natmap(S, d, ix='Mr', layer='ai', z=6, cities=('Астана', 'Алматы', 'Караганда', 'Павлодар', 'Экибастуз', 'Екибастуз', 'Кокшетау', 'Костанай', 'Петропавловск', 'Семей', 'Усть-Каменогорск', 'Актобе', 'Уральск', 'Рудный', 'Жезказган', 'Темиртау', 'Атырау', 'Кызылорда'), tiles='tiles', name='map', off=dict(Костанай=(5, 3, 'left'), Рудный=(-5, -1, 'right'), Темиртау=(5, 4, 'left'), Караганда=(5, -5, 'left'), Экибастуз=(5, -4, 'left'), Екибастуз=(5, -4, 'left')), marks=True):
    """national mosaic stitched from the web tiles, region borders and city names"""
    from PIL import Image
    fl = glob.glob(f'{tiles}/{layer}/{z}/*/*.webp'); T = {(int(os.path.basename(os.path.dirname(q))), int(os.path.basename(q)[:-5])): q for q in fl}; xs, ys = [k[0] for k in T], [k[1] for k in T]; x0, y0, x1, y1 = min(xs), min(ys), max(xs) + 1, max(ys) + 1; A = np.zeros(((y1 - y0) * 256, (x1 - x0) * 256, 4), 'u1')
    for (x, y), q in T.items(): A[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = np.asarray(Image.open(q).convert('RGBA'))
    W = 256 * 2 ** z; px = lambda lo: (np.asarray(lo, float) + 180) / 360 * W - x0 * 256; py = lambda la: (0.5 - np.log((1 + np.sin(np.radians(np.asarray(la, float)))) / (1 - np.sin(np.radians(np.asarray(la, float))))) / (4 * math.pi)) * W - y0 * 256
    b = S['big']; X0, X1, Y0, Y1 = float(px(46.2)), float(px(87.6)), float(py(55.65)), float(py(38.9)); f, a = plt.subplots(figsize=(6.3 * (2.05 if b else 1), 6.3 * (2.05 if b else 1) * (Y1 - Y0) / (X1 - X0))); a.imshow(A, interpolation='antialiased'); g = json.load(open('../geo/regions.geojson', encoding='utf-8'))
    for q in g['features']:
        for poly in (q['geometry']['coordinates'] if q['geometry']['type'] == 'MultiPolygon' else [q['geometry']['coordinates']]):
            for R in poly: R = np.array(R); a.plot(px(R[:, 0]), py(R[:, 1]), color='#5d7186', lw=.9 if b else .45)
    fs = plt.rcParams['font.size']; import matplotlib.patheffects as pe
    if marks:
        q = d[d.main & d.ok].sort_values(ix + 'c', ascending=False); a.scatter(px(q.lon), py(q.lat), s=(q[ix + 'c'].clip(1, 20) * (9 if b else 2.6)), color=EMB, alpha=.78, edgecolor='white', lw=.5 if b else .3, zorder=4)
        for k, v in enumerate((2, 8, 18)): u, w = X0 + (X1 - X0) * (.315 + .055 * k), Y0 + (Y1 - Y0) * .955; a.scatter([u], [w], s=v * (9 if b else 2.6), color=EMB, alpha=.78, edgecolor='white', lw=.4, zorder=4); a.annotate(f'{v} %', (u, w), xytext=(0, -9 * (2 if b else 1)), textcoords='offset points', ha='center', va='center', fontsize=fs * .85, color=SOFT)
        a.annotate('След людей найден', (X0 + (X1 - X0) * .295, Y0 + (Y1 - Y0) * .915), fontsize=fs * .85, color=INK, va='center')
    for _, r in d[d.ru.isin(cities) & (d['pop'] > 5e4)].drop_duplicates('ru').iterrows():
        dx, dy, ha = off.get(r.ru, (4, 0, 'left')); marks or a.plot(px(r.lon), py(r.lat), 'o', ms=5 if b else 2.4, mfc=EMB, mec='white', mew=.8 if b else .4); a.annotate('Экибастуз' if r.ru == 'Екибастуз' else r.ru, (px(r.lon), py(r.lat)), xytext=(dx * (2 if b else 1), dy * (2 if b else 1)), textcoords='offset points', ha=ha, va='center', fontsize=fs * (.8 if b else .78), color=INK, path_effects=[pe.withStroke(linewidth=3 if b else 1.8, foreground='white')])
    a.set_xlim(X0, X1); a.set_ylim(Y1, Y0); a.axis('off'); cx = f.add_axes([.13, .145, .2, .018]); gr = np.linspace(0, 30, 256)[None]; cx.imshow(ramp(np.clip(gr, 0, 60)) / 255, extent=(0, 30, 0, 1), aspect='auto'); cx.set_yticks([]); cx.set_xticks([0, 10, 20, 30], ['0', '10', '20', '30 %'], fontsize=fs * .85); cx.set_title('Потемнение снега', fontsize=fs * .85, loc='left', color=INK, pad=3); [q.set_linewidth(.5) for q in cx.spines.values()]; cx.tick_params(length=2, pad=2); return save(f, name, S)
