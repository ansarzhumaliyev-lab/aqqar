"""sources for the site: snow around big plants and mines + dark spots that the algorithm found by itself far from towns"""
from facts import *
import ghost, glob
hv = ext.hav

def measured(o, p, ix='Mr'):
    """the 3-km disc around every object: raw darkening, trace after the AI, both errors and the double rule, exactly as for the control points"""
    T = pd.DataFrame([dict(id=i, num=-1, kind=s['kind'], ru=s.get('ru') or '', lat=s['lat'], lon=s['lon'], pop=0.) for i, s in enumerate(o)]); G, _ = ghost.measure(T); G = G.reset_index(drop=True); g, _ = two_errors(G.copy(), p.copy(), ix)
    for _, r in g.iterrows(): o[int(r.id)].update(d=round(float(r[ix + 'c']), 1), raw=round(float(r.Mc), 1), err=round(float(r.err), 1), rerr=round(float(r.errM), 1), ok=int(r.ok), sc=int(r.ns))
    return o

def osm_objects():
    o = []
    for f, k in (('quarry', 'mine'), ('industrial', 'industry'), ('plants', 'plant')):
        for e in json.load(open(f'../geo/osm/{f}.json', encoding='utf-8'))['elements']:
            b = e.get('bounds'); t = e['tags']
            if b: la, lo, a = (b['minlat'] + b['maxlat']) / 2, (b['minlon'] + b['maxlon']) / 2, (b['maxlat'] - b['minlat']) * 111 * (b['maxlon'] - b['minlon']) * 111 * math.cos(math.radians(b['minlat']))
            else: la, lo, a = e.get('lat'), e.get('lon'), 0.
            if la is not None: o.append((la, lo, a, k, t.get('name:ru') or t.get('name') or '', t.get('name:kk')))
    return pd.DataFrame(o, columns=['lat', 'lon', 'km2', 'kind', 'name', 'kk'])

def edge(a, X):
    """distance from a point to the edge of the nearest object (object = circle of the same area)"""
    r, i = [], []
    for la, lo in zip(a.lat, a.lon): q = hv(la, lo, X.lat.values, X.lon.values) - np.sqrt(X.km2.values / np.pi); r.append(q.min()); i.append(int(q.argmin()))
    return np.array(r), np.array(i)

NAMES = {'Угольный разрез Шебарколь': 'Угольный разрез Шубарколь', 'Угольный разрез "Каражыра"': 'Угольный разрез Каражыра', 'рудник "ТУР"': 'Рудник Тур', 'Краснооктябрьское бокситовое рудоуправление': 'Краснооктябрьское бокситовое рудоуправление', 'Оркен-Кентобе': 'Рудник Кентобе', 'Дробилка': '', 'Хаджиконган': 'Карьер Хаджиконган'}
def spots(p, near=3.):
    """stable dark spots >= 3 km2, >= 10 km from towns; the list of mines was never shown to the algorithm. Returns table + Fisher test against the control points"""
    S = pd.concat([pd.DataFrame(pickle.load(open(f, 'rb'))[0]) for f in sorted(glob.glob('out/spots_?.pkl'))], ignore_index=True); n0 = len(S); q = S[(S.ns >= 5) & (S.agree >= .7)].sort_values('area', ascending=False).reset_index(drop=True); keep = []
    for i, r in q.iterrows():
        if all(q.tile[j] == r.tile or hv(r.lat, r.lon, q.lat[j], q.lon[j]) > max(4., .7 * (math.sqrt(r.area / math.pi) + math.sqrt(q.area[j] / math.pi))) for j in keep): keep.append(i)
    U = q.loc[keep].reset_index(drop=True); O = osm_objects(); Y = O[(O.kind == 'mine') & (O.km2 >= .3)].reset_index(drop=True); a, i = edge(U, Y); U['km_mine'] = a; U['known'] = a < near; U['mine'] = [NAMES.get(n, n) for n in Y.name[i]]; U['mine_kk'] = Y.kk[i].values; P = p[p.ns >= 5]; b, _ = edge(P, Y); k2, n2 = int((b < near).sum()), len(P)
    def cmp(u): k1, n1 = int((u.km_mine < near).sum()), len(u); return dict(k=k1, n=n1, k0=k2, n0=n2, ratio=round((k1 / n1) / (k2 / n2), 1), p=float(st.fisher_exact([[k1, n1 - k1], [k2, n2 - k2]], alternative='greater')[1]))
    return U, dict(raw=n0, all=len(U), known=int(U.known.sum()), test=cmp(U), strict=cmp(U[U.dvil >= 9]))
