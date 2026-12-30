# -*- coding: utf-8 -*-
"""
AqQar, the short version: how much darker is the snow around Ekibastuz than in the empty steppe?

One clear winter Sentinel-2 scene, one city, one answer. Needs the internet and four packages:
    pip install numpy scipy rasterio pyproj
Run:
    python simple_check.py
The full pipeline does the same for 1,202 scenes and also subtracts the natural darkness of snow with a model.
"""
import math, sys
import numpy as np
import rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import Affine
from pyproj import Transformer
from scipy import ndimage as ndi

sys.stdout.reconfigure(errors='replace')

# --- 1. What we measure ---------------------------------------------------------------------------
NAME, LAT, LON = 'Ekibastuz', 51.7276, 75.3289
SCENE = 'S2B_43UET_20220207_0_L2A'                 # 7 February 2022, tile 43UET
BASE = f'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/U/ET/2022/2/{SCENE}/'

# --- 2. Read the scene ----------------------------------------------------------------------------
# The files already hold reduced copies. We take the one with 160 m pixels: fast, and enough for a city.
def channel(name, factor):
    with rasterio.open(BASE + name + '.tif') as f:
        level = f.overviews(1).index(factor)
        crs, transform = f.crs, f.transform
    with rasterio.open(BASE + name + '.tif', OVERVIEW_LEVEL=level) as f:
        return f.read(1).astype('float32'), crs, transform

green, crs, tr = channel('B03', 16)
red, _, _ = channel('B04', 16)
swir, _, _ = channel('B11', 8)                     # short-wave infrared: snow is black there, clouds are white
N = green.shape[0]
PX = 109800 / N                                    # pixel size, m
print(f'Scene {SCENE}: {N} x {N} pixels, {PX:.0f} m each')
inside = green > 0                                 # zero means the edge of the scene, no data there
SHIFT = 1000                                       # since January 2022 ESA adds 1000 to the numbers, take it back
green, red, swir = [(c - SHIFT) / 1e4 for c in (green, red, swir)]   # file numbers -> share of reflected light

# --- 3. Where the snow is -------------------------------------------------------------------------
# NDSI: snow reflects green light strongly and short-wave infrared hardly at all.
ndsi = (green - swir) / np.maximum(green + swir, 1e-3)
snow = inside & (ndsi > 0.45) & (green > 0.2)

# --- 4. What the land is --------------------------------------------------------------------------
# ESA WorldCover 2021: 30, 40, 60 = grass, cropland, bare soil; 50 = built-up; 10, 20 = trees; 80 = water.
to_lonlat = Transformer.from_crs(crs, 4326, always_xy=True)
left, top = tr.c, tr.f
xs = np.array([left, left + N * PX, left, left + N * PX]); ys = np.array([top, top, top - N * PX, top - N * PX])
lon, lat = to_lonlat.transform(xs, ys)
FINE = 4                                           # read 40 m cells and count shares inside each 160 m pixel
grid = Affine(PX / FINE, 0, left, 0, -PX / FINE, top)
land = np.zeros((N * FINE, N * FINE), 'uint8')
for a in {math.floor(v / 3) * 3 for v in lat}:
    for b in {math.floor(v / 3) * 3 for v in lon}:
        url = f'https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N{a:02d}E{b:03d}_Map.tif'
        with rasterio.open(url) as f, WarpedVRT(f, crs=crs, transform=grid, width=N * FINE, height=N * FINE, resampling=Resampling.nearest, nodata=0) as v:
            part = v.read(1)
        land = np.where(land == 0, part, land)
share = lambda codes: np.isin(land, codes).reshape(N, FINE, N, FINE).mean((1, 3))
opened, built, trees, water = share([30, 40, 60]), share([50]), share([10, 20, 95]), share([80])

# --- 5. Keep open fields only ---------------------------------------------------------------------
# Trees, water, houses and roads darken a pixel on their own, so we drop them together with their neighbours.
near = lambda a: ndi.uniform_filter(a.astype('float32'), 3)
field = (opened >= 0.95) & (near(built) < 0.01) & (near(trees) < 0.05) & (near(water) < 0.02) & snow

# --- 6. The clean level: far steppe in the same scene -----------------------------------------------
towns, count = ndi.label(ndi.binary_closing(built > 0.2, iterations=2), structure=np.ones((3, 3)))
area = ndi.sum(built, towns, np.arange(1, count + 1)) * (PX / 1000) ** 2      # built-up area, km2
dist = lambda big: ndi.distance_transform_edt(~np.isin(towns, np.flatnonzero(area >= big) + 1)) * PX / 1000
remote = field & (dist(1.5) >= 12) & (dist(12) >= 20)                         # 12 km from towns, 20 km from cities
brightness = (green + red) / 2
clean = np.median(brightness[remote])
print(f'Clean snow in the far steppe reflects {100 * clean:.0f}% of visible light ({remote.sum()} pixels)')

# --- 7. Darkening: by how many percent the snow is dimmer than clean snow ----------------------------
D = 100 * (1 - brightness / clean)
x, y = Transformer.from_crs(4326, crs, always_xy=True).transform(LON, LAT)
row, col = int((top - y) / PX), int((x - left) / PX)
own = towns[max(0, row - 8):row + 9, max(0, col - 8):col + 9]                 # the built-up patch of the city itself
city = np.bincount(own[own > 0]).argmax()
from_city = ndi.distance_transform_edt(towns != city) * PX / 1000             # distance from the edge, km

print(f'\n{NAME}: snow darkening')
for a, b in ((0.3, 1), (1, 2), (2, 3), (3, 5), (5, 8), (8, 12), (12, 16), (16, 20)):
    ring = field & (from_city >= a) & (from_city < b)
    print(f'  {a:>4} - {b:<2} km   {np.median(D[ring]):6.1f}%   ({ring.sum()} pixels)')
print(f'\nSpread in the far steppe: {1.48 * np.median(np.abs(D[remote] - np.median(D[remote]))):.1f}%. A signal below this number does not count.')
