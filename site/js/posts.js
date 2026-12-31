/* AqQar: раздел «Посты». Слепые зоны по порядку и расчёт: сколько постов, сколько денег, сколько людей под наблюдением */
(function () {
  'use strict';
  const AQ = window.AQ, h = AQ.h, t = (k, v) => AQ.t(k, v), V = (AQ.view = AQ.view || {});
  const LINK = { b: 'https://kazhydromet.kz/uploads/calendar/324/polugodie_1_file/6a59ee32727cc1-pg-rk-byulleten-novyy-format.pdf', a: 'https://kapital.kz/economic/154117/v-akmolinskoj-oblasti-gazificiruyut-337-naselennyh-punktov-za-tri-goda.html', k: 'https://kapital.kz/economic/150910/zavershena-gazifikaciya-goroda-kosshi.html', h: 'https://www.healtheffects.org/publication/effect-air-pollution-control-mortality-and-hospital-admissions-ireland' };
  let n = 10;
  V.posts = function () {
    const m = AQ.meta, Q = m.queue.map((id) => AQ.byId[id]), all = Q.reduce((a, p) => a + p.pop, 0), list = h('ol', { cls: 'queue' }), o1 = h('div'), o2 = h('div');
    const calc = () => { const S = Q.slice(0, n), pop = S.reduce((a, p) => a + p.pop, 0); return { S, pop, share: Math.round(100 * pop / all), cost: Math.round(n * m.postCost) }; };
    const inp = h('input', { type: 'range', min: 1, max: Q.length, value: n, 'aria-label': t('po_sl'), oninput: (e) => { n = +e.target.value; draw(); } });
    function draw() {
      const c = calc(); inp.style.setProperty('--p', (n - 1) / (Q.length - 1)); inp.setAttribute('aria-valuetext', n + ' ' + AQ.plural(n, t('po_f').split('|')));
      o1.replaceChildren(h('b', { cls: 'num' }, n), h('span', {}, t('po_o1', { f: AQ.plural(n, t('po_f').split('|')), m: AQ.num(c.cost) }))); o2.replaceChildren(h('b', { cls: 'num' }, AQ.num(c.pop)), h('span', {}, t('po_o2', { s: c.share })));
      list.replaceChildren(...Q.map((p, i) => h('li', { cls: i < n ? 'on' : '' }, h('button', { onclick: () => AQ.go('#/p/' + p.id) }, h('i', { cls: 'qn' + (i < n ? ' on' : '') }, i + 1), h('span', { cls: 'q1' }, h('b', {}, AQ.placeName(p)), h('span', { cls: 'r' }, AQ.regName(p.reg))), h('span', { cls: 'num' }, AQ.pct(p.d, 1)), h('span', { cls: 'q2' }, AQ.people(p.pop) + ' · ' + t('po_km', { k: AQ.dist(p.pk) })), h('span', { cls: 'q3' }, '±\u00a0' + AQ.num(p.err, 1))))));
      AQ.map.plan(Q, n);
    }
    const letter = () => { const c = calc(); return t('po_let', { n: n + ' ' + AQ.plural(n, t('po_f').split('|')), k: m.blind.km, p: AQ.num(c.pop), s: c.share, m: AQ.num(c.cost), list: c.S.map((p, i) => t('po_row', { i: i + 1, place: AQ.placeName(p), reg: AQ.regName(p.reg), ppl: AQ.people(p.pop), d: AQ.num(p.d, 1), e: AQ.num(p.err, 1), k: AQ.dist(p.pk) })).join('\n') }); };
    const few = AQ.places.filter((p) => p.ok && !p.own && p.pop >= m.blind.pop && p.pk > m.blind.km && p.sc < m.firmScenes).sort((a, b) => b.pop - a.pop);
    const el = h('article', { cls: 'posts' }, h('h1', {}, t('po_h')), h('p', { cls: 'mute', style: { 'margin-top': '12px' } }, t('po_p', { n: Q.length, k: m.blind.km, s: m.firmScenes })), h('div', { cls: 'plan' }, h('label', {}, t('po_sl'), inp), h('div', { cls: 'facts two' }, o1, o2)), h('p', { cls: 'cap' }, t('po_rule')), h('div', { cls: 'row' }, h('button', { cls: 'btn', onclick: () => AQ.copy(letter(), t('copied')) }, AQ.icon('doc'), t('po_copy'))), list, h('p', { cls: 'cap', style: { 'margin-top': '18px' } }, t('po_note', { n: Q.length })), few.length ? h('p', { cls: 'cap' }, t('po_few'), few.map((p, i) => [i ? ', ' : '', h('a', { href: '#/p/' + p.id }, AQ.placeName(p))]), '.') : null, h('section', { cls: 'sec' }, h('h2', {}, t('po_nx')), h('p', {}, t('po_np')), h('ol', { cls: 'steps' }, t('po_ns', LINK).split('|').map((x) => h('li', {}, h('div', { html: x })))), h('p', { cls: 'note', html: t('po_nd', LINK) })));
    draw(); return el;
  };
})();
