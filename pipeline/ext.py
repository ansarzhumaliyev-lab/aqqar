"""external facts joined to settlements: heating fuel, observation posts, plants, regional coal use"""
import csv, json, math, numpy as np, pandas as pd
G = '../research/ground/'
hav = lambda a, b, c, d: 12742 * np.arcsin(np.sqrt(np.sin(np.radians(c - a) / 2) ** 2 + np.cos(np.radians(a)) * np.cos(np.radians(c)) * np.sin(np.radians(d - b) / 2) ** 2))
HM = {'уголь': 'coal', 'газ': 'gas', 'смешанное': 'mixed'}
# share of the population with network gas by region, start of 2026 (kapital.kz 150290; tengrinews 10.03.2026; primeminister.kz 7.07.2026)
GAS = {'KZ-10': 0, 'KZ-11': 4.1, 'KZ-15': 94.2, 'KZ-23': 99.8, 'KZ-27': 99.7, 'KZ-31': 92., 'KZ-35': 5.8, 'KZ-39': 60.4, 'KZ-47': 99.8, 'KZ-55': 0, 'KZ-59': 0, 'KZ-62': 4.3, 'KZ-63': 3.3, 'KZ-75': 99.6, 'KZ-79': 97.8}
def rd(f): return pd.read_csv(G + f, encoding='utf-8-sig')
def posts(): return rd('posts.csv')
def heat(pl):
    """fuel for a settlement: the city's own source first, then the region (flag hb=1)"""
    C = rd('cities.csv'); C = C[C.heating.notna()]; out, basis = [], []
    for la, lo, iso, pop in zip(pl.lat, pl.lon, pl.iso, pl['pop'].fillna(0)):
        k = hav(la, lo, C.lat.values, C.lon.values); i = int(np.argmin(k))
        if k[i] < 6 and pop > 3000: out.append(HM.get(C.heating.iloc[i])); basis.append(0 if str(C.heating_basis.iloc[i]).startswith('прям') else 1); continue
        g = GAS.get(iso); out.append(None if g is None else 'coal' if g < 10 else 'gas' if g > 90 else 'mixed'); basis.append(1)
    return out, basis
def join(d):
    P = posts(); k = np.stack([hav(d.lat.values, d.lon.values, a, b) for a, b in zip(P.lat, P.lon)]); d['pk'] = k.min(0).round(1); d['pcity'] = P.city.values[k.argmin(0)]; d['heat'], d['hb'] = heat(d); F = rd('household_fuel_by_region_2022.csv'); return d
