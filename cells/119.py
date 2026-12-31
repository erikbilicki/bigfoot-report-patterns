# Version 0.9 checks, part 1: forest inventory audit, forest by population interaction, state spread test,
# status: succeeded | started: 2026-12-31T14:31:25.744Z

import json as _json, os as _os
MATCHED = _json.load(open(_os.environ['CS_WORKDIR'] + '/.cache/nawac_matched_cases.json'))   # NAWAC case numbers judged to match a BFRO report; kept out of the public archive, available on request
# compositional model sensitivity, prediction error measures, and a title search for duplicates with no year limit
import os, sys, re, json, numpy as np, pandas as pd, scipy.stats as st, statsmodels.api as sm, warnings
from matplotlib.path import Path
warnings.filterwarnings('ignore')
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; rng = np.random.default_rng(20270105); rows = []
def add(group, label, value, expected, n, p, reading): rows.append(dict(id='v9-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(n), p=None if p is None else float(p), reading=reading))
def nbfit(y, X, groups=None):
    X = sm.add_constant(X.loc[:, X.std() > 0], has_constant='add'); p0 = sm.Poisson(y, X).fit(disp=0, maxiter=300); kw = dict(cov_type='cluster', cov_kwds={'groups': groups}) if groups is not None else {}
    return sm.NegativeBinomial(y, X).fit(start_params=np.r_[p0.params, 0.5], method='bfgs', maxiter=5000, disp=0, **kw), X
# ---------- 1. forest inventory audit
nf = {}; sys.argv = ['county_forest.py', '/tmp/unused.json', C.rstrip('/')]; exec(open(C + 'county_forest.py').read().split('def add(')[0], nf); c = nf['c']; dF = nf['d']
f = pd.read_csv('/home/claude/county_data/forest/forest_merged.csv', dtype={'state_cnty_fips': str}).set_index('state_cnty_fips'); f = f[~f.index.duplicated()]
miss = c[c.forest.isna()]; inf = miss.index.isin(f.index); fz = f.reindex(miss.index)
zero = inf & (fz.foresland_acres.fillna(0).values <= 0) & (fz.sampledlandwater_acres.fillna(0).values > 0); nosamp = inf & ~zero
print('1. FOREST INVENTORY AUDIT: counties in the lower 48: %d | in the forest model: %d | left out: %d' % (len(c), len(dF), len(miss)))
print('   left out because the inventory row shows zero forest acres on sampled land: %d | row present but no sampled area: %d | no row in the inventory layers: %d' % (zero.sum(), nosamp.sum(), (~inf).sum()))
print('   left-out counties by state:', miss.state_abbr.value_counts().head(12).to_dict()); print('   reports in left-out counties: %d | of those, in zero-forest counties: %d' % (miss.bfro.sum(), miss.bfro[zero].sum()))
print('   no-row counties by state:', miss.state_abbr[~inf].value_counts().head(10).to_dict())
z = lambda s: (s - s.mean()) / s.std()
def forest_fit(d2, extra=None):
    X0 = pd.DataFrame({'pop': z(np.log(d2.population_2020.clip(lower=1))), 'land': z(np.log(d2.land_area_sqmi)), 'water': z(np.log1p(d2.water_pct)), 'relief': z(np.log1p(d2.relief_ft)), 'city': z(np.log1p(d2.city_mi)), 'forest': z(d2.forest)}); X0['forest_pts'] = d2.forest
    if extra: X0[extra] = X0['pop'] * X0['forest']
    FE = pd.get_dummies(d2.state_abbr, drop_first=True, dtype=float); X = pd.concat([X0.drop(columns='forest_pts'), FE], axis=1); return nbfit(d2.bfro, X, pd.factorize(d2.state_abbr)[0]), d2.forest.std()
(m1, _), sd1 = forest_fit(dF); c2 = c.copy(); c2.loc[miss.index[zero], 'forest'] = 0.0; d0 = c2[c2.forest.notna()]; (m2, _), sd2 = forest_fit(d0)
for tag, m, sd, dd in [('as in the paper (zero-forest counties left out)', m1, sd1, dF), ('with zero-forest counties kept at 0%', m2, sd2, d0)]:
    ci = np.exp(m.conf_int().loc['forest']); print('   forest, %-48s counties %d reports %d | x%.2f per SD (%.1f points) (%.2f to %.2f)' % (tag, len(dd), dd.bfro.sum(), np.exp(m.params['forest']), sd, ci[0], ci[1]))
    add('Forest inventory audit', 'Forest multiplier per standard deviation, ' + tag, np.exp(m.params['forest']), None, len(dd), m.pvalues['forest'], '95%% interval %.2f to %.2f clustered by state; one standard deviation is %.1f points; %d reports' % (ci[0], ci[1], sd, dd.bfro.sum()))
add('Forest inventory audit', 'Counties left out of the forest model', len(miss), None, len(c), None, '%d have an inventory row with zero forest acres; %d have a row with no sampled area; %d have no row; they hold %d reports' % (zero.sum(), nosamp.sum(), (~inf).sum(), miss.bfro.sum()))
# ---------- 2. forest by population interaction
(m3, _), _ = forest_fit(dF, 'pop_x_forest'); ci = np.exp(m3.conf_int().loc['pop_x_forest']); print('\n2. INTERACTION: population x forest multiplier %.2f (%.2f to %.2f) p %.3g | AIC %.1f against %.1f without' % (np.exp(m3.params['pop_x_forest']), ci[0], ci[1], m3.pvalues['pop_x_forest'], m3.aic, m1.aic))
for q, lab in [(-1, 'one SD less populous'), (0, 'average population'), (1, 'one SD more populous')]: print('   forest multiplier per SD in a county %-22s x%.2f' % (lab, np.exp(m3.params['forest'] + q * m3.params['pop_x_forest'])))
add('Forest by population interaction', 'Interaction multiplier (population x forest, both standardized)', np.exp(m3.params['pop_x_forest']), 1.0, len(dF), m3.pvalues['pop_x_forest'], '95%% interval %.2f to %.2f clustered by state; forest multiplier per SD is %.2f at one SD below average population, %.2f at average, %.2f at one SD above; AIC %.1f against %.1f' % (ci[0], ci[1], np.exp(m3.params['forest'] - m3.params['pop_x_forest']), np.exp(m3.params['forest']), np.exp(m3.params['forest'] + m3.params['pop_x_forest']), m3.aic, m1.aic))
# ---------- 3. do states differ more than the model allows
X0 = nf['X0']; FO = nf['FO']; FE = nf['FE']; mfe, _ = nbfit(dF.bfro, pd.concat([X0, FO, FE], axis=1)); mno, Xno = nbfit(dF.bfro, pd.concat([X0, FO], axis=1)); lr = 2 * (mfe.llf - mno.llf); dfree = len(mfe.params) - len(mno.params); plr = st.chi2.sf(lr, dfree)
mu = mno.predict(Xno); kk = 1 / mno.params['alpha']; sims = rng.negative_binomial(kk, kk / (kk + mu.values), (2000, len(mu))); stt = dF.state.values; S = pd.DataFrame(sims.T).groupby(stt).sum().T; E_ = mu.groupby(stt).sum(); ratio_s = S / E_; obs = dF.groupby('state').bfro.sum() / E_
spread_obs = np.log(obs[obs > 0]).std(); spread_sim = np.log(ratio_s.clip(lower=0.01)).std(1); print('\n3. STATES: likelihood ratio test of state terms: chi2 %.1f on %d df, p %.2g | SD of log state ratios observed %.2f, simulated under the model without state terms median %.2f (max of 2,000: %.2f)' % (lr, dfree, plr, spread_obs, spread_sim.median(), spread_sim.max()))
for s in ['Washington', 'Illinois', 'Ohio', 'Florida', 'Michigan', 'Wisconsin', 'Minnesota', 'Vermont', 'Maine']:
    lo, hi = np.percentile(ratio_s[s], [2.5, 97.5]); print('   %-11s observed ratio %.2f | range expected from county-level chance alone %.2f to %.2f' % (s, obs[s], lo, hi)); add('State ratios against chance', s, obs[s], 1.0, int((stt == s).sum()), float(((ratio_s[s] >= obs[s]).mean() if obs[s] > 1 else (ratio_s[s] <= obs[s]).mean())), 'Observed over expected reports, model with people, land and forest and no state terms; under that model 95%% of simulated ratios fall between %.2f and %.2f; p is the one-sided simulated share as extreme' % (lo, hi))
add('State ratios against chance', 'Likelihood ratio test of state terms', lr, None, len(dF), plr, 'chi-square on %d degrees of freedom; SD of log state ratios %.2f observed against a simulated median of %.2f and maximum of %.2f in 2,000 draws' % (dfree, spread_obs, spread_sim.median(), spread_sim.max()))
# ---------- 4. compositional model sensitivity and substitution
ns = {}; sys.argv = ['landcover_model.py', C, '/tmp/unused.json']; exec(open(C + 'landcover_model.py').read().split('rows = []')[0], ns); d = ns['d']; design = ns['design']; B6 = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']; g = pd.factorize(d.state_abbr)[0]
base = design(d, []); P0 = d[B6].astype(float).copy(); P0['other'] = (100 - P0.sum(1)).clip(lower=0); parts = list(P0.columns); Dn = len(parts); print('\n4. COMPOSITIONAL MODEL: floor on small shares, multiplier per doubling relative to the rest')
def ilr(Pm, first):
    L = np.log(Pm); order = [first] + [q for q in parts if q != first]; return pd.DataFrame({'ilr%d' % (k + 1): np.sqrt((Dn - k - 1) / (Dn - k)) * (L[order[k]] - L[order[k + 1:]].mean(1)) for k in range(Dn - 1)}, index=Pm.index)
for fl in [0.001, 0.01, 0.1, 0.5]:
    Pm = P0.clip(lower=fl); Pm = Pm.div(Pm.sum(1), axis=0); out = []
    for j in ['woodwet', 'water', 'decid', 'everg', 'marsh']:
        m, _ = nbfit(d.bfro, pd.concat([base, ilr(Pm, j)], axis=1), g); cc = np.sqrt((Dn - 1) / Dn) * np.log(2); ci = m.conf_int().loc['ilr1']; v = np.exp(cc * np.array([m.params['ilr1'], ci[0], ci[1]])); out.append('%s %.2f (%.2f to %.2f) p %.2g' % (j, v[0], v[1], v[2], m.pvalues['ilr1']))
        if j in ('woodwet', 'water'): add('Compositional model, floor on small shares', '%s, floor %.3f%%' % ({'woodwet': 'Woody wetlands', 'water': 'Open water'}[j], fl), v[0], 1.0, len(d), m.pvalues['ilr1'], 'Multiplier per doubling of the share relative to the other six parts; 95%% interval %.2f to %.2f clustered by state; %d counties had this part at or below the floor' % (v[1], v[2], (P0[j] <= fl).sum()))
    print('   floor %.3f%% (AIC %.1f): ' % (fl, m.aic) + ' | '.join(out))
Pm = P0.clip(lower=0.01); Pm = Pm.div(Pm.sum(1), axis=0); mC, XC = nbfit(d.bfro, pd.concat([base, ilr(Pm, 'decid')], axis=1), g); mS, XS = nbfit(d.bfro, design(d, B6), g); med = Pm.median(); med = med / med.sum(); print('   median county composition (%):', (100 * med).round(1).to_dict())
bi = [q for q in mC.params.index if q.startswith('ilr')]; V = mC.cov_params().loc[bi, bi].values; bb = mC.params[bi].values
for j in ['decid', 'everg', 'woodwet', 'water']:
    new = med.copy(); new[j] += 0.10; new['other'] -= 0.10; dz = (ilr(pd.DataFrame([new]), 'decid').values - ilr(pd.DataFrame([med]), 'decid').values).ravel(); est = dz @ bb; se = np.sqrt(dz @ V @ dz)
    print('   move 10 points of other land to %-8s reports x%.2f (%.2f to %.2f), from the median county' % (j, np.exp(est), np.exp(est - 1.96 * se), np.exp(est + 1.96 * se))); add('Compositional model, substitution', 'Ten points of other land replaced by ' + {'decid': 'deciduous forest', 'everg': 'evergreen forest', 'woodwet': 'woody wetlands', 'water': 'open water'}[j], np.exp(est), 1.0, len(d), float(2 * st.norm.sf(abs(est / se))), 'From the median county composition (%.1f%% of this cover, %.1f%% other land); 95%% interval %.2f to %.2f clustered by state' % (100 * med[j], 100 * med['other'], np.exp(est - 1.96 * se), np.exp(est + 1.96 * se)))
# ---------- 5. prediction error measures
DIV = {'New England': 'CT ME MA NH RI VT', 'Middle Atlantic': 'NJ NY PA', 'East North Central': 'IL IN MI OH WI', 'West North Central': 'IA KS MN MO NE ND SD', 'South Atlantic': 'DE DC FL GA MD NC SC VA WV', 'East South Central': 'AL KY MS TN', 'West South Central': 'AR LA OK TX', 'Mountain': 'AZ CO ID MT NV NM UT WY', 'Pacific': 'CA OR WA'}
s2d = {s: k for k, v in DIV.items() for s in v.split()}; dv = d.state_abbr.map(s2d)
def auc(score, pos):
    r = st.rankdata(score); n1 = pos.sum(); n0 = len(pos) - n1; return (r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan
def measures(y, mu, a):
    k_ = 1 / a; lo = st.nbinom.ppf(0.025, k_, k_ / (k_ + mu)); hi = st.nbinom.ppf(0.975, k_, k_ / (k_ + mu)); p0 = st.nbinom.pmf(0, k_, k_ / (k_ + mu)); yv = np.asarray(y)
    return dict(rank=st.spearmanr(mu, yv)[0], mae=np.abs(yv - mu).mean(), mae0=np.abs(yv - yv.mean()).mean(), oe=yv.sum() / mu.sum(), logs=st.nbinom.logpmf(yv, k_, k_ / (k_ + mu)).mean(), cover=((yv >= lo) & (yv <= hi)).mean(), zero_obs=(yv == 0).mean(), zero_pred=p0.mean(), auc0=auc(-p0, yv > 0))
print('\n5. PREDICTION ERROR, leave one census division out (no state terms): land cover model | people and land only'); allm = {'land cover': [], 'people and land only': []}
for k in DIV:
    te = (dv == k).values
    for tag, X in [('land cover', design(d, B6, fe=False)), ('people and land only', design(d, [], fe=False))]:
        m, Xc_ = nbfit(d.bfro[~te], X[~te]); Xt = sm.add_constant(X[te], has_constant='add')[Xc_.columns]; r = measures(d.bfro[te], m.predict(Xt).values, m.params['alpha']); r['n'] = int(te.sum()); allm[tag].append(r)
    a_, b_ = allm['land cover'][-1], allm['people and land only'][-1]
    print('   %-19s rank %.2f|%.2f  mean abs error %.2f|%.2f (%.2f if every county got the division mean)  obs/pred %.2f|%.2f  log score %.3f|%.3f  95%% coverage %.2f|%.2f  zero share obs %.2f pred %.2f|%.2f  any-report AUC %.2f|%.2f' % (k, a_['rank'], b_['rank'], a_['mae'], b_['mae'], a_['mae0'], a_['oe'], b_['oe'], a_['logs'], b_['logs'], a_['cover'], b_['cover'], a_['zero_obs'], a_['zero_pred'], b_['zero_pred'], a_['auc0'], b_['auc0']))
A_ = pd.DataFrame(allm['land cover']); B_ = pd.DataFrame(allm['people and land only']); w = A_.n / A_.n.sum()
for key, lab in [('mae', 'Mean absolute error, reports per county'), ('cover', 'Share of counties inside the 95% predictive interval'), ('auc0', 'Any report or none: area under the curve'), ('logs', 'Mean log score')]:
    va, vb = (A_[key] * w).sum(), (B_[key] * w).sum(); print('   county-weighted %-52s land cover %.3f | people and land only %.3f' % (lab, va, vb)); add('Leave one division out, error measures', lab, va, round(float(vb), 3), int(A_.n.sum()), None, 'County-weighted mean over nine held-out census divisions; expected column is the model with people and land only; land cover model better in %d of 9 divisions; mean absolute error if every county got its division mean: %.3f' % (((A_[key] < B_[key]) if key == 'mae' else (A_[key] > B_[key])).sum(), (A_.mae0 * w).sum()))
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for ft in gj['features']:
    for p in ([ft['geometry']['coordinates']] if ft['geometry']['type'] == 'Polygon' else ft['geometry']['coordinates']): a = np.asarray(p[0]); polys.append((ft['id'], Path(a), a.min(0), a.max(0)))
lo_ = np.array([p[2] for p in polys]); hi_ = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo_[:, 0] <= x) & (hi_[:, 0] >= x) & (lo_[:, 1] <= y) & (hi_[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
ball = pd.read_csv('/home/claude/build/bfro_sightings.csv'); ball = ball[(ball.year >= 1970) & (ball.year <= 2021)].copy(); b = ball[ball.lat.between(24, 50) & ball.lon.between(-125, -66)].copy(); b['fips'] = [county_of(x, y) for x, y in zip(b.lon, b.lat)]
early = b[b.year < 2000].fips.value_counts().reindex(d.index).fillna(0); late = b[b.year >= 2000].fips.value_counts().reindex(d.index).fillna(0); sc = late.sum() / early.sum(); print('   retrospective check in time: fit on %d reports before 2000, compare with %d from 2000 on; predictions scaled by %.2f (ratio of totals)' % (early.sum(), late.sum(), sc))
for tag, X in [('land cover', design(d, B6)), ('people and land only', design(d, []))]:
    m, Xc_ = nbfit(early, X); r = measures(late, m.predict(Xc_).values * sc, m.params['alpha']); print('   %-22s rank %.3f  mean abs error %.2f (%.2f for the mean)  log score %.3f  95%% coverage %.3f  zero share obs %.2f pred %.2f  any-report AUC %.3f' % (tag, r['rank'], r['mae'], r['mae0'], r['logs'], r['cover'], r['zero_obs'], r['zero_pred'], r['auc0']))
    add('Fit before 2000, compare from 2000 on, error measures', tag + ': mean absolute error, reports per county', r['mae'], round(float(r['mae0']), 3), len(d), None, 'Predictions scaled by the ratio of totals (%.2f); expected column is the error of giving every county the mean; 95%% predictive coverage %.3f; share of zero counties %.2f observed, %.2f predicted; any-report AUC %.3f; log score %.3f. Land cover and population are measured after many of the events, so this is a retrospective check, not a forecast' % (sc, r['cover'], r['zero_obs'], r['zero_pred'], r['auc0'], r['logs']))
e_ = early.values; r = dict(mae=np.abs(late.values - e_ * sc).mean()); print('   early counts scaled, as the prediction: mean abs error %.2f' % r['mae'])
# ---------- 6. duplicate search by title with no year limit
nw = pd.read_csv(C + 'nawac_live_cases.csv', dtype={'case': str, 'fips': str}); nw = nw[nw.st.isin(['TX', 'OK', 'AR', 'LA']) & (nw.year <= 2020)].copy(); dup = set(json.load(open(C + 'nawac_bfro_duplicates.json'))['likely_duplicates']); known = dup | set(MATCHED['known_before_title_search'])
b4 = ball[ball.state.isin(['Texas', 'Oklahoma', 'Arkansas', 'Louisiana'])].copy()
STOP = set('about after again along around before being could first from have having into near other over report reports reported saw seen sees their there these they this three through under were what when where which while with witness witnesses bigfoot sasquatch creature animal large hairy possible sighting sightings encounter encounters has had and the for that are two one his her man woman men'.split()); tok = lambda s: {w_ for w_ in re.findall(r'[a-z]{4,}', str(s).lower()) if w_ not in STOP}
def miles(la1, lo1, la2, lo2):
    a = np.radians([la1, lo1]); la2, lo2 = np.radians(la2), np.radians(lo2); h = np.sin((la2 - a[0]) / 2) ** 2 + np.cos(a[0]) * np.cos(la2) * np.sin((lo2 - a[1]) / 2) ** 2; return 3959 * 2 * np.arcsin(np.sqrt(h))
bt = [tok(re.sub(r'^Report \d+: ', '', str(t))) for t in b4.title]; cand = []
for _, x in nw[~nw.case.isin(known)].iterrows():
    tx = tok(x.summary); dm = miles(x.lat, x.lon, b4.lat.values, b4.lon.values)
    for i in np.where(dm <= 40)[0]:
        sh = tx & bt[i]; jac = len(sh) / max(1, len(tx | bt[i]))
        if len(sh) >= 3 and jac >= 0.4: cand.append((x.case, int(x.year), str(x.summary)[:90], int(b4.report.values[i]), int(b4.year.values[i]), re.sub(r'^Report \d+: ', '', str(b4.title.values[i]))[:90], round(float(dm[i]), 1), round(jac, 2)))
print('\n6. TITLE SEARCH WITH NO YEAR LIMIT (within 40 miles, 3+ shared title words, word overlap 0.4+), cases not already matched: %d candidates; total NAWAC cases %d, already matched %d' % (len(cand), len(nw), nw.case.isin(known).sum()))
for q in sorted(cand, key=lambda q: -q[-1]): print('   %s %d | %s || B%d %d | %s | %.0f mi | overlap %.2f' % q)
pd.DataFrame(cand, columns=['case', 'nyear', 'nsum', 'report', 'byear', 'btitle', 'mi', 'jac']).to_csv(C + 'dup_candidates_noyear.csv', index=False)
json.dump({'rows': rows}, open(R + 'eighth_pass_tests.json', 'w'), indent=1); print('\nsaved', len(rows), 'rows')
