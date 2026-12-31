# Preview: do reports the paper never used follow its strongest patterns?
# status: succeeded | started: 2026-12-31T03:53:20.603Z

import os, json, gzip, warnings, numpy as np, pandas as pd, scipy.stats as st
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, maximum_filter, minimum_filter
from matplotlib.path import Path
import statsmodels.api as sm
warnings.filterwarnings('ignore')
cache = os.path.join(os.environ.get('CS_WORKDIR', '/home/claude'), '.cache'); T = '/home/claude/terrain_data/'
new = pd.read_csv('/home/claude/bfro_new/soder/bfro_reports_geocoded.csv'); old = pd.read_csv('/home/claude/bfro_data/bfro_reports_geocoded.csv')
x = new[~new.number.isin(set(old.number)) & new.latitude.notna()].copy(); x['dt'] = pd.to_datetime(x.date, errors='coerce'); x = x[x.dt.notna()]
o = old[old.latitude.notna()].copy(); o['dt'] = pd.to_datetime(o.date, errors='coerce'); o = o[(o.dt.dt.year >= 1970) & (o.dt.dt.year <= 2021)]
print('unused reports with coordinates and a date:', len(x), '| dated 2022 or later:', int((x.dt.dt.year >= 2022).sum()), '| paper reports:', len(o))
rows = []
def add(label, value, expected, n, p, reading):
    rows.append(dict(id='pre-%02d' % (len(rows) + 1), group='Preview on reports the paper never used', label=label, value=round(float(value), 3), expected=None if expected is None else round(float(expected), 3), n=int(n), p=None if p is None else float(p), reading=reading))
# calendar
for name, hit_new, hit_old, chance in [('Saturday', x.dt.dt.dayofweek == 5, o.dt.dt.dayofweek == 5, 1 / 7), ('October', x.dt.dt.month == 10, o.dt.dt.month == 10, 31 / 365.25)]:
    k, n = int(hit_new.sum()), len(x); b = st.binomtest(k, n, chance, alternative='greater'); ci = st.binomtest(k, n).proportion_ci()
    print('%s: new %d of %d = %.1f%% (95%% interval %.0f to %.0f%%) | paper %.1f%% | chance %.1f%% | p vs chance %.3f' % (name, k, n, 100 * k / n, 100 * ci.low, 100 * ci.high, 100 * hit_old.mean(), 100 * chance, b.pvalue))
    add('%s share of reports, %%' % name, 100 * k / n, 100 * hit_old.mean(), n, b.pvalue, 'Expected column is the share in the paper\'s reports; chance is %.1f%%; p is one-sided against chance; 95%% interval %.0f to %.0f%%' % (100 * chance, 100 * ci.low, 100 * ci.high))
# counties and the land cover model fitted on the paper's reports only
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c['fips'] = c.fips.str.zfill(5); c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])].set_index('fips')
t = pd.read_csv(cache + '/county_model_table.csv', dtype={'fips': str}).set_index('fips'); c['bfro'] = t.bfro
lc = pd.read_csv(cache + '/nhgis-landcover/nhgis_county2020_tl2020_nlcd.csv', dtype={'GEOID': str}); lc['fips'] = lc.GEOID.str.zfill(5); lc = lc.set_index('fips'); P = lambda k: 100 * lc['PROP_%d_2021' % k]
c['water'] = P(11); c['decid'] = P(41); c['everg'] = P(42); c['mixed'] = P(43); c['woodwet'] = P(90); c['marsh'] = P(95); c['forest'] = c.decid + c.everg + c.mixed
def xyz(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat); return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
lats = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lats.gz')); lons = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lons.gz')); topo = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20data.gz'))
relief = maximum_filter(topo, 3) - minimum_filter(topo, 3); l = np.where(c.longitude.values < lons[0], c.longitude.values + 360, c.longitude.values)
c['relief_ft'] = map_coordinates(relief, [(c.latitude.values - lats[0]) / (lats[1] - lats[0]), (l - lons[0]) / (lons[1] - lons[0])], order=1, mode='nearest') * 3.28084
pp = json.load(open(T + 'ne/geojson/ne_10m_populated_places_simple.geojson'))['features']; cp = np.array([q['geometry']['coordinates'][:2] for q in pp if (q['properties'].get('pop_max') or 0) >= 50000])
c['city_mi'] = 3958.8 * 2 * np.arcsin(np.clip(cKDTree(xyz(cp[:, 0], cp[:, 1])).query(xyz(c.longitude.values, c.latitude.values))[0] / 2, 0, 1))
d = c[c.decid.notna() & c.bfro.notna()].copy(); z = lambda s: (s - s.mean()) / s.std()
X = pd.DataFrame({'pop': z(np.log(d.population_2020.clip(lower=1))), 'land': z(np.log(d.land_area_sqmi)), 'relief': z(np.log1p(d.relief_ft)), 'city': z(np.log1p(d.city_mi))})
for v in ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']: X[v] = z(np.sqrt(d[v]))
X = sm.add_constant(X); p0 = sm.Poisson(d.bfro, X).fit(disp=0); m = sm.NegativeBinomial(d.bfro, X).fit(start_params=np.r_[p0.params.values, 0.5], method='bfgs', maxiter=2000, disp=0); d['exp'] = m.predict(X)
Xp = sm.add_constant(pd.DataFrame({'pop': z(np.log(d.population_2020.clip(lower=1))), 'land': z(np.log(d.land_area_sqmi))})); pm = sm.Poisson(d.bfro, Xp).fit(disp=0); d['exp_pop'] = pm.predict(Xp)
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    g = f['geometry']; rings = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    for r in rings:
        a = np.asarray(r[0]); polys.append((f['id'], Path(a), a.min(0), a.max(0)))
