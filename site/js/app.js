/* AqQar: запуск, адреса страниц, главная, поиск */
(function () {
  'use strict';
  const AQ = window.AQ, h = AQ.h, t = (k, v) => AQ.t(k, v), V = AQ.view;
  AQ.meta = window.AQ_META; AQ.sources = window.AQ_SOURCES || []; AQ.RINGS = [[0.3, 1], [1, 2], [2, 3], [3, 5], [5, 8], [8, 12]];
  { const { c, r } = window.AQ_PLACES; AQ.places = r.map((row) => { const o = {}; c.forEach((k, i) => (o[k] = row[i])); return o; }); }
  AQ.byId = {}; AQ.places.forEach((p) => (AQ.byId[p.id] = p));

  /* поиск без учёта регистра, казахских букв и ё */
  const norm = (s) => (s || '').toLowerCase().replace(/ё/g, 'е').replace(/[әæ]/g, 'а').replace(/ғ/g, 'г').replace(/қ/g, 'к').replace(/ң/g, 'н').replace(/ө/g, 'о').replace(/[ұү]/g, 'у').replace(/һ/g, 'х').replace(/і/g, 'и').replace(/[^a-zа-я0-9]+/g, ' ').trim(); AQ.norm = norm;
  AQ.places.forEach((p) => (p._k = [p.ru, p.kk, p.en].concat((p.old || '').split('|')).filter(Boolean).map(norm)));
  /* «город Экибастуз» и «Экибастуз» это один и тот же запрос */
  const GEN = /^(город|г|село|с|поселок|пос|п|аул|ауыл|станция|city|town|village)\s+|\s+(город|село|поселок|каласы|ауылы|кенти|city|town|village)$/; AQ.query = (s) => { const q = norm(s); return q.replace(GEN, '') || q; };
  /* сколько букв надо исправить, чтобы из одного слова получилось другое; перестановка соседних букв считается за одну */
  const edits = (a, b) => { let q = [], p = Array.from({ length: b.length + 1 }, (_, j) => j); for (let i = 1; i <= a.length; i++) { const c = [i]; for (let j = 1; j <= b.length; j++) { c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] !== b[j - 1] ? 1 : 0)); if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) c[j] = Math.min(c[j], q[j - 2] + 1); } q = p; p = c; } return p[b.length]; };
  /* русское слово, набранное в английской раскладке: fcnfyf это астана */
  const LAY = Object.fromEntries([..."qwertyuiop[]asdfghjkl;'zxcvbnm,."].map((c, i) => [c, 'йцукенгшщзхъфывапролджэячсмитьбю'[i]]));
  AQ.find = function (s, n, once) {
    const q = AQ.query(s); if (!q) return []; const pick = (f, max) => AQ.places.map((p) => [Math.min(...p._k.map(f)), p]).filter((x) => x[0] <= max).sort((a, b) => a[0] - b[0] || b[1].pop - a[1].pop).slice(0, n || 8).map((x) => x[1]);
    let L = pick((k) => (k === q ? 0 : k.startsWith(q) ? 1 : k.includes(' ' + q) ? 2 : k.includes(q) ? 3 : 9), 3);
    if (!L.length && q.length > 3) { const lim = q.length > 6 ? 2 : 1; L = pick((k) => (Math.abs(k.length - q.length) > lim ? 9 : edits(k, q)), lim); L.near = true; } /* опечатка: предлагаем похожие */
    if (!L.length && !once) for (const a of [/[а-яё]/i.test(s) ? '' : [...s.toLowerCase()].map((c) => LAY[c] || c).join(''), q.includes(' ') ? q.split(' ')[0] : '']) { const M = a.length > 2 ? AQ.find(a, n, true) : []; if (M.length) return M; } /* раскладка или лишнее слово */
    return L;
  };

  function searchBox() {
    let hits = [], opts = [], cur = -1; const inp = h('input', { type: 'search', placeholder: t('search_ph'), 'aria-label': t('search_ph'), autocomplete: 'off', role: 'combobox', 'aria-expanded': 'false', 'aria-controls': 'hits' }), list = h('ul', { cls: 'hits', id: 'hits', role: 'listbox', style: 'display:none' });
    const go = (p) => { list.style.display = 'none'; AQ.go('#/p/' + p.id); };
    const render = () => { hits = AQ.find(inp.value); cur = hits.length ? 0 : -1; const q = inp.value.trim(); list.style.display = q ? '' : 'none'; inp.setAttribute('aria-expanded', String(!!q)); opts = hits.map((p, i) => h('li', { role: 'option', 'aria-selected': i === cur ? 'true' : 'false' }, h('button', { type: 'button', tabindex: -1, onclick: () => go(p) }, h('b', {}, AQ.placeName(p)), h('span', { cls: 'num', style: { color: 'var(--ink)' } }, p.ok ? AQ.pct(p.d) : ''), h('span', {}, [AQ.regName(p.reg), p.pop ? AQ.num(p.pop) : null].filter(Boolean).join(' · '))))); list.replaceChildren(...(hits.near && hits.length ? [h('li', { cls: 'mute small', role: 'presentation', style: { padding: '8px 12px 4px' } }, t('search_near'))] : []), ...(opts.length ? opts : [h('li', { cls: 'mute', style: { padding: '12px' } }, t('search_none'))])); };
    inp.addEventListener('input', render); inp.addEventListener('focus', () => { if (inp.value) render(); if (innerWidth <= 900) setTimeout(() => box.scrollIntoView({ block: 'start', behavior: AQ.calm() ? 'auto' : 'smooth' }), 280); }); /* на телефоне поднимаем поле над клавиатурой */ inp.addEventListener('blur', () => setTimeout(() => (list.style.display = 'none'), 180));
    inp.addEventListener('keydown', (e) => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (!hits.length) return; cur = (cur + (e.key === 'ArrowDown' ? 1 : -1) + hits.length) % hits.length; opts.forEach((l, i) => l.setAttribute('aria-selected', String(i === cur))); opts[cur].scrollIntoView({ block: 'nearest' }); } else if (e.key === 'Enter' && hits[cur]) go(hits[cur]); else if (e.key === 'Escape') { inp.value = ''; render(); } });
    const box = h('div', { cls: 'search' }, AQ.icon('search'), inp, list); return box;
  }

  let group = 'city';
  AQ.rankRow = (p, i, max) => h('li', {}, h('button', { onclick: () => AQ.go('#/p/' + p.id) }, h('i', { cls: 'num' }, i + 1), h('span', {}, h('b', {}, AQ.placeName(p)), h('span', { cls: 'r' }, AQ.regName(p.reg))), h('span', { cls: 'num' }, AQ.pct(p.d)), h('span', { cls: 'bar', style: { '--v': Math.max(1, 100 * p.d / max) + '%', '--c': AQ.soot(p.d) } })));
  V.home = function () {
    AQ.map.select(null); const m = AQ.meta, list = h('ol', { cls: 'rank' }), seg = h('div', { cls: 'seg', role: 'group', 'aria-label': t('g_label') });
    const fill = () => { const L = AQ.places.filter((p) => p.g === group && p.rank).sort((a, b) => a.rank - b.rank).slice(0, 7), mx = Math.max(1, ...L.map((p) => p.d)); list.replaceChildren(...L.map((p, i) => AQ.rankRow(p, i, mx))); seg.replaceChildren(...['city', 'town', 'village'].map((g) => h('button', { 'aria-pressed': String(g === group), onclick: () => { group = g; fill(); } }, t('g_' + g)))); }; fill();
    return h('div', {}, h('section', { cls: 'lead' }, h('h1', {}, t('home_h')), h('p', {}, t('home_p')), searchBox()), h('div', { cls: 'facts' }, h('div', {}, h('b', { cls: 'num' }, AQ.num(m.nMeasured)), h('span', {}, t('f1'))), h('div', {}, h('b', { cls: 'num' }, AQ.num(m.nDet)), h('span', {}, t('f2'))), h('div', {}, h('b', { cls: 'num' }, AQ.num(m.blind.n)), h('a', { href: '#/posts' }, t('f3', { k: m.blind.km, p: AQ.num(m.blind.people / 1000) })))), h('section', { cls: 'sec' }, h('h2', {}, t('why_h')), h('p', { html: t('why_p', { u: 'https://www.worldbank.org/en/news/press-release/2023/04/25/kazakhstan-discusses-actions-to-reduce-air-pollution-with-partners', n: m.blind.n, p: AQ.num(m.blind.people / 1000) }) }), h('a', { cls: 'more', href: '#/posts' }, t('why_a'))), h('section', { cls: 'sec' }, h('h2', {}, t('top_h')), h('p', {}, t('top_p')), seg, list, h('a', { cls: 'more', href: '#/cities' }, t('top_more'))), h('section', { cls: 'sec' }, h('h2', {}, t('any_h')), h('p', {}, t('any_p'))));
  };

  /* ---------- каркас ---------- */
  const LANGS = [['ru', 'RU'], ['kk', 'ҚАЗ'], ['en', 'EN']];
  function header() {
    const r = route()[0], nav = [['', 'nav_map'], ['cities', 'nav_cities'], ['posts', 'nav_posts'], ['sources', 'nav_sources'], ['lab', 'nav_lab'], ['method', 'nav_method']], cur = ['p', 'at'].includes(r) ? '' : r;
    document.getElementById('top').replaceChildren(h('div', { cls: 'brand' }, h('a', { href: '#/', 'aria-label': 'AqQar' }, h('span', { html: AQ.logo, style: { display: 'flex' } }), h('b', {}, 'AqQar')), h('div', { cls: 'lang', role: 'group', 'aria-label': 'Language' }, LANGS.map(([k, n]) => h('button', { lang: k, 'aria-pressed': String(AQ.lang === k), onclick: () => setLang(k) }, n)))), h('nav', { 'aria-label': t('nav_label') }, nav.map(([k, n]) => h('a', { href: '#/' + k, 'aria-current': cur === k ? 'page' : null }, t(n)))));
  }
  function setLang(k) { AQ.lang = k; try { localStorage.setItem('aqqar.lang', k); } catch (e) { /* приватный режим */ } document.documentElement.lang = k; document.querySelectorAll('[data-t]').forEach((e) => (e.textContent = t(e.dataset.t)));
    const u = new URLSearchParams(location.search); if (u.has('lang') && u.get('lang') !== k) { u.set('lang', k); try { history.replaceState(history.state, '', '?' + u + location.hash); } catch (e) { /* открыто из папки */ } } render(); AQ.map.refresh(); }
  const route = () => location.hash.replace(/^#\/?/, '').split('/');
  AQ.go = (u) => { if (location.hash === u) render(); else location.hash = u; };
  /* у каждой записи истории свой номер: после «Назад» список открывается на том же месте */
  const seen = {}; let now = null; try { history.scrollRestoration = 'manual'; } catch (e) { /* старый браузер */ }
  function render() {
    const [r, a] = route(), v = document.getElementById('view'), phone = innerWidth <= 900; let el, id = history.state && history.state.aq;
    if (now) seen[now] = phone ? scrollY : v.scrollTop; if (!id) { id = String(Math.random()); try { history.replaceState({ aq: id }, ''); } catch (e) { /* нет доступа */ } } now = id;
    document.body.dataset.wide = ['cities', 'sources', 'lab', 'method'].includes(r) ? '1' : '0'; header(); AQ.tip && AQ.tip(null); if (AQ.map.raw) AQ.map.raw.invalidateSize({ pan: false }); /* ширина панели уже новая, а на телефоне карта бывает скрыта */
    { const n = document.querySelector('#top nav'), c = n && n.querySelector('[aria-current]'); if (c) n.scrollLeft = c.offsetLeft - n.clientWidth / 2 + c.offsetWidth / 2; }
    if (r !== 'posts') AQ.map.plan(null);
    if (r === 'p') el = V.passport(a); else if (r === 'at') { const [la, lo] = (a || '').split(',').map(Number); el = isFinite(la) && isFinite(lo) ? V.at(la, lo) : V.home(); } else if (V[r] && r !== 'home') { AQ.map.select(null); el = V[r](); } else el = V.home();
    document.title = (r === 'p' && AQ.byId[a] ? AQ.placeName(AQ.byId[a]) + ' · ' : '') + t('title'); v.replaceChildren(el); const top = seen[id];
    if (!phone) v.scrollTop = top || 0; else if (top != null) scrollTo(0, top); else if (r) document.getElementById('panel').scrollIntoView({ block: 'start' }); else scrollTo(0, 0);
  }
  let saved = null; try { saved = localStorage.getItem('aqqar.lang'); } catch (e) { /* нет доступа */ } const q = new URLSearchParams(location.search).get('lang');
  AQ.lang = LANGS.some((l) => l[0] === q) ? q : LANGS.some((l) => l[0] === saved) ? saved : 'ru';
  document.querySelector('.skip').addEventListener('click', (e) => { e.preventDefault(); document.getElementById('panel').focus(); });
  AQ.map.init(); addEventListener('hashchange', render); setLang(AQ.lang);
})();
