# Test education, rural status and population change against county report counts; refresh the all-tests correction
# status: succeeded | started: 2026-12-31T04:14:12.319Z

import os, sys, json, re, numpy as np, pandas as pd, scipy.stats as st, statsmodels.api as sm
from matplotlib.path import Path
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'
sys.argv = ['landcover_model.py', C, '/tmp/unused.json']
exec(open(C + 'landcover_model.py').read().split('rows = []')[0])          # the paper's own county table, design and fit functions
B = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']
# ---- education file (USDA ERS): adults 25+ by schooling, 1970 to 2019-23, and rural-urban codes
e = pd.read_csv('/mnt/user-data/uploads/73a48c02-Education2023.csv', encoding='latin-1', dtype=str)
e['fips'] = e['FIPS Code'].str.zfill(5); e['v'] = pd.to_numeric(e.Value.str.replace(',', ''), errors='coerce'); w = e.pivot_table(index='fips', columns='Attribute', values='v', aggfunc='first')
per = {'1970': ['Less than a high school diploma, 1970', 'High school diploma only, 1970', 'Some college (1-3 years), 1970', 'Four years of college or higher, 1970']}
per['1980'] = [x.replace('1970', '1980') for x in per['1970']]
for y in ['1990', '2000', '2008-12', '2019-23']: per[y] = [s + ', ' + y for s in ['Less than high school graduate', 'High school graduate (or equivalency)', 'Some college or associate degree', "Bachelor's degree or higher"]]
for y, cols in per.items(): d['adults_' + y] = w[cols].sum(axis=1, min_count=4).reindex(d.index); d['ba_' + y] = (100 * w[cols[3]] / w[cols].sum(axis=1, min_count=4)).reindex(d.index); d['nohs_' + y] = (100 * w[cols[0]] / w[cols].sum(axis=1, min_count=4)).reindex(d.index)
d['rucc'] = w['2023 Rural-urban Continuum Code'].reindex(d.index)
k = d.dropna(subset=['adults_1970', 'adults_2000', 'adults_2019-23', 'ba_2019-23', 'rucc']).copy(); k = k[(k.adults_1970 > 0)]
print('counties in the land cover model %d | with education, adults and rural code in every year used %d | BFRO reports in them %d of %d' % (len(d), len(k), k.bfro.sum(), d.bfro.sum()))
print('adults 25+, 2019-23 against 2020 population: rank correlation %.3f | median county: bachelor share %.1f%%, no high school %.1f%%, adults 2019-23 over 1970 %.2f' % (st.spearmanr(k['adults_2019-23'], k.population_2020)[0], k['ba_2019-23'].median(), k['nohs_2019-23'].median(), (k['adults_2019-23'] / k.adults_1970).median()))
k['growth70'] = np.log(k['adults_2019-23'] / k.adults_1970); k['growth00'] = np.log(k['adults_2019-23'] / k.adults_2000)
rows = []
def add(group, label, value, expected, n, p, reading): rows.append(dict(id='dem-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(n), p=None if p is None else float(p), reading=reading))
def run(tag, y, dd, extra, show):
    X = design(dd, B)
    for name, s in extra.items(): X[name] = z(s)
    m = fit(y, X); ci = m.conf_int(); print('\n%s | counties %d, reports %d, AIC %.1f' % (tag, len(dd), y.sum(), m.aic))
    for v in show:
        print('  %-52s %.2f (%.2f to %.2f) p %.2g' % (v, np.exp(m.params[v]), np.exp(ci.loc[v, 0]), np.exp(ci.loc[v, 1]), m.pvalues[v]))
        if v in extra: add(tag, v, np.exp(m.params[v]), 1.0, len(dd), m.pvalues[v], 'Reports multiply by this for one standard deviation more of the factor, with population, land, terrain, land cover and state held fixed; 95%% interval %.2f to %.2f' % (np.exp(ci.loc[v, 0]), np.exp(ci.loc[v, 1])))
    return m
base = run('Baseline, same counties', k.bfro, k, {}, ['pop', 'decid', 'everg', 'woodwet', 'water'])
G = 'Demographics added to the land cover model, one at a time'
run(G, k.bfro, k, {"Adults with a bachelor's degree, 2019-23 share": k['ba_2019-23']}, ["Adults with a bachelor's degree, 2019-23 share"])
run(G, k.bfro, k, {'Adults without a high school diploma, 2019-23 share': k['nohs_2019-23']}, ['Adults without a high school diploma, 2019-23 share'])
run(G, k.bfro, k, {'Rural-urban code, 1 most urban to 9 most rural': k.rucc}, ['Rural-urban code, 1 most urban to 9 most rural'])
run(G, k.bfro, k, {'Growth in adults, 1970 to 2019-23 (log)': k.growth70}, ['Growth in adults, 1970 to 2019-23 (log)'])
allx = {"Adults with a bachelor's degree, 2019-23 share": k['ba_2019-23'], 'Rural-urban code, 1 most urban to 9 most rural': k.rucc, 'Growth in adults, 1970 to 2019-23 (log)': k.growth70}
mall = run('Demographics added together', k.bfro, k, allx, ['pop', 'decid', 'everg', 'woodwet', 'water'] + list(allx))
add('Demographics added together', 'Model fit gain over land cover alone (AIC drop)', base.aic - mall.aic, None, len(k), None, 'Positive means the three demographic factors together improve the fit; land cover model AIC %.1f, with demographics %.1f' % (base.aic, mall.aic))
# ---- reports by decade against the population of that decade
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']):
        r = np.asarray(p[0]); polys.append((f['id'], Path(r), r.min(0), r.max(0)))
lo = np.array([p[2] for p in polys]); hi = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021)].copy(); b['fips'] = [county_of(x, y) for x, y in zip(b.lon, b.lat)]
PER = [('1970s', 1970, 1979, '1970'), ('1980s', 1980, 1989, '1980'), ('1990s', 1990, 1999, '1990'), ('2000s', 2000, 2009, '2000'), ('2010 to 2021', 2010, 2021, '2008-12')]
for nm, a, bb, yr in PER: k['n_' + nm] = b[(b.year >= a) & (b.year <= bb)].groupby('fips').size().reindex(k.index).fillna(0).astype(int)
print('\nreports by period in these counties:', {nm: int(k['n_' + nm].sum()) for nm, *_ in PER}, '| adults, millions:', {yr: round(k['adults_' + yr].sum() / 1e6, 1) for *_, yr in PER})
k = k[(k[['adults_' + yr for *_, yr in PER]] > 0).all(axis=1)]
XB = design(k, B); stack = []; 
for i, (nm, a, bb, yr) in enumerate(PER):
    X = XB.copy(); X['pop_then'] = np.log(k['adults_' + yr]); X['pop_now_raw'] = np.log(k['adults_2019-23'])
    for j, (n2, *_) in enumerate(PER[1:]): X['per_' + n2] = float(n2 == nm)
    X['y'] = k['n_' + nm].values; stack.append(X)
