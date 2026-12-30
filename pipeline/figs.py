"""figures for the paper (mode 'paper': Arial, compact) and for slides/poster (mode 'slide': Segoe UI, large). All values come from out/final.pkl"""
import json, os, pickle, math, glob
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle
INK, SOFT, GRID, EMB, BLUE, GREY, NIGHT = '#12161b', '#5b6672', '#dfe4e8', '#cf4310', '#1f6fcb', '#8b97a3', '#1b2531'
RAMP = [(0, 255, 255, 255), (3, 236, 235, 233), (6, 211, 208, 204), (10, 170, 165, 159), (15, 125, 119, 113), (22, 82, 77, 72), (30, 43, 40, 37), (45, 18, 16, 15)]
CM = LinearSegmentedColormap.from_list('soot', [(a / 45, (r / 255, g / 255, b / 255)) for a, r, g, b in RAMP])
ru = lambda v, k=1: f'{v:.{k}f}'.replace('.', ',').replace('-', '\u2212')
def setup(mode):
    big = mode == 'slide'; plt.rcParams.update({'font.family': 'Segoe UI' if big else 'Arial', 'font.size': 15 if big else 9, 'axes.edgecolor': '#9aa5b0', 'axes.linewidth': .8, 'axes.labelcolor': SOFT, 'text.color': INK, 'xtick.color': SOFT, 'ytick.color': SOFT, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': False, 'figure.dpi': 100, 'savefig.dpi': 200 if big else 300, 'savefig.facecolor': 'white', 'legend.frameon': False, 'axes.unicode_minus': True}); return dict(big=big, lw=3 if big else 1.8, ms=9 if big else 5, k=1.0 if big else .62)
def save(f, name, S): os.makedirs('fig', exist_ok=True); p = f"fig/{name}_{'slide' if S['big'] else 'paper'}.png"; f.savefig(p, bbox_inches='tight', pad_inches=.06); plt.close(f); return p
def comma(ax, x=False):
    from matplotlib.ticker import FuncFormatter; g = FuncFormatter(lambda v, _: f'{v:g}'.replace('.', ',').replace('-', '\u2212')); ax.yaxis.set_major_formatter(g); x and ax.xaxis.set_major_formatter(g)

def decay(F, S):
    """trace against distance, one constant set of places with all five rings: cities and towns (left); villages against abandoned villages and empty steppe on a larger scale (right)"""
    b = S['big']; f, (a, c) = plt.subplots(1, 2, figsize=(6.3 * (1.95 if b else 1), 2.75 * (1.85 if b else 1)), gridspec_kw=dict(width_ratios=[1.12, 1], wspace=.24)); X = np.arange(5); T = ['0,3–1', '1–2', '2–3', '3–5', '5–8']; N = {k: F['decay'][k]['n'] for k in F['decay']}; sp = lambda n: f'{n:,}'.replace(',', '\u00a0')
    def line(ax, k, n, col, ls='-', band=True, lab=None):
        r = F['decay'][k]['rings'][:5]; y, lo, hi = [np.array([v[i] if v else np.nan for v in r]) for i in (0, 1, 2)]
        if band: ax.fill_between(X, lo, hi, color=col, alpha=.12, lw=0)
        ax.plot(X, y, color=col, lw=S['lw'], ls=ls, marker='o', ms=S['ms'], mec='white', mew=1, label=lab or n)
    line(a, 'big', f"города от 50 тыс. ({N['big']})", INK); line(a, 'town', f"5–50 тыс. ({N['town']})", EMB); line(a, 'placebo', f"пустая степь ({sp(N['placebo'])})", GREY, '--')
    line(c, 'village', f"сёла 500–5\u00a0000 ({N['village']})", BLUE); line(c, 'ghost', f"заброшенные сёла ({N['ghost']})", '#8a5fa8', ':'); line(c, 'placebo', 'пустая степь', GREY, '--')
    for ax, l in ((a, 'а'), (c, 'б')): ax.axhline(0, color='#9aa5b0', lw=.8); ax.set_xticks(X, T, fontsize=plt.rcParams['font.size'] * .96); ax.yaxis.grid(True, color=GRID, lw=.7); ax.set_axisbelow(True); ax.legend(loc='upper right', fontsize=plt.rcParams['font.size'] * .92, handlelength=1.8); comma(ax); ax.set_xticks(X, T); b or ax.text(-.02, 1.03, l, transform=ax.transAxes, fontweight='bold', ha='left', va='bottom', color=INK); ax.set_xlabel('Расстояние от окраины, км')
    a.set_ylabel('След людей, %'); a.set_ylim(-1, 9.5); c.set_ylim(-.2, 1.2); return save(f, 'decay', S)

def pop(F, S):
    g = F['pop']['groups']; f, ax = plt.subplots(figsize=(6.3 * (1.6 if S['big'] else .52), 2.7 * (1.6 if S['big'] else 1))); n = ['степь'] + [x['g'].replace('-', '–').replace(' тыс.', '\nтыс.') for x in g]; v = [F['pop']['placebo']] + [x['med'] for x in g]; c = [GREY] + [EMB] * len(g); ax.bar(range(len(n)), v, color=c, width=.66); 
    for i, x in enumerate(g): ax.plot([i + 1] * 2, [x['lo'], x['hi']], color=INK, lw=1.2 if not S['big'] else 2); ax.text(i + 1, x['hi'] + .25, ru(x['med']), ha='center', va='bottom', color=INK, fontsize=plt.rcParams['font.size'] * .95)
    ax.set_xticks(range(len(n)), n, fontsize=plt.rcParams['font.size'] * (.8 if not S['big'] else .9)); ax.set_ylabel('Потемнение снега, %'); ax.yaxis.grid(True, color=GRID, lw=.7); ax.set_axisbelow(True); ax.set_xlabel('Число жителей'); comma(ax); ax.set_xticks(range(len(n)), n); return save(f, 'pop', S)

def wind(F, S):
    r = F['wind']['demeaned']['rel']; f, ax = plt.subplots(figsize=(6.3 * (1.0 if S['big'] else .44), 2.7 * (1.6 if S['big'] else 1))); X = [180, 135, 90, 45, 0, 45, 90, 135]; o = [4, 5, 6, 7, 0, 1, 2, 3]; lab = ['против\nветра', '', 'сбоку', '', 'по ветру', '', 'сбоку', '']; v = [r[i] for i in o]; ax.bar(range(8), v, color=[EMB if i in (7, 0, 1) else GREY for i in o], width=.7); ax.axhline(0, color='#9aa5b0', lw=.8); ax.set_xticks(range(8), lab, fontsize=plt.rcParams['font.size'] * .9); ax.set_ylabel('Отклонение, проц. пункты'); ax.yaxis.grid(True, color=GRID, lw=.7); ax.set_axisbelow(True); comma(ax); ax.set_xticks(range(8), lab); return save(f, 'wind', S)

PMO = {'Павлодар': (0, -8, 'center'), 'Астана': (0, 7, 'center'), 'Темиртау': (5, 0, 'left'), 'Кокшетау': (-5, 0, 'right'), 'Караганда': (0, 7, 'center'), 'Костанай': (6, 0, 'left'), 'Кандыагаш': (4, 6, 'left'), 'Хромтау': (-5, 0, 'right'), 'Индерборский': (6, 0, 'left'), 'Кенкияк': (6, -1, 'left'), 'Риддер': (6, 1, 'left'), 'Лисаковск': (-1, 7, 'center'), 'Аксу': (4, 8, 'center'), 'Сарань': (6, 0, 'left')}
def pm10(ax, K, S, ind='PM10_mean'):
    """snow trace against winter PM10 at the official posts, every point is named"""
    q = K[['ru', 'v', ind]].dropna(); b = S['big']; x = q[ind] * 1000; ax.scatter(x, q.v, s=70 if b else 24, color=EMB, edgecolor='white', lw=1, zorder=3); ax.set_xscale('log'); e = 1.7 if b else 1; nm = {'Екибастуз': 'Экибастуз', 'Аксу': 'Аксу (Акмолинская обл.)'}
    for n, u, v in zip(q.ru, x, q.v): dx, dy, ha = PMO.get(n, (6, 0, 'left')); ax.annotate(nm.get(n, n), (u, v), xytext=(dx * e, dy * e), textcoords='offset points', ha=ha, va='center', fontsize=plt.rcParams['font.size'] * .88)
    ax.set_xticks([10, 20, 50, 100, 200], ['10', '20', '50', '100', '200']); ax.minorticks_off(); ax.set_xlim(2.9, 560); ax.set_ylim(-2, 24); ax.set_yticks([0, 5, 10, 15, 20]); ax.set_xlabel('PM10 зимой на постах, мкг/м³'); ax.set_ylabel('След людей, %'); ax.yaxis.grid(True, color=GRID, lw=.7); ax.set_axisbelow(True); comma(ax); ax.set_xticks([10, 20, 50, 100, 200], ['10', '20', '50', '100', '200'])
def dust(ax, T, S):
    """Temirtau 2019: darkening at the sampling points by class of suspended matter; box = middle half of the points, line = median"""
    C = T['dust']['cls']; b = S['big']; fs = plt.rcParams['font.size']; L = ['<150', '150–\n250', '250–\n500', '500–\n1\u00a0000', '>1\u00a0000']
    for i, q in enumerate(C): ax.bar(i, q['q3'] - q['q1'], bottom=q['q1'], width=.62, color=EMB, alpha=.28 + .13 * i, lw=0); ax.plot([i - .31, i + .31], [q['med']] * 2, color=INK, lw=3 if b else 1.8, solid_capstyle='butt'); ax.text(i, q['q3'] + .5, ru(q['med'], 0), ha='center', va='bottom', color=INK, fontsize=fs * .95, fontweight='bold')
    ax.set_xticks(range(5), L, fontsize=fs * .9); ax.set_ylim(0, 34); ax.set_yticks([0, 10, 20, 30]); ax.set_xlabel('Взвешенные вещества в снеге, мг/л'); ax.set_ylabel('Потемнение снега, %'); ax.yaxis.grid(True, color=GRID, lw=.7); ax.set_axisbelow(True); comma(ax); ax.set_xticks(range(5), L)
def ground(K, T, S):
    b = S['big']; f, (a, c) = plt.subplots(1, 2, figsize=(6.3 * (2.05 if b else 1), 2.75 * (1.95 if b else 1)), gridspec_kw=dict(width_ratios=[1, 1.28], wspace=.26)); dust(a, T, S); pm10(c, K, S)
    for ax, l in ((a, 'а'), (c, 'б')): b or ax.text(-.02, 1.03, l, transform=ax.transAxes, fontweight='bold', ha='left', va='bottom', color=INK)
    return save(f, 'ground', S)

def region_lines(ax, lw=.6, color='#5d7186'):
    g = json.load(open('../geo/regions.geojson', encoding='utf-8'))
    for f in g['features']:
        P = f['geometry']['coordinates'] if f['geometry']['type'] == 'MultiPolygon' else [f['geometry']['coordinates']]
        for poly in P:
            for ring in poly: a = np.array(ring); ax.plot(a[:, 0], a[:, 1], color=color, lw=lw, zorder=1)
BL = {'Косшы': (-26, -9, 'right'), 'Шахтинск': (-7, 0, 'right'), 'Шортанды': (-10, 13, 'right'), 'Солнечный': (0, 9, 'center'), 'Аксуат': (0, -9, 'center'), 'Осакаровка': (22, 6, 'left'), 'Жанаарка': (-7, 0, 'right'), 'Каражал': (0, -9, 'center'), 'Миялы': (0, -9, 'center'), 'Есиль': (-6, 0, 'right'), 'Тайынша': (7, 6, 'left'), 'Круглоозёрное': (0, -9, 'center')}
def blind(d, B, S, lab=BL):
    """the zones of the definition (from 3000 residents) in strong colour, other marks far from a post small and pale, and the posts themselves"""
    import ext
    P = ext.posts(); g = S['big']; f, ax = plt.subplots(figsize=(6.3 * (1.9 if g else 1), 3.45 * (1.9 if g else 1))); region_lines(ax, .5 if not g else .9, '#aeb8c2'); m = d[d.main & d.ok & (d.pk > 15)]; o = m[~m.osm.isin(B.osm)]; q = B.sort_values('pop', ascending=False); k = 1.9 if g else 1; n1, n2 = len(q), len(o)
    ax.scatter(o.lon, o.lat, s=9 * k ** 2, color='#eab79f', edgecolor='white', lw=.3, zorder=2, label=f'другие следы вдали от постов ({n2})'); ax.scatter(P.lon, P.lat, s=11 * k ** 2, color=BLUE, marker='^', edgecolor='white', lw=.4, zorder=3, label='пост Казгидромета'); ax.scatter(q.lon, q.lat, s=(9 + np.sqrt(q['pop']) / 4.2) * k ** 2, color=EMB, edgecolor='white', lw=.6, zorder=4, label=f'слепая зона, от 3\u00a0000 жителей ({n1})')
    for r in q.itertuples():
        if r.ru in lab: dx, dy, ha = lab[r.ru]; ax.annotate(dict(Косшы='Косшы, Акмол').get(r.ru, r.ru), (r.lon, r.lat), xytext=(dx * k, dy * k), textcoords='offset points', ha=ha, va='center', fontsize=plt.rcParams['font.size'] * .9, color=INK, zorder=3, arrowprops=dict(arrowstyle='-', lw=.5, color='#5b6672', shrinkA=0, shrinkB=2) if abs(dx) + abs(dy) > 14 else None)
    ax.set_xlim(46, 87.6); ax.set_ylim(39.6, 55.6); ax.set_aspect(1 / math.cos(math.radians(48))); ax.axis('off'); h, l = ax.get_legend_handles_labels(); ax.legend([h[2], h[0], h[1]], [l[2], l[0], l[1]], loc='lower right', bbox_to_anchor=(1.03, -.05), fontsize=plt.rcParams['font.size'] * .84, handletextpad=.1, labelspacing=.35); return save(f, 'blind', S)

KP = [(.5, (.3, .6), 1035), (.7, (.6, 1.0), 1203), (1.6, (1.3, 1.9), 294), (2.2, (1.9, 2.6), 191), (3.2, (2.7, 3.7), 142), (4.5, (3.9, 5.1), 117)]; P0 = 47
def kar_data():
    """20 m darkening around Karaganda CHP-3: median map, per-scene profile to the north-east, one-parameter optical law"""
    z = np.load('out/kar20.npz'); L = np.load('out/kar20_lc.npz'); A = np.where(z['A'] == -32768, np.nan, z['A'] / 100.); fld = L['fld']; N = A.shape[1]; yy, xx = np.mgrid[0:N, 0:N]; dx = (xx + .5 - N / 2) * .02; dy = (N / 2 - yy - .5) * .02; r = np.hypot(dx, dy); az = np.degrees(np.arctan2(dx, dy)) % 360; sec = np.abs((az - 45 + 180) % 360 - 180) <= 45
    F = np.where(fld, A, np.nan); M = np.nanmedian(F, 0); M[np.isfinite(F).sum(0) < 3] = np.nan; T = []; D = []; n = []
    for km, (a, b), p in KP:
        m = (r >= a) & (r < b) & sec; q = M[m & np.isfinite(M)]; D.append(float(np.median(q))); n.append(len(q)); row = []
        for i in range(len(F)): v = F[i][m]; v = v[np.isfinite(v)]; row.append(float(np.median(v)) if len(v) >= 30 else np.nan)
        T.append(row)
    T = np.array(T).T; P = np.array([p for *_, p in KP], float); y = -np.log(1 - np.array(D) / 100); x = np.sqrt(P) - math.sqrt(P0); k = float(np.exp(np.mean(np.log(y / x)))); ks = y / x
    return dict(M=M, L=L, T=T, D=np.array(D), n=n, P=P, k=k, kr=(float(ks.min()), float(ks.max())), ids=[str(i) for i in z['ids']], A=A)
def kar(S, Q=None, w=12.):
    Q = Q or kar_data(); b = S['big']; f, (a, c) = plt.subplots(1, 2, figsize=(6.3 * (2.05 if b else 1), 3.0 * (2.05 if b else 1)), gridspec_kw=dict(width_ratios=[1, 1.12], wspace=.3)); N = Q['M'].shape[0]; h = int(w / .02); s = np.s_[N // 2 - h:N // 2 + h, N // 2 - h:N // 2 + h]; from scipy import ndimage as ndi
    A = np.nanmedian(np.where(np.isfinite(Q['A']), Q['A'], np.nan), 0)[s]; bu, wa, tr = [Q['L'][k][s] / 100. for k in ('built', 'water', 'tree')]; g = CM(np.clip(A, 0, 45) / 45)[..., :3]; nd = ~np.isfinite(A); g[nd] = (.8, .83, .87); g = g + (np.array([163, 193, 224]) / 255 - g) * np.clip(wa * 1.4, 0, 1)[..., None]; g = g + (np.array([238, 140, 98]) / 255 - g) * (np.clip(bu * 1.3, 0, 1) * .85)[..., None]; a.imshow(np.clip(g, 0, 1), extent=(-w, w, -w, w), interpolation='antialiased')
    th = np.linspace(0, math.pi / 2, 60)
    for R in (1, 3, 5): a.plot(R * np.sin(th), R * np.cos(th), color=BLUE, lw=1.6 if b else .9); a.text(-.25, R, f'{R}' + (' км' if R == 5 else ''), color=BLUE, fontsize=plt.rcParams['font.size'] * .8, fontweight='bold', ha='right', va='center', bbox=dict(boxstyle='round,pad=.1', fc=(1, 1, 1, .85), ec='none'))
    a.plot([0, 0], [0, 5], color=BLUE, lw=1.2 if b else .7); a.plot([0, 5], [0, 0], color=BLUE, lw=1.2 if b else .7); a.plot(0, 0, marker='o', ms=S['ms'] * 1.1, mfc=EMB, mec='white', mew=1.2); a.annotate('ТЭЦ-3', (0, 0), xytext=(-6, -4), textcoords='offset points', ha='right', va='top', fontweight='bold', color=INK, bbox=dict(boxstyle='round,pad=.15', fc=(1, 1, 1, .8), ec='none')); a.set_xticks([]); a.set_yticks([]); [v.set_visible(False) for v in a.spines.values()]; a.plot([-w + 1, -w + 6], [-w + 1.1] * 2, color=INK, lw=2.5 if b else 1.6); a.text(-w + 3.5, -w + 1.5, '5 км', ha='center', va='bottom', color=INK, fontsize=plt.rcParams['font.size'] * .9, bbox=dict(boxstyle='round,pad=.1', fc=(1, 1, 1, .7), ec='none'))
    lo, hi = np.nanpercentile(Q['T'], 25, axis=0), np.nanpercentile(Q['T'], 75, axis=0); X = np.linspace(47, 1500, 300); c.plot(X, 100 * (1 - np.exp(-Q['k'] * (np.sqrt(X) - math.sqrt(P0)))), color=GREY, lw=S['lw'], ls='--', zorder=1); c.vlines(Q['P'], lo, hi, color=EMB, lw=S['lw'] * .8, alpha=.5); c.plot(Q['P'], Q['D'], 'o', color=EMB, ms=S['ms'] * 1.25, mec='white', mew=1, zorder=3); c.set_xscale('log')
    e = 1.7 if b else 1; PO = {.5: (-7, 0, 'right'), .7: (7, 0, 'left'), 1.6: (7, -5, 'left'), 2.2: (5, 9, 'right'), 3.2: (-6, 4, 'right'), 4.5: (-6, -5, 'right')}
    for (km, _, p), y in zip(KP, Q['D']): ox, oy, ha = PO[km]; c.annotate(ru(km) + ' км', (p, y), xytext=(ox * e, oy * e), textcoords='offset points', va='center', ha=ha, fontsize=plt.rcParams['font.size'] * .92, bbox=dict(boxstyle='round,pad=.05', fc=(1, 1, 1, .75), ec='none'), zorder=2)
    from matplotlib.ticker import FixedLocator, NullLocator; c.set_xlim(52, 2300); c.set_ylim(0, 55); comma(c, True); c.xaxis.set_major_locator(FixedLocator([100, 200, 500, 1000])); c.xaxis.set_minor_locator(NullLocator()); c.set_xlabel('Пыль по пробам снега, мг/м² в сутки'); c.set_ylabel('Потемнение со спутника, %'); c.yaxis.grid(True, color=GRID, lw=.7); c.set_axisbelow(True); return save(f, 'kar', S), Q
