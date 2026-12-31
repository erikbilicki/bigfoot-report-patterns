# Fit the county report model with wetlands, open water and forest type from the land cover file
# status: succeeded | started: 2026-12-31T03:21:15.511Z

import os, subprocess, sys, textwrap
cache = os.path.join(os.environ.get('CS_WORKDIR', '/home/claude'), '.cache')
script = textwrap.dedent(r'''
# landcover_model.py: do county report counts follow wetlands, open water and forest type, with people, land and state held fixed?
import json, sys, gzip, warnings, numpy as np, pandas as pd, scipy.stats as st
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, maximum_filter, minimum_filter
import statsmodels.api as sm
warnings.filterwarnings('ignore')
CACHE, out_path = sys.argv[1:3]; T = '/home/claude/terrain_data/'
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c['fips'] = c.fips.str.zfill(5); c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])].set_index('fips')
t = pd.read_csv(CACHE + '/county_model_table.csv', dtype={'fips': str}).set_index('fips'); c['bfro'] = t.bfro; c['nawac'] = t.nawac
lc = pd.read_csv(CACHE + '/nhgis-landcover/nhgis_county2020_tl2020_nlcd.csv', dtype={'GEOID': str}); lc['fips'] = lc.GEOID.str.zfill(5); lc = lc.set_index('fips')
P = lambda k: 100 * lc['PROP_%d_2021' % k]
c['water'] = P(11); c['decid'] = P(41); c['everg'] = P(42); c['mixed'] = P(43); c['forest'] = P(41) + P(42) + P(43); c['woodwet'] = P(90); c['marsh'] = P(95)
f = pd.read_csv('/home/claude/county_data/forest/forest_merged.csv', dtype={'state_cnty_fips': str}).set_index('state_cnty_fips'); f = f[(f.foresland_acres > 0) & (f.sampledlandwater_acres > 0)]
c['fia'] = (100 * f.foresland_acres / f.sampledlandwater_acres).clip(upper=100)
def xyz(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat); return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
lats = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lats.gz')); lons = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lons.gz')); topo = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20data.gz'))
relief = maximum_filter(topo, 3) - minimum_filter(topo, 3); l = np.where(c.longitude.values < lons[0], c.longitude.values + 360, c.longitude.values)
c['relief_ft'] = map_coordinates(relief, [(c.latitude.values - lats[0]) / (lats[1] - lats[0]), (l - lons[0]) / (lons[1] - lons[0])], order=1, mode='nearest') * 3.28084
pp = json.load(open(T + 'ne/geojson/ne_10m_populated_places_simple.geojson'))['features']; cp = np.array([x['geometry']['coordinates'][:2] for x in pp if (x['properties'].get('pop_max') or 0) >= 50000])
c['city_mi'] = 3958.8 * 2 * np.arcsin(np.clip(cKDTree(xyz(cp[:, 0], cp[:, 1])).query(xyz(c.longitude.values, c.latitude.values))[0] / 2, 0, 1))
d = c[c.forest.notna() & c.bfro.notna()].copy(); z = lambda s: (s - s.mean()) / s.std()
print('counties in model', len(d), 'of', len(c), '| BFRO reports', int(d.bfro.sum()), '| states', d.state_abbr.nunique())
k = d.dropna(subset=['fia']); print('satellite forest share against Forest Service inventory share: rank correlation %.3f across %d counties' % (st.spearmanr(k.forest, k.fia)[0], len(k)))
print('median county shares, %:', {v: round(float(d[v].median()), 1) for v in ['forest', 'decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']})
LAB = {'pop': 'Population (log)', 'land': 'Land area (log)', 'relief': 'Local relief (log)', 'city': 'Miles to a city of 50,000+ (log)', 'forest': 'Forest, all types, share of county',
       'decid': 'Deciduous forest share', 'everg': 'Evergreen forest share', 'mixed': 'Mixed forest share', 'woodwet': 'Woody wetlands share', 'marsh': 'Open marsh share', 'water': 'Open water share'}
def design(d, extra, fe=True):
    X = pd.DataFrame({'pop': z(np.log(d.population_2020.clip(lower=1))), 'land': z(np.log(d.land_area_sqmi)), 'relief': z(np.log1p(d.relief_ft)), 'city': z(np.log1p(d.city_mi))})
    for v in extra: X[v] = z(np.sqrt(d[v]))
    if fe: X = pd.concat([X, pd.get_dummies(d.state_abbr, drop_first=True, dtype=float)], axis=1)
    return sm.add_constant(X.loc[:, X.std() > 0])
def fit(y, X):
    p0 = sm.Poisson(y, X).fit(disp=0, maxiter=200)
    return sm.NegativeBinomial(y, X).fit(start_params=np.r_[p0.params.values, 0.5], method='bfgs', maxiter=2000, disp=0)
rows = []
def add(group, label, value, expected, n, p, reading):
    rows.append(dict(id='lc-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=None if expected is None else round(float(expected), 3), n=int(n), p=None if p is None else float(p), reading=reading))
def report(tag, d, y, extra, fe=True, keep=True):
    m = fit(y, design(d, extra, fe)); ci = m.conf_int(); print('\n%s | counties %d, reports %d, AIC %.1f' % (tag, len(d), y.sum(), m.aic))
    for v in ['pop', 'land', 'relief', 'city'] + extra:
        if v not in m.params: continue
        e, lo, hi, p = np.exp(m.params[v]), np.exp(ci.loc[v, 0]), np.exp(ci.loc[v, 1]), m.pvalues[v]
        print('  %-38s %.2f (%.2f to %.2f) p %.2g' % (LAB[v], e, lo, hi, p))
        if keep: add(tag, LAB[v], e, 1.0, len(d), p, 'Reports multiply by this for one standard deviation more of the factor (shares on a square-root scale), state held fixed; 95%% interval %.2f to %.2f' % (lo, hi))
    if keep: add(tag, 'Model fit (AIC, lower is better)', m.aic, None, len(d), None, 'Same counties across the land cover models')
    return m
A = ['forest', 'woodwet', 'marsh', 'water']; B = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']
m0 = report('Land cover: forest only', d, d.bfro, ['forest'])
mA = report('Land cover: forest, wetlands and water', d, d.bfro, A)
mB = report('Land cover: forest by type, wetlands and water', d, d.bfro, B)
report('check, no state terms: forest by type, wetlands and water', d, d.bfro, B, fe=False, keep=False)
four = d[d.state_abbr.isin(['TX', 'OK', 'AR', 'LA'])]
report('Land cover: NAWAC, four states', four, four.nawac, B)
report('check: BFRO in the same four states', four, four.bfro, B, keep=False)
d['exp'] = mB.predict(design(d, B))
print('\ncounties around Remer: reports, expected from the forest-type model, then shares in %')
for fp, nm in [('27137', 'St. Louis'), ('27061', 'Itasca'), ('27007', 'Beltrami'), ('27021', 'Cass'), ('27001', 'Aitkin'), ('27035', 'Crow Wing'), ('27057', 'Hubbard')]:
    r = d.loc[fp]; print('  %-10s %2d vs %.1f | decid %.0f, everg %.0f, mixed %.0f, woody wetland %.0f, marsh %.0f, water %.0f' % (nm, r.bfro, r.exp, r.decid, r.everg, r.mixed, r.woodwet, r.marsh, r.water))
    add('Land cover: counties around Remer', nm + ' County', r.bfro, r.exp, r.population_2020, None, 'BFRO reports observed; expected from the forest-type model with state terms; deciduous %.0f%%, evergreen %.0f%%, mixed %.0f%%, woody wetlands %.0f%%, open marsh %.0f%%, open water %.0f%%' % (r.decid, r.everg, r.mixed, r.woodwet, r.marsh, r.water))
meta = [{'label': 'Land cover', 'value': 'County shares of 2021 National Land Cover Database classes from the IPUMS NHGIS land cover summaries, version 19.0 (2020 counties); forest is classes 41, 42 and 43; the source table is not redistributed here'},
        {'label': 'landcover_model.py', 'value': open(sys.argv[0]).read()}]
json.dump({'rows': rows, 'meta': meta}, open(out_path, 'w'), indent=1)
''')
sp = os.path.join(cache, 'landcover_model.py'); open(sp, 'w').write(script)
r = subprocess.run([sys.executable, sp, cache, 'landcover_model.json'], capture_output=True, text=True)
print(r.stdout[-6000:]); print(r.stderr[-2500:])

