"""stage 7: facts + tables -> site/data/*.js and the open CSV. Reads out/final.pkl made by run_facts.py; nothing is typed by hand except old city names."""
import json, os, pickle, re, sys, math
import numpy as np, pandas as pd
import names
from facts import *
OLD = {'Астана': 'Нур-Султан|Целиноград|Акмола|Акмолинск|Astana', 'Конаев': 'Капшагай|Капчагай|Кунаев|Konaev|Kapshagay', 'Шымкент': 'Чимкент|Chimkent', 'Алтай': 'Зыряновск', 'Риддер': 'Лениногорск', 'Атырау': 'Гурьев', 'Актау': 'Шевченко', 'Семей': 'Семипалатинск|Semipalatinsk|Semey', 'Тараз': 'Джамбул|Жамбыл', 'Актобе': 'Актюбинск', 'Костанай': 'Кустанай', 'Кокшетау': 'Кокчетав', 'Алматы': 'Алма-Ата|Верный|Alma-Ata', 'Уральск': 'Орал|Uralsk', 'Усть-Каменогорск': 'Оскемен|Oskemen|Ust-Kamenogorsk', 'Петропавловск': 'Кызылжар|Петропавл|Petropavl|Petropavlovsk', 'Экибастуз': 'Екибастуз', 'Жезказган': 'Джезказган', 'Талдыкорган': 'Талды-Курган', 'Кандыагаш': 'Октябрьск', 'Тобыл': 'Затобольск', 'Ерейментау': 'Ерментау', 'Аксу': 'Ермак', 'Бурабай': 'Боровое|Borovoe', 'Караганда': 'Karagandy|Qaraghandy|Qaragandy', 'Кызылорда': 'Кзыл-Орда', 'Туркестан': 'Туркистан'}
jd = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'), default=lambda v: None if (isinstance(v, float) and not math.isfinite(v)) else (float(v) if isinstance(v, np.floating) else int(v) if isinstance(v, np.integer) else str(v)))
nn = lambda v, k=1: None if v is None or not np.isfinite(v) else math.copysign(math.floor(abs(float(v)) * 10 ** k + .5 + 1e-9) / 10 ** k, float(v)) + 0.  # half up, as in the paper
grp = lambda p: 'city' if p >= 50000 else 'town' if p >= 5000 else 'village'

def borders(tol=.012):
    from shapely.geometry import shape, mapping
    g = json.load(open('../geo/regions.geojson', encoding='utf-8')); o = []
    for f in g['features']:
        s = shape(f['geometry']).simplify(tol, preserve_topology=True); m = mapping(s); rnd = lambda c: [rnd(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 3), round(c[1], 3)]; o.append(dict(type='Feature', properties={}, geometry=dict(type=m['type'], coordinates=rnd(m['coordinates']))))
    return dict(type='FeatureCollection', features=o)

def places(d, ix, W):
    """all settlements of the country; measured ones carry the numbers"""
    pl = pd.read_csv('places.csv'); regs = pl.dropna(subset=['iso']).drop_duplicates('iso').sort_values('iso'); RG = [dict(iso=a, ru=b, kk=c, en=names.REG[b]) for a, b, c in zip(regs.iso, regs.reg_ru, regs.reg_kk)]; ri = {r['iso']: i for i, r in enumerate(RG)}; D = d.set_index('osm'); D = D[~D.index.duplicated()]; m = d[d.main & (d.ns >= 5)].copy(); m['g'] = m['pop'].fillna(0).map(grp); m['rank'] = m.groupby('g')[ix + 'c'].rank(ascending=False, method='first'); of = m.groupby('g').size().to_dict(); m = m[m.ok]; rk = dict(zip(m.osm, m['rank'])); own = {(r.tile, r.lab): int(r.osm) for r in d[d.main].itertuples()}; P = ext.posts(); K = np.stack([hav(pl.lat.values, pl.lon.values, a, b) for a, b in zip(P.lat, P.lon)]).min(0); H, _ = ext.heat(pl); C = ['id', 'ru', 'kk', 'en', 'old', 'lat', 'lon', 'pop', 'reg', 'area', 'd', 'err', 'ok', 'raw', 'rerr', 'foot', 'r', 'rr', 'w', 'sc', 'own', 'rank', 'of', 'g', 'heat', 'post', 'pk']; R = []
    for i, p in pl.iterrows():
        pop = 0 if not np.isfinite(p['pop']) else int(p['pop']); q = D.loc[p.osm] if p.osm in D.index else None; g = grp(pop); en = names.english(p.ru, p.en); kk = p.kk if isinstance(p.kk, str) and p.kk != p.ru else None
        row = [int(p.osm), p.ru, kk, en, OLD.get(p.ru) if pop > 15000 or (p.ru == 'Бурабай' and pop > 3000) else None, round(p.lat, 4), round(p.lon, 4), pop, ri.get(p.iso)]
        if q is None: row += [None] * 14 + [g]
        else: r = rk.get(int(p.osm)); row += [nn(q.area, 2), nn(q[ix + 'c']), nn(q.err), int(q.ok), nn(q.Mc), nn(q.errM), int(q.foot) if q.ok else 0, [nn(q.get(ix + k, np.nan)) for k in RK], [nn(q.get('M' + k, np.nan)) for k in RK], [q.w.get(y, (None,))[0] for y in W], int(q.ns), None if q.main else own.get((q.tile, q.lab)), None if r is None or not np.isfinite(r) else int(r), of.get(g) if r is not None else None, g]
        row += [H[i], 1 if K[i] < 6 else 0, round(float(K[i]), 1) if K[i] < 20 else int(round(K[i]))]; assert len(row) == len(C), (len(row), len(C)); R.append(row)
    return RG, dict(c=C, r=R), pl.assign(pk=K, heat=H)

