"""stage 8 driver: final.pkl + spots -> site/data (meta.js, places.js, sources.js, demo.js, open CSV, code archive)"""
from core import *
from build_site import *
import base64, zlib, zipfile, glob, warnings
from scipy import stats as st
warnings.filterwarnings('ignore')
SITE = r'site'
def put(name, var, o):
    f = os.path.join(SITE, 'data', name); s = f'window.{var}={jd(o)};'; open(f, 'w', encoding='utf-8').write(s); return len(s) // 1024

KZL = {'Экибастуз': (9, 4, 's'), 'Аксу': (9, 4, 's'), 'Сарань': (9, 4, 's'), 'Темиртау': (9, 4, 's'), 'Караганда': (0, -11, 'm'), 'Астана': (0, -11, 'm'), 'Павлодар': (0, 19, 'm'), 'Кокшетау': (-9, 4, 'e'), 'Костанай': (9, 4, 's'), 'Кандыагаш': (0, -11, 'm'), 'Лисаковск': (0, -11, 'm'), 'Хромтау': (-9, 4, 'e'), 'Риддер': (9, 4, 's')}
def kaz_chart(K, k, pl, ind='PM10_mean'):
    q = K[['ru', 'v', ind]].dropna(); by = pl.sort_values('pop', ascending=False).drop_duplicates('ru').set_index('ru'); pts = []
    for n, y, x in zip(q.ru, q.v, q[ind] * 1000):
        b = by.loc[n] if n in by.index else None; o = dict(x=round(float(x), 1), y=round(float(y), 1), ru=n, kk=None if b is None or not isinstance(b.kk, str) else b.kk, en=None if b is None or not isinstance(b.en, str) else b.en)
        if n == 'Аксу': o.update(ru='Аксу (Акмолинская обл.)', kk='Ақсу (Ақмола обл.)', en='Aksu (Akmola region)')  # не путать с городом Аксу в Павлодарской области
        if n in KZL: dx, dy, a = KZL[n]; o.update(l=1, dx=dx, dy=dy, a={'s': 'start', 'e': 'end', 'm': 'middle'}[a])
        pts.append(o)
    X = [p['x'] for p in pts]; Y = max(p['y'] for p in pts); y1 = int(math.ceil(Y / 5) * 5); lo, hi = min(X) * .8, max(X) * 1.35
    return dict(pts=pts, x0=round(lo, 1), x1=round(hi, 1), y0=min(0, int(math.floor(min(p['y'] for p in pts) / 2) * 2)), y1=y1, yt=list(range(0, y1 + 1, 5 if y1 <= 25 else 10)), xt=[v for v in (5, 10, 20, 50, 100, 200, 300, 500) if lo <= v <= hi], rho=k[ind]['rho'], n=k[ind]['n'], p=k[ind]['p'])

def demo(osm, t, sid=None):
    """one stored scene of the raw satellite bands, so the live check also works without the internet"""
    pl = pd.read_csv('places.csv').set_index('osm').loc[osm]; z = np.load(f'comp/{t}.npz'); me = [m for m in json.loads(str(z['meta'])) if m['ok']]; epsg, tr = int(z['epsg']), [float(v) for v in z['tr']]; m = next((q for q in me if q['id'] == sid), None) or min(me, key=lambda q: (q['mad'], -q['snow'])); PL = {s['id']: s for f in ('plan', 'plan_south') for s in json.load(open(f'scan/{f}.json', encoding='utf-8'))['plan']}[m['id']]
    s = np.load(f"scan/npz/{m['id']}.npz"); off = offset_dn(PL, s); x, y = Transformer.from_crs(4326, epsg, always_xy=True).transform(pl.lon, pl.lat); lc = landcover(t, epsg, z['tr']); pk = lambda b: base64.b64encode(zlib.compress(b, 9)).decode(); B = {}
    for k, n in dict(g='green', r='red', n='nir08', s='swir16').items():
        v = s[k].astype('i4'); v = np.where(v > 0, np.maximum(1, np.round((v - off) / 4) * 4), 0).astype('u2').ravel(); d = np.diff(v.astype('i4'), prepend=0).astype('u2'); B[n] = pk((d & 255).astype('u1').tobytes() + (d >> 8).astype('u1').tobytes())
    B['scl'] = pk(s['c'].astype('u1').ravel().tobytes()); LC = {k: pk(np.clip(np.round(lc[k] * 100), 0, 100).astype('u1').ravel().tobytes()) for k in ('open', 'built', 'tree', 'water')}
    sc = dict(id=m['id'], date=m['date'], cloud=round(PL['cc'], 1), snow=round(PL['snow'], 1), sun=round(PL['sun'], 1), epsg=epsg, tr=tr, col=round((x - tr[2]) / PX, 2), row=round((tr[5] - y) / PX, 2), baseline=float(PL['base'] or 0), offset=0, edge=20); return dict(scene=sc, bands=B, lc=LC), m

