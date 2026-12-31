# Rerun NAWAC land cover, water and location tests without duplicate reports, and trace three mismatched numbers
# status: failed | started: 2026-12-31T05:04:53.345Z

import os, sys, json, re, subprocess, pandas as pd, numpy as np
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; D = C + 'dedup/'; os.makedirs(D, exist_ok=True)
if 'drop_hi' in globals():
    json.dump({'likely_duplicates': sorted(drop_hi), 'same_county_same_year': sorted(drop_all), 'pairs': hi_[['nawac', 'bfro', 'jaccard']].round(3).values.tolist()}, open(C + 'nawac_bfro_duplicates.json', 'w'))
dup = set(json.load(open(C + 'nawac_bfro_duplicates.json'))['likely_duplicates']); print('likely duplicate NAWAC cases on file:', len(dup))
h = json.load(open(R + 'nawac_history.json')); h2 = dict(h); h2['rows'] = [r for r in h['rows'] if r['id'][-8:] not in dup]; json.dump(h2, open(D + 'nawac_history.json', 'w')); print('NAWAC rows', len(h['rows']), '->', len(h2['rows']))
# county table with NAWAC counts recomputed is needed by landcover_model.py: copy the table and replace the nawac column
from matplotlib.path import Path
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']):
        a = np.asarray(p[0]); polys.append((f['id'], Path(a), a.min(0), a.max(0)))
lo = np.array([p[2] for p in polys]); hi = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
t = pd.read_csv(C + 'county_model_table.csv', dtype={'fips': str}).set_index('fips'); q = pd.DataFrame(h2['rows']); q['fips'] = [county_of(float(x), float(y)) for x, y in zip(q.lon, q.lat)]
t['nawac'] = q.groupby('fips').size().reindex(t.index).fillna(0).astype(int); t.to_csv(D + 'county_model_table.csv'); print('NAWAC placed in table:', int(t.nawac.sum()))
os.system('cp -r %snhgis-landcover %s 2>/dev/null' % (C, D))
out = {}
for s, args in [('landcover_model.py', [D, D + 'landcover_model.json']), ('water_tests.py', [D + 'water_tests.json']), ('habitat_tests.py', [D + 'habitat_tests.json', D])]:
    src = open(C + s).read().replace("/home/claude/results/nawac_history.json", D + 'nawac_history.json'); open(D + s, 'w').write(src)
    p = subprocess.run([sys.executable, D + s] + args, capture_output=True, text=True); print('\n####', s, 'exit', p.returncode, p.stderr[-400:] if p.returncode else '')
    new = {(r['group'], r['label']): r for r in json.load(open(args[0] if s != 'landcover_model.py' else args[1]))['rows']}; old = {(r['group'], r['label']): r for r in json.load(open(R + s.replace('.py', '.json')))['rows']}
    for k, r in new.items():
        if 'NAWAC' in k[0] and k in old:
            o = old[k]; print('  %-34s %-34s all %-8s (p %s) | no duplicates %-8s (p %s) n %s' % (k[0][:34], k[1][:34], o['value'], None if o['p'] is None else '%.2g' % o['p'], r['value'], None if r['p'] is None else '%.2g' % r['p'], r['n']))
# ---- traces for three mismatches
cal = json.load(open(R + 'calendar_tests.json'))['rows']
for r in cal:
    if ('Saturday' in r['label'] or 'October' in r['label']) : print('calendar:', r['group'], '|', r['label'], r['value'], r['expected'], r['n'], '|', r['reading'][:160])
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021)]; dt = pd.to_datetime(b.date, errors='coerce')
print('all located reports 1970 to 2021: n %d, Saturday %.1f%%, October %.1f%%' % (dt.notna().sum(), 100 * (dt.dt.dayofweek == 5).mean(), 100 * (dt.dt.month == 10).mean()))
fs = open(C + 'followup_tests.py').read(); i = fs.find('# ---------- bears'); print(fs[i:i + 1300])
cm = json.load(open(R + 'county_model.json'))['rows']
for r in cm:
    if 'q' in r['label'].lower() or 'Tuolumne' in r['label'] or 'Le Flore' in r['label']: print('county_model:', r['id'], r['group'][:40], '|', r['label'][:60], r['value'], r['expected'], '|', r['reading'][:140])

