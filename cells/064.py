# Rebuild the duplicate list, rerun NAWAC land cover, water and location tests without duplicates, and trace three mismatched numbers
# status: succeeded | started: 2026-12-31T05:05:21.219Z

import os, sys, json, re, html, subprocess, pandas as pd, numpy as np
from matplotlib.path import Path
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; D = C + 'dedup/'; os.makedirs(D, exist_ok=True)
FOUR = ['Texas', 'Oklahoma', 'Arkansas', 'Louisiana']
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']):
        a = np.asarray(p[0]); polys.append((f['id'], Path(a), a.min(0), a.max(0)))
lo = np.array([p[2] for p in polys]); hi = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
h = json.load(open(R + 'nawac_history.json')); nwall = pd.DataFrame(h['rows']); nwall['case'] = nwall.id.str[-8:]; nwall['year'] = pd.to_numeric(nwall.event_date.astype(str).str[:4]); nwall['fips'] = [county_of(float(x), float(y)) for x, y in zip(nwall.lon, nwall.lat)]
if not os.path.exists(C + 'nawac_bfro_duplicates.json'):
    # same rule as the review test: same county, years within one, word overlap above 0.181 (the 99.9th percentile of unrelated pairs found there)
    b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021) & b.state.isin(FOUR)].copy(); b['fips'] = [county_of(x, y) for x, y in zip(b.lon, b.lat)]; b = b.dropna(subset=['fips'])
    raw = pd.read_csv('/home/claude/bfro_data/bfro_reports_geocoded.csv', low_memory=False); txt = dict(zip(raw.number.astype('Int64').astype(str), raw.observed.fillna('').astype(str)))
    page = open('/home/claude/nawac/live/data.html', encoding='utf-8', errors='replace').read()
    cells = [[html.unescape(re.sub(r'<[^>]+>', '', c)).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r_, flags=re.S)] for r_ in re.findall(r'<tr[^>]*>(.*?)</tr>', page, flags=re.S)]
    obs = {c[0]: c[6] for c in cells if re.fullmatch(r'\d{8}', c[0])}
    STOP = set('about after again there their where which would could should other these those something anything because before behind between through while still being never looked could around thought started nothing walked little people right heard sound sounds night woods trees creature animal'.split())
    words = lambda s: {w for w in re.findall(r'[a-z]{5,}', s.lower()) if w not in STOP}
    b['w'] = b.report.astype(str).map(txt).fillna('').map(words); nw = nwall[nwall.state.isin(FOUR) & nwall.fips.notna()].copy(); nw['w'] = nw.case.map(obs).fillna('').map(words); pairs = []; sameyr = set()
    for i, n_ in nw.iterrows():
        for j, q in b[(b.fips == n_.fips) & ((b.year - n_.year).abs() <= 1)].iterrows():
            u = len(n_.w | q.w); jac = len(n_.w & q.w) / u if u else 0.0
            if q.year == n_.year: sameyr.add(n_.case)
            if jac > 0.181: pairs.append([n_.case, int(q.report), round(jac, 3)])
    json.dump({'likely_duplicates': sorted({p[0] for p in pairs}), 'same_county_same_year': sorted(sameyr), 'pairs': pairs, 'rule': 'same county, years within one, share of distinct words of five or more letters in common above 0.181'}, open(C + 'nawac_bfro_duplicates.json', 'w'))
dj = json.load(open(C + 'nawac_bfro_duplicates.json')); dup = set(dj['likely_duplicates']); print('likely duplicate NAWAC cases:', len(dup), '| pairs', len(dj['pairs']), '| same county and year', len(dj['same_county_same_year']))
h2 = dict(h); h2['rows'] = [r for r in h['rows'] if r['id'][-8:] not in dup]; json.dump(h2, open(D + 'nawac_history.json', 'w')); print('NAWAC rows', len(h['rows']), '->', len(h2['rows']))
t = pd.read_csv(C + 'county_model_table.csv', dtype={'fips': str}).set_index('fips'); t['nawac'] = nwall[~nwall.case.isin(dup)].groupby('fips').size().reindex(t.index).fillna(0).astype(int); t.to_csv(D + 'county_model_table.csv'); print('NAWAC placed in county table:', int(t.nawac.sum()))
os.system('cp -r %snhgis-landcover %s 2>/dev/null' % (C, D))
for s, args, outp in [('landcover_model.py', [D[:-1], D + 'landcover_model.json'], D + 'landcover_model.json'), ('water_tests.py', [D + 'water_tests.json'], D + 'water_tests.json'), ('habitat_tests.py', [D + 'habitat_tests.json', D[:-1]], D + 'habitat_tests.json')]:
    src = open(C + s).read().replace("/home/claude/results/nawac_history.json", D + 'nawac_history.json'); open(D + s, 'w').write(src)
    p = subprocess.run([sys.executable, D + s] + args, capture_output=True, text=True); print('\n####', s, 'exit', p.returncode, p.stderr[-500:] if p.returncode else '')
    if p.returncode: continue
    new = {(r['group'], r['label']): r for r in json.load(open(outp))['rows']}; old = {(r['group'], r['label']): r for r in json.load(open(R + s.replace('.py', '.json')))['rows']}
    for k, r in new.items():
        if 'NAWAC' in k[0] and k in old:
            o = old[k]; print('  %-36s %-34s all %-8s (p %s) | no duplicates %-8s (p %s) n %s' % (k[0][:36], k[1][:34], o['value'], None if o['p'] is None else '%.2g' % o['p'], r['value'], None if r['p'] is None else '%.2g' % r['p'], r['n']))
# ---- traces for three mismatches
for r in json.load(open(R + 'calendar_tests.json'))['rows']:
    if 'Saturday' in r['label'] or 'October' in r['label']: print('calendar:', r['group'], '|', r['label'], r['value'], r['expected'], r['n'], '|', r['reading'][:170])
bb = pd.read_csv('/home/claude/build/bfro_sightings.csv'); bb = bb[(bb.year >= 1970) & (bb.year <= 2021)]; dt = pd.to_datetime(bb.date, errors='coerce')
print('all located reports 1970 to 2021: n %d, Saturday %.1f%%, October %.1f%%' % (dt.notna().sum(), 100 * (dt.dt.dayofweek == 5).mean(), 100 * (dt.dt.month == 10).mean()))
fs = open(C + 'followup_tests.py').read(); i = fs.find('# ---------- bears'); print(fs[i:i + 1100])
for r in json.load(open(R + 'county_model.json'))['rows']:
    if 'smallest' in r['label'].lower() or 'lowest' in r['label'].lower() or 'Tuolumne' in r['label'] or 'Le Flore' in r['label'] or ' q' in r['label']: print('county_model:', r['id'], r['group'][:44], '|', r['label'][:60], r['value'], r['expected'], '|', r['reading'][:150])

