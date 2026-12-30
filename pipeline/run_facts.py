"""stage 6 driver: run_facts.main() -> out/final.pkl (tables) and out/facts.json (all numbers quoted anywhere)"""
from facts import *
import glob, pickle, json

def ai_quality(pd_='pred'):
    """how well the counterfactual describes land that the model has not seen (control land only)"""
    q = []
    for f in sorted(glob.glob(pd_ + '/MGRS-*.npz')):
        if 'tmp' in f: continue
        z = np.load(f); q.append(json.loads(str(z['q']))); z.close()
    q = pd.DataFrame(q); w = q.dropna(subset=['r2']); W = w.n / w.n.sum(); sw = lambda c: float((w[c] * W).sum()); ss = lambda c: float(1 - ((1 - w[c]) * w.sd ** 2 * w.n).sum() / (w.sd ** 2 * w.n).sum()); d = w.dropna(subset=['d_raw']); nd = d.nd / d.nd.sum()
    return dict(tiles=len(q), tuned=int(q.tuned.sum()), px=int(w.n.sum()), r2_nat=round(ss('r2_nat'), 3), r2=round(ss('r2'), 3), r2_med=round(float(w.r2.median()), 3), gt_raw=round(100 * sw('gt_raw'), 1), gt=round(100 * sw('gt'), 1), discs=int(d.nd.sum()), d_raw=round(float(((d.d_raw ** 2) * nd).sum() ** .5), 2), d_tun=round(float(((d.d_tun ** 2) * nd).sum() ** .5), 2), d95_raw=round(float((d.d95_raw * nd).sum()), 2), d95=round(float((d.d95 * nd).sum()), 2)), q

def scenes_used():
    n, dates, npx = set(), [], 0
    for f in glob.glob('comp/MGRS-*.npz'):
        if 'tmp' in f: continue
        z = np.load(f)
        for m in json.loads(str(z['meta'])):
            if m['ok']: n.add((os.path.basename(f), m['date'])); dates.append(m['date'])
        if 'D' in z.files: npx += int((z['D'] != -32768).sum())
        z.close()
    return dict(scenes=len(n), first=min(dates), last=max(dates), px_mln=round(npx / 1e6, 1), km2=round(npx * (PX / 1000) ** 2 / 1000))

def loo(K, a):
    """rank correlation when any one settlement is left out"""
    q = K[['v', a]].dropna(); r = [float(st.spearmanr(q.v.drop(i), q[a].drop(i))[0]) for i in q.index]; return [round(min(r), 2), round(max(r), 2)]

def kar_check(pd_):
    """published dust load north-east of the Karaganda plant against the satellite at the same distances"""
    o = []
    for r, v in KARD:
        a = point_profile(*KAR, pd_=pd_, rings=((max(.25, r - .35), r + .35),), sector=(45, 50))[0]; o.append(dict(km=r, dust=v, d=a['med'], n=a['n']))
    q = [(x['dust'], x['d']) for x in o if x['d'] is not None]; a = st.spearmanr(*zip(*q)); return dict(pts=o, rho=round(float(a[0]), 2), p=round(float(a[1]), 3), n=len(q), ring=point_profile(*KAR, pd_=pd_), ne=point_profile(*KAR, pd_=pd_, sector=(45, 45)), sw=point_profile(*KAR, pd_=pd_, sector=(225, 45)))

def placebo_points(p, ix, n=400, seed=4): q = p.dropna(subset=[ix + 'c']); return q.sample(min(n, len(q)), random_state=seed)

