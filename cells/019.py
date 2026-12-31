# Fit a county model of report counts on population, area, water, terrain and distance to cities, then check what survives
# status: succeeded | started: 2026-12-31T01:33:37.209Z

import os, subprocess, sys
wd_ = os.environ.get('CS_WORKDIR', '.'); os.makedirs(os.path.join(wd_, '.cache'), exist_ok=True)
sp = os.path.join(wd_, '.cache', 'county_model.py')
open(sp, 'w').write(r'''
import json, re, sys, gzip, numpy as np, pandas as pd, scipy.stats as st
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, maximum_filter, minimum_filter
from matplotlib.path import Path
import statsmodels.api as sm
T = '/home/claude/terrain_data/'
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str, 'state_fips': str})
c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])].set_index('fips')
# county polygons, for placing each report in a county
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    ps = [f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']
    for p in ps:
        r = np.asarray(p[0]); polys.append((f['id'], Path(r), r.min(0), r.max(0)))
lo = np.array([p[2] for p in polys]); hi = np.array([p[3] for p in polys])
def county_of(lon, lat):
    out = []
    for x, y in zip(lon, lat):
        idx = np.where((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y))[0]
        out.append(next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None))
    return out
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021)].copy(); b['fips'] = county_of(b.lon.values, b.lat.values)
nw = pd.DataFrame(json.load(open('/home/claude/results/nawac_history.json'))['rows']); nw['fips'] = county_of(nw.lon.astype(float).values, nw.lat.astype(float).values)
print('BFRO placed in a county:', b.fips.notna().sum(), 'of', len(b), '| in the 48 states table:', b.fips.isin(c.index).sum(), '| NAWAC placed:', nw.fips.isin(c.index).sum(), 'of', len(nw))
c['bfro'] = b.groupby('fips').size().reindex(c.index).fillna(0).astype(int); c['nawac'] = nw.groupby('fips').size().reindex(c.index).fillna(0).astype(int)
# covariates
def xyz(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat); return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
lats = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lats.gz')); lons = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lons.gz')); topo = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20data.gz'))
relief = maximum_filter(topo, 3) - minimum_filter(topo, 3)
def grid(a, lon, lat):
    l = np.where(lon < lons[0], lon + 360, lon); return map_coordinates(a, [(lat - lats[0]) / (lats[1] - lats[0]), (l - lons[0]) / (lons[1] - lons[0])], order=1, mode='nearest')
pp = json.load(open(T + 'ne/geojson/ne_10m_populated_places_simple.geojson'))['features']
cp = np.array([f['geometry']['coordinates'][:2] for f in pp if (f['properties'].get('pop_max') or 0) >= 50000])
c['city_mi'] = 3958.8 * 2 * np.arcsin(np.clip(cKDTree(xyz(cp[:, 0], cp[:, 1])).query(xyz(c.longitude.values, c.latitude.values))[0] / 2, 0, 1))
c['relief_ft'] = grid(relief, c.longitude.values, c.latitude.values) * 3.28084
c['water_pct'] = 100 * c.water_area_sqmi / (c.water_area_sqmi + c.land_area_sqmi)
z = lambda s: (s - s.mean()) / s.std()
X0 = pd.DataFrame({'Population (log)': z(np.log(c.population_2020.clip(lower=1))), 'Land area (log)': z(np.log(c.land_area_sqmi)), 'Water share of area (log)': z(np.log1p(c.water_pct)),
                   'Local relief (log)': z(np.log1p(c.relief_ft)), 'Miles to a city of 50,000+ (log)': z(np.log1p(c.city_mi))})
FE = pd.get_dummies(c.state_abbr, drop_first=True, dtype=float)
def fit(y, X, sub=None):
    if sub is not None: y, X = y[sub], X[sub]
    X = sm.add_constant(X.loc[:, X.std() > 0]); m = sm.NegativeBinomial(y, X).fit(disp=0, maxiter=500, method='bfgs'); return m, X
rows = []
def add(group, label, value, expected, n, p, reading):
    rows.append(dict(id='cm-%03d' % (len(rows) + 1), group=group, label=label, value=None if value is None else round(float(value), 3), expected=None if expected is None else round(float(expected), 3),
                     n=None if n is None else int(n), p=None if p is None else float(p), reading=reading))
m1, X1 = fit(c.bfro, X0); m2, X2 = fit(c.bfro, pd.concat([X0, FE], axis=1))
print('counties', len(c), 'reports', c.bfro.sum(), '| converged', m1.mle_retvals['converged'], m2.mle_retvals['converged'], '| AIC', round(m1.aic, 1), round(m2.aic, 1), '| null AIC', round(sm.NegativeBinomial(c.bfro, np.ones(len(c))).fit(disp=0).aic, 1))
for name in X0.columns:
    for tag, m in (('no state terms', m1), ('with state terms', m2)):
        ci = np.exp(m.conf_int().loc[name]); print('  %-34s %-16s rate ratio %.2f (%.2f to %.2f) p %.2g' % (name, tag, np.exp(m.params[name]), ci[0], ci[1], m.pvalues[name]))
    ci = np.exp(m2.conf_int().loc[name])
    add('County model: what predicts report counts', name, np.exp(m2.params[name]), 1, len(c), m2.pvalues[name],
        'Reports multiply by this for one standard deviation more of the factor, state held fixed; 95%% interval %.2f to %.2f; without state terms %.2f' % (ci[0], ci[1], np.exp(m1.params[name])))
c['exp1'] = m1.predict(X1); c['exp2'] = m2.predict(X2); a2 = m2.params['alpha']
# how much do people and land explain?
print('rank correlation observed vs expected: no state terms %.3f, with %.3f' % (st.spearmanr(c.bfro, c.exp1)[0], st.spearmanr(c.bfro, c.exp2)[0]))
add('County model: fit', 'Observed against expected, rank correlation', st.spearmanr(c.bfro, c.exp2)[0], None, len(c), None, 'How closely population, land, water, relief, city distance and state track county report counts; without state terms %.2f' % st.spearmanr(c.bfro, c.exp1)[0])
# states against the people-and-land model (no state terms)
sg = c.groupby('state').agg(obs=('bfro', 'sum'), exp=('exp1', 'sum')); sg['ratio'] = sg.obs / sg.exp
print(sg.sort_values('ratio', ascending=False).round(2).head(8)); print(sg.loc[['Minnesota', 'Wisconsin', 'Michigan', 'Texas', 'California', 'Maine']].round(2))
for s in ['Washington', 'Minnesota', 'Wisconsin', 'Michigan']:
    add('County model: states against people and land', s, sg.loc[s, 'obs'], sg.loc[s, 'exp1' if 'exp1' in sg else 'exp'], None, None, 'Reports observed; expected from the model without state terms; ratio %.2f' % sg.loc[s, 'ratio'])
# counties above expectation (with state terms)
r_ = 1 / a2; pr = r_ / (r_ + c.exp2); c['pv'] = st.nbinom.sf(c.bfro - 1, r_, pr)
o = np.argsort(c.pv.values); q = np.empty(len(c)); q[o] = np.minimum.accumulate((c.pv.values[o] * len(c) / (np.arange(len(c)) + 1))[::-1])[::-1]; c['q'] = np.minimum(q, 1)
top = c[c.q < 0.10].sort_values('pv'); print('counties above expectation at q < 0.10:', len(top)); print(top[['county', 'state_abbr', 'bfro', 'exp2', 'q']].head(15).round(3).to_string())
for f, r in top.head(12).iterrows():
    add('County model: counties above expectation', '%s, %s' % (r.county, r.state_abbr), r.bfro, r.exp2, r.population_2020, r.q, 'Reports observed; expected from the model with state terms; n is 2020 population; p column is the false-discovery q')
add('County model: counties above expectation', 'Counties flagged at q < 0.10', len(top), None, len(c), None, 'Out of all counties in the 48 states')
# Minnesota near Remer
mnc = c[(c.state_abbr == 'MN') & c.county.isin(['Cass County', 'Itasca County', 'Aitkin County', 'Crow Wing County', 'St. Louis County', 'Beltrami County', 'Hubbard County'])]
print(mnc[['county', 'bfro', 'nawac', 'exp1', 'exp2', 'population_2020']].round(2).to_string())
for f, r in mnc.iterrows():
    add('County model: counties around Remer', r.county, r.bfro, r.exp2, r.population_2020, None, 'BFRO reports observed; expected with state terms; expected from people and land alone %.1f; n is 2020 population' % r.exp1)
# does BFRO-NAWAC agreement survive adjustment? (TX, OK, AR, LA)
sub = c.state_abbr.isin(['TX', 'OK', 'AR', 'LA']).values; XS = pd.concat([X0, pd.get_dummies(c.state_abbr[sub], drop_first=True, dtype=float).reindex(c.index).fillna(0)], axis=1)
mb, Xb = fit(c.bfro, XS, sub); mn_, Xn = fit(c.nawac, XS, sub)
rb = (c.bfro[sub] - mb.predict(Xb)) / np.sqrt(mb.predict(Xb) * (1 + mb.params['alpha'] * mb.predict(Xb))); rn = (c.nawac[sub] - mn_.predict(Xn)) / np.sqrt(mn_.predict(Xn) * (1 + mn_.params['alpha'] * mn_.predict(Xn)))
raw = st.spearmanr(c.bfro[sub], c.nawac[sub]); adj = st.spearmanr(rb, rn)
print('four states: counties', sub.sum(), 'raw rho %.3f p %.2g | after adjustment rho %.3f p %.2g' % (raw[0], raw[1], adj[0], adj[1]))
add('County model: BFRO and NAWAC agreement', 'Raw county counts', raw[0], 0, sub.sum(), raw[1], 'Rank correlation across counties in Texas, Oklahoma, Arkansas and Louisiana')
add('County model: BFRO and NAWAC agreement', 'After removing people, land and state', adj[0], 0, sub.sum(), adj[1], 'Rank correlation of what each collection has left over once the same model is fitted to it')
ex = c[sub].assign(rb=rb, rn=rn); ex = ex[(ex.rb > 1) & (ex.rn > 1)].sort_values('rn', ascending=False); print(ex[['county', 'state_abbr', 'bfro', 'nawac', 'population_2020']].head(10).to_string())
for f, r in ex.head(6).iterrows():
    add('County model: BFRO and NAWAC agreement', 'High in both after adjustment: %s, %s' % (r.county, r.state_abbr), r.nawac, r.bfro, r.population_2020, None, 'Value is NAWAC reports, expected column holds BFRO reports, n is 2020 population')
meta = [{'label': 'county_model.py', 'value': open(__file__).read()},
        {'label': 'Inputs', 'value': 'County population (2020), land and water area from the datahub us-counties table; BFRO reports 1970 to 2021 and NAWAC reports through 2020 placed in counties by position; coarse relief and distance to cities as in the habitat tests. Forest cover is not in the model.'}]
json.dump({'rows': rows, 'meta': meta}, open(sys.argv[1], 'w'), allow_nan=False)
c[['state_abbr', 'county', 'population_2020', 'bfro', 'nawac', 'exp1', 'exp2', 'q']].round(3).to_csv(sys.argv[2] + '/county_model_table.csv')
''')
r = subprocess.run([sys.executable, sp, 'county_model.json', os.path.join(wd_, '.cache')], capture_output=True, text=True); print(r.stdout[-7000:], r.stderr[-3000:])