FUEL = dict(coal='уголь / coal', gas='газ / gas', mixed='уголь и газ / both')
def csv_out(d, ix, W, f):
    """open table for Excel: semicolons and decimal commas, an empty cell where the population is unknown, firm marks first, every column explained in its title"""
    q = d[d.main].copy(); q['tier'] = np.where(~q.ok, 0, np.where(q.ns < 5, 1, 2)); q = q.sort_values(['tier', ix + 'c'], ascending=False); one = lambda s: [nn(v) for v in s]
    o = pd.DataFrame({'Название / name (ru)': q.ru, 'Атауы / name (kk)': q.kk, 'Name (en)': [names.english(a, b) for a, b in zip(q.ru, q.en)], 'Область / region': q.reg_ru, 'Жителей / population': [int(v) if np.isfinite(v) and v > 0 else None for v in q['pop']], 'Вывод / verdict': [('след найден / footprint found' if n >= 5 else 'предварительно / preliminary') if k else ('мало снимков / few images' if n < 3 else 'не обнаружен / not detected') for k, n in zip(q.ok, q.ns)],
        'След людей, % / human footprint, %': one(q[ix + 'c']), 'Погрешность следа, ± / footprint uncertainty, ±': one(q.err), 'Всё потемнение, % / total darkening, %': one(q.Mc), 'Погрешность потемнения, ± / darkening uncertainty, ±': one(q.errM), 'Ясных снимков / clear images': q.ns, 'След тянется на, км / footprint reaches, km': [int(v) if k and v > 0 else None for k, v in zip(q.ok, q.foot)], 'До поста Казгидромета, км / to a station, km': one(q.pk), 'Чем топят / heating fuel': [FUEL.get(v) for v in q.heat], 'Широта / latitude': q.lat.round(4), 'Долгота / longitude': q.lon.round(4)})
    for k, n in zip(RK, ['0,3–1', '1–2', '2–3', '3–5', '5–8', '8–12']): o[f'След в {n} км от окраины, % / footprint at {n.replace(",", ".")} km, %'] = one(q[ix + k])
    for y in W: o[f'След зимой {y - 1}/{y % 100}, % / footprint in winter {y - 1}/{y % 100}, %'] = one([np.nan if v.get(y) is None or v[y][0] is None else v[y][0] for v in q.w])
    o['Номер OpenStreetMap / OpenStreetMap id'] = q.osm; o['Квадрат Sentinel-2 / Sentinel-2 tile'] = q.tile
    for c in ('Жителей / population', 'След тянется на, км / footprint reaches, km'): o[c] = pd.array(o[c].tolist(), dtype='Int64')
    o.to_csv(f, index=False, encoding='utf-8-sig', sep=';', decimal=','); return len(o)

