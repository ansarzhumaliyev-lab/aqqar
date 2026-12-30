/* AqQar live — считает потемнение снега вокруг любой точки прямо в браузере.
   Источники (открытые, без ключей): Sentinel-2 L2A (Copernicus, каталог Earth Search / AWS),
   ESA WorldCover 2021 (Planetary Computer), ERA5 (Open-Meteo).
   Алгоритм повторяет расчёт исследования (core.py в архиве с кодом): сетка 160 м, только открытые поля,
   сравнение с фоном из удалённых полей того же кадра. */
(function (root) {
  'use strict';
  const STAC = 'https://earth-search.aws.element84.com/v1/search';
  const PC = 'https://planetarycomputer.microsoft.com/api';
  const N = 687, PX = 109800 / N, KM = PX / 1000;
  const RINGS = [[0.3, 1], [1, 2], [2, 3], [3, 5], [5, 8], [8, 12], [12, 16], [16, 20], [20, 25]];
  const GT = () => root.GeoTIFF || (typeof require !== 'undefined' ? require('geotiff') : null);
  const P4 = () => root.proj4 || (typeof require !== 'undefined' ? require('proj4') : null);

  const median = (a) => { if (!a.length) return NaN; const b = Float32Array.from(a).sort(); const m = b.length >> 1; return b.length % 2 ? b[m] : (b[m - 1] + b[m]) / 2; };
  async function getJSON(url, opt, tries = 3) {
    let err;
    for (let i = 0; i < tries; i++) {
      try { const r = await fetch(url, opt); if (r.ok) return await r.json(); err = new Error('HTTP ' + r.status); } catch (e) { err = e; }
      if (i === tries - 1 || (typeof navigator !== 'undefined' && navigator.onLine === false)) break; // без сети ждать нечего
      await new Promise((s) => setTimeout(s, 700 * (i + 1)));
    }
    throw err;
  }

  /* ---------- поиск снимков ---------- */
  async function findScenes(lon, lat, { from, to, cloud = 20, snow = 40 } = {}) {
    const body = {
      collections: ['sentinel-2-l2a'], intersects: { type: 'Point', coordinates: [lon, lat] },
      datetime: `${from}T00:00:00Z/${to}T23:59:59Z`, limit: 100,
      query: { 'eo:cloud_cover': { lt: cloud }, 's2:snow_ice_percentage': { gt: snow }, 'view:sun_elevation': { gte: 12 }, 's2:nodata_pixel_percentage': { lt: 45 } },
      sortby: [{ field: 'properties.datetime', direction: 'desc' }],
    };
    const j = await getJSON(STAC, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    return (j.features || []).map((f) => {
      const p = f.properties, tr = f.assets.green['proj:transform'];
      const [x, y] = P4()('EPSG:4326', utm(p['proj:epsg']), [lon, lat]);
      const col = (x - tr[2]) / PX, row = (tr[5] - y) / PX;
      return {
        id: f.id, date: p.datetime.slice(0, 10), cloud: p['eo:cloud_cover'], snow: p['s2:snow_ice_percentage'], sun: p['view:sun_elevation'], nodata: p['s2:nodata_pixel_percentage'] || 0,
        epsg: p['proj:epsg'], tr, col, row, edge: Math.min(col, row, N - 1 - col, N - 1 - row) * KM,
        baseline: parseFloat(p['s2:processing_baseline'] || '0'),
        href: Object.fromEntries(['green', 'red', 'nir08', 'swir16', 'scl'].map((k) => [k, f.assets[k].href])),
      };
    }).filter((s) => s.edge > 4);
  }
  const utm = (epsg) => `+proj=utm +zone=${epsg % 100} +datum=WGS84 +units=m +no_defs`;
  /* лучший кадр: ясный, снежный, точка не у края, при прочих равных — свежее */
  /* чем меньше, тем лучше: ясно, много снега, точка не у края, солнце не слишком низко; после 20 марта снег тает */
  const score = (s) => s.cloud * 1.0 + (100 - s.snow) * 0.25 + Math.max(0, 22 - s.edge) * 1.4 + Math.max(0, 17 - s.sun) * 2 + Math.max(0, s.sun - 34) * 3 + (/-(03-(2[1-9]|3)|04)/.test(s.date) ? 12 : 0) + s.nodata * 0.3;

  async function overview(url, width) {
    const t = await GT().fromUrl(url); const n = await t.getImageCount(); let best = null;
    for (let i = 0; i < n; i++) { const im = await t.getImage(i); if (im.getWidth() === width) { best = im; break; } if (im.getWidth() > width) best = im; }
    const r = await best.readRasters({ interleave: true }); return { data: r, w: best.getWidth(), h: best.getHeight(), img: best };
  }

  /* ---------- земной покров ---------- */
  async function landcover(scene, onStep) {
    const p4 = P4(), U = utm(scene.epsg), G = 24, step = N / (G - 1), LO = new Float64Array(G * G), LA = new Float64Array(G * G);
    let x0 = 999, x1 = -999, y0 = 999, y1 = -999;
    for (let i = 0; i < G; i++) for (let j = 0; j < G; j++) {
      const [lo, la] = p4(U, 'EPSG:4326', [scene.tr[2] + j * step * PX, scene.tr[5] - i * step * PX]); LO[i * G + j] = lo; LA[i * G + j] = la;
      x0 = Math.min(x0, lo); x1 = Math.max(x1, lo); y0 = Math.min(y0, la); y1 = Math.max(y1, la);
    }
    const q = await getJSON(PC + '/stac/v1/search', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ collections: ['esa-worldcover'], bbox: [x0, y0, x1, y1], datetime: '2021-01-01T00:00:00Z/2021-12-31T23:59:59Z', limit: 10 }) });
    const tok = (await getJSON(PC + '/sas/v1/token/esa-worldcover')).token;
    const parts = [];
    await Promise.all(q.features.map(async (f) => {
      const t = await GT().fromUrl(f.assets.map.href + '?' + tok), base = await t.getImage(0), bb = base.getBoundingBox(); let im = null;
      const n = await t.getImageCount(); for (let i = 0; i < n; i++) { const g = await t.getImage(i); if (g.getWidth() >= 4400 && g.getWidth() <= 4600) { im = g; break; } if (g.getWidth() >= 4500) im = g; }
      const W = im.getWidth(), H = im.getHeight(), sx = (bb[2] - bb[0]) / W, sy = (bb[3] - bb[1]) / H;
      const c0 = Math.max(0, Math.floor((x0 - bb[0]) / sx) - 2), c1 = Math.min(W, Math.ceil((x1 - bb[0]) / sx) + 2), r0 = Math.max(0, Math.floor((bb[3] - y1) / sy) - 2), r1 = Math.min(H, Math.ceil((bb[3] - y0) / sy) + 2);
      if (c1 <= c0 || r1 <= r0) return;
      const d = await im.readRasters({ window: [c0, r0, c1, r1], interleave: true }); parts.push({ d, w: c1 - c0, h: r1 - r0, ox: bb[0] + c0 * sx, oy: bb[3] - r0 * sy, sx, sy }); onStep && onStep();
    }));
    const K = 3, n2 = N * N, open = new Float32Array(n2), built = new Float32Array(n2), tree = new Float32Array(n2), water = new Float32Array(n2), w = 1 / (K * K);
    for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) for (let a = 0; a < K; a++) for (let b = 0; b < K; b++) {
      const fi = (r + (a + .5) / K) / step, fj = (c + (b + .5) / K) / step, i = Math.min(G - 2, fi | 0), j = Math.min(G - 2, fj | 0), u = fi - i, v = fj - j, o = i * G + j;
      const lo = (LO[o] * (1 - v) + LO[o + 1] * v) * (1 - u) + (LO[o + G] * (1 - v) + LO[o + G + 1] * v) * u, la = (LA[o] * (1 - v) + LA[o + 1] * v) * (1 - u) + (LA[o + G] * (1 - v) + LA[o + G + 1] * v) * u;
      let k = 0; for (const p of parts) { const x = ((lo - p.ox) / p.sx) | 0, y = ((p.oy - la) / p.sy) | 0; if (x >= 0 && y >= 0 && x < p.w && y < p.h) { k = p.d[y * p.w + x]; if (k) break; } }
      const q2 = r * N + c; if (k === 30 || k === 40 || k === 60) open[q2] += w; else if (k === 50) built[q2] += w; else if (k === 10 || k === 20 || k === 95) tree[q2] += w; else if (k === 80) water[q2] += w;
    }
    return { open, built, tree, water };
  }

  /* ---------- растровая математика ---------- */
  function box(a, rad) { // среднее в окне (2r+1)²
    const t = new Float32Array(N * N), o = new Float32Array(N * N), d = 2 * rad + 1, cl = (v) => v < 0 ? 0 : v > N - 1 ? N - 1 : v;
    for (let r = 0; r < N; r++) { let s = 0; for (let k = -rad; k <= rad; k++) s += a[r * N + cl(k)]; for (let c = 0; c < N; c++) { t[r * N + c] = s / d; s += a[r * N + cl(c + rad + 1)] - a[r * N + cl(c - rad)]; } }
    for (let c = 0; c < N; c++) { let s = 0; for (let k = -rad; k <= rad; k++) s += t[cl(k) * N + c]; for (let r = 0; r < N; r++) { o[r * N + c] = s / d; s += t[cl(r + rad + 1) * N + c] - t[cl(r - rad) * N + c]; } }
    return o;
  }
  function edt(src) { // точное евклидово расстояние до src=1 (Felzenszwalb), км
    const INF = 1e12, f = new Float64Array(N), d = new Float64Array(N), v = new Int32Array(N), z = new Float64Array(N + 1), g = new Float64Array(N * N); let any = false;
    for (let i = 0; i < N * N; i++) { g[i] = src[i] ? 0 : INF; if (src[i]) any = true; }
    if (!any) return new Float32Array(N * N).fill(99);
    const pass = () => { let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF; for (let q = 1; q < N; q++) { let s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]); while (s <= z[k]) { k--; s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]); } k++; v[k] = q; z[k] = s; z[k + 1] = INF; } k = 0; for (let q = 0; q < N; q++) { while (z[k + 1] < q) k++; d[q] = (q - v[k]) * (q - v[k]) + f[v[k]]; } };
    for (let c = 0; c < N; c++) { for (let r = 0; r < N; r++) f[r] = g[r * N + c]; pass(); for (let r = 0; r < N; r++) g[r * N + c] = d[r]; }
    for (let r = 0; r < N; r++) { for (let c = 0; c < N; c++) f[c] = g[r * N + c]; pass(); for (let c = 0; c < N; c++) g[r * N + c] = d[c]; }
    return Float32Array.from(g, (x) => Math.sqrt(x) * KM);
  }
  function clusters(built) { // связные пятна застройки после замыкания разрывов
    const dil = (a) => { const o = new Uint8Array(N * N); for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) { const i = r * N + c; o[i] = a[i] || (r && a[i - N]) || (r < N - 1 && a[i + N]) || (c && a[i - 1]) || (c < N - 1 && a[i + 1]) ? 1 : 0; } return o; };
    const ero = (a) => { const o = new Uint8Array(N * N); for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) { const i = r * N + c; o[i] = a[i] && (!r || a[i - N]) && (r === N - 1 || a[i + N]) && (!c || a[i - 1]) && (c === N - 1 || a[i + 1]) ? 1 : 0; } return o; };
    const b = ero(ero(dil(dil(Uint8Array.from(built, (x) => x > 0.2 ? 1 : 0))))), lab = new Int32Array(N * N), area = [0], st = [];
    for (let i = 0; i < N * N; i++) if (b[i] && !lab[i]) { const id = area.length; let s = 0; st.push(i); lab[i] = id; while (st.length) { const q = st.pop(), r = (q / N) | 0, c = q % N; s += built[q]; for (let a = -1; a < 2; a++) for (let e = -1; e < 2; e++) { const y = r + a, x = c + e; if (y >= 0 && x >= 0 && y < N && x < N) { const o = y * N + x; if (b[o] && !lab[o]) { lab[o] = id; st.push(o); } } } } area.push(s * KM * KM); }
    return { lab, area };
  }
  function reference(v, m) { // гладкий уровень чистого снега: медианы блоков 4 км + нормированная свёртка
    const B = 25, nb = Math.ceil(N / B), num = new Float64Array(nb * nb), den = new Float64Array(nb * nb); let used = 0;
    for (let i = 0; i < nb; i++) for (let j = 0; j < nb; j++) { const a = []; for (let r = i * B; r < Math.min(N, (i + 1) * B); r++) for (let c = j * B; c < Math.min(N, (j + 1) * B); c++) if (m[r * N + c]) a.push(v[r * N + c]); if (a.length >= 20) { const w = Math.min(200, a.length); num[i * nb + j] = median(a) * w; den[i * nb + j] = w; used++; } }
    if (used < 8) return null;
    const S = 5, R = 20, k = Array.from({ length: 2 * R + 1 }, (_, i) => Math.exp(-((i - R) ** 2) / (2 * S * S))), conv = (a) => { const t = new Float64Array(nb * nb), o = new Float64Array(nb * nb); for (let i = 0; i < nb; i++) for (let j = 0; j < nb; j++) { let s = 0; for (let q = -R; q <= R; q++) { const x = j + q; if (x >= 0 && x < nb) s += a[i * nb + x] * k[q + R]; } t[i * nb + j] = s; } for (let i = 0; i < nb; i++) for (let j = 0; j < nb; j++) { let s = 0; for (let q = -R; q <= R; q++) { const y = i + q; if (y >= 0 && y < nb) s += t[y * nb + j] * k[q + R]; } o[i * nb + j] = s; } return o; };
    const A = conv(num), D = conv(den), G = A.map((x, i) => x / Math.max(D[i], 1e-9)), out = new Float32Array(N * N), cl = (x) => x < 0 ? 0 : x > nb - 1 ? nb - 1 : x;
    for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) { const y = cl((r + .5) / B - .5), x = cl((c + .5) / B - .5), i = Math.min(nb - 2, y | 0), j = Math.min(nb - 2, x | 0), u = y - i, w = x - j; out[r * N + c] = (G[i * nb + j] * (1 - w) + G[i * nb + j + 1] * w) * (1 - u) + (G[(i + 1) * nb + j] * (1 - w) + G[(i + 1) * nb + j + 1] * w) * u; }
    return out;
  }

  /* Радиометрический сдвиг +1000 (обработка ESA ≥ 04.00). Метка каталога местами неверна, поэтому решает физика:
     если в SWIR заметная доля пикселей ниже 900, сдвиг уже снят (иначе отражение было бы отрицательным). */
  function offsetDN(scene, bands) {
    if (scene.offset != null) return scene.offset;
    if (scene.baseline < 4) return 0;
    let n = 0, low = 0; const snow = [], all = [];
    for (let i = 0; i < N * N; i++) { const w = bands.swir16[i]; if (!w) continue; n++; if (w < 900) low++; if (i % 5 === 0) { all.push(w); if (bands.scl[i] === 11) snow.push(w); } }
    const share = low / Math.max(1, n), med = median(snow.length > 100 ? snow : all);
    if (scene.baseline >= 5) return share < 1e-4 && med > 1600 ? 1000 : 0;
    return share >= 0.002 || med < 1250 ? 0 : 1000;
  }

  /* ---------- расчёт ---------- */
  function compute(scene, bands, lc) {
    const n2 = N * N, off = offsetDN(scene, bands), g = new Float32Array(n2), vis = new Float32Array(n2), nir = new Float32Array(n2), good = new Uint8Array(n2), field = new Uint8Array(n2), remote = new Uint8Array(n2);
    const bb = box(lc.built, 1), tb = box(lc.tree, 1), wb = box(lc.water, 1), { lab, area } = clusters(lc.built);
    const sel = (f) => { const o = new Uint8Array(n2); for (let i = 0; i < n2; i++) o[i] = lab[i] && f(area[lab[i]]) ? 1 : 0; return o; };
    const dt = edt(sel((a) => a >= 1.5)), db = edt(sel((a) => a >= 12)), dv = edt(sel((a) => a >= 0.05 && a < 1.5)), dAll = edt(sel((a) => a >= 0.05));
    let okField = 0, nField = 0;
    for (let i = 0; i < n2; i++) {
      const G = (bands.green[i] - off) / 1e4, R = (bands.red[i] - off) / 1e4, W = (bands.swir16[i] - off) / 1e4, L = bands.scl[i]; g[i] = G; vis[i] = (G + R) / 2; nir[i] = (bands.nir08[i] - off) / 1e4;
      field[i] = lc.open[i] >= 0.95 && bb[i] < 0.01 && tb[i] < 0.05 && wb[i] < 0.02 ? 1 : 0;
      good[i] = bands.green[i] > 0 && (G - W) / Math.max(G + W, 1e-3) > 0.45 && G > 0.2 && nir[i] > 0.05 && (L === 5 || L === 7 || L === 11) ? 1 : 0;
      if (field[i]) { nField++; okField += good[i]; }
      remote[i] = field[i] && good[i] && dt[i] >= 12 && db[i] >= 20 && dv[i] >= 2.5 ? 1 : 0;
    }
    let nr = 0; for (let i = 0; i < n2; i++) nr += remote[i];
    if (nr < 1500) return { error: 'background', snowShare: okField / Math.max(1, nField) };
    const ref = reference(vis, remote), refn = reference(nir, remote); if (!ref || !refn) return { error: 'background', snowShare: okField / Math.max(1, nField) };
    const D = new Float32Array(n2).fill(NaN), Dn = new Float32Array(n2).fill(NaN), q = []; for (let i = 0; i < n2; i++) if (field[i] && good[i]) { D[i] = 1 - vis[i] / ref[i]; Dn[i] = 1 - nir[i] / refn[i]; if (remote[i]) q.push(D[i]); }
    const bias = median(q), mad = 1.4826 * median(q.map((x) => Math.abs(x - bias))), refs = []; for (let i = 0; i < n2; i += 7) if (remote[i]) refs.push(ref[i]);
    for (let i = 0; i < n2; i++) D[i] -= bias;
    /* пятно застройки, к которому относится выбранная точка */
    const pc = Math.round(scene.col), pr = Math.round(scene.row); let home = 0, bd = 1e9;
    for (let r = Math.max(0, pr - 14); r < Math.min(N, pr + 15); r++) for (let c = Math.max(0, pc - 14); c < Math.min(N, pc + 15); c++) { const l = lab[r * N + c]; if (l && area[l] >= 0.05) { const d = Math.hypot(r - pr, c - pc); if (d < bd) { bd = d; home = l; } } }
    let dist; if (home) { const h = new Uint8Array(n2); for (let i = 0; i < n2; i++) h[i] = lab[i] === home ? 1 : 0; dist = edt(h); } else { dist = new Float32Array(n2); for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) dist[r * N + c] = Math.hypot(r - pr, c - pc) * KM; }
    const rings = RINGS.map(([a, b]) => { const v = [], w = []; for (let i = 0; i < n2; i++) if (dist[i] >= a && dist[i] < b && D[i] === D[i] && (!home || dist[i] <= dAll[i] + KM * 1.5 || b > 5)) { v.push(D[i]); w.push(Dn[i]); } return { from: a, to: b, n: v.length, d: v.length >= 12 ? 100 * median(v) : null, dn: v.length >= 12 ? 100 * median(w) : null }; });
    return { D, dist, home, homeArea: home ? area[home] : 0, rings, mad: 100 * mad, ref: median(refs), snowShare: okField / Math.max(1, nField), built: lc.built, water: lc.water, reliable: median(refs) >= 0.68 && mad <= 0.07 && okField / Math.max(1, nField) >= 0.45 };
  }

  async function analyze({ lon, lat, scene, from, to, onProgress = () => {} }) {
    onProgress('search', 0.04);
    if (!scene) { const L = await findScenes(lon, lat, { from, to }); if (!L.length) return { error: 'noscene' }; scene = L.sort((a, b) => score(a) - score(b))[0]; }
    onProgress('bands', 0.1, scene); let k = 0; const keys = ['green', 'red', 'nir08', 'swir16', 'scl'], bands = {};
    const lcP = landcover(scene, () => onProgress('land', 0.1 + 0.8 * (++k) / 7, scene));
    await Promise.all(keys.map(async (b) => { const o = await overview(scene.href[b], N); let d = o.data; if (o.w !== N || o.h !== N) { const e = new Float32Array(N * N); for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) e[r * N + c] = d[Math.min(o.h - 1, (r * o.h / N) | 0) * o.w + Math.min(o.w - 1, (c * o.w / N) | 0)]; d = e; } bands[b] = d; onProgress('bands', 0.1 + 0.8 * (++k) / 7, scene); }));
    const lc = await lcP; onProgress('math', 0.93, scene); await new Promise((r) => setTimeout(r, 20)); const res = compute(scene, bands, lc); onProgress('done', 1, scene);
    return Object.assign(res, { scene });
  }
  async function snowAge(lon, lat, date) { // дней после последнего снегопада ≥ 1 см (ERA5)
    const d0 = new Date(new Date(date) - 45 * 864e5).toISOString().slice(0, 10); const host = (Date.now() - new Date(date)) / 864e5 > 6 ? 'archive-api.open-meteo.com/v1/archive' : 'api.open-meteo.com/v1/forecast';
    const j = await getJSON(`https://${host}?latitude=${lat.toFixed(2)}&longitude=${lon.toFixed(2)}&start_date=${d0}&end_date=${date}&daily=snowfall_sum&timezone=UTC`); const s = j.daily.snowfall_sum; for (let k = 0; k < s.length; k++) if (s[s.length - 1 - k] >= 1) return k; return null;
  }
  const api = { analyze, findScenes, compute, landcover, overview, snowAge, score, N, KM, RINGS };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AqLive = api;
})(typeof window !== 'undefined' ? window : globalThis);
