/* AqQar: мелкие общие функции */
(function () {
  'use strict';
  const AQ = (window.AQ = window.AQ || {});

  /* создать элемент: h('div', {class:'x', onclick:f}, 'текст', узел, [узлы]) */
  AQ.h = function (tag, props) {
    const svg = /^(svg|path|circle|rect|line|g|text|polyline|polygon|defs|linearGradient|stop|title|clipPath)$/.test(tag);
    const e = svg ? document.createElementNS('http://www.w3.org/2000/svg', tag) : document.createElement(tag);
    for (const k in props || {}) {
      const v = props[k]; if (v == null || v === false) continue;
      if (k === 'html') e.innerHTML = v; else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), v);
      else if (k === 'style' && typeof v === 'object') for (const s in v) e.style.setProperty(s, v[s]);
      else e.setAttribute(k === 'cls' ? 'class' : k, v === true ? '' : v);
    }
    const add = (c) => { if (c == null || c === false) return; if (Array.isArray(c)) c.forEach(add); else e.append(c.nodeType ? c : document.createTextNode(c)); };
    for (let i = 2; i < arguments.length; i++) add(arguments[i]);
    return e;
  };

  /* числа по правилам языка: в русском и казахском запятая и неразрывный пробел */
  AQ.num = function (x, d) {
    if (x == null || !isFinite(x)) return '–';
    const s = Math.abs(x).toFixed(d || 0).split('.'), en = AQ.lang === 'en';
    s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, en ? ',' : '\u00a0');
    return (x < 0 && +Math.abs(x).toFixed(d || 0) !== 0 ? '\u2212' : '') + s.join(en ? '.' : ',');
  };
  AQ.dist = (x) => AQ.num(x, x < 20 ? 1 : 0);
  AQ.pct = (x, d) => AQ.num(x, d == null ? (Math.abs(x) < 10 ? 1 : 0) : d) + (AQ.lang === 'en' ? '%' : '\u00a0%');
  /* согласование с числом: plural(5, ['зима','зимы','зим']), по-английски plural(1, ['winter','winters']) */
  AQ.plural = function (n, f) { if (AQ.lang === 'en') return n === 1 ? f[0] : f[1]; if (AQ.lang !== 'ru') return f[0]; const a = Math.abs(n) % 100, b = a % 10; return a > 10 && a < 20 ? f[2] : b > 1 && b < 5 ? f[1] : b === 1 ? f[0] : f[2]; };
  /* что мы знаем о месте: null нет оценки, 'few' мало снимков, 'no' след не найден, 'ok' найден */
  AQ.state = (p) => (p.d == null ? null : p.ok ? 'ok' : p.sc < AQ.meta.minScenes ? 'few' : 'no');
  AQ.level = (p) => (!p.ok ? 0 : p.d < 3 ? 1 : p.d < 6 ? 2 : p.d < 12 ? 3 : 4);
  AQ.fill = (p) => { const s = AQ.state(p); return s === 'ok' ? AQ.soot(p.d) : s === 'no' ? '#fff' : '#b9c4ce'; };
  AQ.dot = (d) => 2 + 1.7 * Math.sqrt(Math.max(0.5, d)); /* радиус кружка: площадь растёт вместе со следом */
  AQ.brief = (p) => { const s = AQ.state(p); return s === 'ok' ? AQ.t('trace_by') + ' ' + AQ.pct(p.d) : s ? AQ.t(s === 'no' ? 'no_trace' : 'few_img') : ''; };
  /* ожидаемая доля случайных отметок среди мест такого размера, %: от и до */
  AQ.risk = (p) => { const n = p.pop, i = n < 500 ? 0 : n < 2000 ? 1 : n < 10000 ? 2 : n < 50000 ? 3 : 4; return AQ.meta.falseShare[i].map((v) => Math.round(100 * v)); };
  AQ.span = (r) => (r[0] === r[1] ? '' + r[0] : r[0] + '–' + r[1]);
  AQ.people = (n) => AQ.t('people', { n: AQ.num(n), w: AQ.plural(n, AQ.t('f_ppl').split('|')) });
  AQ.srcName = (s) => s[AQ.lang] || s.ru || AQ.t('src_' + s.kind);
  AQ.calm = () => matchMedia('(prefers-reduced-motion:reduce)').matches;
  AQ.date = function (iso) { const [y, m, d] = iso.split('-'); return AQ.lang === 'en' ? `${+d} ${'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[m - 1]} ${y}` : `${d}.${m}.${y}`; };

  /* цвет снега: белый → сажа. Контраст усилен, чтобы глаз видел то, что видит спутник */
  const RAMP = [[0, 255, 255, 255], [3, 236, 235, 233], [6, 211, 208, 204], [10, 170, 165, 159], [15, 125, 119, 113], [22, 82, 77, 72], [30, 43, 40, 37], [45, 18, 16, 15]];
  AQ.RAMP = RAMP;
  AQ.rgb = function (d) {
    if (!(d > 0)) return [255, 255, 255];
    for (let i = 1; i < RAMP.length; i++) if (d <= RAMP[i][0]) { const a = RAMP[i - 1], b = RAMP[i], t = (d - a[0]) / (b[0] - a[0]); return [1, 2, 3].map((k) => Math.round(a[k] + (b[k] - a[k]) * t)); }
    return RAMP[RAMP.length - 1].slice(1);
  };
  AQ.soot = (d) => `rgb(${AQ.rgb(d).join(',')})`;
  AQ.rampCSS = () => 'linear-gradient(90deg,' + RAMP.map((r) => `rgb(${r[1]},${r[2]},${r[3]}) ${(r[0] / 45 * 100).toFixed(1)}%`).join(',') + ')';

  /* всплывающая подсказка */
  let tip;
  AQ.tip = function (ev, html) {
    if (!tip) { tip = AQ.h('div', { cls: 'tip', role: 'status' }); document.body.append(tip); }
    if (html == null) { tip.classList.remove('on'); return; }
    tip.innerHTML = html; tip.classList.add('on'); const r = tip.getBoundingClientRect(), x = ev.clientX, y = ev.clientY;
    tip.style.left = Math.max(8, Math.min(innerWidth - r.width - 8, x - r.width / 2)) + 'px'; tip.style.top = (y - r.height - 14 < 6 ? y + 18 : y - r.height - 14) + 'px';
  };
  AQ.toast = function (msg) { document.querySelectorAll('.toast').forEach((t) => t.remove()); const t = AQ.h('div', { cls: 'toast', role: 'status' }, msg); document.body.append(t); setTimeout(() => t.remove(), 3200); };
  AQ.copy = async function (text, msg) {
    let ok = false; const a = AQ.h('textarea', { readonly: true, rows: 14 }); a.value = text;
    try { await navigator.clipboard.writeText(text); ok = true; } catch (e) { document.body.append(a); a.select(); try { ok = document.execCommand('copy'); } catch (x) { /* запрещено */ } a.remove(); }
    if (ok) return AQ.toast(msg); /* браузер не дал скопировать: показываем текст, чтобы его можно было выделить */
    const d = AQ.h('dialog', { cls: 'copybox' }, AQ.h('p', {}, AQ.t('copy_no')), a, AQ.h('form', { method: 'dialog' }, AQ.h('button', { cls: 'btn' }, AQ.t('close')))); d.addEventListener('close', () => d.remove()); document.body.append(d); d.showModal(); a.select();
  };
  AQ.save = function (name, blob) { const a = AQ.h('a', { href: URL.createObjectURL(blob), download: name }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); };
  AQ.km = function (a, b, c, d) { const r = Math.PI / 180, s = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2; return 12742 * Math.asin(Math.sqrt(s)); };

  const P = {
    search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/>', back: '<path d="M15 5l-7 7 7 7"/>', sat: '<path d="M4 20c0-4.400 3.600-8 8-8M4 16a4 4 0 0 1 4 4M13 7l4 4M10.500 9.500l4 4 6-6-4-4zM17 3l4 4"/>',
    print: '<path d="M7 9V4h10v5M7 17H4V9h16v8h-3M7 14h10v6H7z"/>', doc: '<path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6"/>', down: '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>',
    all: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', link: '<path d="M10 14a4 4 0 0 0 6 .4l3-3a4 4 0 0 0-5.700-5.700l-1.200 1.200M14 10a4 4 0 0 0-6-.4l-3 3a4 4 0 0 0 5.700 5.700l1.200-1.200"/>',
  };
  AQ.icon = (n) => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('fill', 'none'); s.setAttribute('stroke', 'currentColor'); s.setAttribute('stroke-width', '2'); s.setAttribute('stroke-linecap', 'round'); s.setAttribute('stroke-linejoin', 'round'); s.setAttribute('aria-hidden', 'true'); s.innerHTML = P[n]; return s; };
  /* знак: след сажи вокруг посёлка, вид сверху */
  AQ.logo = '<svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="19" fill="#fff" stroke="#12161b" stroke-width="1.600"/><circle cx="21" cy="20.500" r="14" fill="#d3d0cc"/><circle cx="22" cy="21" r="9.600" fill="#7d7771"/><circle cx="22.600" cy="21.400" r="5.600" fill="#2b2825"/><circle cx="22.800" cy="21.500" r="2.100" fill="#ff6b2c"/></svg>';
})();