S = pd.concat(stack); mu, sd = S.pop_then.mean(), S.pop_then.std(); y = S.pop('y')
def panel(use):
    X = S.drop(columns=['pop', 'pop_then', 'pop_now_raw']).copy(); X['people'] = (S[use] - mu) / sd; return fit(y, X)
m_then, m_now = panel('pop_then'), panel('pop_now_raw')
print('county by period, %d rows: adults counted in that period, effect per SD %.2f, AIC %.1f | adults counted in 2019-23 for every period, effect %.2f, AIC %.1f' % (len(S), np.exp(m_then.params['people']), m_then.aic, np.exp(m_now.params['people']), m_now.aic))
print('  land cover effects with period-matched population:', {v: round(float(np.exp(m_then.params[v])), 2) for v in B}, '| with 2019-23 population:', {v: round(float(np.exp(m_now.params[v])), 2) for v in B})
G2 = 'Population matched to the decade of the report'
add(G2, 'Model fit gain from using the population of each period (AIC drop)', m_now.aic - m_then.aic, None, len(S), None, 'County-by-period counts, five periods. Positive means the population of the time predicts reports better than current population; AIC %.1f against %.1f' % (m_then.aic, m_now.aic))
for v in ['decid', 'everg', 'woodwet', 'water']: add(G2, LAB[v] + ', effect with period-matched population', np.exp(m_then.params[v]), round(float(np.exp(m_now.params[v])), 3), len(S), m_then.pvalues[v], 'Expected column holds the same effect when current population is used for every period')
# ---- did reports fall where population fell?
X = design(k, B); X['earlier'] = z(np.log1p(k['n_2000s'])); X['growth'] = z(k.growth00); m = fit(k['n_2010 to 2021'], X); ci = m.conf_int()
print('\nreports 2010 to 2021 given reports in the 2000s: growth in adults 2000 to 2019-23, effect per SD %.2f (%.2f to %.2f) p %.2g | reports in the 2000s %.2f p %.2g' % (np.exp(m.params.growth), np.exp(ci.loc['growth', 0]), np.exp(ci.loc['growth', 1]), m.pvalues.growth, np.exp(m.params.earlier), m.pvalues.earlier))
add('Did reports fall where population fell', 'Growth in adults 2000 to 2019-23, effect on reports 2010 to 2021', np.exp(m.params.growth), 1.0, len(k), m.pvalues.growth, 'Reports in 2010 to 2021 given the county count in the 2000s, land cover, people and state; 95%% interval %.2f to %.2f' % (np.exp(ci.loc['growth', 0]), np.exp(ci.loc['growth', 1])))
q = k[(k['n_2000s'] + k['n_2010 to 2021']) >= 3]; sh = q['n_2010 to 2021'] / (q['n_2000s'] + q['n_2010 to 2021']); r = st.spearmanr(q.growth00, sh)
print('counties with 3+ reports since 2000 (%d): share of them after 2010 against growth, rho %.3f p %.2g | shrinking counties %d, share after 2010 %.1f%% | growing %d, %.1f%%' % (len(q), r[0], r[1], (q.growth00 < 0).sum(), 100 * q.loc[q.growth00 < 0, 'n_2010 to 2021'].sum() / max(1, (q.loc[q.growth00 < 0, 'n_2000s'] + q.loc[q.growth00 < 0, 'n_2010 to 2021']).sum()), (q.growth00 >= 0).sum(), 100 * q.loc[q.growth00 >= 0, 'n_2010 to 2021'].sum() / (q.loc[q.growth00 >= 0, 'n_2000s'] + q.loc[q.growth00 >= 0, 'n_2010 to 2021']).sum()))
add('Did reports fall where population fell', 'Share of reports after 2010 against growth, counties with 3+ reports since 2000', r[0], 0.0, len(q), r[1], 'Rank correlation; positive would mean growing counties kept more of their reports')
meta = [{'label': 'Inputs', 'value': 'USDA Economic Research Service, Educational attainment for adults age 25 and older for the United States, States, and counties, 1970-2023 (file dated 2025-01-31); the land cover county table of landcover_model.py; BFRO located reports 1970 to 2021'},
        {'label': 'Note', 'value': 'Adults age 25 and older stand in for population in each census year, since the file holds counts of adults by schooling. County measures describe places, not the people who file reports.'}, {'label': 'landcover_model.py (county table, design and fit)', 'value': open(C + 'landcover_model.py').read()}]
json.dump({'rows': rows, 'meta': meta}, open('demographic_tests.json', 'w'), indent=1); print('\nrows saved', len(rows))
# ---- Minnesota expected counts from the paper's forest-type model (state terms in), for the search guide
mB = fit(d.bfro, design(d, B)); d['expB'] = mB.predict(design(d, B)); mn = d[d.state_abbr == 'MN']
print(mn.sort_values('expB', ascending=False)[['county', 'bfro', 'expB', 'woodwet', 'water', 'forest']].head(14).round(1).to_string(index=False), '| sum expected %.1f, reports %d' % (mn.expB.sum(), mn.bfro.sum()))

