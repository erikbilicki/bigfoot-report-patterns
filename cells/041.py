# Build the top-25 county table and an inventory of every test with a correction across all of them
# status: succeeded | started: 2026-12-31T03:40:06.557Z

import os, json, gzip, warnings, numpy as np, pandas as pd, scipy.stats as st
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, maximum_filter, minimum_filter
import statsmodels.api as sm
warnings.filterwarnings('ignore')
cache = os.path.join(os.environ.get('CS_WORKDIR', '/home/claude'), '.cache'); T = '/home/claude/terrain_data/'
# ---------- county expectations from the land cover model, without and with state terms
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c['fips'] = c.fips.str.zfill(5); c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])].set_index('fips')
t = pd.read_csv(cache + '/county_model_table.csv', dtype={'fips': str}).set_index('fips'); c['bfro'] = t.bfro
lc = pd.read_csv(cache + '/nhgis-landcover/nhgis_county2020_tl2020_nlcd.csv', dtype={'GEOID': str}); lc['fips'] = lc.GEOID.str.zfill(5); lc = lc.set_index('fips'); P = lambda k: 100 * lc['PROP_%d_2021' % k]
c['water'] = P(11); c['decid'] = P(41); c['everg'] = P(42); c['mixed'] = P(43); c['woodwet'] = P(90); c['marsh'] = P(95)
def xyz(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat); return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
lats = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lats.gz')); lons = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lons.gz')); topo = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20data.gz'))
relief = maximum_filter(topo, 3) - minimum_filter(topo, 3); l = np.where(c.longitude.values < lons[0], c.longitude.values + 360, c.longitude.values)
c['relief_ft'] = map_coordinates(relief, [(c.latitude.values - lats[0]) / (lats[1] - lats[0]), (l - lons[0]) / (lons[1] - lons[0])], order=1, mode='nearest') * 3.28084
pp = json.load(open(T + 'ne/geojson/ne_10m_populated_places_simple.geojson'))['features']; cp = np.array([x['geometry']['coordinates'][:2] for x in pp if (x['properties'].get('pop_max') or 0) >= 50000])
c['city_mi'] = 3958.8 * 2 * np.arcsin(np.clip(cKDTree(xyz(cp[:, 0], cp[:, 1])).query(xyz(c.longitude.values, c.latitude.values))[0] / 2, 0, 1))
d = c[c.decid.notna() & c.bfro.notna()].copy(); z = lambda s: (s - s.mean()) / s.std(); B = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']
def design(fe):
    X = pd.DataFrame({'pop': z(np.log(d.population_2020.clip(lower=1))), 'land': z(np.log(d.land_area_sqmi)), 'relief': z(np.log1p(d.relief_ft)), 'city': z(np.log1p(d.city_mi))})
    for v in B: X[v] = z(np.sqrt(d[v]))
    if fe: X = pd.concat([X, pd.get_dummies(d.state_abbr, drop_first=True, dtype=float)], axis=1)
    return sm.add_constant(X.loc[:, X.std() > 0])
def fit(X):
    p0 = sm.Poisson(d.bfro, X).fit(disp=0, maxiter=200); return sm.NegativeBinomial(d.bfro, X).fit(start_params=np.r_[p0.params.values, 0.5], method='bfgs', maxiter=2000, disp=0)
Xn, Xs = design(False), design(True); mn, ms = fit(Xn), fit(Xs); d['exp_nat'] = mn.predict(Xn); d['exp_state'] = ms.predict(Xs)
a = ms.params['alpha']; r = 1 / a; d['p_tail'] = st.nbinom.sf(d.bfro - 1, r, r / (r + d.exp_state))
def bh(p):
    p = np.asarray(p, float); o = np.argsort(p); q = p[o] * len(p) / np.arange(1, len(p) + 1); q = np.minimum.accumulate(q[::-1])[::-1]; out = np.empty(len(p)); out[o] = np.minimum(q, 1); return out
d['q'] = bh(d.p_tail); print('counties', len(d), '| reports', int(d.bfro.sum()), '| counties with q < 0.10:', int((d.q < 0.10).sum()), '| smallest q %.3f' % d.q.min())
top = d.sort_values(['bfro', 'exp_nat'], ascending=[False, True]).head(25).copy(); top['ratio'] = top.bfro / top.exp_nat
print('25th county has', int(top.bfro.iloc[-1]), 'reports; counties tied at that count:', int((d.bfro == top.bfro.iloc[-1]).sum()))
print('top 25 hold', int(top.bfro.sum()), 'reports, %.1f%% of all; states:' % (100 * top.bfro.sum() / d.bfro.sum()), top.state_abbr.value_counts().to_dict())
out = top[['county', 'state_abbr', 'bfro', 'exp_nat', 'ratio', 'exp_state', 'q']].round({'exp_nat': 1, 'ratio': 1, 'exp_state': 1, 'q': 2}); print(out.to_string(index=False))
out.to_csv(cache + '/top25_counties.csv', index=False)
# ---------- every test with a p-value, one correction across all
fam = {'calendar_tests': 'Calendar, moon, weather, deer season', 'pattern_tests': 'Movement, drift, persistence, agreement', 'habitat_tests': 'Report locations against random points', 'county_model': 'County model (inventory forest)',
       'water_tests': 'Rivers against lakes', 'landcover_model': 'Land cover model', 'followup_tests': 'Agreement across eras, bears'}
rows = []
for f, name in fam.items():
    for x in json.load(open('/home/claude/results/%s.json' % f))['rows']:
        if x.get('p') is None or 'furthest above' in x['group'] or 'Remer' in x['group']: continue
        rows.append(dict(family=name, test=x['group'], item=x['label'], value=x['value'], n=x['n'], p=float(x['p'])))
A = pd.DataFrame(rows); A['q_all'] = bh(A.p); A['nominal'] = A.p < 0.05; A['survives'] = A.q_all < 0.05
print('\ntests with a p-value:', len(A), '| p < 0.05:', int(A.nominal.sum()), '| still below 0.05 after correction across all:', int(A.survives.sum()), '| expected by chance at 0.05: %.1f' % (0.05 * len(A)))
print(A.groupby('family', sort=False).agg(tests=('p', 'size'), nominal=('nominal', 'sum'), survive=('survives', 'sum')).to_string())
lost = A[A.nominal & ~A.survives]; print('\nbelow 0.05 before correction, not after:'); print(lost[['test', 'item', 'value', 'p', 'q_all']].round({'p': 4, 'q_all': 3}).to_string(index=False))
print('\nlargest p that survives: %.4f' % A[A.survives].p.max())
A.round({'q_all': 4}).to_csv('all_tests_with_correction.csv', index=False)

