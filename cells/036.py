# Compute and print the numbers the three paper figures will show
# status: succeeded | started: 2026-12-31T03:27:18.013Z

import os, json, re, gzip, warnings, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, maximum_filter, minimum_filter
import statsmodels.api as sm
warnings.filterwarnings('ignore')
cache = os.path.join(os.environ.get('CS_WORKDIR', '/home/claude'), '.cache'); T = '/home/claude/terrain_data/'
# --- state ratios from the county model with forest inventory share and no state terms (as in section 4.1)
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c['fips'] = c.fips.str.zfill(5); c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])].set_index('fips')
t = pd.read_csv(cache + '/county_model_table.csv', dtype={'fips': str}).set_index('fips'); c['bfro'] = t.bfro
f = pd.read_csv('/home/claude/county_data/forest/forest_merged.csv', dtype={'state_cnty_fips': str}).set_index('state_cnty_fips'); f = f[(f.foresland_acres > 0) & (f.sampledlandwater_acres > 0)]
c['forest'] = (100 * f.foresland_acres / f.sampledlandwater_acres).clip(upper=100)
def xyz(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat); return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
lats = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lats.gz')); lons = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lons.gz')); topo = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20data.gz'))
relief = maximum_filter(topo, 3) - minimum_filter(topo, 3); l = np.where(c.longitude.values < lons[0], c.longitude.values + 360, c.longitude.values)
c['relief_ft'] = map_coordinates(relief, [(c.latitude.values - lats[0]) / (lats[1] - lats[0]), (l - lons[0]) / (lons[1] - lons[0])], order=1, mode='nearest') * 3.28084
pp = json.load(open(T + 'ne/geojson/ne_10m_populated_places_simple.geojson'))['features']; cp = np.array([x['geometry']['coordinates'][:2] for x in pp if (x['properties'].get('pop_max') or 0) >= 50000])
c['city_mi'] = 3958.8 * 2 * np.arcsin(np.clip(cKDTree(xyz(cp[:, 0], cp[:, 1])).query(xyz(c.longitude.values, c.latitude.values))[0] / 2, 0, 1))
c['water_pct'] = 100 * c.water_area_sqmi / (c.water_area_sqmi + c.land_area_sqmi)
d = c[c.forest.notna() & c.bfro.notna()].copy(); z = lambda s: (s - s.mean()) / s.std()
X = sm.add_constant(pd.DataFrame({'pop': z(np.log(d.population_2020.clip(lower=1))), 'land': z(np.log(d.land_area_sqmi)), 'water': z(np.log1p(d.water_pct)), 'relief': z(np.log1p(d.relief_ft)), 'city': z(np.log1p(d.city_mi)), 'forest': z(d.forest)}))
p0 = sm.Poisson(d.bfro, X).fit(disp=0); m = sm.NegativeBinomial(d.bfro, X).fit(start_params=np.r_[p0.params.values, 0.5], method='bfgs', maxiter=2000, disp=0)
d['exp'] = m.predict(X); s = d.groupby('state_abbr').agg(obs=('bfro', 'sum'), exp=('exp', 'sum'), counties=('bfro', 'size')).reset_index(); s['ratio'] = s.obs / s.exp
print('counties', len(d), 'states', len(s), 'reports', int(d.bfro.sum()))
print('check against section 4.1 (WA 4.14, IL 3.45, OH 3.36, FL 2.00, MI 1.11, WI 0.79, MN 0.55, VT 0.15, ME 0.12):')
print(s.set_index('state_abbr').loc[['WA', 'IL', 'OH', 'FL', 'MI', 'WI', 'MN', 'VT', 'ME'], ['obs', 'exp', 'ratio']].round(2).T.to_string())
print('ratio range %.2f to %.2f; states above 2: %s; below 0.5: %s' % (s.ratio.min(), s.ratio.max(), ', '.join(s[s.ratio > 2].sort_values('ratio', ascending=False).state_abbr), ', '.join(s[s.ratio < 0.5].sort_values('ratio').state_abbr)))
s.to_csv(cache + '/fig_state_ratios.csv', index=False)
# --- land cover effects
lc = pd.DataFrame(json.load(open('/home/claude/results/landcover_model.json'))['rows'])
k = lc[lc.group.isin(['Land cover: forest by type, wetlands and water', 'Land cover: NAWAC, four states']) & lc.label.str.contains('share')].copy()
ci = k.reading.str.extract(r'95% interval ([\d.]+) to ([\d.]+)').astype(float); k['lo'] = ci[0].values; k['hi'] = ci[1].values
k['who'] = np.where(k.group.str.contains('NAWAC'), 'NAWAC', 'BFRO'); k[['who', 'label', 'value', 'lo', 'hi', 'n', 'p']].to_csv(cache + '/fig_landcover.csv', index=False)
print(k[['who', 'label', 'value', 'lo', 'hi', 'n']].to_string(index=False))
# --- agreement across eras
fo = pd.DataFrame(json.load(open('/home/claude/results/followup_tests.json'))['rows']); e = fo[fo.group.str.startswith('Agreement')].copy()
e['adj'] = e.reading.str.extract(r'model expectation ([\d.]+)').astype(float); e[['label', 'value', 'adj', 'n']].to_csv(cache + '/fig_eras.csv', index=False)
print(e[['label', 'value', 'adj', 'n']].to_string(index=False))