def main(ix='Mr', rings='out/rings2.pkl', old='out/rings_old.pkl', pd_='pred', verbose=True):
    S, P, I = load([rings]); d = ext.join(settlements(S)); d['pop'] = d['pop'].astype(float); p = geo(pd.DataFrame(P)); F = dict(ix=ix, made=datetime.date.today().isoformat(), tiles=len(I)); F['scenes'] = scenes_used(); F['choose'] = choose(d, p); F['noise'] = noise(p, ix); F['noise_raw'] = noise(p, 'M'); F['halves'] = halves(d, ix); d, p = two_errors(d, p, ix); d = winters(d, I, ix); d = footprint(d, ix)
    q = p.dropna(subset=[ix + 'c', 'err']); m = d[d.main]; q3 = q[q.ns >= MINS]; F['fp'] = round(100 * float(q3.ok.mean()), 1); F['fp_raw'] = round(100 * float(q3.okM.mean()), 1); F['fp_ai'] = round(100 * float(q3.okA.mean()), 1); F['n_placebo3'] = len(q3); F['few'] = int((m.ns < MINS).sum()); F['fn_neg'] = round(100 * float((q[ix + 'c'] < -q.err).mean()), 1); F['n_placebo'] = len(q)
    F['n_all'] = len(d); F['n_main'] = len(m); F['n_det'] = int(m.ok.sum()); F['n_det_raw'] = int(m.okM.sum()); F['n_det_ai'] = int(m.okA.sum()); F['n6'] = int((m.ok & (m[ix + 'c'] >= 6)).sum()); F['n12'] = int((m.ok & (m[ix + 'c'] >= 12)).sum()); F['raw12'] = int((m.okM & (m.Mc >= 12)).sum()); F['pop_measured'] = int(d['pop'].fillna(0).sum()); F['neg'] = int((m[ix + 'c'] < -m.err).sum()); F['err_med'] = round(float(m.err.median()), 2)
    thr = {i: F['noise']['p95'] for i in range(20)}; F['pop'] = bypop(d, p, ix, thr); m2 = m.assign(b=pd.cut(m['pop'], [-1, 500, 2000, 10000, 50000, 2e5, 1e8], labels=False), det=m.ok); F['det_by_pop'] = [[int(b), round(100 * float(g.det.mean()), 1), int(g.det.sum()), len(g)] for b, g in m2.groupby('b')]
    F['decay'] = decay(d, p, ix); a, L, Z = age(S, P, I, d, ix); F['age'] = a; F['wind'] = wind(d, I, ix); F['sun'] = sun(d, I, ix); F['heat'] = heat_test(d, ix); K, k = kaz(d, ix); F['kaz'] = k; F['kaz_loo'] = loo(K, 'PM10_mean'); R = region_test(d, ix); F['region'] = R[['reg_ru', 'median', 'mean', 'det', 'count', 'household_coal_kt']].round(3).to_dict('records')
    r = R.dropna(subset=['household_coal_kt']); r = r[r['count'] >= 15]; s = st.spearmanr(r.household_coal_kt, r['median']); F['region_rho'] = dict(rho=round(float(s[0]), 2), p=round(float(s[1]), 3), n=len(r))
    G, F['ghost'] = ghosts(p, ix); F['heat_ctrl'] = heat_ctrl(d, p, G, ix); F['decay']['ghost'] = curve(G, ix); F['false_share'] = false_share(d, p, F['ghost']['k'] / F['ghost']['n3']); F['n_tested'] = int((m.ns >= MINS).sum()); F['false_n'] = [round(F['n_tested'] * F['fp'] / 100), round(F['n_tested'] * F['ghost']['k'] / F['ghost']['n3'])]; F['halves5'] = halves(m[m['pop'] >= 5000], ix); c0 = m[(m['pop'] >= 3000) & (m.pk > 15) & (m.ns >= 5)]; F['blind_cand'] = len(c0); F['blind_false'] = [round(len(c0) * float(p[p.ns >= MINS].dropna(subset=['Mc']).ok.mean()), 1), round(len(c0) * F['ghost']['k'] / F['ghost']['n3'], 1)]; B, b = blind(d, ix); F['blind'] = b; F['kar'] = kar_check(pd_)
    on = None
    if os.path.exists(old): So, Po, Io = load([old]); od = settlements(So); on, o = oldnew(d, od, ix); on0, o0 = oldnew(d.assign(errx=d.errM), od, 'M'); c0 = on0[on0['pop'] >= 100000]; o0['cities'] = c0[['ru', 'pop', 'o', 'n']].round(2).to_dict('records'); F['oldnew_raw'] = o0; F['oldnew'] = o; c = on[on['pop'] >= 100000]; F['oldnew']['cities'] = c[['ru', 'pop', 'o', 'n', 'ns_o', 'ns_n', 'err']].round(2).to_dict('records'); F['oldnew']['noise'] = noise(pd.DataFrame(Po), ix)['sd']
    if pd_: F['ai'], aq = ai_quality(pd_)
    pickle.dump(dict(G=G, d=d, p=p, K=K, R=R, B=B, on=on, L=L, F=F), open('out/final.pkl', 'wb')); json.dump(F, open('out/facts.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda v: float(v) if isinstance(v, np.floating) else int(v) if isinstance(v, np.integer) else str(v)); return F, d, p, K, R, B, on
