# Test median age, rural share and census population by decade against county report counts
# status: succeeded | started: 2026-12-31T04:35:40.733Z

import os, sys, json, numpy as np, pandas as pd, scipy.stats as st
from matplotlib.path import Path
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'
sys.argv = ['landcover_model.py', C, '/tmp/unused.json']
exec(open(C + 'landcover_model.py').read().split('rows = []')[0])          # the paper's county table, design and fit
B = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']
n = pd.read_csv('/home/claude/nhgis_ts2/nhgis0002_csv/nhgis0002_ts_nominal_county.csv', dtype={'STATEFP': str, 'COUNTYFP': str}, encoding='latin-1', low_memory=False)
n = n[n.STATEFP.notna() & n.COUNTYFP.notna()].copy(); n['fips'] = n.STATEFP.str.zfill(2) + n.COUNTYFP.str.zfill(3); print('rows', len(n), '| fips unique', n.fips.is_unique)
n = n.groupby('fips').first()
YR = ['1970', '1980', '1990', '2000', '2010', '2020']
for y in YR: d['pop_' + y] = n['AV0AA' + y].reindex(d.index); d['rural_' + y] = (100 * n['D15AB' + y] / (n['D15AA' + y] + n['D15AB' + y])).reindex(d.index)
for y in YR[1:]: d['age_' + y] = n['AR9AA' + y].reindex(d.index)
print('matched to the model table:', d.pop_2020.notna().sum(), 'of', len(d), '| complete in every census 1970 to 2020:', d[['pop_' + y for y in YR]].notna().all(axis=1).sum(), '| median age 2020 present', d.age_2020.notna().sum(), '| rural 2020 present', d.rural_2020.notna().sum())
print('2020 census population against the table already in use: rank correlation %.4f | national total 1970 %.1f M, 2020 %.1f M' % (st.spearmanr(d.pop_2020, d.population_2020, nan_policy='omit')[0], d.pop_1970.sum() / 1e6, d.pop_2020.sum() / 1e6))
k = d.dropna(subset=['pop_' + y for y in YR] + ['age_2020', 'rural_2020', 'age_1980']).copy(); k = k[(k[['pop_' + y for y in YR]] > 0).all(axis=1)]
k['growth70'] = np.log(k.pop_2020 / k.pop_1970); k['growth00'] = np.log(k.pop_2020 / k.pop_2000); k['aging'] = k.age_2020 - k.age_1980
print('counties used %d, BFRO reports %d | median county: median age %.1f, rural share %.0f%%, population 2020 over 1970 %.2f | counties smaller in 2020 than 1970: %d' % (len(k), k.bfro.sum(), k.age_2020.median(), k.rural_2020.median(), (k.pop_2020 / k.pop_1970).median(), (k.growth70 < 0).sum()))
rows = []
def add(group, label, value, expected, nn, p, reading): rows.append(dict(id='dm2-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(nn), p=None if p is None else float(p), reading=reading))
def run(tag, y, dd, extra, show):
    X = design(dd, B)
    for name, s in extra.items(): X[name] = z(s)
    m = fit(y, X); ci = m.conf_int(); print('\n%s | counties %d, reports %d, AIC %.1f' % (tag, len(dd), y.sum(), m.aic))
    for v in show:
        print('  %-50s %.2f (%.2f to %.2f) p %.2g' % (v, np.exp(m.params[v]), np.exp(ci.loc[v, 0]), np.exp(ci.loc[v, 1]), m.pvalues[v]))
        if v in extra: add(tag, v, np.exp(m.params[v]), 1.0, len(dd), m.pvalues[v], 'Reports multiply by this for one standard deviation more of the factor, with population, land, terrain, land cover and state held fixed; 95%% interval %.2f to %.2f' % (np.exp(ci.loc[v, 0]), np.exp(ci.loc[v, 1])))
    return m
base = run('Baseline, same counties', k.bfro, k, {}, ['pop', 'decid', 'everg', 'woodwet', 'water'])
G = 'Census factors added to the land cover model, one at a time'
run(G, k.bfro, k, {'Median age, 2020': k.age_2020}, ['Median age, 2020'])
run(G, k.bfro, k, {'Rural share of population, 2020': k.rural_2020}, ['Rural share of population, 2020'])
run(G, k.bfro, k, {'Population growth, 1970 to 2020 (log)': k.growth70}, ['Population growth, 1970 to 2020 (log)'])
run(G, k.bfro, k, {'Rise in median age, 1980 to 2020, years': k.aging}, ['Rise in median age, 1980 to 2020, years'])
allx = {'Median age, 2020': k.age_2020, 'Rural share of population, 2020': k.rural_2020, 'Population growth, 1970 to 2020 (log)': k.growth70}
mall = run('Census factors added together', k.bfro, k, allx, ['pop', 'decid', 'everg', 'woodwet', 'water'] + list(allx))
add('Census factors added together', 'Model fit gain over land cover alone (AIC drop)', base.aic - mall.aic, None, len(k), None, 'Positive means the three factors together improve the fit; AIC %.1f against %.1f' % (mall.aic, base.aic))
# ---- reports by decade against the census population of that decade
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']):
        r = np.asarray(p[0]); polys.append((f['id'], Path(r), r.min(0), r.max(0)))
lo = np.array([p[2] for p in polys]); hi = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021)].copy(); b['fips'] = [county_of(x, y) for x, y in zip(b.lon, b.lat)]
PER = [('1970s', 1970, 1979, '1970'), ('1980s', 1980, 1989, '1980'), ('1990s', 1990, 1999, '1990'), ('2000s', 2000, 2009, '2000'), ('2010 to 2021', 2010, 2021, '2010')]
for nm, a, bb, yr in PER: k['n_' + nm] = b[(b.year >= a) & (b.year <= bb)].groupby('fips').size().reindex(k.index).fillna(0).astype(int)
XB = design(k, B); stack = []
for nm, a, bb, yr in PER:
    X = XB.copy(); X['pop_then'] = np.log(k['pop_' + yr]); X['pop_now'] = np.log(k.pop_2020)
    for n2, *_ in PER[1:]: X['per_' + n2] = float(n2 == nm)
    X['y'] = k['n_' + nm].values; stack.append(X)
