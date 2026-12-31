# Add forest share to the county model for the counties that have it and see what changes
# status: succeeded | started: 2026-12-31T02:12:43.320Z

import os, subprocess, sys
wd_ = os.environ.get('CS_WORKDIR', '.'); sp = os.path.join(wd_, '.cache', 'county_forest.py')
open(sp, 'w').write(r'''
import json, sys, gzip, numpy as np, pandas as pd, scipy.stats as st
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, maximum_filter, minimum_filter
import statsmodels.api as sm
T = '/home/claude/terrain_data/'; CACHE = sys.argv[2]
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])].set_index('fips')
t = pd.read_csv(CACHE + '/county_model_table.csv', dtype={'fips': str}).set_index('fips'); c['bfro'] = t.bfro; c['nawac'] = t.nawac
f = pd.read_csv('/home/claude/county_data/forest/fia2019_all.csv', dtype={'state_cnty_fips': str}).set_index('state_cnty_fips')
f = f[(f.foresland_acres > 0) & (f.sampledlandwater_acres > 0)]; c['forest'] = (100 * f.foresland_acres / f.sampledlandwater_acres).clip(upper=100)
def xyz(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat); return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
lats = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lats.gz')); lons = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lons.gz')); topo = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20data.gz'))
relief = maximum_filter(topo, 3) - minimum_filter(topo, 3)
l = np.where(c.longitude.values < lons[0], c.longitude.values + 360, c.longitude.values)
c['relief_ft'] = map_coordinates(relief, [(c.latitude.values - lats[0]) / (lats[1] - lats[0]), (l - lons[0]) / (lons[1] - lons[0])], order=1, mode='nearest') * 3.28084
pp = json.load(open(T + 'ne/geojson/ne_10m_populated_places_simple.geojson'))['features']
cp = np.array([x['geometry']['coordinates'][:2] for x in pp if (x['properties'].get('pop_max') or 0) >= 50000])
c['city_mi'] = 3958.8 * 2 * np.arcsin(np.clip(cKDTree(xyz(cp[:, 0], cp[:, 1])).query(xyz(c.longitude.values, c.latitude.values))[0] / 2, 0, 1))
c['water_pct'] = 100 * c.water_area_sqmi / (c.water_area_sqmi + c.land_area_sqmi)
d = c[c.forest.notna()].copy(); z = lambda s: (s - s.mean()) / s.std()
X0 = pd.DataFrame({'Population (log)': z(np.log(d.population_2020.clip(lower=1))), 'Land area (log)': z(np.log(d.land_area_sqmi)), 'Water share of area (log)': z(np.log1p(d.water_pct)),
                   'Local relief (log)': z(np.log1p(d.relief_ft)), 'Miles to a city of 50,000+ (log)': z(np.log1p(d.city_mi))})
FE = pd.get_dummies(d.state_abbr, drop_first=True, dtype=float); FO = pd.DataFrame({'Forest share of county': z(d.forest)})
def fit(y, X):
    X = sm.add_constant(X.loc[:, X.std() > 0]); return sm.NegativeBinomial(y, X).fit(disp=0, maxiter=500, method='bfgs'), X
ma, Xa = fit(d.bfro, pd.concat([X0, FE], axis=1)); mb, Xb = fit(d.bfro, pd.concat([X0, FO, FE], axis=1)); mc, Xc = fit(d.bfro, pd.concat([X0, FO], axis=1))
print('counties with forest data', len(d), 'in', d.state_abbr.nunique(), 'states; reports', int(d.bfro.sum()), '| forest SD %.1f points' % d.forest.std())
print('AIC without forest %.1f, with forest %.1f | converged' % (ma.aic, mb.aic), ma.mle_retvals['converged'], mb.mle_retvals['converged'], mc.mle_retvals['converged'])
rows = []
def add(group, label, value, expected, n, p, reading):
    rows.append(dict(id='cf-%03d' % (len(rows) + 1), group=group, label=label, value=None if value is None else round(float(value), 3), expected=None if expected is None else round(float(expected), 3),
                     n=None if n is None else int(n), p=None if p is None else float(p), reading=reading))
for name in list(X0.columns) + ['Forest share of county']:
    ci = np.exp(mb.conf_int().loc[name]); print('  %-34s rate ratio %.2f (%.2f to %.2f) p %.2g' % (name, np.exp(mb.params[name]), ci[0], ci[1], mb.pvalues[name]))
    add('With forest cover: what predicts report counts', name, np.exp(mb.params[name]), 1, len(d), mb.pvalues[name], 'Reports multiply by this for one standard deviation more of the factor, state held fixed; 95%% interval %.2f to %.2f; counties in the %d states with forest data' % (ci[0], ci[1], d.state_abbr.nunique()))
add('With forest cover: fit', 'Model fit (AIC, lower is better)', mb.aic, ma.aic, len(d), None, 'Value is with forest, expected column is without forest, same counties')
d['exp_a'] = ma.predict(Xa); d['exp_b'] = mb.predict(Xb); d['exp_c'] = mc.predict(Xc)
print('rank correlation observed vs expected: without forest %.3f, with %.3f' % (st.spearmanr(d.bfro, d.exp_a)[0], st.spearmanr(d.bfro, d.exp_b)[0]))
sg = d.groupby('state').agg(obs=('bfro', 'sum'), exp=('exp_c', 'sum'), n=('bfro', 'size')); sg['ratio'] = sg.obs / sg.exp; print(sg.sort_values('ratio').round(2).to_string())
for s in ['Washington', 'Ohio', 'Minnesota', 'Wisconsin', 'Michigan', 'Maine']:
    if s in sg.index: add('With forest cover: states against people, land and forest', s, sg.loc[s, 'obs'], sg.loc[s, 'exp'], sg.loc[s, 'n'], None, 'Reports observed; expected from the model with forest and no state terms; n is counties with forest data; ratio %.2f' % sg.loc[s, 'ratio'])
mn = d[(d.state_abbr == 'MN') & d.county.isin(['Cass County', 'Itasca County', 'Aitkin County', 'Crow Wing County', 'St. Louis County', 'Beltrami County', 'Hubbard County'])]
print(mn[['county', 'forest', 'bfro', 'exp_c', 'exp_b']].round(2).to_string())
for fp, r in mn.iterrows():
    add('With forest cover: counties around Remer', r.county, r.bfro, r.exp_c, r.population_2020, None, 'BFRO reports observed; expected from people, land and forest; %.0f%% forest; expected with state terms as well %.1f' % (r.forest, r.exp_b))
a = mb.params['alpha']; r_ = 1 / a; d['pv'] = st.nbinom.sf(d.bfro - 1, r_, r_ / (r_ + d.exp_b)); o = np.argsort(d.pv.values); q = np.empty(len(d)); q[o] = np.minimum.accumulate((d.pv.values[o] * len(d) / (np.arange(len(d)) + 1))[::-1])[::-1]; d['q'] = np.minimum(q, 1)
print('smallest q', round(d.q.min(), 3)); print(d.sort_values('pv')[['county', 'state_abbr', 'forest', 'bfro', 'exp_b', 'q']].head(8).round(3).to_string())
mnall = d[d.state_abbr == 'MN'].sort_values('pv')[['county', 'forest', 'bfro', 'exp_b', 'pv']].head(6).round(3); print(mnall.to_string())
sub = d.state_abbr.isin(['TX', 'AR']); print('East Texas and Arkansas counties with forest data:', int(sub.sum()), d[sub].state_abbr.value_counts().to_dict())
def resid(y, X):
    m, XX = fit(y, X); mu = m.predict(XX); return (y - mu) / np.sqrt(mu * (1 + m.params['alpha'] * mu))
XS = pd.concat([X0[sub], FO[sub], pd.get_dummies(d.state_abbr[sub], drop_first=True, dtype=float)], axis=1)
raw = st.spearmanr(d.bfro[sub], d.nawac[sub]); adj = st.spearmanr(resid(d.bfro[sub], XS), resid(d.nawac[sub], XS)); print('agreement raw rho %.3f p %.2g | after people, land, forest, state rho %.3f p %.2g' % (raw[0], raw[1], adj[0], adj[1]))
add('With forest cover: BFRO and NAWAC agreement', 'Raw county counts, Arkansas and forested Texas', raw[0], 0, int(sub.sum()), raw[1], 'Rank correlation across the Arkansas and Texas counties that have forest data')
add('With forest cover: BFRO and NAWAC agreement', 'After removing people, land, forest and state', adj[0], 0, int(sub.sum()), adj[1], 'Rank correlation of what each collection has left over once the same model, with forest, is fitted to it')
old = json.load(open('/home/claude/results/county_model.json')); old['rows'] = [r for r in old['rows'] if not r['id'].startswith('cf-')] + rows
old['meta'] = [m for m in old['meta'] if m['label'] not in ('county_forest.py', 'Forest data')] + [{'label': 'county_forest.py', 'value': open(__file__).read()},
    {'label': 'Forest data', 'value': 'Forest Service FIA Landcover County Estimates 2019 (forest land acres over sampled land and water acres), supplied by the user from the agency API on 2026-12-30; %d of 3,109 counties in the 48 states have values, in %d states' % (len(d), d.state_abbr.nunique())}]
json.dump(old, open(sys.argv[1], 'w'), allow_nan=False); print('rows now', len(old['rows']))
''')
r = subprocess.run([sys.executable, sp, 'county_model.json', os.path.join(wd_, '.cache')], capture_output=True, text=True); print(r.stdout[-6500:], r.stderr[-2500:])

