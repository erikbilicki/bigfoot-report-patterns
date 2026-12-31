# Version 0.5 quick checks: agreement without empty counties, forest effect in percent terms, preview report years
# status: failed | started: 2026-12-31T08:28:52.337Z

import os, sys, json, numpy as np, pandas as pd, scipy.stats as st, statsmodels.api as sm, warnings
from matplotlib.path import Path
warnings.filterwarnings('ignore')
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'
rows = []
def add(group, label, value, expected, n, p, reading): rows.append(dict(id='v5-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(n), p=None if p is None else float(p), reading=reading))
# ---------- 1. agreement with and without counties empty in both collections
FOUR = {'48': 'Texas', '40': 'Oklahoma', '05': 'Arkansas', '22': 'Louisiana'}
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']):
        a = np.asarray(p[0]); polys.append((f['id'], Path(a), a.min(0), a.max(0)))
lo = np.array([p[2] for p in polys]); hi = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
ball = pd.read_csv('/home/claude/build/bfro_sightings.csv'); ball = ball[(ball.year >= 1970) & (ball.year <= 2021)].copy()
b = ball[ball.state.isin(FOUR.values())].copy(); b['fips'] = [county_of(x, y) for x, y in zip(b.lon, b.lat)]; b = b[b.fips.notna()]
nw = pd.DataFrame(json.load(open(R + 'nawac_history.json'))['rows']); nw = nw[nw.state.isin(FOUR.values())].copy(); nw['fips'] = [county_of(x, y) for x, y in zip(nw.lon, nw.lat)]; nw = nw.dropna(subset=['fips'])
t = pd.read_csv(C + 'county_model_table.csv', dtype={'fips': str}); t = t[t.fips.str[:2].isin(FOUR)].set_index('fips'); IX = t.index
dj = json.load(open(C + 'nawac_bfro_duplicates.json')); drop_hi = set(dj['likely_duplicates']); print('rule:', str(dj['rule'])[:200], '| likely duplicates', len(drop_hi))
cnt = lambda fips: pd.Series(list(fips)).value_counts().reindex(IX).fillna(0).values
rng = np.random.default_rng(20261231)
def boot(x, y, n=2000):
    k = rng.integers(0, len(x), (n, len(x))); v = [st.spearmanr(x[i], y[i])[0] for i in k]; return np.nanpercentile(v, [2.5, 97.5])
print('four states: counties %d | BFRO %d | NAWAC %d' % (len(IX), len(b), len(nw)))
for tag, q in [('All NAWAC reports', nw), ('Likely duplicates removed', nw[~nw.case.isin(drop_hi)])]:
    x, y = cnt(b.fips), cnt(q.fips); both0 = (x == 0) & (y == 0); m = ~both0; bb = (x > 0) & (y > 0)
    r_all = st.spearmanr(x, y); r_any = st.spearmanr(x[m], y[m]); ci = boot(x[m], y[m]); r_both = st.spearmanr(x[bb], y[bb]); kt = st.kendalltau(x, y)
    # presence agreement
    tab = pd.crosstab(x > 0, y > 0); orr = st.fisher_exact(tab.values)
    print('%s (NAWAC %d): all %d counties rho %.3f | empty in both %d (%.0f%%) | counties with a report in either: n %d rho %.3f (95%% %.3f to %.3f) p %.2g | with reports in both: n %d rho %.3f p %.2g | Kendall tau-b all %.3f | presence odds ratio %.1f p %.2g' % (tag, len(q), len(x), r_all[0], both0.sum(), 100 * both0.mean(), m.sum(), r_any[0], ci[0], ci[1], r_any[1], bb.sum(), r_both[0], r_both[1], kt[0], orr[0], orr[1]))
    add('Agreement without counties empty in both collections', tag + ': counties with a report in either collection', r_any[0], round(float(r_all[0]), 3), m.sum(), r_any[1], 'Rank correlation of BFRO and NAWAC county counts; expected column is the value across all %d counties; %d counties (%.0f%%) have no report in either; 95%% interval %.3f to %.3f from 2,000 resamples of counties' % (len(x), both0.sum(), 100 * both0.mean(), ci[0], ci[1]))
    add('Agreement without counties empty in both collections', tag + ': counties with reports in both collections', r_both[0], round(float(r_all[0]), 3), bb.sum(), r_both[1], 'Rank correlation within counties that have at least one report in each collection')
# ---------- 2. forest effect in percentage terms
ns = {}; sys.argv = ['county_forest.py', '/tmp/unused.json', C.rstrip('/')]
exec(open(C + 'county_forest.py').read().split('def add(')[0], ns); d, X0, FO, FE = ns['d'], ns['X0'], ns['FO'], ns['FE']
X = sm.add_constant(pd.concat([X0, FO, FE], axis=1)); y = d.bfro
p0 = sm.Poisson(y, X).fit(disp=0, maxiter=200)
m = sm.NegativeBinomial(y, X).fit(start_params=np.r_[p0.params, 0.5], method='bfgs', maxiter=3000, disp=0, cov_type='cluster', cov_kwds={'groups': pd.factorize(d.state_abbr)[0]})
name = 'Forest share of county'; be, se = m.params[name], m.bse[name]; sd = d.forest.std()
print('\nforest: counties %d | SD %.1f points | mean %.1f | quartiles %s | per SD %.3f (%.3f to %.3f) converged %s' % (len(d), sd, d.forest.mean(), d.forest.quantile([.25, .5, .75]).round(1).tolist(), np.exp(be), np.exp(be - 1.96 * se), np.exp(be + 1.96 * se), m.mle_retvals['converged']))
for a, c_ in [(25, 50), (50, 75), (25, 75)]:
    k = (c_ - a) / sd; v = [np.exp(k * be), np.exp(k * (be - 1.96 * se)), np.exp(k * (be + 1.96 * se))]; print('  %d%% -> %d%% forest: x%.2f (%.2f to %.2f)' % (a, c_, *v))
    add('Forest effect in percentage terms', 'County at %d%% forest against one at %d%%' % (c_, a), v[0], 1.0, len(d), m.pvalues[name], 'Expected reports multiply by this, other factors and state held fixed; forest enters the model as a straight line in percentage points (SD %.1f points); 95%% interval %.2f to %.2f, errors clustered by state' % (sd, v[1], v[2]))
# does a curve fit better than a line?
X2 = X.copy(); X2['forest_sq'] = ns['z'](d.forest ** 2) if 'z' in ns else (d.forest**2 - (d.forest**2).mean()) / (d.forest**2).std()
p2 = sm.Poisson(y, X2).fit(disp=0, maxiter=200); m2 = sm.NegativeBinomial(y, X2).fit(start_params=np.r_[p2.params, 0.5], method='bfgs', maxiter=3000, disp=0)
m1 = sm.NegativeBinomial(y, X).fit(start_params=np.r_[p0.params, 0.5], method='bfgs', maxiter=3000, disp=0)
print('  straight line AIC %.1f | with a squared term AIC %.1f (squared term p %.3g)' % (m1.aic, m2.aic, m2.pvalues['forest_sq']))
add('Forest effect in percentage terms', 'Model fit with a squared forest term (AIC)', m2.aic, round(float(m1.aic), 1), len(d), m2.pvalues['forest_sq'], 'Expected column is the straight-line model; lower is better; p is for the squared term')
# ---------- 3. event years of the 60 preview reports
new = pd.read_csv('/home/claude/bfro_new/soder/bfro_reports_geocoded.csv'); old = pd.read_csv('/home/claude/bfro_data/bfro_reports_geocoded.csv')
x = new[~new.number.isin(set(old.number)) & new.latitude.notna()].copy(); x['dt'] = pd.to_datetime(x.date, errors='coerce'); x = x[x.dt.notna()]; yr = x.dt.dt.year
print('\npreview reports %d | event year: before 1970 %d, 1970-2021 %d, 2022 or later %d | range %d to %d | by year from 2015: %s' % (len(x), (yr < 1970).sum(), yr.between(1970, 2021).sum(), (yr >= 2022).sum(), yr.min(), yr.max(), yr[yr >= 2015].value_counts().sort_index().to_dict()))
add('Preview reports', 'Preview reports with an event year of 2022 or later', (yr >= 2022).sum(), None, len(x), None, 'Of %d located, dated reports absent from the file used in the paper; %d have event years 1970 to 2021 and %d before 1970' % (len(x), yr.between(1970, 2021).sum(), (yr < 1970).sum()))
json.dump({'rows': rows}, open(R + 'fifth_pass_tests.json', 'w'), indent=1); print('saved', len(rows))