BAD = re.compile('мясо|хлеб|мол(очн|зав|око)|кондит|пив|водоканал|мебел|кирпич|асфальт|АБЗ|птице|мельн|мук|мельк|элеват|масл|швей|тепли|гараж|автобус|таксо|скла|кожев|рыб|вин|спирт|керамз|щеб|строй|авто|хлоп|фарм|гофро|светотех|МСБ|сельмаш|посуды|бывш|подстанц|станция Завод|суконн|локомотив|быстровозв|рис|сыр|судорем|ремонт|мехзавод|механич|инструмент|трансформ|электротех|аккумулят|мостов|бетон|ЖБИ|водокач|биокомб|осетр|ГКП|сервис|закуп|конструк|изделия|энергозавод|радио|нефтяного обор|машиностр|цех|тяжёл|нефтемаш|агрорем|домостр|жби|автомат|пласт|лес', re.I)
GOOD = re.compile('ГОК|горно|обогат|металлург|металл|алюмин|ферро|цемент|цинк|свин|медь|медеп|титан|кокс|нефтехим|НПЗ|нефтеперераб|глинозем|глинозём|рудник|карьер|разрез|Qarmet|Arcelor|сталь|литей|фосфор|хром|кремн|кеніші|мине', re.I)
def sources(p):
    """curated power plants + named heavy industry and mines from OSM + spots found by the algorithm"""
    import srcs, names; o = []; pl = ext.rd('plants.csv')
    for _, r in pl[pl.lat.notna()].iterrows():
        f = str(r.fuel); k = 'gas' if f.startswith('газ') else 'coal'
        if f.startswith('не пров'): continue
        o.append(dict(kind=k, lat=round(r.lat, 4), lon=round(r.lon, 4), ru=r.plant))
    def add(e, kind):
        b = e.get('bounds'); la, lo = ((b['minlat'] + b['maxlat']) / 2, (b['minlon'] + b['maxlon']) / 2) if b else (e.get('lat'), e.get('lon')); t = e['tags']; n = t.get('name:ru') or t.get('name')
        if la is None or (n and any(hav(la, lo, x['lat'], x['lon']) < 1.2 for x in o if x['kind'] == kind)): return
        o.append(dict(kind=kind, lat=round(la, 4), lon=round(lo, 4), ru=n, kk=t.get('name:kk'), en=t.get('name:en')))
    for f in ('industrial', 'plants'):
        for e in json.load(open(f'../geo/osm/{f}.json', encoding='utf-8'))['elements']:
            n = e['tags'].get('name:ru') or e['tags'].get('name') or ''
            if e['tags'].get('power') or not GOOD.search(n) or BAD.search(n): continue
            add(e, 'mine' if re.search('карьер|разрез|рудник|кеніш', n, re.I) else 'industry')
    for e in json.load(open('../geo/osm/quarry.json', encoding='utf-8'))['elements']:
        b = e.get('bounds'); 
        if not b: continue
        ha = (b['maxlat'] - b['minlat']) * 111 * (b['maxlon'] - b['minlon']) * 111 * math.cos(math.radians(b['minlat']))
        if ha >= 1.5 and e['tags'].get('name'): add(e, 'mine')
    for e in json.load(open('../geo/osm/plants.json', encoding='utf-8'))['elements']:
        if e['tags'].get('landuse') == 'landfill': add(e, 'dump')
    o = srcs.measured([x for x in o if x['ru'] not in names.DROP], p); U, info = srcs.spots(p); P = pd.read_csv('places.csv'); T = P[P['pop'].fillna(0) >= 3000].reset_index(drop=True); P = P[P['pop'].fillna(0) >= 300].reset_index(drop=True)
    for x in o:
        if x['kind'] == 'dump': names.apply(x)
        else: k = hav(x['lat'], x['lon'], T.lat.values, T.lon.values); i = int(np.argmin(k)); x['near'] = int(T.osm[i]); x['nk'] = int(k[i] + .5); names.apply(x)
    for _, s in U.sort_values('d', ascending=False).iterrows():
        k = hav(s.lat, s.lon, P.lat.values, P.lon.values); i = int(np.argmin(k)); o.append(dict(kind='ai' if s.known else 'spot', lat=round(s.lat, 4), lon=round(s.lon, 4), d=nn(s.d), area=nn(s.area), ru=(s.mine or None) if s.known else None, kk=(s.mine_kk if isinstance(s.mine_kk, str) else None) if s.known else None, near=int(P.osm[i]), nk=round(float(k[i])))); s.known and names.apply(o[-1])
    return o, info, U
