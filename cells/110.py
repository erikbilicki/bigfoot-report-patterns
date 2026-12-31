# Checks 1, 4, 5, 6, 7: Class A vs B roads, persistence grids, night moon test, county shrinkage, report text types
# status: succeeded | started: 2026-12-31T13:08:04.024Z

import os, sys, re, json, numpy as np, pandas as pd, scipy.stats as st, statsmodels.api as sm, warnings
from matplotlib.path import Path
warnings.filterwarnings('ignore')
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; rng = np.random.default_rng(20270101)
rows = []
def add(group, label, value, expected, n, p, reading): rows.append(dict(id='v7-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(n), p=None if p is None else float(p), reading=reading))
z = lambda s: (s - s.mean()) / s.std()
# ---------- data
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021) & b.lat.between(24, 50) & b.lon.between(-125, -66)].copy()
r = pd.read_csv('/home/claude/bfro_data/bfro_reports_geocoded.csv', low_memory=False)[['number', 'observed', 'moon_phase']].drop_duplicates('number')
b = b.merge(r, left_on='report', right_on='number', how='left'); b['dt'] = pd.to_datetime(b.date, errors='coerce'); b['dec'] = (b.year // 10) * 10
h = pd.read_csv(C + 'habitat_features_bfro.csv'); h = h[h.y == 1].copy(); h['k'] = h.lon.round(3).astype(str) + '_' + h.lat.round(3).astype(str); h = h.drop_duplicates('k')
b['k'] = b.lon.round(3).astype(str) + '_' + b.lat.round(3).astype(str); b = b.merge(h[['k', 'elev', 'relief', 'water', 'road', 'city']], on='k', how='left')
print('reports %d | with text %d | with terrain features %d | class %s' % (len(b), b.observed.notna().sum(), b.road.notna().sum(), b.cls.value_counts().to_dict()))
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']):
        a = np.asarray(p[0]); polys.append((f['id'], Path(a), a.min(0), a.max(0)))
lo_ = np.array([p[2] for p in polys]); hi_ = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo_[:, 0] <= x) & (hi_[:, 0] >= x) & (lo_[:, 1] <= y) & (hi_[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
b['fips'] = [county_of(x, y) for x, y in zip(b.lon, b.lat)]
txt = (b.title.fillna('') + ' . ' + b.observed.fillna('')).str.lower()
# ---------- 1. Class A against Class B, one model
q = b[b.cls.isin(['A', 'B']) & b.road.notna()].copy(); t_ = txt.loc[q.index]
act = {'driving': r'\b(driving|drove|driver|motorist|passenger|headlights|windshield)\b', 'hunting': r'\bhunt', 'camping': r'\bcamp', 'fishing': r'\bfish', 'hiking': r'\b(hiking|hiker|hiked|backpack)', 'at home': r'\b(porch|backyard|back yard|my house|our house|bedroom|window)\b'}
for a_, pat in act.items(): q[a_] = t_.str.contains(pat).astype(float)
X = pd.DataFrame({'Miles to a major road': z(np.log(q.road.clip(lower=0.05))), 'Miles to mapped water': z(np.log(q.water.clip(lower=0.05))), 'Miles to a city': z(np.log(q.city.clip(lower=0.05))), 'Local relief': z(np.log(q.relief.clip(lower=1))), 'Elevation': z(q.elev)})
FE = pd.concat([pd.get_dummies(q.state, drop_first=True, dtype=float), pd.get_dummies(q.dec, prefix='d', drop_first=True, dtype=float)], axis=1); FE = FE.loc[:, FE.sum() > 0]
yA = (q.cls == 'A').astype(float); g = pd.factorize(q.state)[0]
def logit(Xm):
    m = sm.Logit(yA, sm.add_constant(Xm)).fit(disp=0, maxiter=200, cov_type='cluster', cov_kwds={'groups': g}); return m
m1 = logit(pd.concat([X, FE], axis=1)); m2 = logit(pd.concat([X, q[list(act)], FE], axis=1))
print('\n1. CLASS A AGAINST CLASS B, n %d (A %d, B %d); odds of Class A per SD, state and decade held fixed, clustered by state' % (len(q), yA.sum(), len(q) - yA.sum()))
for nm in X.columns:
    for tag, m in [('terrain only', m1), ('with witness activity', m2)]:
        ci = np.exp(m.conf_int().loc[nm]); print('   %-24s %-22s %.2f (%.2f to %.2f) p %.3g' % (nm, tag, np.exp(m.params[nm]), ci[0], ci[1], m.pvalues[nm]))
        add('Class A against Class B in one model', nm + ', ' + tag, np.exp(m.params[nm]), 1.0, len(q), m.pvalues[nm], 'Odds that a report is Class A and not Class B for one standard deviation more of the factor (log scale), state and decade held fixed; 95%% interval %.2f to %.2f, clustered by state' % (ci[0], ci[1]))
for a_ in act:
    ci = np.exp(m2.conf_int().loc[a_]); print('   activity %-10s share %.1f%% | odds of Class A %.2f (%.2f to %.2f) p %.3g' % (a_, 100 * q[a_].mean(), np.exp(m2.params[a_]), ci[0], ci[1], m2.pvalues[a_]))
    add('Class A against Class B in one model', 'Report text mentions ' + a_, np.exp(m2.params[a_]), 1.0, len(q), m2.pvalues[a_], 'Odds that a report is Class A when its text matches the keyword group; %.1f%% of reports match; 95%% interval %.2f to %.2f' % (100 * q[a_].mean(), ci[0], ci[1]))
print('   median miles to a major road: Class A %.2f, Class B %.2f' % (q.road[q.cls == 'A'].median(), q.road[q.cls == 'B'].median()))
# ---------- 4. persistence at other grids
def cells(size, shift, equal_area):
    la = np.floor((b.lat + shift * size) / size); lon = b.lon * (np.cos(np.radians((la + 0.5) * size)) if equal_area else 1.0); return la.astype(int).astype(str) + '_' + np.floor((lon + shift * size) / size).astype(int).astype(str)
def persist(cell, dec):
    t = pd.DataFrame({'cell': cell, 'dec': dec}); c = t.groupby('cell').agg(n=('dec', 'size'), k=('dec', 'nunique')); c = c[c.n >= 5]; return len(c), (c.k >= 4).sum()
print('\n4. PERSISTENCE: cells with 5+ reports that span 4+ decades, against 500 shuffles of decades within states')
for size, shift, ea in [(0.25, 0, False), (0.25, 0.5, False), (0.25, 0, True), (0.125, 0, False), (0.5, 0, False), (0.5, 0.5, False), (1.0, 0, False), (1.0, 0.5, False)]:
    cell = cells(size, shift, ea).values; o = persist(cell, b.dec.values)
    nul = np.array([persist(cell, b.groupby('state').dec.transform(lambda x: rng.permutation(x.values)).values)[1] for _ in range(500)])
    lab = '%.3g-degree cells%s%s' % (size, ', shifted half a cell' if shift else '', ', equal-area' if ea else ''); plo = (nul <= o[1]).mean(); phi = (nul >= o[1]).mean()
    print('   %-42s %3d of %3d | expected %.1f | share at or below %.3f, at or above %.3f' % (lab, o[1], o[0], nul.mean(), plo, phi))
    add('Persistence at other grids', lab, o[1], round(float(nul.mean()), 1), o[0], 2 * min(plo, phi) if min(plo, phi) < 0.5 else 1.0, 'Cells with five or more reports that span four or more decades; expected is the mean of 500 shuffles of decades within states; n is eligible cells; p is two-sided from the shuffles')
# ---------- 5. moon phase on night reports
e = b[b.dt.notna() & ~b.dt.dt.day.isin([1, 15]) & b.moon_phase.notna() & b.observed.notna()].copy(); te = txt.loc[e.index]
night = te.str.contains(r'\b(at night|that night|late night|late at night|midnight|after dark|nightfall|headlights?|flashlight|moonlight|moonlit|pitch black|(?:9|10|11|12|1|2|3|4) ?(?::\d\d)? ?(?:a\.?m\.?)\b|(?:9|10|11) ?(?::\d\d)? ?(?:p\.?m\.?)\b)'); day = te.str.contains(r'\b(daylight|broad daylight|afternoon|noon|midday|mid-day|sunny|in the morning)\b') & ~night
full = e.moon_phase.between(0.4375, 0.5625); bright = e.moon_phase.between(0.25, 0.75); bins = np.floor(((e.moon_phase + 0.0625) % 1) * 8).astype(int)
print('\n5. MOON: exact-dated reports with a phase and text %d | night by keywords %d | day by keywords %d | neither %d' % (len(e), night.sum(), day.sum(), (~night & ~day).sum()))
for tag, mk in [('All exact-dated reports', pd.Series(True, index=e.index)), ('Night reports (keywords)', night), ('Day reports (keywords)', day)]:
    n = int(mk.sum()); k = int(full[mk].sum()); bt = st.binomtest(k, n, 0.125); ci = bt.proportion_ci(); chi = st.chisquare(np.bincount(bins[mk], minlength=8)); kb = int(bright[mk].sum()); bb = st.binomtest(kb, n, 0.5)
    print('   %-26s n %4d | full-moon days %.1f%% (%.1f to %.1f; 12.5%% expected) p %.3f | eight phases p %.3f | brighter half of the cycle %.1f%% p %.3f' % (tag, n, 100 * k / n, 100 * ci.low, 100 * ci.high, bt.pvalue, chi.pvalue, 100 * kb / n, bb.pvalue))
    add('Moon phase by time of day', tag + ': share on full-moon days, %', 100 * k / n, 12.5, n, bt.pvalue, '95%% interval %.1f to %.1f; test across all eight phases p %.3f; share in the brighter half of the cycle %.1f%% (p %.3f against 50%%)' % (100 * ci.low, 100 * ci.high, chi.pvalue, 100 * kb / n, bb.pvalue))
# ---------- 6. county estimates with shrinkage
ns = {}; sys.argv = ['landcover_model.py', C, '/tmp/unused.json']; exec(open(C + 'landcover_model.py').read().split('rows = []')[0], ns); d = ns['d']; B6 = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']
Xc = ns['design'](d, B6); mc = ns['fit'](d.bfro, Xc); mu = mc.predict(); al = float(mc.params['alpha']); kk = 1 / al
post_mean = (kk + d.bfro) / (kk + mu); plo_ = st.gamma.ppf(0.025, kk + d.bfro, scale=1 / (kk + mu)); phi_ = st.gamma.ppf(0.975, kk + d.bfro, scale=1 / (kk + mu)); up = st.nbinom.ppf(0.975, kk, kk / (kk + mu)); ptail = st.nbinom.sf(d.bfro - 1, kk, kk / (kk + mu))
d2 = d.assign(mu=mu, ratio=d.bfro / mu, shrunk=post_mean, lo=plo_, hi=phi_, up=up, ptail=ptail)
print('\n6. COUNTIES, land cover model with state terms: dispersion alpha %.2f | counties %d | counts above their own 97.5%% predictive bound: %d (about %.0f expected) | shrunken interval wholly above 1: %d, wholly above 2: %d' % (al, len(d2), (d2.bfro > d2.up).sum(), 0.025 * len(d2), (d2.lo > 1).sum(), (d2.lo > 2).sum()))
show = d2.sort_values('ptail').head(8); print(show[['county', 'state_abbr', 'bfro', 'mu', 'ratio', 'shrunk', 'lo', 'hi', 'up', 'ptail']].round(2).to_string())
for nm, stt in [('Tuolumne', 'CA'), ('Skamania', 'WA'), ('Collier', 'FL')]:
    x = d2[(d2.county.str.contains(nm)) & (d2.state_abbr == stt)].iloc[0]
    add('County estimates with shrinkage', '%s County, %s' % (nm, stt), x.shrunk, round(float(x.ratio), 2), x.bfro, x.ptail, 'Reports over within-state expectation after shrinking toward 1 by the model dispersion; expected column is the raw ratio; n is reports; %.1f expected; 95%% interval %.2f to %.2f; p is the chance of a count this high under the model; the county 97.5%% predictive bound is %d reports' % (x.mu, x.lo, x.hi, x.up))
add('County estimates with shrinkage', 'Counties above their own 97.5% predictive bound', (d2.bfro > d2.up).sum(), round(0.025 * len(d2), 1), len(d2), None, 'Expected column is 2.5%% of counties; dispersion alpha %.2f; %d counties have a shrunken 95%% interval wholly above 1' % (al, (d2.lo > 1).sum()))
# ---------- 7. report types from titles
ti = b.title.fillna('').str.lower()
vis = ti.str.contains(r'\b(sees?|saw|seen|sighting|sightings|observes?|observed|watch(?:es|ed)?|spots?|spotted|encounters?|encountered|crosses|crossing|walks?|walking|runs?|running|standing)\b'); snd = ti.str.contains(r'\b(hears?|heard|vocalizations?|vocalization|screams?|howls?|knocks?|knocking|sounds?|whoops?|yells?|calls?|noises?)\b'); trk = ti.str.contains(r'\b(tracks?|footprints?|prints?|trackway)\b')
b['kind'] = np.where(vis, 'sighting', np.where(trk, 'tracks', np.where(snd, 'sounds', 'other')))
print('\n7. REPORT TYPES from titles:', b.kind.value_counts().to_dict()); print(pd.crosstab(b.kind, b.cls).to_string())
ex = b[b.dt.notna() & ~b.dt.dt.day.isin([1, 15])]
for kd in ['sighting', 'sounds', 'tracks', 'other']:
    cnts = b[b.kind == kd].fips.value_counts().reindex(d.index).fillna(0); Xk = sm.add_constant(Xc.drop(columns=[c for c in Xc.columns if c == 'const'], errors='ignore'))
    try:
        p0 = sm.Poisson(cnts, Xk).fit(disp=0, maxiter=300); mk_ = sm.NegativeBinomial(cnts, Xk).fit(start_params=np.r_[p0.params, 0.5], method='bfgs', maxiter=3000, disp=0, cov_type='cluster', cov_kwds={'groups': pd.factorize(d.state_abbr)[0]}); ci = np.exp(mk_.conf_int())
        s_ = ' | '.join('%s %.2f (%.2f to %.2f)' % (v, np.exp(mk_.params[v]), ci.loc[v, 0], ci.loc[v, 1]) for v in ['decid', 'everg', 'woodwet', 'water'])
    except Exception as err: s_ = 'model failed: %s' % err; mk_ = None
    sat = ex[ex.kind == kd]; ks = int((sat.dt.dt.dayofweek == 5).sum()); pA = (b[b.kind == kd].cls == 'A').mean()
    print('   %-9s reports %4d in model counties %d | Class A %.0f%% | Saturday %.1f%% of %d exact-dated | %s' % (kd, (b.kind == kd).sum(), int(cnts.sum()), 100 * pA, 100 * ks / max(len(sat), 1), len(sat), s_))
    if mk_ is not None:
        for v, nm in [('decid', 'Deciduous forest'), ('everg', 'Evergreen forest'), ('woodwet', 'Woody wetlands'), ('water', 'Open water')]: add('Land cover model by report type', '%s reports: %s' % (kd.capitalize(), nm), np.exp(mk_.params[v]), 1.0, int(cnts.sum()), mk_.pvalues[v], 'Multiplier per standard deviation, state held fixed, clustered by state; 95%% interval %.2f to %.2f; type assigned from keywords in the report title; n is reports' % (ci.loc[v, 0], ci.loc[v, 1]))
    add('Calendar by report type', '%s reports: Saturday share, %%' % kd.capitalize(), 100 * ks / max(len(sat), 1), 14.3, len(sat), st.binomtest(ks, len(sat), 1 / 7).pvalue if len(sat) else None, 'Exact-dated reports of this type; %.0f%% are Class A' % (100 * pA))
json.dump({'rows': rows}, open(R + 'sixth_pass_tests.json', 'w'), indent=1); pd.to_pickle(dict(b=b, d2=d2), C + 'sixth_pass_state.pkl'); print('\nsaved', len(rows))
