/* AqQar: графики на чистом SVG. Одна ось, тонкие метки, подсказка при наведении */
(function () {
  'use strict';
  const AQ = window.AQ, h = AQ.h;
  const nice = (m) => { const p = Math.pow(10, Math.floor(Math.log10(m || 1))), r = m / p; return (r <= 1 ? 1 : r <= 2 ? 2 : r <= 2.5 ? 2.5 : r <= 5 ? 5 : 10) * p; };
  const ticks = (max, n) => { const s = nice(max / n), a = []; for (let v = 0; v <= max + s * 0.001; v += s) a.push(+v.toFixed(6)); return a; };
  const svg = (w, ht, label) => h('svg', { viewBox: `0 0 ${w} ${ht}`, role: 'img', 'aria-label': label || '' });
  const hover = (el, html) => { el.addEventListener('pointermove', (e) => AQ.tip(e, html)); el.addEventListener('pointerleave', () => AQ.tip(null)); return el; };
  const wrap = (...k) => h('div', { cls: 'chart' }, k);

  /* профиль следа: кольца вокруг посёлка. rings=[{from,to,d}], noise=±%, second = сравнение */
  AQ.ringChart = function (rings, o) {
    o = o || {}; const W = 400, H = 210, L = 42, R = 10, T = 14, B = 40, xm = o.max || 12, vals = rings.filter((r) => r.d != null);
    const m = Math.max(4, o.noise || 0, ...vals.map((r) => r.d), ...(o.second || []).map((r) => r.d || 0)), tk = ticks(m * 1.08, 4), top = Math.max(tk[tk.length - 1], m * 1.08);
    const x = (v) => L + (W - L - R) * v / xm, y = (v) => T + (H - T - B) * (1 - Math.max(0, v) / top), s = svg(W, H, o.label);
    tk.forEach((v) => { s.append(h('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), class: v ? 'grid' : 'axis' }), h('text', { x: L - 8, y: y(v) + 4, 'text-anchor': 'end' }, AQ.num(v, v % 1 ? 1 : 0) + '%')); });
    if (o.noise) s.append(h('rect', { x: L, width: W - L - R, y: y(o.noise), height: y(0) - y(o.noise), fill: o.dark ? '#3a4857' : '#e6f0fb', opacity: .75 }));
    vals.filter((r) => r.from < xm).forEach((r) => {
      const x0 = x(r.from) + 1, x1 = x(Math.min(r.to, xm)) - 1, y0 = y(r.d), hh = Math.max(1.5, y(0) - y0);
      s.append(hover(h('rect', { x: x0, y: y0, width: Math.max(2, x1 - x0), height: hh, rx: Math.min(4, hh / 2), fill: AQ.soot(Math.max(r.d, .5)), stroke: o.dark ? '#dfe7ee' : '#5b554f', 'stroke-width': 1 }), `<b>${AQ.num(r.from, r.from % 1 ? 1 : 0)}–${r.to} ${AQ.t('u_km')}</b><br>${AQ.t('darker_by')} ${AQ.pct(r.d, 1)}`));
      if (x1 - x0 > 26 || r === vals[0]) s.append(h('text', { class: 'v', x: (x0 + x1) / 2, y: y0 - 5, 'text-anchor': 'middle' }, AQ.num(r.d, r.d < 10 ? 1 : 0)));
    });
    if (o.second) { let p = ''; o.second.filter((r) => r.d != null && r.from < xm).forEach((r, i) => { p += (i ? 'L' : 'M') + x(r.from) + ' ' + y(r.d) + 'L' + x(Math.min(r.to, xm)) + ' ' + y(r.d); }); s.append(h('path', { d: p, fill: 'none', stroke: '#ff6b2c', 'stroke-width': 2.5, 'stroke-linejoin': 'round' })); }
    (xm > 12 ? [0, 5, 10, 15, 20, 25] : [0, 1, 2, 3, 5, 8, 12]).forEach((v) => s.append(h('text', { x: x(v), y: H - B + 17, 'text-anchor': 'middle' }, v)));
    s.append(h('text', { x: (L + W - R) / 2, y: H - 5, 'text-anchor': 'middle' }, AQ.t('ax_dist'))); return wrap(s);
  };

  /* столбцы по зимам или категориям: items=[{k,v,n,tip}] */
  AQ.barChart = function (items, o) {
    o = o || {}; const W = o.w || 400, H = o.h || 178, L = 42, R = 6, T = 20, B = 28, ok = items.filter((i) => i.v != null), m = Math.max(o.min || 2, ...ok.map((i) => i.hi || i.v)), tk = ticks(m * 1.05, 3), top = Math.max(tk[tk.length - 1], m * 1.08);
    const st = (W - L - R) / items.length, y = (v) => T + (H - T - B) * (1 - Math.max(0, v) / top), s = svg(W, H, o.label);
    tk.forEach((v) => s.append(h('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), class: v ? 'grid' : 'axis' }), h('text', { x: L - 8, y: y(v) + 4, 'text-anchor': 'end' }, AQ.num(v, v % 1 ? 1 : 0) + (o.unit == null ? '%' : o.unit))));
    items.forEach((it, i) => {
      const bw = Math.min(o.bw || 40, st * .62), cx = L + st * (i + .5);
      if (it.v != null) {
        const y0 = y(it.v), hh = Math.max(1.5, y(0) - y0); s.append(hover(h('rect', { x: cx - bw / 2, y: y0, width: bw, height: hh, rx: Math.min(4, hh / 2), fill: it.c || AQ.soot(Math.max(it.v, .5)), stroke: it.c ? 'none' : '#5b554f', 'stroke-width': 1 }), it.tip || `<b>${it.k}</b><br>${AQ.pct(it.v, 1)}`));
        if (it.lo != null) s.append(h('path', { d: `M${cx} ${y(it.lo)}V${y(it.hi)}M${cx - 5} ${y(it.lo)}h10M${cx - 5} ${y(it.hi)}h10`, stroke: '#12161b', 'stroke-width': 1.5, fill: 'none' }));
        s.append(h('text', { class: 'v', x: cx, y: (it.hi ? y(it.hi) : y0) - 6, 'text-anchor': 'middle' }, AQ.num(it.v, o.dec != null ? o.dec : it.v < 10 ? 1 : 0)));
      } else s.append(h('text', { x: cx, y: y(0) - 7, 'text-anchor': 'middle' }, '–'));
      s.append(h('text', { x: cx, y: H - 9, 'text-anchor': 'middle' }, it.k));
    });
    return wrap(s);
  };

  /* точки: pts=[{x,y,c,tip,label}], логарифм по x при o.log; line=[[x,y],…] */
  AQ.scatter = function (pts, o) {
    const W = o.w || 520, H = o.h || 320, L = 50, R = 14, T = 14, B = 46, lx = o.log ? Math.log10 : (v) => v, x0 = lx(o.x0), x1 = lx(o.x1), y0 = o.y0 || 0, y1 = o.y1;
    const x = (v) => L + (W - L - R) * (lx(v) - x0) / (x1 - x0), y = (v) => T + (H - T - B) * (1 - (Math.min(y1, Math.max(y0, v)) - y0) / (y1 - y0)), s = svg(W, H, o.label);
    o.yt.forEach((v) => s.append(h('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), class: v === y0 || v === 0 ? 'axis' : 'grid' }), h('text', { x: L - 8, y: y(v) + 4, 'text-anchor': 'end' }, AQ.num(v, v % 1 ? 1 : 0) + (o.yu || ''))));
    o.xt.forEach((t) => s.append(h('text', { x: x(t[0]), y: H - B + 18, 'text-anchor': 'middle' }, t[1])));
    if (o.line) s.append(h('path', { d: 'M' + o.line.map((p) => x(p[0]) + ' ' + y(p[1])).join('L'), fill: 'none', stroke: o.lc || '#12161b', 'stroke-width': 2 }));
    pts.forEach((p) => { const c = h('circle', { cx: x(p.x), cy: y(p.y), r: p.r || 4, fill: p.c || '#1f6fcb', 'fill-opacity': o.op || .75, stroke: '#fff', 'stroke-width': 1 }); if (p.tip) hover(c, p.tip); if (p.go) { c.style.cursor = 'pointer'; c.addEventListener('click', p.go); } s.append(c); });
    pts.filter((p) => p.label).forEach((p) => s.append(h('text', { class: 'v', x: x(p.x) + (p.dx || 8), y: y(p.y) + (p.dy || 4), 'text-anchor': p.a || 'start' }, p.label)));
    s.append(h('text', { x: (L + W - R) / 2, y: H - 6, 'text-anchor': 'middle' }, o.xl || '')); if (o.yl) s.append(h('text', { x: 14, y: (T + H - B) / 2, transform: `rotate(-90 14 ${(T + H - B) / 2})`, 'text-anchor': 'middle' }, o.yl)); return wrap(s);
  };

  /* линии: series=[{name,c,pts:[[x,y]],lo:[],hi:[]}] */
  AQ.lineChart = function (series, o) {
    const W = o.w || 520, H = o.h || 260, L = 46, R = 14, T = 16, B = 44, x = (v) => L + (W - L - R) * (v - o.x0) / (o.x1 - o.x0), y = (v) => T + (H - T - B) * (1 - (v - o.y0) / (o.y1 - o.y0)), s = svg(W, H, o.label);
    o.yt.forEach((v) => s.append(h('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), class: v === 0 ? 'axis' : 'grid' }), h('text', { x: L - 8, y: y(v) + 4, 'text-anchor': 'end' }, AQ.num(v, v % 1 ? 1 : 0) + (o.yu == null ? '%' : o.yu))));
    o.xt.forEach((t) => s.append(h('text', { x: x(t[0]), y: H - B + 18, 'text-anchor': 'middle' }, t[1])));
    (o.marks || []).forEach((m) => s.append(h('line', { x1: x(m[0]), x2: x(m[0]), y1: T, y2: H - B, stroke: '#aeb9c3', 'stroke-width': 1.5, 'stroke-dasharray': '4 4' }), h('text', { x: x(m[0]) + 6, y: T + 10 }, m[1])));
    series.forEach((q) => {
      if (q.lo) s.append(h('path', { d: 'M' + q.pts.map((p, i) => x(p[0]) + ' ' + y(q.hi[i])).join('L') + 'L' + q.pts.map((p, i) => x(p[0]) + ' ' + y(q.lo[i])).reverse().join('L') + 'Z', fill: q.c, opacity: .14 }));
      s.append(h('path', { d: 'M' + q.pts.map((p) => x(p[0]) + ' ' + y(p[1])).join('L'), fill: 'none', stroke: q.c, 'stroke-width': 2.5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }));
      q.pts.forEach((p, i) => s.append(hover(h('circle', { cx: x(p[0]), cy: y(p[1]), r: 4.5, fill: q.c, stroke: '#fff', 'stroke-width': 2 }), `<b>${q.name}</b><br>${(o.xf || String)(p[0])}: ${AQ.num(p[1], 1)}${o.yu == null ? '%' : o.yu}${q.n ? '<br>n = ' + q.n[i] : ''}`)));
    });
    s.append(h('text', { x: (L + W - R) / 2, y: H - 5, 'text-anchor': 'middle' }, o.xl || '')); const c = wrap(s);
    if (series.length > 1) c.append(h('div', { cls: 'key' }, series.map((q) => h('span', {}, h('i', { style: { background: q.c } }), q.name)))); return c;
  };
})();
