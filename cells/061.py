# Run the three review tests: equal-sample era agreement, duplicate incidents, and 2001 land cover
# status: succeeded | started: 2026-12-31T05:00:29.996Z

import os, sys, re, json, html, numpy as np, pandas as pd, scipy.stats as st
from matplotlib.path import Path
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; rng = np.random.default_rng(20261230)
FOUR = {'48': 'Texas', '40': 'Oklahoma', '05': 'Arkansas', '22': 'Louisiana'}
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']):
        a = np.asarray(p[0]); polys.append((f['id'], Path(a), a.min(0), a.max(0)))
lo = np.array([p[2] for p in polys]); hi = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
ball = pd.read_csv('/home/claude/build/bfro_sightings.csv'); ball = ball[(ball.year >= 1970) & (ball.year <= 2021)].copy(); ball['fips'] = [county_of(x, y) for x, y in zip(ball.lon, ball.lat)]
b = ball[ball.state.isin(FOUR.values()) & ball.fips.notna()].copy()
nw = pd.DataFrame(json.load(open(R + 'nawac_history.json'))['rows']); nw = nw[nw.state.isin(FOUR.values())].copy(); nw['year'] = pd.to_numeric(nw.event_date.astype(str).str[:4]); nw['fips'] = [county_of(x, y) for x, y in zip(nw.lon, nw.lat)]; nw = nw.dropna(subset=['fips'])
t = pd.read_csv(C + 'county_model_table.csv', dtype={'fips': str}); t = t[t.fips.str[:2].isin(FOUR)].set_index('fips'); IX = t.index
print('four states: counties %d | BFRO %d | NAWAC %d' % (len(t), len(b), len(nw)))
rows = []
def add(group, label, value, expected, n, p, reading): rows.append(dict(id='rev-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(n), p=None if p is None else float(p), reading=reading))
cnt = lambda fips: pd.Series(fips).value_counts().reindex(IX).fillna(0).values
rho = lambda x, y: st.spearmanr(x, y)[0]

# ================= TEST A: is same-era agreement higher than cross-era agreement once the samples are the same size?
B = {'early': b[b.year < 2000].fips.values, 'mid': b[b.year.between(2000, 2005)].fips.values, 'late': b[b.year >= 2006].fips.values}
N = {'early': nw[nw.year < 2000].fips.values, 'mid': nw[nw.year.between(2000, 2005)].fips.values, 'late': nw[nw.year >= 2006].fips.values}
print('\nTEST A. reports per era, BFRO:', {k: len(v) for k, v in B.items()}, '| NAWAC:', {k: len(v) for k, v in N.items()})
m = min(len(v) for v in list(B.values()) + list(N.values())); print('every era thinned at random to %d reports per collection, 2,000 draws' % m)
pairs = [('early', 'early'), ('mid', 'mid'), ('late', 'late'), ('early', 'late'), ('late', 'early'), ('early', 'mid'), ('mid', 'early'), ('mid', 'late'), ('late', 'mid')]
full = {pq: rho(cnt(B[pq[0]]), cnt(N[pq[1]])) for pq in pairs}
draws = {pq: [] for pq in pairs}; diff = []
for _ in range(2000):
    tb = {k: cnt(rng.choice(v, m, replace=False)) for k, v in B.items()}; tn = {k: cnt(rng.choice(v, m, replace=False)) for k, v in N.items()}
    r = {pq: rho(tb[pq[0]], tn[pq[1]]) for pq in pairs}
    for pq in pairs: draws[pq].append(r[pq])
    diff.append(np.mean([r[pq] for pq in pairs[:3]]) - np.mean([r[pq] for pq in pairs[3:]]))
for pq in pairs:
    d = np.array(draws[pq]); kind = 'same era' if pq[0] == pq[1] else 'different eras'
    print('  BFRO %-5s x NAWAC %-5s (%s): all reports %.3f | at %d each: mean %.3f, middle 95%% of draws %.3f to %.3f' % (pq[0], pq[1], kind, full[pq], m, d.mean(), *np.percentile(d, [2.5, 97.5])))
    add('Era agreement at equal sample size', 'BFRO %s against NAWAC %s (%s)' % (pq[0], pq[1], kind), d.mean(), round(float(full[pq]), 3), len(IX), None, 'Mean rank correlation over 2,000 random thinnings to %d reports per collection; middle 95%% of draws %.3f to %.3f; expected column holds the value with all reports. Early is before 2000, mid is 2000 to 2005, late is 2006 and later' % (m, *np.percentile(d, [2.5, 97.5])))
diff = np.array(diff); print('  same-era mean minus different-era mean, across thinnings: %.3f (middle 95%% %.3f to %.3f); share of draws at or below zero %.3f' % (diff.mean(), *np.percentile(diff, [2.5, 97.5]), (diff <= 0).mean()))
# uncertainty from which counties are in the sample: resample counties, one thinning per resample
bd = []
for _ in range(2000):
    k = rng.integers(0, len(IX), len(IX)); tb = {q: cnt(rng.choice(v, m, replace=False))[k] for q, v in B.items()}; tn = {q: cnt(rng.choice(v, m, replace=False))[k] for q, v in N.items()}
    r = {pq: rho(tb[pq[0]], tn[pq[1]]) for pq in pairs}; bd.append(np.mean([r[pq] for pq in pairs[:3]]) - np.mean([r[pq] for pq in pairs[3:]]))
bd = np.array(bd); print('  with counties resampled as well: difference %.3f, 95%% interval %.3f to %.3f, share at or below zero %.3f' % (bd.mean(), *np.percentile(bd, [2.5, 97.5]), (bd <= 0).mean()))
add('Era agreement at equal sample size', 'Same-era mean minus different-era mean', bd.mean(), 0.0, len(IX), float((bd <= 0).mean()), 'Three same-era pairs against six different-era pairs, every era thinned to %d reports; 95%% interval %.3f to %.3f from 2,000 resamples of counties; p is the share of resamples at or below zero' % (m, *np.percentile(bd, [2.5, 97.5])))

# ================= TEST B: the same incident in both collections
raw = pd.read_csv('/home/claude/bfro_data/bfro_reports_geocoded.csv', low_memory=False); txt = dict(zip(raw.number.astype('Int64').astype(str), raw.observed.fillna('').astype(str)))
b['text'] = b.report.astype(str).map(txt).fillna('')
page = open('/home/claude/nawac/live/data.html', encoding='utf-8', errors='replace').read()
cells = [[html.unescape(re.sub(r'<[^>]+>', '', c)).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r_, flags=re.S)] for r_ in re.findall(r'<tr[^>]*>(.*?)</tr>', page, flags=re.S)]
obs = {c[0]: c[6] for c in cells if re.fullmatch(r'\d{8}', c[0])}; ttl = {c[0]: c[5] for c in cells if re.fullmatch(r'\d{8}', c[0])}
nw['case'] = nw.id.str[-8:]; nw['text'] = nw.case.map(obs).fillna(''); nw['ttl'] = nw.case.map(ttl).fillna('')
STOP = set('about after again there their where which would could should other these those something anything because before behind between through while still being never looked could around thought started nothing walked little people right heard sound sounds night woods trees creature animal'.split())
words = lambda s: {w for w in re.findall(r'[a-z]{5,}', s.lower()) if w not in STOP}
b['w'] = b.text.map(words); nw['w'] = nw.text.map(words)
cand = []
for i, n_ in nw.iterrows():
    for j, q in b[(b.fips == n_.fips) & ((b.year - n_.year).abs() <= 1)].iterrows():
        u = len(n_.w | q.w); jac = len(n_.w & q.w) / u if u else 0.0; cand.append((jac, len(n_.w & q.w), n_.case, int(n_.year), n_.ttl[:70], int(q.report), int(q.year), str(q.title)[:70], n_.fips))
cd = pd.DataFrame(cand, columns=['jaccard', 'shared', 'nawac', 'ny', 'nawac_title', 'bfro', 'by', 'bfro_title', 'fips']).sort_values('jaccard', ascending=False)
# what similarity do two unrelated reports reach? pairs from different counties, same four states
bw = b.w.values; nww = nw.w.values; base = []
for _ in range(20000):
    x = bw[rng.integers(len(bw))]; y = nww[rng.integers(len(nww))]; u = len(x | y); base.append(len(x & y) / u if u else 0.0)
base = np.array(base); thr = np.percentile(base, 99.9)
print('\nTEST B. NAWAC reports with a BFRO report in the same county within one year: %d of %d (candidate pairs %d)' % (cd.nawac.nunique(), len(nw), len(cd)))
print('word overlap of unrelated report pairs: median %.3f, 99th percentile %.3f, 99.9th %.3f' % (np.median(base), np.percentile(base, 99), thr))
hi_ = cd[cd.jaccard > thr]; print('candidate pairs above the 99.9th percentile of unrelated pairs: %d, covering %d NAWAC reports' % (len(hi_), hi_.nawac.nunique()))
print(cd.head(14)[['jaccard', 'shared', 'nawac', 'ny', 'nawac_title', 'bfro', 'by', 'bfro_title']].round(3).to_string(index=False))
same = cd[cd.ny == cd.by]; drop_all = set(same.nawac); drop_hi = set(hi_.nawac)
x = cnt(b.fips.values); Z = [np.log(t.population_2020.values), np.log(t.exp1.values)]
def partial(x, y, Z):
    Rk = lambda v: st.rankdata(v); Zr = np.c_[np.ones(len(x)), *[Rk(z) for z in Z]]
    rx = Rk(x) - Zr @ np.linalg.lstsq(Zr, Rk(x), rcond=None)[0]; ry = Rk(y) - Zr @ np.linalg.lstsq(Zr, Rk(y), rcond=None)[0]; return np.corrcoef(rx, ry)[0, 1]
for lab, dr in [('all NAWAC reports', set()), ('likely duplicates removed (text overlap above unrelated pairs)', drop_hi), ('every NAWAC report sharing a county and year with a BFRO report removed (upper bound)', drop_all)]:
    y = cnt(nw[~nw.case.isin(dr)].fips.values); r0 = rho(x, y); rp = partial(x, y, Z)
    print('  agreement, %s: NAWAC %d, raw %.3f, adjusted %.3f' % (lab, int(y.sum()), r0, rp))
    add('Agreement with possible duplicate incidents removed', lab[0].upper() + lab[1:], r0, round(float(rp), 3), len(IX), st.spearmanr(x, y)[1], 'Rank correlation of BFRO and NAWAC county counts, four states, all years; expected column holds the value after removing population and model expectation; NAWAC reports used %d' % int(y.sum()))

# ================= TEST C: land cover of 2001 in place of 2021
sys.argv = ['landcover_model.py', C, '/tmp/unused.json']; _b = b; exec(open(C + 'landcover_model.py').read().split('rows = []')[0]); b = _b
LC = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']; CODE = dict(decid=41, everg=42, mixed=43, woodwet=90, marsh=95, water=11)
d01 = d.copy()
for v, k in CODE.items(): d01[v] = (100 * lc['PROP_%d_2001' % k]).reindex(d.index)
print('\nTEST C. counties %d | rank correlation of 2001 and 2021 shares:' % len(d), {v: round(float(st.spearmanr(d[v], d01[v])[0]), 3) for v in LC}, '| median absolute change, points:', {v: round(float((d[v] - d01[v]).abs().median()), 2) for v in LC})
early = ball[ball.year < 2000].groupby('fips').size().reindex(d.index).fillna(0).astype(int); late = ball[ball.year >= 2010].groupby('fips').size().reindex(d.index).fillna(0).astype(int)
for lab, y in [('All reports, 1970 to 2021', d.bfro), ('Reports before 2000', early), ('Reports 2010 to 2021', late)]:
    out = {}
    for yr, dd in [('2021', d), ('2001', d01)]:
        mm = fit(y, design(dd, LC)); out[yr] = (mm, {v: float(np.exp(mm.params[v])) for v in LC})
    print('  %s (%d reports): 2021 cover AIC %.1f, 2001 cover AIC %.1f' % (lab, y.sum(), out['2021'][0].aic, out['2001'][0].aic)); print('     2021:', {v: round(e, 2) for v, e in out['2021'][1].items()}); print('     2001:', {v: round(e, 2) for v, e in out['2001'][1].items()})
    for v in ['decid', 'everg', 'woodwet', 'water']: add('Land cover of 2001 against 2021', '%s: %s' % (lab, LAB[v]), out['2001'][1][v], round(out['2021'][1][v], 3), len(d), float(out['2001'][0].pvalues[v]), 'Multiplier per standard deviation with 2001 land cover; expected column holds the same with 2021 land cover; model fit (AIC) %.1f with 2001 cover against %.1f with 2021' % (out['2001'][0].aic, out['2021'][0].aic))
meta = [{'label': 'Purpose', 'value': 'Three tests asked for by independent reviewers of the draft paper, run on 2026-12-30 after the reviews: era agreement at equal sample size, agreement with possible duplicate incidents removed, and the land cover model with 2001 land cover. Random seed 20261230.'},
        {'label': 'Inputs', 'value': 'BFRO located reports 1970 to 2021 with report text (Renner file); NAWAC public list read 2026-12-30 with report text; county table of the county model; IPUMS NHGIS land cover summaries for 2001 and 2021 (source table not included).'}]
json.dump({'rows': rows, 'meta': meta}, open('review_tests.json', 'w'), indent=1); print('\nrows saved', len(rows))