README = """AqQar: код расчёта

Как повторить карту (Python 3.11+, пакеты: numpy scipy pandas scikit-learn rasterio pyproj shapely requests pillow matplotlib openpyxl):
 1. plan.py, tiles.py   выбор ясных зимних сцен Sentinel-2 в открытом каталоге Earth Search
 2. harvest.py       загрузка каналов B03, B04, B08, B11 и маски SCL в сетке 160 м
 3. compose.py       потемнение D по каждой сцене и медиана по сценам (core.py: маска, чистый уровень, формула)
 4. summer.py, dem.py, weather.py   летние снимки, рельеф, погода для модели ИИ
 5. ai_run.py        обучение модели «снег без людей» (ai.py: признаки), проверка на блоках 5° × 2,5° (примерно 360 × 280 км)
 6. tune_run.py      донастройка на далёкой степи каждого участка, проверка на блоках 40 км
 7. rings_run.py     кольца вокруг каждого населённого пункта и контрольные точки (rings2.py)
 8. run_facts.py     все числа работы (facts.py, stats1.py, agg.py, ext.py)
 9. ghost.py         вторая контрольная группа: заброшенные сёла
10. spots.py, srcs.py   тёмные пятна вдали от посёлков, снег вокруг станций и заводов
11. render.py, build_site.py, make_site.py   плитки карты и данные сайта
12. kar20.py, figs.py   сверка с пробами снега у Карагандинской ТЭЦ-3 на сетке 20 м, рисунки
13. extra.py, zones_xlsx.py   сверка с постами, очередь слепых зон, таблицы для текста работы
14. pavlodar.py     сверка с пробами снега из кварталов Павлодара
15. tm_plan.py, tm_get.py, temirtau.py   300 проб снега в Темиртау и снимки той же зимы; temirtau_karta/ чтение напечатанной карты проб
16. parity.py, parity_t.js   сверка расчёта в браузере (site/js/live.js) с расчётом на Python

prostoy_raschet.py   короткий пример с пояснениями: одна сцена, один город. С него удобно начать.

Открытые таблицы сайта: разделитель точка с запятой, десятичная запятая. В Python: pd.read_csv(файл, sep=';', decimal=',').

Данные: Copernicus Sentinel-2, ESA WorldCover 2021, Copernicus DEM, ERA5 через Open-Meteo, © участники OpenStreetMap (ODbL).
"""
CODE = 'core compose plan plan2 harvest scan_one summer dem weather ai ai_run local tune_run rings2 rings_run agg stats1 ext facts run_facts ghost spots srcs render build_site names make_site kar20 figs figs2 figs3 extra zones_xlsx pavlodar temirtau tm_plan tm_get parity tiles places prostoy_raschet'.split()
def code_zip():
    f = os.path.join(SITE, 'data', 'aqqar_code.zip'); n = 0
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('README.txt', README)
        for c in CODE:
            if os.path.exists(c + '.py'): z.writestr(c + '.py', open(c + '.py', encoding='utf-8').read().replace(repr(SITE)[1:-1].replace('\\\\', '\\'), 'site')); n += 1
            else: print('no file', c)
        for c in 'reg1 reg2 reg3 points comps iso osm vals soot soot2 soot3 cmp_soot'.split(): z.writestr(f'temirtau_karta/{c}.py', open(f'../tm/{c}.py', encoding='utf-8').read()); n += 1
        z.writestr('parity_t.js', open('../web/parity/t.js', encoding='utf-8').read().replace(SITE.replace('\\', '/'), './site'))
    return n + 1

def tile_list():
    """which map tiles exist: layer -> zoom -> x -> ranges of y (so the page never asks for a missing file)"""
    o = {}
    for k in ('ai', 'raw'):
        for f in glob.glob(f'tiles/{k}/*/*/*.webp'): z, x, y = [int(v) for v in f.replace('\\', '/')[:-5].split('/')[-3:]]; o.setdefault(k, {}).setdefault(z, {}).setdefault(x, []).append(y)
    def run(v):
        v = sorted(v); r = [[v[0], v[0]]]
        for y in v[1:]:
            if y == r[-1][1] + 1: r[-1][1] = y
            else: r.append([y, y])
        return r
    return {k: {z: {x: run(v) for x, v in q.items()} for z, q in u.items()} for k, u in o.items()}
