"""winter 2018/19 images over Temirtau: same rules as the national map (1 Jan - 20 March, sun >= 17, cloud < 12 %); 160 m scenes for the clean level and 20 m windows"""
import sys, os, json, time; sys.stdout.reconfigure(encoding='utf-8')
from scan_one import *
from rasterio.windows import from_bounds
L = [s for s in json.load(open('scan/temirtau_2019.json')) if s['tile'] == 'MGRS-43UCR' and '2019-01-01' <= s['date'] <= '2019-03-20' and s['sun'] >= 17 and s['cc'] < 12]
by = {}
for s in L:
    if s['date'] not in by or (s['base'] or '') < (by[s['date']]['base'] or ''): by[s['date']] = s
L = [by[k] for k in sorted(by)]; print(len(L), [(s['id'], round(s['cc'], 1)) for s in L]); json.dump(L, open('scan/tm_used.json', 'w')); box = (344400, 5539000, 367300, 5556900); W, H = (box[2] - box[0]) // 20, (box[3] - box[1]) // 20; t0 = time.time(); K = dict(g='green', r='red', n='nir08', s='swir16', c='scl')
def rd(h):
    for k in range(4):
        try:
            with rasterio.open(h) as d: w = from_bounds(*box, transform=d.transform).round_offsets().round_lengths(); return d.read(1, window=w, out_shape=(H, W))
        except Exception as e: err = e; time.sleep(2 * (k + 1))
    raise err
def one(s):
    a = fetch(s['href'], f"scan/npz/{s['id']}.npz"); f = f"fr/tm_{s['id']}.npz"
    if not os.path.exists(f): np.savez_compressed(f + '.tmp.npz', box=np.array(box), **{k: rd(s['href'][v]) for k, v in K.items()}); os.replace(f + '.tmp.npz', f)
    print(s['id'], a, round(time.time() - t0), flush=True)
with ThreadPoolExecutor(3) as ex: list(ex.map(one, L))
print('DONE', round(time.time() - t0))
