# Rebuild the NAWAC table from the full public list and compare it with the repaired copy
# status: succeeded | started: 2026-12-31T04:11:37.341Z

import os, re, html, json, shutil, glob, numpy as np, pandas as pd
from matplotlib.path import Path
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'
bk = C + 'before_full_nawac/'; os.makedirs(bk, exist_ok=True)
if not os.path.exists(bk + 'nawac_history.json'):   # keep the earlier copies once, never overwrite them
    for f in glob.glob(R + '*.json') + [C + 'county_model_table.csv', C + 'habitat_features_bfro.csv']: shutil.copy(f, bk)
old = pd.DataFrame(json.load(open(bk + 'nawac_history.json'))['rows']); old['case'] = old.id.str[-8:]; old = old.set_index('case')
t = open('/home/claude/nawac/live/data.html', encoding='utf-8', errors='replace').read()
cells = [[html.unescape(re.sub(r'<[^>]+>', '', c)).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, flags=re.S)] for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t, flags=re.S)]
L = pd.DataFrame([c for c in cells if re.fullmatch(r'\d{8}', c[0])], columns=['case', 'year', 'cls', 'st', 'county', 'summary', 'obs', 'vicinity', 'latlon']).set_index('case')
L['year'] = pd.to_numeric(L.year, errors='coerce'); ll = L.latlon.str.split(',', expand=True); L['lat'] = pd.to_numeric(ll[0], errors='coerce'); L['lon'] = pd.to_numeric(ll[1], errors='coerce')
print('live cases', len(L), '| year missing', L.year.isna().sum(), '| coordinates missing or zero', (L.lat.isna() | L.lon.isna() | (L.lat == 0)).sum(), '| years', L.year.min(), L.year.max())
print('scripts that use kind, score or summary of NAWAC rows:', [f for f in os.listdir(C) if f.endswith('.py') and re.search(r'nw\.(kind|score|summary)|nw\[.(kind|score|summary)', open(C + f).read())])
# place each case in a county from its own coordinates
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []; nm = {}
for f in gj['features']:
    nm[f['id']] = f['properties'].get('name', '')
    for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']):
        r = np.asarray(p[0]); polys.append((f['id'], Path(r), r.min(0), r.max(0)))
lo = np.array([p[2] for p in polys]); hi = np.array([p[3] for p in polys])
def county_of(x, y):
    if not np.isfinite(x) or not np.isfinite(y): return None
    idx = np.where((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y))[0]
    return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
L['fips'] = [county_of(x, y) for x, y in zip(L.lon, L.lat)]; L['fname'] = L.fips.map(nm)
norm = lambda s: re.sub(r'[^a-z]', '', re.sub(r'\b(parish|county)\b', '', str(s).lower()))
L['match'] = [norm(a) == norm(b) and a != '' for a, b in zip(L.county, L.fname)]
print('coordinates fall in a US county:', L.fips.notna().sum(), '| in the county the list names:', L.match.sum(), '| county left blank on the list:', (L.county == '').sum(), '| named county differs:', ((L.county != '') & L.fips.notna() & ~L.match).sum())
print(L[(L.county != '') & L.fips.notna() & ~L.match][['year', 'st', 'county', 'fname', 'lat', 'lon']].head(12).to_string())
# how good was the repair of the page-reader copy?
j = old.join(L[['lat', 'lon', 'fips']], rsuffix='_live', how='inner'); j['lat'] = j.lat.astype(float); j['lon'] = j.lon.astype(float)
dmi = 3958.8 * 2 * np.arcsin(np.sqrt(np.sin(np.radians(j.lat_live - j.lat) / 2) ** 2 + np.cos(np.radians(j.lat)) * np.cos(np.radians(j.lat_live)) * np.sin(np.radians(j.lon_live - j.lon) / 2) ** 2)); j['dmi'] = dmi
j['fips_old'] = [county_of(x, y) for x, y in zip(j.lon, j.lat)]
print('\nearlier copy against the list, %d shared cases: same position within 1 mile %d | 1 to 25 miles %d | over 25 miles %d | median miles off %.1f' % (len(j), (dmi < 1).sum(), ((dmi >= 1) & (dmi <= 25)).sum(), (dmi > 25).sum(), dmi.median()))
print('placed in the same county as the list now gives: %d of %d' % ((j.fips_old == j.fips).sum(), len(j)), '| by earlier precision label:', j.groupby('precision').apply(lambda q: '%d of %d same county, median %.1f mi' % ((q.fips_old == q.fips).sum(), len(q), q.dmi.median())).to_dict())
L.drop(columns=['obs']).to_csv(C + 'nawac_live_cases.csv'); print('saved', len(L))