def spots_csv(U):
    o = U.sort_values('d', ascending=False); one = lambda s: [nn(v) for v in s]; pd.DataFrame({'Карьер рядом / mine nearby': ['да / yes' if v else 'нет / no' for v in o.known], 'Название карьера / mine': [names.apply(dict(kind='ai', ru=m if isinstance(m, str) and m else None))['ru'] if k else None for k, m in zip(o.known, o.mine)], 'След, % / footprint, %': one(o.d), 'Всё потемнение, % / total darkening, %': one(o.raw), 'Площадь, км² / area, km²': one(o.area), 'Ясных снимков / clear images': o.ns, 'До города, км (пусто: дальше 99) / to a town, km (empty: over 99)': one(o.dtown.where(o.dtown < 99)), 'До села, км (пусто: дальше 99) / to a village, km (empty: over 99)': one(o.dvil.where(o.dvil < 99)), 'Широта / latitude': o.lat.round(4), 'Долгота / longitude': o.lon.round(4)}).to_csv(os.path.join(SITE, 'data', 'aqqar_spots.csv'), index=False, encoding='utf-8-sig', sep=';', decimal=',')
def main(demo_osm=None, demo_tile=None, demo_scene=None, KQ=None, X=None):
    os.makedirs(os.path.join(SITE, 'data'), exist_ok=True); z = pickle.load(open('out/final.pkl', 'rb')); d, p, K, B, F = z['d'], z['p'], z['K'], z['B'], z['F']; ix = F['ix']; W = [2022, 2023, 2024, 2025, 2026]; RG, PLS, pl = places(d, ix, W); src, info, U = sources(p); spots_csv(U); m = d[d.main]; q = B.copy(); q['w_'] = (q[ix + 'c'] - q.err) * q['pop']; queue = [int(v) for v in q.sort_values('w_', ascending=False).osm]; PO = ext.posts()
    sci = dict(dec={k: [None if v is None else v[0] for v in F['decay'][k]['rings']] for k in ('big', 'town', 'village', 'ghost', 'placebo')}, pop=[[i, g['med'], g['lo'], g['hi'], g['n']] for i, g in enumerate(F['pop']['groups'])], pl=dict(med=F['noise']['med'], n=F['noise']['n']), wind={k: F['wind']['demeaned'][k] for k in ('rel', 'diff', 'lo', 'hi')}, kaz=kaz_chart(K, F['kaz'], pl), ai=F.get('ai', {}), spots=info, ghost=F['ghost'], fp=F['fp'], heat=dict(dd=F['heat_ctrl']), scenes=F['scenes']['scenes'])
    sci['decn'] = F['decay']['big']['n']; assert F['decay']['big']['down'] == F['decay']['big']['n'], 'спад не у всех городов: поправить текст m_dec_p'
    if X: T = X['tm']; sci['tm'] = dict(points=T['points'], n=T['n'], rho=nn(T['rho'], 2), scenes=T['scenes'], soot=nn(T['soot'], 2), cls=[[a, b, n, nn(v)] for a, b, n, v, *_ in T['cls']])
    if KQ: r = st.spearmanr(KQ['P'], KQ['D'])[0]; pe = [st.spearmanr(range(6), q)[0] for q in __import__('itertools').permutations(range(6))]; sci['kar'] = dict(pts=[dict(km=k, dust=round(float(a)), d=round(float(b), 1)) for k, a, b in zip((.5, .7, 1.6, 2.2, 3.2, 4.5), KQ['P'], KQ['D'])], k=round(KQ['k'], 5), p0=47, rho=round(float(r), 2), p=round(float(np.mean(np.abs(pe) >= abs(r) - 1e-9)), 3))
    meta = dict(tiles=tile_list(), regions=[{k: r[k] for k in ('ru', 'kk', 'en')} for r in RG], borders=borders(), noise=round(F['err_med'], 1), winters=W, maxTile=9, nMeasured=F['n_main'], nDet=F['n_det'], fp=F['fp'], falseShare=[[g['false'], g['false2']] for g in F['false_share']], minScenes=3, firmScenes=5, blind=dict(n=F['blind']['n'], people=F['blind']['people'], few=F['blind']['few'], km=F['blind']['far'], pop=F['blind']['lo']), queue=queue, postCost=10.6, posts=[[round(a, 3), round(b, 3), c] for a, b, c in zip(PO.lat, PO.lon, PO.city)], demo=dict(place=demo_osm) if demo_osm else None, sci=sci, made=F['made'])
    print('regions', [r['ru'] for r in RG][:3], len(RG)); print('KB places', put('places.js', 'AQ_PLACES', PLS), 'meta', put('meta.js', 'AQ_META', meta), 'sources', put('sources.js', 'AQ_SOURCES', [o for o in src if o['kind'] != 'spot']), 'csv rows', csv_out(d, ix, W, os.path.join(SITE, 'data', 'aqqar_places.csv')), 'code files', code_zip())
    if demo_osm: D, mm = demo(demo_osm, demo_tile, demo_scene); print('demo KB', put('demo.js', 'AQ_DEMO', D), mm['id'], mm)
    return RG, PLS, src, meta
