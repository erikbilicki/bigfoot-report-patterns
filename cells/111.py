# Checks 2 and 3: spatial filtering of the county land cover model, and out-of-sample prediction by region and by era
# status: succeeded | started: 2026-12-31T13:09:19.623Z

import os, sys, json, numpy as np, pandas as pd, scipy.stats as st, statsmodels.api as sm, warnings
from scipy.spatial import cKDTree
from matplotlib.path import Path
warnings.filterwarnings('ignore')
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; rng = np.random.default_rng(20270102)
rows = []
def add(group, label, value, expected, n, p, reading): rows.append(dict(id='v7s-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(n), p=None if p is None else float(p), reading=reading))
ns = {}; sys.argv = ['landcover_model.py', C, '/tmp/unused.json']; exec(open(C + 'landcover_model.py').read().split('rows = []')[0], ns); d = ns['d']; design = ns['design']; B6 = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']; SHOW = [('decid', 'Deciduous forest'), ('everg', 'Evergreen forest'), ('woodwet', 'Woody wetlands'), ('water', 'Open water')]
gj = json.load(open('/home/claude/nawac/counties.geojson')); cen = {}; polys = []
for f in gj['features']:
    rings = [np.asarray(p[0]) for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates'])]
    big = max(rings, key=len); cen[f['id']] = big.mean(0)
    for a in rings: polys.append((f['id'], Path(a), a.min(0), a.max(0)))
xy = np.array([cen[i] for i in d.index]); print('counties %d | centroids found %d' % (len(d), len(xy)))
lon, lat = np.radians(xy[:, 0]), np.radians(xy[:, 1]); P3 = np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
nb = cKDTree(P3).query(P3, 7)[1][:, 1:]; n = len(d); W = np.zeros((n, n)); W[np.repeat(np.arange(n), 6), nb.ravel()] = 1
def moran(e, perms=999):
    e = e - e.mean(); f = lambda v: (v * v[nb].mean(1)).sum() / (v * v).sum(); obs = f(e); nul = np.array([f(rng.permutation(e)) for _ in range(perms)]); return obs, (1 + (nul >= obs).sum()) / (perms + 1)
def nbfit(y, X, cluster=True):
    X = X if 'const' in X.columns else sm.add_constant(X, has_constant='add'); p0 = sm.Poisson(y, X).fit(disp=0, maxiter=300)
    kw = dict(cov_type='cluster', cov_kwds={'groups': pd.factorize(d.loc[X.index].state_abbr)[0]}) if cluster else {}
    return sm.NegativeBinomial(y, X).fit(start_params=np.r_[p0.params, 0.5], method='bfgs', maxiter=5000, disp=0, **kw), X
def pearson(m, X, y): mu = m.predict(X); a = m.params['alpha']; return (y - mu) / np.sqrt(mu + a * mu ** 2)
# ---------- 2. spatial filtering
X0 = design(d, B6); m0, X0c = nbfit(d.bfro, X0); I_raw = moran(np.log1p(d.bfro.values)); I0 = moran(pearson(m0, X0c, d.bfro).values)
print('\n2. SPATIAL FILTERING. Moran I (six nearest counties): log counts %.3f (p %.3f) | baseline model residuals %.3f (p %.3f) | converged %s' % (*I_raw, *I0, m0.mle_retvals['converged']))
Ws = (W + W.T) / 2; Mc = np.eye(n) - 1.0 / n; ev, EV = np.linalg.eigh(Mc @ Ws @ Mc); order = np.argsort(ev)[::-1]; ev, EV = ev[order], EV[:, order]; print('   eigenvectors with eigenvalue above a quarter of the largest: %d' % (ev > 0.25 * ev[0]).sum())
base = {v: np.exp(m0.params[v]) for v, _ in SHOW}
for v, nm in SHOW: ci = np.exp(m0.conf_int().loc[v]); add('Spatial filtering of the land cover model', nm + ': no spatial terms', np.exp(m0.params[v]), 1.0, n, m0.pvalues[v], 'Multiplier per standard deviation, state held fixed, clustered by state; 95%% interval %.2f to %.2f; residual Moran I %.3f' % (ci[0], ci[1], I0[0]))
for K in [25, 50, 100]:
    E = pd.DataFrame(EV[:, :K], index=d.index, columns=['ev%d' % i for i in range(K)]); mK, XK = nbfit(d.bfro, pd.concat([X0, E], axis=1)); IK = moran(pearson(mK, XK, d.bfro).values); ci = np.exp(mK.conf_int())
    print('   %3d Moran eigenvectors: residual Moran I %.3f (p %.3f) | AIC %.1f (baseline %.1f) | converged %s | ' % (K, *IK, mK.aic, m0.aic, mK.mle_retvals['converged']) + ' | '.join('%s %.2f (%.2f to %.2f) p %.2g' % (v, np.exp(mK.params[v]), ci.loc[v, 0], ci.loc[v, 1], mK.pvalues[v]) for v, _ in SHOW))
    for v, nm in SHOW: add('Spatial filtering of the land cover model', '%s: with %d Moran eigenvectors' % (nm, K), np.exp(mK.params[v]), round(float(base[v]), 3), n, mK.pvalues[v], 'Multiplier per standard deviation with %d spatial eigenvectors of the six-nearest-county graph added; expected column is the value without them; 95%% interval %.2f to %.2f, clustered by state; residual Moran I %.3f (p %.3f) against %.3f without; AIC %.1f against %.1f' % (K, ci.loc[v, 0], ci.loc[v, 1], IK[0], IK[1], I0[0], mK.aic, m0.aic))
# ---------- 3a. leave one region out
DIV = {'New England': 'CT ME MA NH RI VT', 'Middle Atlantic': 'NJ NY PA', 'East North Central': 'IL IN MI OH WI', 'West North Central': 'IA KS MN MO NE ND SD', 'South Atlantic': 'DE DC FL GA MD NC SC VA WV', 'East South Central': 'AL KY MS TN', 'West South Central': 'AR LA OK TX', 'Mountain': 'AZ CO ID MT NV NM UT WY', 'Pacific': 'CA OR WA'}
s2d = {s: k for k, v in DIV.items() for s in v.split()}; d['div'] = d.state_abbr.map(s2d); print('\n3a. LEAVE ONE REGION OUT (no state terms). counties without a division:', d['div'].isna().sum())
XF = design(d, B6, fe=False); XB = design(d, [], fe=False); res = []
for k in DIV:
    te = (d['div'] == k).values; out = {}
    for tag, X in [('land cover', XF), ('people and land only', XB)]:
        m, Xc_ = nbfit(d.bfro[~te], X[~te], cluster=False); Xt = sm.add_constant(X[te], has_constant='add')[Xc_.columns]; mu = m.predict(Xt); a = m.params['alpha']; kk = 1 / a
        out[tag] = (st.spearmanr(mu, d.bfro[te])[0], d.bfro[te].sum() / mu.sum(), st.nbinom.logpmf(d.bfro[te], kk, kk / (kk + mu)).mean())
    res.append((k, int(te.sum()), int(d.bfro[te].sum()), *out['land cover'], *out['people and land only']))
    print('   %-19s counties %4d reports %4d | land cover model: rank corr %.2f, observed/predicted %.2f, log score %.3f | people and land only: %.2f, %.2f, %.3f' % res[-1])
    add('Leave one region out', k + ': land cover model, rank correlation of predicted with observed', out['land cover'][0], round(float(out['people and land only'][0]), 3), int(te.sum()), None, 'Model fitted on the other eight census divisions, no state terms; expected column is the same for a model with people and land only; observed over predicted total %.2f (%.2f for people and land only); mean log score %.3f against %.3f; %d reports' % (out['land cover'][1], out['people and land only'][1], out['land cover'][2], out['people and land only'][2], int(d.bfro[te].sum())))
rr = np.array([x[3:] for x in res]); print('   mean rank corr: land cover %.2f, people and land %.2f | land cover higher in %d of 9 | log score higher in %d of 9 | observed/predicted ranges %.2f to %.2f' % (rr[:, 0].mean(), rr[:, 3].mean(), (rr[:, 0] > rr[:, 3]).sum(), (rr[:, 2] > rr[:, 5]).sum(), rr[:, 1].min(), rr[:, 1].max()))
add('Leave one region out', 'Mean rank correlation across nine divisions, land cover model', rr[:, 0].mean(), round(float(rr[:, 3].mean()), 3), 9, None, 'Expected column is the model with people and land only; land cover model higher in %d of 9 divisions by rank correlation and %d of 9 by log score; observed over predicted totals range %.2f to %.2f' % ((rr[:, 0] > rr[:, 3]).sum(), (rr[:, 2] > rr[:, 5]).sum(), rr[:, 1].min(), rr[:, 1].max()))
# ---------- 3b. fit on early reports, predict later ones
lo_ = np.array([p[2] for p in polys]); hi_ = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo_[:, 0] <= x) & (hi_[:, 0] >= x) & (lo_[:, 1] <= y) & (hi_[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021) & b.lat.between(24, 50) & b.lon.between(-125, -66)].copy(); b['fips'] = [county_of(x, y) for x, y in zip(b.lon, b.lat)]
early = b[b.year < 2000].fips.value_counts().reindex(d.index).fillna(0); late = b[b.year >= 2000].fips.value_counts().reindex(d.index).fillna(0); print('\n3b. FIT ON 1970-1999 (%d reports), PREDICT 2000-2021 (%d reports), with state terms' % (early.sum(), late.sum()))
out = {}
for tag, X in [('land cover', design(d, B6)), ('people and land only', design(d, []))]:
    m, Xc_ = nbfit(early, X, cluster=False); mu = m.predict(Xc_); out[tag] = st.spearmanr(mu, late)[0]; print('   %-22s rank corr of prediction with later counts %.3f' % (tag, out[tag]))
r_same = st.spearmanr(early, late)[0]; mL, XL = nbfit(late, design(d, B6)); ci = np.exp(mL.conf_int()); mE, XE = nbfit(early, design(d, B6)); ciE = np.exp(mE.conf_int())
print('   early counts themselves against later counts %.3f' % r_same); print('   coefficients early | late: ' + ' ; '.join('%s %.2f | %.2f' % (v, np.exp(mE.params[v]), np.exp(mL.params[v])) for v, _ in SHOW))
add('Fit on 1970 to 1999, predict 2000 to 2021', 'Land cover model: rank correlation of prediction with later county counts', out['land cover'], round(float(out['people and land only']), 3), n, None, 'Model with state terms fitted on %d reports before 2000 and compared with %d later reports; expected column is the model with people and land only; early counts themselves correlate with later counts at %.3f' % (early.sum(), late.sum(), r_same))
for v, nm in SHOW: add('Fit on 1970 to 1999, predict 2000 to 2021', nm + ': multiplier on reports from 2000 on', np.exp(mL.params[v]), round(float(np.exp(mE.params[v])), 3), n, mL.pvalues[v], 'Expected column is the multiplier on reports before 2000; 95%% intervals %.2f to %.2f (2000 on) and %.2f to %.2f (before 2000), clustered by state' % (ci.loc[v, 0], ci.loc[v, 1], ciE.loc[v, 0], ciE.loc[v, 1]))
json.dump({'rows': rows}, open(R + 'sixth_pass_spatial.json', 'w'), indent=1); print('saved', len(rows))
