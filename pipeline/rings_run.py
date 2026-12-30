"""driver: rings_run.py k n outfile [preddir]"""
import sys, glob, os, time, pickle; sys.stdout.reconfigure(encoding='utf-8')
import rings2, numpy as np, pandas as pd
k, n, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; pd_ = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != '-' else None; cd = sys.argv[5] if len(sys.argv) > 5 else 'comp'; T = sorted(os.path.basename(f)[:-4] for f in glob.glob(cd + '/MGRS-*.npz') if 'tmp' not in f)[k::n]; pl = pd.read_csv('places.csv'); res = pickle.load(open(out, 'rb')) if os.path.exists(out) else {}; t0 = time.time()
for j, t in enumerate(T):
    sig = os.path.getmtime(f'{cd}/{t}.npz') + (os.path.getmtime(f'{pd_}/{t}.npz') if pd_ and os.path.exists(f'{pd_}/{t}.npz') else 0)
    if t in res and res[t][3] == sig: continue
    a, b, c = rings2.tile_run(t, pl, cd, pd_, np.random.default_rng(5 + sum(map(ord, t)))); res[t] = (a, b, c, sig)
    if j % 10 == 0: pickle.dump(res, open(out + '.tmp', 'wb')); os.replace(out + '.tmp', out); print(j + 1, len(T), t, 'sec', round(time.time() - t0), flush=True)
pickle.dump(res, open(out + '.tmp', 'wb')); os.replace(out + '.tmp', out); print('DONE', len(res), 'min', round((time.time() - t0) / 60, 1))