S = pd.concat(stack); mu, sd = S.pop_then.mean(), S.pop_then.std(); y = S.pop('y')
def panel(use):
    X = S.drop(columns=['pop', 'pop_then', 'pop_now']).copy(); X['people'] = (S[use] - mu) / sd; return fit(y, X)
m_then, m_now = panel('pop_then'), panel('pop_now')
print('\ncounty by period, %d rows, %d reports: census population of that period, effect per SD %.2f, AIC %.1f | 2020 population for every period, effect %.2f, AIC %.1f' % (len(S), y.sum(), np.exp(m_then.params['people']), m_then.aic, np.exp(m_now.params['people']), m_now.aic))
print('  land cover effects, period-matched:', {v: round(float(np.exp(m_then.params[v])), 2) for v in B}, '| with 2020 population:', {v: round(float(np.exp(m_now.params[v])), 2) for v in B})
G2 = 'Census population matched to the decade of the report'
add(G2, 'Model fit gain from using the population of each period (AIC drop)', m_now.aic - m_then.aic, None, len(S), None, 'County-by-period counts, five periods. Positive means the census population of the time predicts reports better than 2020 population; AIC %.1f against %.1f' % (m_then.aic, m_now.aic))
for v in ['decid', 'everg', 'woodwet', 'water']: add(G2, LAB[v] + ', effect with period-matched population', np.exp(m_then.params[v]), round(float(np.exp(m_now.params[v])), 3), len(S), m_then.pvalues[v], 'Expected column holds the same effect when 2020 population is used for every period')
X = design(k, B); X['earlier'] = z(np.log1p(k['n_2000s'])); X['growth'] = z(k.growth00); m = fit(k['n_2010 to 2021'], X); ci = m.conf_int()
print('reports 2010 to 2021 given reports in the 2000s: population growth 2000 to 2020, effect per SD %.2f (%.2f to %.2f) p %.2g' % (np.exp(m.params.growth), np.exp(ci.loc['growth', 0]), np.exp(ci.loc['growth', 1]), m.pvalues.growth))
add('Did reports fall where population fell', 'Population growth 2000 to 2020, effect on reports 2010 to 2021', np.exp(m.params.growth), 1.0, len(k), m.pvalues.growth, 'Reports in 2010 to 2021 given the county count in the 2000s, land cover, people and state; 95%% interval %.2f to %.2f' % (np.exp(ci.loc['growth', 0]), np.exp(ci.loc['growth', 1])))
q = k[(k['n_2000s'] + k['n_2010 to 2021']) >= 3]; sh = q['n_2010 to 2021'] / (q['n_2000s'] + q['n_2010 to 2021']); r = st.spearmanr(q.growth00, sh); dn = q.growth00 < 0
print('counties with 3+ reports since 2000 (%d): share after 2010 against growth, rho %.3f p %.2g | shrinking %d, share after 2010 %.1f%% | growing %d, %.1f%%' % (len(q), r[0], r[1], dn.sum(), 100 * q.loc[dn, 'n_2010 to 2021'].sum() / (q.loc[dn, 'n_2000s'] + q.loc[dn, 'n_2010 to 2021']).sum(), (~dn).sum(), 100 * q.loc[~dn, 'n_2010 to 2021'].sum() / (q.loc[~dn, 'n_2000s'] + q.loc[~dn, 'n_2010 to 2021']).sum()))
add('Did reports fall where population fell', 'Share of reports after 2010 against population growth, counties with 3+ reports since 2000', r[0], 0.0, len(q), r[1], 'Rank correlation; positive would mean growing counties kept more of their reports. Shrinking counties %d, growing %d' % (dn.sum(), (~dn).sum()))
meta = [{'label': 'Inputs', 'value': 'IPUMS NHGIS time series tables AV0 (total population, 1970 to 2020), D15 (persons by urban/rural status, 1970 to 2020) and AR9 (median age, 1980 to 2020), county level, nominal integration; the land cover county table of landcover_model.py; BFRO located reports 1970 to 2021. The NHGIS source table is not included.'},
        {'label': 'Note', 'value': 'County measures describe places, not the people who file reports.'}, {'label': 'landcover_model.py (county table, design and fit)', 'value': open(C + 'landcover_model.py').read()}]
json.dump({'rows': rows, 'meta': meta}, open('census_tests.json', 'w'), indent=1); print('rows saved', len(rows))

