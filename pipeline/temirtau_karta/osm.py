import json, sys, urllib.request, urllib.parse
Q = '[out:json][timeout:90];(way["highway"~"motorway|trunk|primary|secondary|tertiary|residential|unclassified|service|living_street"](49.93,72.68,50.22,73.24);way["railway"](49.93,72.68,50.22,73.24);way["waterway"](49.93,72.68,50.22,73.24);way["natural"="water"](49.93,72.68,50.22,73.24);relation["natural"="water"](49.93,72.68,50.22,73.24);way["landuse"~"industrial|landfill|cemetery"](49.93,72.68,50.22,73.24););out geom;'
for u in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'):
    try:
        r = urllib.request.Request(u, data=urllib.parse.urlencode({'data': Q}).encode(), headers={'User-Agent': 'snow-map-research/1.0'}); b = urllib.request.urlopen(r, timeout=95).read(); json.loads(b); open('tm/osm.json', 'wb').write(b); print(u, len(b)); break
    except Exception as e: print(u, repr(e)[:200])
