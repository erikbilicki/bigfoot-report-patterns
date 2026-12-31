# Test long-term drift, seasonal movement by region, place persistence, and BFRO–NAWAC agreement
# status: succeeded | started: 2026-12-31T00:41:19.443Z

import json, re, os, numpy as np, pandas as pd, scipy.stats as st
rng = np.random.default_rng(11)
b = pd.read_csv('/home/claude/build/bfro_sightings.csv')
b = b[(b.year >= 1970) & (b.year <= 2021)].copy()
print(len(b), b.season.value_counts().to_dict()); print(b.county.head(3).tolist())
out = []
# A. long-term drift of where reports come from
b['dec'] = (b.year // 10 * 10).astype(int)
g = b.groupby('dec').agg(n=('lat','size'), lat=('lat','mean'), lon=('lon','mean'), west=('lon', lambda x: 100*(x < -104).mean()), east=('lon', lambda x: 100*(x > -90).mean())).round(2)
print(g)
r_lon = st.spearmanr(b.year, b.lon); r_lat = st.spearmanr(b.year, b.lat)
print('year vs lon rho %.3f p %.2g | year vs lat rho %.3f p %.2g' % (r_lon[0], r_lon[1], r_lat[0], r_lat[1]))
# within-state drift (removes the spread of reporting between states)
bs = b.copy(); bs['latc'] = bs.lat - bs.groupby('state').lat.transform('mean'); bs['lonc'] = bs.lon - bs.groupby('state').lon.transform('mean')
print('within-state: year vs lat rho %.3f p %.2g | lon rho %.3f p %.2g' % (*st.spearmanr(bs.year, bs.latc), *st.spearmanr(bs.year, bs.lonc)))
# B. seasonal north-south movement by region
REG = {'Pacific':['Washington','Oregon','California'], 'Rockies':['Idaho','Montana','Wyoming','Colorado','Utah'], 'Upper Midwest':['Minnesota','Wisconsin','Michigan'],
       'Ohio Valley':['Ohio','Pennsylvania','West Virginia','Kentucky','Indiana','Illinois'], 'South Central':['Texas','Oklahoma','Arkansas','Louisiana'],
       'Southeast':['Florida','Georgia','Alabama','Tennessee','North Carolina','South Carolina','Mississippi','Virginia']}
for name, sts in REG.items():
    d = b[b.state.isin(sts) & b.season.isin(['Summer','Winter'])]
    # centre on state so that a state's seasonal mix does not pose as movement
    y = (d.lat - d.groupby('state').lat.transform('mean')).values; s = (d.season == 'Summer').values
    obs = y[s].mean() - y[~s].mean()
    null = np.array([ (lambda p: y[p].mean() - y[~p].mean())(rng.permutation(s)) for _ in range(5000)])
    p = (np.abs(null) >= abs(obs)).mean()
    print('%-14s summer n %4d winter n %4d  summer minus winter %.1f miles north  p %.3f' % (name, s.sum(), (~s).sum(), obs*69, p))
    out.append(dict(test='Seasonal north-south shift', group=name, value=round(obs*69,1), n=int(len(d)), p=float(p)))
# C. persistence of places across decades against a shuffled-year null
b['cell'] = (np.floor(b.lat/0.25)).astype(int).astype(str) + '_' + (np.floor(b.lon/0.25)).astype(int).astype(str)
def persist(dec):
    t = pd.DataFrame({'cell': b.cell.values, 'dec': dec}); c = t.groupby('cell').agg(n=('dec','size'), k=('dec','nunique')); c = c[c.n >= 5]
    return len(c), (c.k >= 4).sum(), c.k.mean()
o = persist(b.dec.values)
nulls = []
for _ in range(1000):
    d2 = b.groupby('state').dec.transform(lambda x: rng.permutation(x.values)).values
    nulls.append(persist(d2)[1:])
nulls = np.array(nulls)
print('cells with 5+ reports: %d; with reports in 4+ decades: %d (shuffled mean %.1f, range %d-%d); mean decades %.2f vs %.2f; p(low) %.3f' % (o[0], o[1], nulls[:,0].mean(), nulls[:,0].min(), nulls[:,0].max(), o[2], nulls[:,1].mean(), (nulls[:,0] <= o[1]).mean()))
# D. do two independent collections agree on where and when? (TX, OK, AR, LA)
norm = lambda s: re.sub(r'[^a-z]', '', str(s).lower().replace('parish','').replace('county',''))
nw = pd.DataFrame(json.load(open('/home/claude/results/nawac_history.json'))['rows'])
S4 = ['Texas','Oklahoma','Arkansas','Louisiana']; FI = {'Texas':'48','Oklahoma':'40','Arkansas':'05','Louisiana':'22'}
gj = json.load(open('/home/claude/nawac/counties.geojson'))
allc = [(s, norm(f['properties']['name'])) for f in gj['features'] for s in S4 if f['id'][:2] == FI[s]]
bc = b[b.state.isin(S4)].assign(k=lambda d: d.county.map(norm)).groupby(['state','k']).size()
nc = nw[nw.state.isin(S4)].assign(k=lambda d: d.place.str.split(',').str[0].map(norm)).groupby(['state','k']).size()
t = pd.DataFrame(index=pd.MultiIndex.from_tuples(allc)); t['bfro'] = bc.reindex(t.index).fillna(0).values; t['nawac'] = nc.reindex(t.index).fillna(0).values
print('counties', len(t), 'BFRO matched', int(t.bfro.sum()), 'of', int(b.state.isin(S4).sum()), '| NAWAC matched', int(t.nawac.sum()), 'of', int(nw.state.isin(S4).sum()))
print('county counts: Spearman rho %.3f p %.2g' % st.spearmanr(t.bfro, t.nawac))
for s in S4:
    q = t.xs(s, level=0); print('  %-9s counties %3d rho %.3f p %.2g' % (s, len(q), *st.spearmanr(q.bfro, q.nawac)))
both = t[(t.bfro >= 5) & (t.nawac >= 5)].sort_values('nawac', ascending=False); print(both.head(12))
print('counties with any BFRO %d, any NAWAC %d, both %d' % ((t.bfro>0).sum(), (t.nawac>0).sum(), ((t.bfro>0)&(t.nawac>0)).sum()))
yb = b[b.state.isin(S4)].groupby('year').size().reindex(range(1970, 2021)).fillna(0)
yn = nw[nw.state.isin(S4) & nw.event_date.str.len().eq(4)].assign(y=lambda d: d.event_date.astype(int)).groupby('y').size().reindex(range(1970, 2021)).fillna(0)
print('yearly counts 1970-2020: rho %.3f p %.2g; year-to-year changes rho %.3f p %.2g' % (*st.spearmanr(yb, yn), *st.spearmanr(yb.diff().dropna(), yn.diff().dropna())))
print('peak years BFRO', yb.sort_values(ascending=False).head(4).to_dict(), 'NAWAC', yn.sort_values(ascending=False).head(4).to_dict())

