import json, numpy as np, sys
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from pyproj import Transformer
sys.stdout.reconfigure(encoding='utf-8')
im = np.asarray(Image.open('dlwork/tm15_0.jpeg').convert('RGB')).astype('f4'); L = im @ np.array([.3, .59, .11], 'f4'); H, W = L.shape
bh = ndi.grey_closing(L, size=(7, 7)) - L                                    # thin dark details
black = L < 75; near = ndi.binary_dilation(black, iterations=3)
g = np.where(near, 0, np.clip(bh, 0, 30)); g[:4] = g[-4:] = 0; g[:, :4] = g[:, -4:] = 0; print('bh pct', np.percentile(bh, [50, 90, 97, 99]))
line = (g > 9); lab, n = ndi.label(line, np.ones((3, 3))); sz = ndi.sum(line, lab, range(1, n + 1)); keep = np.isin(lab, 1 + np.flatnonzero(sz >= 14)); print('pixels', line.sum(), keep.sum())
Image.fromarray((255 - keep.astype('u1') * 255)).save('shots/tm_lines.png'); np.save('tm/lines.npy', keep)
# OSM lines in UTM 43N
T = Transformer.from_crs(4326, 32643, always_xy=True); E = json.load(open('tm/osm.json', encoding='utf-8'))['elements']; WAY = []
for e in E:
    t = e.get('tags', {}); G = [e['geometry']] if 'geometry' in e else [m['geometry'] for m in e.get('members', []) if 'geometry' in m]
    for q in G:
        x, y = T.transform([p['lon'] for p in q], [p['lat'] for p in q]); k = 'water' if t.get('natural') == 'water' else 'rail' if 'railway' in t else 'river' if 'waterway' in t else 'land' if 'landuse' in t else 'hw_' + t.get('highway', '?'); WAY.append((k, np.c_[x, y], t.get('name', '')))
import pickle, collections; pickle.dump(WAY, open('tm/ways.pkl', 'wb')); print(collections.Counter(k for k, _, _ in WAY).most_common(20))
