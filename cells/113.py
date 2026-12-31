# Compositional land cover model, wider duplicate candidates between the two databases, and package versions
# status: succeeded | started: 2026-12-31T13:22:05.489Z

import os, sys, re, json, numpy as np, pandas as pd, scipy.stats as st, statsmodels.api as sm, warnings, importlib.metadata as md
warnings.filterwarnings('ignore')
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'
rows = []
def add(group, label, value, expected, n, p, reading): rows.append(dict(id='v8-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(n), p=None if p is None else float(p), reading=reading))
ns = {}; sys.argv = ['landcover_model.py', C, '/tmp/unused.json']; exec(open(C + 'landcover_model.py').read().split('rows = []')[0], ns); d = ns['d']; design = ns['design']; B6 = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']
LAB = {'decid': 'Deciduous forest', 'everg': 'Evergreen forest', 'mixed': 'Mixed forest', 'woodwet': 'Woody wetlands', 'marsh': 'Open marsh', 'water': 'Open water', 'other': 'All other land (crops, pasture, grass, shrub, built-up, barren)'}
def nbfit(y, X):
    X = X if 'const' in X.columns else sm.add_constant(X, has_constant='add'); p0 = sm.Poisson(y, X).fit(disp=0, maxiter=300)
    return sm.NegativeBinomial(y, X).fit(start_params=np.r_[p0.params, 0.5], method='bfgs', maxiter=5000, disp=0, cov_type='cluster', cov_kwds={'groups': pd.factorize(d.state_abbr)[0]})
# ---------- 1. compositional model
P = d[B6].astype(float).copy(); print('share columns range:', P.min().round(3).to_dict(), '| max row sum %.1f' % P.sum(1).max()); P['other'] = (100 - P.sum(1)).clip(lower=0)
zeros = (P <= 0.01).sum().to_dict(); P = P.clip(lower=0.01); P = P.div(P.sum(1), axis=0); L = np.log(P); D = P.shape[1]; parts = list(P.columns); base = design(d, []); m_sqrt = nbfit(d.bfro, design(d, B6))
print('\n1. COMPOSITIONAL MODEL: %d parts | counties with a part at or below 0.01%% (set to 0.01%%): %s' % (D, zeros))
for j in parts:
    order = [j] + [q for q in parts if q != j]; Z = pd.DataFrame({'ilr%d' % (k + 1): np.sqrt((D - k - 1) / (D - k)) * (L[order[k]] - L[order[k + 1:]].mean(1)) for k in range(D - 1)}, index=d.index)
    m = nbfit(d.bfro, pd.concat([base, Z], axis=1)); c = np.sqrt((D - 1) / D) * np.log(2); b = m.params['ilr1']; ci = m.conf_int().loc['ilr1']; v = np.exp(c * np.array([b, ci[0], ci[1]]))
    print('   %-62s doubling its share relative to the rest: x%.2f (%.2f to %.2f) p %.2g' % (LAB[j], v[0], v[1], v[2], m.pvalues['ilr1']))
    add('Compositional land cover model', LAB[j], v[0], 1.0, len(d), m.pvalues['ilr1'], 'Reports multiply by this when the share of this cover doubles relative to the geometric mean of the other six parts, with people, land, terrain and state held fixed; 95%% interval %.2f to %.2f, clustered by state' % (v[1], v[2]))
print('   AIC: compositional %.1f | square-root shares %.1f' % (m.aic, m_sqrt.aic)); add('Compositional land cover model', 'Model fit (AIC)', m.aic, round(float(m_sqrt.aic), 1), len(d), None, 'Expected column is the model with square-root shares used in the paper; lower is better')
# ---------- 2. wider duplicate candidates
nw = pd.read_csv(C + 'nawac_live_cases.csv', dtype={'case': str, 'fips': str}); nw = nw[nw.st.isin(['TX', 'OK', 'AR', 'LA']) & (nw.year <= 2020)].copy(); dj = json.load(open(C + 'nawac_bfro_duplicates.json')); dup = set(dj['likely_duplicates'])
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021) & b.state.isin(['Texas', 'Oklahoma', 'Arkansas', 'Louisiana'])].copy()
r = pd.read_csv('/home/claude/bfro_data/bfro_reports_geocoded.csv', low_memory=False)[['number', 'location_details', 'observed']].drop_duplicates('number'); b = b.merge(r, left_on='report', right_on='number', how='left')
def miles(la1, lo1, la2, lo2):
    a = np.radians([la1, lo1]); la2, lo2 = np.radians(la2), np.radians(lo2); h = np.sin((la2 - a[0]) / 2) ** 2 + np.cos(a[0]) * np.cos(la2) * np.sin((lo2 - a[1]) / 2) ** 2; return 3959 * 2 * np.arcsin(np.sqrt(h))
