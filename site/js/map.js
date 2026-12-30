/* AqQar: карта. Плитки снега посчитаны заранее и лежат в папке tiles, интернет не нужен */
(function () {
  'use strict';
  const AQ = window.AQ, h = AQ.h, BOUNDS = L.latLngBounds([40.7, 46.6], [55.4, 87.2]);
  let map, snow, gPl, gSrc, gSel, gLab, gBord, gQ, canvas, layerKey = 'ai', labelsOn = true, srcOn = false, selected = null, queue = null, legOpen = innerWidth > 900 && innerHeight > 760, zoomBox = null, clk = 0;
  const TRI = '<svg width="16" height="14" viewBox="0 0 16 14"><path d="M8 1l7 12H1z" fill="#1f6fcb" stroke="#fff" stroke-width="1.6"/></svg>';

  const name = (p) => p[AQ.lang] || p.ru; AQ.placeName = name;
  AQ.regName = (i) => { const r = AQ.meta.regions[i]; return r ? r[AQ.lang] || r.ru : ''; };

  function init() {
    map = L.map('map', { zoomControl: false, minZoom: 3.5, maxZoom: 12, zoomSnap: 0.25, zoomDelta: 0.75, wheelPxPerZoomLevel: 90, maxBounds: [[10, 30], [70, 104]], maxBoundsViscosity: 0.7, preferCanvas: true }); home(true);
    map.attributionControl.setPrefix(false);
    map.attributionControl.addAttribution('Copernicus Sentinel-2 · ESA WorldCover · © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>');
    zoomBox = L.control.zoom({ position: 'topright' }).addTo(map).getContainer(); { const a = L.DomUtil.create('a', 'zall', zoomBox); a.href = '#'; a.setAttribute('role', 'button'); a.append(AQ.icon('all')); L.DomEvent.disableClickPropagation(a); L.DomEvent.on(a, 'click', (e) => { L.DomEvent.stop(e); home(); }); }
    L.Control.Scale.include({ _updateMetric(m) { const v = this._getRoundNum(m); this._updateScale(this._mScale, v < 1000 ? AQ.num(v) + ' ' + AQ.t('u_m') : AQ.num(v / 1000) + ' ' + AQ.t('u_km'), v / m); } }); L.control.scale({ imperial: false, position: 'bottomleft' }).addTo(map);
    canvas = L.canvas({ padding: 0.3, tolerance: 4 }); ['bord', 'pl', 'src', 'sel'].forEach((k, i) => { map.createPane(k).style.zIndex = 410 + i * 10; }); map.getPane('bord').style.pointerEvents = 'none';
    gBord = L.layerGroup().addTo(map); gPl = L.layerGroup().addTo(map); gSrc = L.layerGroup().addTo(map); gSel = L.layerGroup().addTo(map); gLab = L.layerGroup().addTo(map); gQ = L.layerGroup().addTo(map);
    setSnow(layerKey); if (AQ.meta.borders) L.geoJSON(AQ.meta.borders, { pane: 'bord', interactive: false, style: { color: '#5d7186', weight: 1, opacity: 0.55, fill: false } }).addTo(gBord);
    drawPlaces(); drawSources();
    map.on('moveend zoomend', () => { drawPlaces(); drawLabels(); });
    map.on('click', (e) => { clearTimeout(clk); clk = setTimeout(() => AQ.go(`#/at/${e.latlng.lat.toFixed(4)},${e.latlng.lng.toFixed(4)}`), 260); }); map.on('dblclick', () => clearTimeout(clk)); /* двойной щелчок только приближает */
    new ResizeObserver(() => map.invalidateSize({ animate: false })).observe(document.getElementById('map')); hud(); drawLabels();
  }
  function setSnow(k) { layerKey = k; if (snow) map.removeLayer(snow); snow = L.tileLayer(`tiles/${k}/{z}/{x}/{y}.webp`, { minZoom: 3, minNativeZoom: 4, maxNativeZoom: AQ.meta.maxTile || 9, maxZoom: 12, bounds: BOUNDS.pad(0.05), className: 'sq', keepBuffer: 3, errorTileUrl: 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7' }); const url = snow.getTileUrl, T = (AQ.meta.tiles || {})[k]; if (T) snow.getTileUrl = function (c) { const R = (T[c.z] || {})[c.x]; return R && R.some(([a, b]) => c.y >= a && c.y <= b) ? url.call(this, c) : this.options.errorTileUrl; };
    const layer = snow; layer.on('tileerror', (e) => { const n = (e.tile._n = (e.tile._n || 0) + 1), u = layer.getTileUrl(e.coords); if (n < 6 && u !== layer.options.errorTileUrl) setTimeout(() => { if (e.tile.isConnected) e.tile.src = u; }, 250 * n); }); /* слабая сеть: пробуем ещё раз */
    layer.addTo(map); }
  const home = (now) => map.fitBounds(BOUNDS, { animate: !now && !AQ.calm(), paddingTopLeft: [8, innerWidth > 900 ? 8 : 112], paddingBottomRight: [8, innerWidth > 900 ? (legOpen ? 290 : 60) : 8] });

  /* какие посёлки показывать на текущем масштабе */
  const minPop = (z) => (z < 5.5 ? 90000 : z < 6.5 ? 30000 : z < 7.5 ? 8000 : z < 8.5 ? 1500 : 0);
  function visible() { const b = map.getBounds().pad(0.05), z = map.getZoom(), m = minPop(z); return AQ.places.filter((p) => (p.pop >= m || (p.ok && !p.own) || p === selected || (queue && queue.has(p))) && b.contains([p.lat, p.lon])); }
  function drawPlaces() {
    gPl.clearLayers(); const z = map.getZoom();
    const k = z < 6 ? 1 : z < 8 ? 1.25 : 1.5; visible().slice(0, 1800).sort((a, b) => (z < 8 ? a.pop - b.pop : (a.ok || 0) - (b.ok || 0) || b.d - a.d)).forEach((p) => { /* на карте страны крупные города сверху, чтобы по ним можно было попасть */
      const o = p.ok ? { radius: k * AQ.dot(p.d), weight: 1.2, color: '#fff', fillColor: '#cf4310', fillOpacity: 0.85 } : { radius: z < 6 ? 3 : 4, weight: 1.6, color: '#12161b', fillColor: AQ.fill(p), fillOpacity: 1 };
      const c = L.circleMarker([p.lat, p.lon], Object.assign({ renderer: canvas, pane: 'pl', bubblingMouseEvents: false }, o));
      c.bindTooltip(`<b>${name(p)}</b>${p.d == null ? '' : '<br>' + AQ.brief(p)}`, { className: 'tt', direction: 'top', offset: [0, -6] }); c.on('click', () => AQ.go('#/p/' + p.id)); gPl.addLayer(c);
    });
  }
  function drawLabels() {
    gLab.clearLayers(); if (!labelsOn) return; const at = (p) => map.latLngToContainerPoint([p.lat, p.lon]), size = map.getSize(), box = queue ? [...queue].map((p) => { const q = at(p); return [q.x - 13, q.y - 13, q.x + 13, q.y + 13, p]; }).concat(AQ.meta.posts.map(([lat, lon]) => { const q = at({ lat, lon }); return [q.x - 7, q.y - 8, q.x + 7, q.y + 4]; })) : [], top = (p) => (p === selected ? 2 : queue && queue.has(p) ? 1 : 0), L0 = visible().filter((p) => p.pop >= minPop(map.getZoom()) || p === selected || (queue && queue.has(p))).sort((a, b) => top(b) - top(a) || b.pop - a.pop).slice(0, 400); let n = 0;
    for (const p of L0) {
      if (n > 90) break; const q = at(p), t = name(p), big = p.pop > 150000 || p === selected, w = t.length * (big ? 8.6 : 7.2) + 6, g = queue && queue.has(p) ? 15 : p.ok ? Math.max(8, 1.25 * AQ.dot(p.d) + 3) : 8;
      const side = (l) => (l ? [q.x - g - w, q.y - 9, q.x - g, q.y + 9] : [q.x + g - 1, q.y - 9, q.x + g + w, q.y + 9]), free = (r) => r[0] > 2 && r[2] < size.x - 4 && !box.some((o) => o[4] !== p && r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]); /* подпись справа от точки, а если там занято, то слева */
      const left = !free(side(false)) && (p !== selected || free(side(true))), r = side(left); if (!free(r) && p !== selected) continue; box.push(r, [q.x - 7, q.y - 7, q.x + 7, q.y + 7]); n++;
      gLab.addLayer(L.marker([p.lat, p.lon], { keyboard: false, icon: L.divIcon({ className: '', iconSize: [0, 0], iconAnchor: [left ? g : -g, 8], html: `<div class="lb ${big ? 'big' : p.pop < 5000 ? 'sm' : ''}${left ? ' left' : ''}">${t}</div>` }) }).on('click', () => AQ.go('#/p/' + p.id)));
    }
  }
  function drawSources() {
    gSrc.clearLayers(); if (!srcOn) return;
    if (queue) return;
    AQ.sources.forEach((s) => { if (s.kind === 'dump') return; const m = L.marker([s.lat, s.lon], { pane: 'src', keyboard: false, icon: L.divIcon({ className: '', iconSize: [14, 14], iconAnchor: [7, 7], html: `<i class="dot ${s.kind}"></i>` }) }); m.bindTooltip(`<b>${AQ.srcName(s)}</b><br>${AQ.t('src_' + s.kind)}${s.d != null && s.ok !== 0 ? '<br>' + AQ.t('trace_by') + ' ' + AQ.pct(s.d) : ''}`, { className: 'tt', direction: 'top', offset: [0, -8] }); m.on('click', () => AQ.go('#/at/' + s.lat + ',' + s.lon)); gSrc.addLayer(m); });
  }
  function select(p, opt) {
    selected = p && p.id ? p : null; gSel.clearLayers(); if (!p) { drawPlaces(); drawLabels(); return; }
    const base = Math.sqrt((p.area || 0.2) / Math.PI) * 1000, ring = (km, o) => gSel.addLayer(L.circle([p.lat, p.lon], Object.assign({ pane: 'sel', renderer: L.svg({ pane: 'sel' }), radius: base + km * 1000, fill: false, interactive: false, color: '#ff6b2c', weight: 2 }, o)));
    if (p.foot) ring(p.foot, {}); ring(0, { weight: 1.5, dashArray: '3 5' }); gSel.addLayer(L.circleMarker([p.lat, p.lon], { pane: 'sel', renderer: L.svg({ pane: 'sel' }), radius: 6, color: '#ff6b2c', weight: 3, fillColor: '#fff', fillOpacity: 1, interactive: false }));
    if (!opt || opt.fly !== false) { const z = Math.max(map.getZoom(), p.pop > 100000 ? 9 : 9.75); if (AQ.calm()) map.setView([p.lat, p.lon], z, { animate: false }); else map.flyTo([p.lat, p.lon], z, { duration: 0.9 }); } drawPlaces(); drawLabels();
  }

  /* очередь на проверку: синие треугольники это посты Казгидромета, номера это места, куда ставить следующие */
  function plan(L0, n) {
    gQ.clearLayers(); const was = !!queue; queue = L0 ? new Set(L0) : null;
    if (L0) { AQ.meta.posts.forEach((q) => gQ.addLayer(L.marker([q[0], q[1]], { keyboard: false, icon: L.divIcon({ className: '', iconSize: [16, 14], iconAnchor: [8, 9], html: TRI }) }).bindTooltip(q[2], { className: 'tt', direction: 'top', offset: [0, -8] }))); L0.slice().reverse().forEach((p) => { const i = L0.indexOf(p); gQ.addLayer(L.marker([p.lat, p.lon], { keyboard: false, zIndexOffset: 500 + (i < n ? 100 - i : 0), icon: L.divIcon({ className: '', iconSize: [26, 26], iconAnchor: [13, 13], html: `<div class="qn${i < n ? ' on' : ''}">${i + 1}</div>` }) }).bindTooltip(`<b>${name(p)}</b><br>${AQ.brief(p)}`, { className: 'tt', direction: 'top', offset: [0, -12] }).on('click', () => AQ.go('#/p/' + p.id))); }); }
    if (was !== !!queue) { hud(); drawSources(); drawPlaces(); drawLabels(); if (queue) home(); }
  }
  /* легенда и слои */
  function hud() {
    [...zoomBox.children].forEach((a, i) => { const s = AQ.t(['z_in', 'z_out', 'z_all'][i]); a.title = s; a.setAttribute('aria-label', s); });
    const box = document.getElementById('hud'); box.replaceChildren(); const sw = (key, on, f) => h('label', {}, h('input', { type: 'checkbox', checked: on, onchange: (e) => f(e.target.checked) }), AQ.t(key));
    box.append(h('div', { cls: 'legend' + (legOpen ? '' : ' shut') }, h('button', { cls: 'lt', type: 'button', 'aria-expanded': String(legOpen), title: AQ.t(legOpen ? 'leg_hide' : 'leg_show'), onclick: () => { legOpen = !legOpen; hud(); } }, h('b', {}, AQ.t('leg_title')), AQ.icon('back')), h('div', { cls: 'strip', style: { background: AQ.rampCSS() } }), h('div', { cls: 'ticks' }, [0, 5, 10, 20, 30, 45].map((v) => h('span', { style: { left: v / 45 * 100 + '%' } }, v === 0 ? '0' : v === 45 ? '45%' : v))), h('div', { cls: 'nod' }, h('i'), AQ.t('leg_no')), queue ? h('div', { cls: 'nod' }, h('span', { html: TRI, style: { width: '22px', display: 'flex', 'justify-content': 'center' } }), AQ.t('leg_post')) : null,
      h('div', { cls: 'lsz' }, h('b', {}, AQ.t('leg_tr')), [2, 6, 12, 18].map((v) => h('span', {}, h('i', { style: { width: 2 * AQ.dot(v) + 'px', height: 2 * AQ.dot(v) + 'px' } }), v + (AQ.lang === 'en' ? '%' : '\u00a0%')))),
      h('div', { cls: 'sw' }, sw('leg_ai', layerKey === 'ai', (c) => setSnow(c ? 'ai' : 'raw')), sw('leg_src', srcOn, (c) => { srcOn = c; drawSources(); }), sw('leg_lab', labelsOn, (c) => { labelsOn = c; drawLabels(); }))));
  }
  AQ.map = { init, home, select, plan, refresh: () => { hud(); drawPlaces(); drawLabels(); drawSources(); }, get raw() { return map; } };
})();