def county_of(lon, lat):
    out = []
    for px, py in zip(lon, lat):
        hit = None
        for fid, path, lo, hi in polys:
            if lo[0] <= px <= hi[0] and lo[1] <= py <= hi[1] and path.contains_point((px, py)): hit = fid; break
        out.append(hit)
    return out
x['fips'] = county_of(x.longitude.values, x.latitude.values); xi = x[x.fips.isin(d.index)]; print('placed in a modelled county:', len(xi), 'of', len(x))
cnt = xi.fips.value_counts().reindex(d.index).fillna(0)
for lab, col in [('paper\'s report counts', 'bfro'), ('land cover model expectation', 'exp'), ('population and land only', 'exp_pop')]:
    r, p = st.spearmanr(cnt, d[col]); print('new-report counts by county against %s: rank correlation %.3f, p %.2g' % (lab, r, p))
    add('County counts of unused reports against ' + lab, r, 0.0, len(d), p, 'Rank correlation across %d counties; %d unused reports' % (len(d), len(xi)))
# does the fitted model place the new reports better than people and land alone? log-likelihood of where they fell
def ll(col): pr = d[col] / d[col].sum(); return float(np.log(pr.loc[xi.fips]).sum())
gain = ll('exp') - ll('exp_pop'); rng = np.random.default_rng(5)
print('log-likelihood of the new reports\' counties: land cover model %.1f, people and land only %.1f, uniform %.1f' % (ll('exp'), ll('exp_pop'), -len(xi) * np.log(len(d))))
sim = np.array([np.log((d.exp / d.exp.sum()).loc[s]).sum() - np.log((d.exp_pop / d.exp_pop.sum()).loc[s]).sum() for s in (rng.choice(d.index, size=len(xi), p=(d.exp_pop / d.exp_pop.sum()).values) for _ in range(2000))])
pv = (1 + (sim >= gain).sum()) / 2001; print('gain from land cover %.1f log units; if reports followed people and land only, gain would average %.1f; p %.4f' % (gain, sim.mean(), pv))
add('Gain in fit from land cover for unused reports, log units', gain, sim.mean(), len(xi), pv, 'How much better the paper\'s land cover model predicts which counties the unused reports fell in than population and land alone; expected column is the mean gain if they followed population and land only, 2,000 simulations')
for v, nm in [('forest', 'forest'), ('woodwet', 'woody wetland')]:
    a = d.loc[xi.fips, v]; w = d.population_2020 / d.population_2020.sum(); pw = np.average(d[v], weights=w)
    print('%s share of county: unused reports median %.1f%%, mean %.1f%% | all counties median %.1f%% | population-weighted mean %.1f%% | paper reports mean %.1f%%' % (nm, a.median(), a.mean(), d[v].median(), pw, np.average(d[v], weights=d.bfro)))
    add('Mean %s share of the county, %%' % nm, a.mean(), np.average(d[v], weights=d.bfro), len(xi), None, 'Unused reports; expected column is the same mean for the paper\'s reports; the mean county weighted by population is %.1f%%' % pw)
top = xi.state.value_counts(); print('states of unused reports:', top.head(8).to_dict())
json.dump({'rows': rows, 'meta': [{'label': 'Source', 'value': 'Reports in a public copy of the BFRO geocoded file updated to February 2023 whose report numbers are absent from the file the paper uses; a preview, not a confirmation'}]}, open('preview_unused_reports.json', 'w'), indent=1)