STOP = set('about after again along around before being could first from have having into near other over report reports reported saw seen sees their there these they this three through under were what when where which while with witness witnesses bigfoot sasquatch creature animal large hairy possible sighting sightings encounter encounters has had and the for that are two one his her man woman men'.split())
tok = lambda s: {w for w in re.findall(r'[a-z]{4,}', str(s).lower()) if w not in STOP}
print('\n2. WIDER DUPLICATE SEARCH: NAWAC %d (already matched %d) | BFRO %d' % (len(nw), nw.case.isin(dup).sum(), len(b)))
cand = []
for _, x in nw[~nw.case.isin(dup)].iterrows():
    q = b[(b.year - x.year).abs() <= 2]; dm = miles(x.lat, x.lon, q.lat.values, q.lon.values); q = q.assign(mi=dm); q = q[q.mi <= 25]; tx = tok(x.summary) | tok(x.vicinity)
    for _, y_ in q.iterrows():
        tb = tok(y_.title) | tok(y_.location_details); sh = tx & tb; cand.append(dict(case=x.case, nyear=int(x.year), ncounty=x.county, nsum=str(x.summary)[:95], vic=str(x.vicinity)[:22], report=int(y_.report), byear=int(y_.year), bcounty=str(y_.county)[:18], btitle=re.sub(r'^Report \d+: ', '', str(y_.title))[:110], mi=round(float(y_.mi), 1), shared=' '.join(sorted(sh))[:60], k=len(sh), vic_in=str(x.vicinity).lower() in (str(y_.title) + ' ' + str(y_.location_details)).lower() if len(str(x.vicinity)) > 3 else False))
cd = pd.DataFrame(cand); print('pairs within 25 miles and 2 years: %d, involving %d NAWAC cases' % (len(cd), cd.case.nunique()))
cd['score'] = cd.k + 2 * cd.vic_in + (cd.mi <= 5) + (cd.nyear == cd.byear); best = cd.sort_values(['score', 'mi'], ascending=[False, True]).drop_duplicates('case'); best.to_csv(C + 'dup_candidates_wide.csv', index=False)
print('NAWAC cases by best score:', best.score.value_counts().sort_index().to_dict())
pd.set_option('display.width', 400); pd.set_option('display.max_colwidth', 120)
for _, x in best[best.score >= 3].head(70).iterrows(): print('%s %d %-12s | %s [%s]\n      bfro %d %d %-14s %5.1f mi sc %d | %s | shared: %s' % (x.case, x.nyear, str(x.ncounty)[:12], x.nsum, x.vic, x.report, x.byear, x.bcounty, x.mi, x.score, x.btitle, x.shared))
# ---------- 3. versions
want = ['numpy', 'pandas', 'scipy', 'statsmodels', 'matplotlib', 'numpyro', 'jax', 'jaxlib', 'requests', 'openpyxl', 'patsy', 'packaging', 'python-dateutil']
print('\npython', sys.version.split()[0], {w: (md.version(w) if any(True for _ in [0]) else None) for w in want if any(dd.metadata['Name'].lower() == w for dd in md.distributions())})
open(C + 'freeze.txt', 'w').write('\n'.join(sorted('%s==%s' % (dd.metadata['Name'], dd.version) for dd in md.distributions() if dd.metadata['Name'])))
json.dump({'rows': rows}, open(R + 'seventh_pass_tests.json', 'w'), indent=1); print('saved', len(rows))
