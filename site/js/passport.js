/* AqQar: паспорт населённого пункта и живая проверка по спутниковому снимку */
(function () {
  'use strict';
  const AQ = window.AQ, h = AQ.h, t = (k, v) => AQ.t(k, v), V = (AQ.view = AQ.view || {});
  const back = () => h('button', { cls: 'back', onclick: () => AQ.go('#/') }, AQ.icon('back'), t('back'));
  AQ.back = () => { const b = back(); const s = b.querySelector('svg'); s.style.width = '18px'; s.style.height = '18px'; return b; };
  const dirName = (a) => t('dirs').split('|')[Math.round(((a % 360) + 360) % 360 / 45) % 8];
  const bearing = (a, b, c, d) => { const r = Math.PI / 180; return Math.atan2(Math.sin((d - b) * r) * Math.cos(c * r), Math.cos(a * r) * Math.sin(c * r) - Math.sin(a * r) * Math.cos(c * r) * Math.cos((d - b) * r)) / r; };

  function near(lat, lon, km) { return AQ.sources.filter((s) => s.kind !== 'ai').map((s) => ({ s, k: AQ.km(lat, lon, s.lat, s.lon) })).filter((x) => x.k <= km).sort((a, b) => a.k - b.k); }
  /* источники собраны только по Казахстану, поэтому за его границей выводов не делаем */
  const inKZ = (lat, lon) => AQ.meta.borders.features.some(({ geometry: g }) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some(([r]) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if (r[i][1] > lat !== r[j][1] > lat && lon < (r[j][0] - r[i][0]) * (lat - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) c = !c; return c; }));
  function sourceList(lat, lon, home) {
    const L = near(lat, lon, 25).filter((x) => x.s.kind !== 'dump' || x.s.ru).slice(0, 6); if (!L.length) return h('p', { cls: 'mute small', style: { 'margin-top': '10px' } }, t(home || inKZ(lat, lon) ? 'src_none' : 'src_abroad'));
    return h('ul', { cls: 'src' }, L.map(({ s, k }) => h('li', {}, h('i', { cls: 'dot ' + s.kind }), h('a', { cls: 'nm', href: `#/at/${s.lat},${s.lon}` }, AQ.srcName(s)), h('span', { cls: 'mute small' }, AQ.num(k, k < 10 ? 1 : 0) + ' ' + t('u_km') + ', ' + dirName(bearing(lat, lon, s.lat, s.lon))))));
  }

  V.passport = function (id) {
    const p = AQ.byId[id]; if (!p) { AQ.go('#/'); return h('div'); }
    AQ.map.select(p); const st = AQ.state(p), lv = AQ.level(p), n = AQ.placeName(p), alt = [p.kk, p.ru, p.en].filter((x, i, a) => x && x !== n && a.indexOf(x) === i).join(' · '), R = AQ.RINGS, W = p.w ? p.w.filter((x) => x != null).length : 0;
    const el = h('article', { cls: 'pass' }, AQ.back(), h('h1', {}, n), h('p', { cls: 'alt' }, [AQ.regName(p.reg), p.pop ? AQ.people(p.pop) : null, alt].filter(Boolean).join(' · ')));
    if (!st) el.append(h('div', { cls: 'note' }, h('span', { html: t('nodata') })));
    else {
      const risk = AQ.risk(p), doubt = st === 'ok' && risk[0] >= 25; /* у маленьких сёл случайной бывает каждая третья отметка */
      const big = st === 'ok' ? [AQ.num(p.d, p.d < 10 ? 1 : 0), h('small', {}, '\u00a0%')] : st === 'few' ? [AQ.num(p.d, 0), h('small', {}, '\u00a0% ?')] : h('span', { cls: 'none' }, t(p.d > p.err ? 'unsure' : 'none'));
      el.append(h('div', { cls: 'verdict' }, h('div', { cls: 'swatch', style: { background: `radial-gradient(circle at 50% 50%, ${p.r.map((d, i) => AQ.soot(st === 'ok' ? d || 0 : 0) + ' ' + Math.round([8, 22, 36, 54, 76, 100][i]) + '%').join(',')})` }, title: t('swatch') }), h('div', {}, h('div', { cls: 'big num' }, big), st === 'ok' ? h('p', { cls: 'unit' }, t('big_u')) : null, h('p', { cls: 'what', html: t(st === 'few' ? 'lvlx' : doubt ? 'lvlr' : st === 'no' && p.d > p.err ? 'lvl0b' : 'lvl' + lv, { n: p.sc }) }))));
      if (st === 'ok') el.append(split(p));
      if (p.own && AQ.byId[p.own]) el.append(h('p', { cls: 'small mute', style: { 'margin-top': '12px' } }, t('own'), h('a', { href: '#/p/' + p.own }, AQ.placeName(AQ.byId[p.own])), '.'));
      if (st === 'ok' && p.sc < AQ.meta.firmScenes) el.append(h('div', { cls: 'note warn', html: t('prelim', { n: p.sc }) }));
      if (doubt) el.append(h('div', { cls: 'note warn', html: t('small_risk', { s: AQ.span(risk) }) }));
      const q = AQ.meta.queue.indexOf(p.id); if (q >= 0) el.append(h('div', { cls: 'note warn', html: t('blind', { k: AQ.dist(p.pk), i: q + 1, n: AQ.meta.queue.length }) })); else if (st === 'ok' && p.pk > AQ.meta.blind.km) el.append(h('div', { cls: 'note' }, t('far_post', { k: AQ.dist(p.pk) })));
      const row = (k, v) => [h('dt', {}, k), h('dd', {}, v)];
      el.append(h('dl', { cls: 'kv' }, row(t('kv_trace'), AQ.num(p.d, 1) + ' ± ' + AQ.pct(p.err, 1)), row(t('kv_raw'), AQ.num(p.raw, 1) + ' ± ' + AQ.pct(p.rerr, 1)), st === 'ok' && p.foot ? row(t('kv_foot'), AQ.num(p.foot) + ' ' + t('u_km')) : null, p.rank ? row(t('rk_' + p.g), t('rank_of', { a: p.rank, b: AQ.num(p.of) })) : null, row(t('kv_scenes'), t('scenes_n', { n: p.sc, w: W, f: AQ.plural(p.sc, t('f_img').split('|')), z: AQ.plural(W, t('f_win').split('|')) })), st === 'ok' ? row(t('kv_false'), t('about', { s: AQ.span(risk) })) : null, p.heat ? row(t('kv_heat'), t('heat_' + p.heat)) : null, row(t('kv_post'), p.post ? t('yes') : t('no_near', { k: AQ.dist(p.pk) }))));
      const lim = (x) => AQ.num(x, x < 10 ? 1 : 0); if (st !== 'few') el.append(h('p', { cls: 'cap' }, st === 'ok' ? t('pm_ok', { d: AQ.num(p.d, 1), e: AQ.num(p.err, 1), a: lim(Math.max(0, p.d - p.err)), b: lim(p.d + p.err) }) : t('pm_no')));
      if (st !== 'few') el.append(h('section', { cls: 'sec ch' }, h('h2', {}, t('ring_h')), AQ.ringChart(R.map(([a, b], i) => ({ from: a, to: b, d: p.r[i] })), { noise: p.err, label: t('ring_h') + ' ' + n }), h('p', { cls: 'cap' }, t('ring_c', { e: AQ.pct(p.err, 1) }))));
      const ws = AQ.meta.winters; if (W > 1) el.append(h('section', { cls: 'sec ch' }, h('h2', {}, t('win_h')), AQ.barChart(ws.map((w, i) => ({ k: w, v: p.w[i] })), { label: t('win_h') }), h('p', { cls: 'cap' }, t('win_c'))));
    }
    el.append(liveBox(p.lat, p.lon, p));
    el.append(h('section', { cls: 'sec' }, h('h2', {}, t('near_h')), h('p', {}, t('near_p')), sourceList(p.lat, p.lon, true)));
    if (st === 'ok') el.append(h('section', { cls: 'sec act' }, h('h2', {}, t('act_h')), h('p', {}, t('act_p')), h('div', { cls: 'row' }, h('button', { cls: 'btn', onclick: () => AQ.copy(letter(p), t('copied')) }, AQ.icon('doc'), t('act_letter')), h('button', { cls: 'btn ghost', onclick: () => print() }, AQ.icon('print'), t('act_print')), /^http/.test(location.protocol) ? h('button', { cls: 'btn ghost', onclick: () => share(n) }, AQ.icon('link'), t('act_link')) : null)));
    el.append(h('p', { cls: 'cap pr' }, t('print_src')));
    return el;
  };
  /* из чего складывается потемнение: серое объясняет природа, чёрное остаётся на людей */
  function split(p) {
    const nat = Math.max(0, p.raw - p.d), all = Math.max(p.raw, p.d), few = nat < Math.max(0.3, 0.05 * all), up = p.d > p.raw + 0.3, key = up ? 'splitup' : few ? 'split0' : 'split', T = t(key, { raw: AQ.pct(p.raw, 1), nat: AQ.pct(nat, 1), d: AQ.pct(p.d, 1) });
    return h('div', { cls: 'split' }, h('div', { cls: 'sbar', role: 'img', 'aria-label': T }, h('i', { style: { flex: String(p.d), background: AQ.soot(Math.max(p.d, 8)) } }), few ? null : h('i', { cls: 'nat', style: { flex: String(nat) } })), h('div', { cls: 'skey' }, h('span', {}, t('sp_man')), few ? null : h('span', {}, t('sp_nat'))), h('p', { cls: 'cap' }, T));
  }
  /* на телефоне открывается меню «Поделиться», на компьютере адрес копируется */
  const share = (n) => { if (navigator.share && matchMedia('(pointer:coarse)').matches) navigator.share({ title: n + ' · AqQar', url: location.href }).catch(() => { /* передумали */ }); else AQ.copy(location.href, t('copied_l')); };
  /* письмо зависит от места: есть ли пост, известно ли население, есть ли рядом крупные объекты */
  const letter = (p) => { const L = near(p.lat, p.lon, 25).filter((x) => x.s.kind !== 'dump').slice(0, 3); return t('letter', { who: t(p.pop ? 'let_who' : 'let_who0', { pop: AQ.num(p.pop), lat: p.lat.toFixed(4), lon: p.lon.toFixed(4) }), r2: t(p.post ? 'let_r2p' : 'let_r2'), r3: t(L.length ? 'let_r3s' : 'let_r3'), place: AQ.placeName(p), reg: AQ.regName(p.reg), d: AQ.pct(p.d, 1), raw: AQ.pct(p.raw, 1), e: AQ.pct(p.err, 1), post: p.post ? t('let_here') : t('let_far', { k: AQ.dist(p.pk) }), n: p.sc + ' ' + AQ.plural(p.sc, t('f_img').split('|')), src: L.map(({ s, k }) => AQ.srcName(s) + ' (' + (k < 1 ? t('let_1km') : AQ.num(k, 0) + ' ' + t('u_km')) + ')').join('; ') || t('let_nosrc') }); };

  V.at = function (lat, lon) {
    let best = null; AQ.places.forEach((p) => { const k = AQ.km(lat, lon, p.lat, p.lon); if (!best || k < best.k) best = { p, k }; });
    if (!best || best.k > 1500) { AQ.go('#/'); return h('div'); }
    const s = AQ.sources.find((x) => x.lat === lat && x.lon === lon), home = inKZ(lat, lon), row = (k, v) => [h('dt', {}, k), h('dd', {}, v)]; /* станция, завод, карьер или просто точка */
    AQ.map.select({ lat, lon, pop: 0, area: 0.03 }, { fly: !!s || !AQ.map.raw.getBounds().contains([lat, lon]) });
    const el = h('article', { cls: 'pass' }, AQ.back(), h('h1', {}, s ? s[AQ.lang] || s.ru || t(s.kind === 'ai' ? 'mine_noname' : 'src_' + s.kind) : t('at_h')), h('p', { cls: 'alt' }, (s ? t('src_' + s.kind) + ' · ' : '') + lat.toFixed(4) + ', ' + lon.toFixed(4)));
    if (s && s.d != null) el.append(h('dl', { cls: 'kv' }, row(t(s.kind === 'ai' ? 'kv_trace' : 'c_dark3'), s.kind === 'ai' ? AQ.pct(s.d) : s.ok ? AQ.num(s.d, 1) + ' ± ' + AQ.pct(s.err, 1) : t('no_trace')), s.area && s.kind === 'ai' ? row(t('kv_area'), AQ.num(s.area, 1) + ' ' + t('u_km2')) : null), h('p', { cls: 'cap' }, t(s.kind === 'ai' ? 'at_ai' : 'big_p')));
    el.append(h('p', { cls: 'mute', style: { 'margin-top': '12px' } }, t(home ? 'at_near' : 'at_near0'), h('a', { href: '#/p/' + best.p.id }, AQ.placeName(best.p)), ', ' + AQ.num(best.k, best.k < 10 ? 1 : 0) + ' ' + t('u_km')), liveBox(lat, lon, null), h('section', { cls: 'sec' }, h('h2', {}, t('near_h')), sourceList(lat, lon)), h('p', { cls: 'more' }, h('a', { href: `https://www.google.com/maps/@${lat},${lon},2500m/data=!3m1!1e3`, target: '_blank', rel: 'noopener' }, t('gmap'))));
    return el;
  };

  /* ---------- живая проверка ---------- */
  const seasons = () => { const y = new Date().getFullYear(), m = new Date().getMonth(), last = m >= 10 ? y + 1 : y, o = []; for (let k = last; k >= 2019; k--) o.push(k); return o; };
  let last = null; /* последний результат: остаётся на экране, когда меняют язык */
  function liveBox(lat, lon, p) {
    let job = 0; const box = h('section', { cls: 'live' }), body = h('div'); box.append(h('h2', {}, t('live_h')), h('p', {}, t('live_p')), body);
    const idle = (msg) => {
      last = null; const sel = h('select', { 'aria-label': t('live_season') }, seasons().map((y) => h('option', { value: y }, t('winter') + ' ' + (y - 1) + '/' + String(y).slice(2))));
      body.replaceChildren(msg ? h('p', { style: { color: '#ffc7ab' } }, msg) : '', h('div', { cls: 'row' }, sel, h('button', { cls: 'btn', onclick: () => search(+sel.value) }, AQ.icon('sat'), t('live_go'))), p && AQ.meta.demo && AQ.meta.demo.place === p.id ? h('div', { cls: 'row' }, h('button', { cls: 'btn ghost', onclick: demo }, t('live_demo'))) : '');
    };
    const bar = h('div', { cls: 'prog' }, h('i')), step = h('p', { cls: 'small' }); const prog = (k, v, s) => { bar.style.setProperty('--p', v); step.textContent = t('st_' + k) + (s && s.date ? ' ' + AQ.date(s.date) : ''); };
    const wait = () => body.replaceChildren(bar, step, h('div', { cls: 'row' }, h('button', { cls: 'btn ghost', onclick: () => { job++; idle(); } }, t('cancel')))), fail = (e) => { console.warn(e); idle(navigator.onLine === false ? t('live_off') : t('live_err')); };
    async function search(y) {
      const my = ++job; wait(); prog('search', 0.05);
      try { const now = new Date().toISOString().slice(0, 10), to = y + '-03-31' < now ? y + '-03-31' : now, L = await AqLive.findScenes(lon, lat, { from: y - 1 + '-11-15', to }); if (my !== job) return; if (!L.length) return idle(t('live_none')); L.sort((a, b) => AqLive.score(a) - AqLive.score(b)); run(L[0], L, 2); }
      catch (e) { if (my === job) fail(e); }
    }
    /* tries: сколько раз можно самим взять следующую дату, если снег на снимке подтаял; weak: лучший из слабых */
    async function run(scene, L, tries, weak) {
      const my = ++job, next = () => L.find((x) => x !== scene && !x.no); wait(); prog('bands', 0.08, scene);
      try {
        const r = await AqLive.analyze({ lon, lat, scene, onProgress: (...a) => { if (my === job) prog(...a); } }); if (my !== job) return;
        if (r.error || (!r.reliable && tries)) { scene.no = r.error ? 2 : 1; const s = next(); if (s) return run(s, L, Math.max(0, tries - (r.error ? 0 : 1)), weak || (r.error ? null : { r, scene })); }
        if (r.error && !weak) return idle(t('live_bg')); const w = weak && (r.error || !r.reliable) ? weak : { r, scene }; show(w.r, w.scene, L.filter((x) => x.no !== 2));
        const age = await AqLive.snowAge(lon, lat, w.scene.date).catch(() => null); if (my === job && last && age != null) { last.age = age; aged(age); }
      } catch (e) { if (my === job) fail(e); }
    }
    const aged = (d) => { const s = body.querySelector('.age'); if (s && d != null) s.textContent = d ? t('snowage', { n: d, w: AQ.plural(d, t('days').split('|')) }) : t('snowage0'); };
    async function demo() {
      const my = ++job; body.replaceChildren(bar, step); prog('bands', 0.3);
      try { await new Promise((ok, no) => { if (window.AQ_DEMO) return ok(); const s = h('script', { src: 'data/demo.js', onload: ok, onerror: no }); document.head.append(s); }); const D = await AQ.unpackDemo(); prog('math', 0.9, D.scene); await new Promise((r) => setTimeout(r, 40)); if (my !== job) return; const r = AqLive.compute(D.scene, D.bands, D.lc); r.scene = D.scene; show(r, D.scene, [D.scene]); } catch (e) { console.warn(e); idle(t('live_err')); }
    }
    function show(r, scene, L) {
      last = { lat, lon, r, scene, L }; const c = h('canvas', { width: 640, height: 640, role: 'img', 'aria-label': t('live_map') }); paint(c, r, scene); const inner = r.rings.slice(0, 3).filter((x) => x.d != null), sum = inner.reduce((a, x) => a + x.n, 0), d = sum ? inner.reduce((a, x) => a + x.d * x.n, 0) / sum : null, light = d != null && d < -0.5;
      const pick = h('select', { 'aria-label': t('live_dates'), onchange: (e) => { const s = L.find((x) => x.id === e.target.value); if (s) run(s, L, 0); } }, L.slice().sort((a, b) => b.date.localeCompare(a.date)).slice(0, 30).map((s) => h('option', { value: s.id, selected: s.id === scene.id }, AQ.date(s.date) + ', ' + t('cloud') + ' ' + AQ.num(s.cloud) + '%')));
      body.replaceChildren(c, h('div', { cls: 'out' }, h('span', { cls: 'num' }, d == null ? '–' : AQ.pct(light ? -d : d, Math.abs(d) < 10 ? 1 : 0)), h('span', {}, d == null ? t('live_nofield') : t(light ? 'live_neg' : 'live_res', { date: AQ.date(scene.date) })), p && p.d != null ? h('span', { cls: 'num', style: { 'font-size': '22px', color: '#ff9b6b' } }, AQ.pct(p.raw)) : '', p && p.d != null ? h('span', { cls: 'small' }, t('live_norm')) : ''), h('p', { cls: 'age small' }), AQ.ringChart(r.rings.map((x) => ({ from: x.from, to: x.to, d: x.d })), { max: 25, dark: true, noise: Math.min(6, 1.6 * r.mad), second: p && p.d != null ? AQ.RINGS.map(([a, b], i) => ({ from: a, to: b, d: p.rr[i] })) : null, label: t('ring_h') }), h('p', { cls: 'cap' }, t(p && p.d != null ? 'live_cap2' : 'live_cap')), r.reliable ? '' : h('p', { cls: 'small', style: { color: '#ffc7ab' } }, t('live_weak')), h('div', { cls: 'row' }, pick, h('button', { cls: 'btn ghost', onclick: () => { job++; idle(); } }, t('live_other'))));
    }
    if (last && last.lat === lat && last.lon === lon) { const w = last; show(w.r, w.scene, w.L); last.age = w.age; aged(w.age); } else idle(); return box;
  }
  function paint(c, r, s) {
    const N = AqLive.N, rad = Math.round(15 / AqLive.KM), n = 2 * rad, o = document.createElement('canvas'); o.width = o.height = n; const g = o.getContext('2d'), im = g.createImageData(n, n), x0 = Math.round(s.col) - rad, y0 = Math.round(s.row) - rad;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const X = x + x0, Y = y + y0, k = (y * n + x) * 4; let q = [43, 56, 70]; if (X >= 0 && Y >= 0 && X < N && Y < N) { const i = Y * N + X; if (r.D[i] === r.D[i]) q = AQ.rgb(100 * r.D[i]); else if (r.built[i] > 0.2) q = [233, 122, 74]; else if (r.water[i] > 0.4) q = [120, 164, 208]; else q = [120, 134, 148]; } im.data[k] = q[0]; im.data[k + 1] = q[1]; im.data[k + 2] = q[2]; im.data[k + 3] = 255; }
    g.putImageData(im, 0, 0); const G = c.getContext('2d'); G.imageSmoothingEnabled = true; G.imageSmoothingQuality = 'high'; G.drawImage(o, 0, 0, c.width, c.height); const k = c.width / n; G.strokeStyle = '#ff6b2c'; G.lineWidth = 2.5; G.beginPath(); G.arc(c.width / 2, c.height / 2, 7, 0, 7); G.stroke(); const km = 5 / AqLive.KM * k; G.fillStyle = 'rgba(18,22,27,.75)'; G.fillRect(16, c.height - 48, km + 20, 34); G.fillStyle = '#fff'; G.fillRect(26, c.height - 24, km, 3); G.font = '600 15px Golos, sans-serif'; G.fillText('5 ' + t('u_km'), 26, c.height - 30);
  }
  AQ.unpackDemo = async function () {
    const D = window.AQ_DEMO, un = async (s) => { const b = Uint8Array.from(atob(s), (c) => c.charCodeAt(0)); return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()); }, bands = {}, lc = {};
    for (const k in D.bands) { const a = await un(D.bands[k]); if (k === 'scl') bands[k] = a; else { const n = a.length / 2, o = new Float32Array(n); let v = 0; for (let i = 0; i < n; i++) { v = (v + (a[i] | (a[i + n] << 8))) & 65535; o[i] = v; } bands[k] = o; } }
    for (const k in D.lc) lc[k] = Float32Array.from(await un(D.lc[k]), (x) => x / 100); return { scene: D.scene, bands, lc };
  };
})();
