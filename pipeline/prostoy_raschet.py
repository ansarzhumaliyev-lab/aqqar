# -*- coding: utf-8 -*-
"""
AqQar: простой пример. Насколько темнее снег вокруг Экибастуза, чем в далёкой степи?

Один ясный зимний снимок Sentinel-2, один город, один ответ. Нужны интернет и пакеты:
    pip install numpy scipy rasterio pyproj
Запуск:
    python prostoy_raschet.py
Полный расчёт по стране делает то же самое, но по 1 202 снимкам, и ещё вычитает природную пестроту снега (ИИ).
"""
import math, sys
import numpy as np
import rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import Affine
from pyproj import Transformer
from scipy import ndimage as ndi

sys.stdout.reconfigure(errors='replace')          # чтобы старая консоль Windows не спотыкалась о символы

# --- 1. Что считаем -----------------------------------------------------------------------------
NAME, LAT, LON = 'Экибастуз', 51.7276, 75.3289
SCENE = 'S2B_43UET_20220207_0_L2A'                 # снимок 7 февраля 2022 года, квадрат 43UET
BASE = f'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/U/ET/2022/2/{SCENE}/'

# --- 2. Читаем снимок ---------------------------------------------------------------------------
# В файле уже лежат уменьшенные копии. Берём ту, где пиксель 160 м: быстро, и хватает для города.
def channel(name, factor):
    with rasterio.open(BASE + name + '.tif') as f:
        level = f.overviews(1).index(factor)
        crs, transform = f.crs, f.transform
    with rasterio.open(BASE + name + '.tif', OVERVIEW_LEVEL=level) as f:
        return f.read(1).astype('float32'), crs, transform

green, crs, tr = channel('B03', 16)                # зелёный
red, _, _ = channel('B04', 16)                     # красный
swir, _, _ = channel('B11', 8)                     # коротковолновый инфракрасный: в нём снег чёрный, а облака белые
N = green.shape[0]
PX = 109800 / N                                    # размер пикселя, м
print(f'Снимок {SCENE}: {N} x {N} пикселей по {PX:.0f} м')
inside = green > 0                                 # ноль = край снимка, там данных нет
SHIFT = 1000                                       # с января 2022 года ESA прибавляет к числам 1000, вычитаем обратно
green, red, swir = [(c - SHIFT) / 1e4 for c in (green, red, swir)]   # числа в файле -> доля отражённого света

# --- 3. Где снег ---------------------------------------------------------------------------------
# NDSI: снег ярко отражает зелёный свет и почти не отражает коротковолновый инфракрасный.
ndsi = (green - swir) / np.maximum(green + swir, 1e-3)
snow = inside & (ndsi > 0.45) & (green > 0.2)

# --- 4. Какая это земля --------------------------------------------------------------------------
# Карта ESA WorldCover 2021: 30, 40, 60 = луг, пашня, голая земля; 50 = застройка; 10, 20 = деревья; 80 = вода.
to_lonlat = Transformer.from_crs(crs, 4326, always_xy=True)
left, top = tr.c, tr.f
xs = np.array([left, left + N * PX, left, left + N * PX]); ys = np.array([top, top, top - N * PX, top - N * PX])
lon, lat = to_lonlat.transform(xs, ys)
FINE = 4                                           # берём клетки по 40 м и считаем доли в пикселе 160 м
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

# --- 5. Берём только открытые поля ----------------------------------------------------------------
# Лес, вода, дома и дороги темнят пиксель сами по себе, поэтому их убираем вместе с соседями.
near = lambda a: ndi.uniform_filter(a.astype('float32'), 3)
field = (opened >= 0.95) & (near(built) < 0.01) & (near(trees) < 0.05) & (near(water) < 0.02) & snow

# --- 6. Чистый уровень: далёкая степь того же снимка ------------------------------------------------
towns, count = ndi.label(ndi.binary_closing(built > 0.2, iterations=2), structure=np.ones((3, 3)))
area = ndi.sum(built, towns, np.arange(1, count + 1)) * (PX / 1000) ** 2      # площадь застройки, км2
dist = lambda big: ndi.distance_transform_edt(~np.isin(towns, np.flatnonzero(area >= big) + 1)) * PX / 1000
remote = field & (dist(1.5) >= 12) & (dist(12) >= 20)                         # 12 км от посёлков, 20 км от городов
brightness = (green + red) / 2
clean = np.median(brightness[remote])
print(f'Чистый снег далёкой степи отражает {100 * clean:.0f} % видимого света ({remote.sum()} пикселей)')

# --- 7. Потемнение: на сколько процентов снег тусклее чистого ----------------------------------------
D = 100 * (1 - brightness / clean)
x, y = Transformer.from_crs(4326, crs, always_xy=True).transform(LON, LAT)
row, col = int((top - y) / PX), int((x - left) / PX)
own = towns[max(0, row - 8):row + 9, max(0, col - 8):col + 9]                 # пятно застройки самого города
city = np.bincount(own[own > 0]).argmax()
from_city = ndi.distance_transform_edt(towns != city) * PX / 1000             # расстояние от окраины, км

print(f'\n{NAME}: потемнение снега')
for a, b in ((0.3, 1), (1, 2), (2, 3), (3, 5), (5, 8), (8, 12), (12, 16), (16, 20)):
    ring = field & (from_city >= a) & (from_city < b)
    print(f'  {a:>4} - {b:<2} км   {np.median(D[ring]):6.1f} %   ({ring.sum()} пикселей)')
print(f'\nРазброс в далёкой степи: {1.48 * np.median(np.abs(D[remote] - np.median(D[remote]))):.1f} %. Сигнал меньше этого числа не считаем.')
