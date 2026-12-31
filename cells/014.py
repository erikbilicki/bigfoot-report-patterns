# Write the movement, persistence and cross-source tests as a table for the dashboard
# status: succeeded | started: 2026-12-31T00:48:22.911Z

import os, subprocess, sys
wd_ = os.environ.get('CS_WORKDIR', '.'); os.makedirs(os.path.join(wd_, '.cache'), exist_ok=True)
sp = os.path.join(wd_, '.cache', 'pattern_tests.py')
open(sp, 'w').write(r'''
import json, re, sys, numpy as np, pandas as pd, scipy.stats as st
rng = np.random.default_rng(11)
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021)].copy()
rows = []
def add(group, label, value, expected, n, p, reading, k):
    rows.append(dict(id='%s-%02d' % (re.sub(r'[^a-z]+', '-', group.lower())[:14], k), group=group, label=label,
                     value=None if value is None else round(float(value), 3), expected=None if expected is None else round(float(expected), 3),
                     n=int(n), p=None if p is None else float(p), reading=reading))
b['dec'] = (b.year // 10 * 10).astype(int)
g = b.groupby('dec').agg(n=('lat', 'size'), west=('lon', lambda x: 100 * (x < -104).mean()))
bs = b.copy(); bs['latc'] = bs.lat - bs.groupby('state').lat.transform('mean'); bs['lonc'] = bs.lon - bs.groupby('state').lon.transform('mean')
r1 = st.spearmanr(bs.year, bs.latc); r2 = st.spearmanr(bs.year, bs.lonc); r3 = st.spearmanr(b.year, b.lon)
REG = {'Pacific': ['Washington', 'Oregon', 'California'], 'Rockies': ['Idaho', 'Montana', 'Wyoming', 'Colorado', 'Utah'], 'Upper Midwest': ['Minnesota', 'Wisconsin', 'Michigan'],
       'Ohio Valley': ['Ohio', 'Pennsylvania', 'West Virginia', 'Kentucky', 'Indiana', 'Illinois'], 'South Central': ['Texas', 'Oklahoma', 'Arkansas', 'Louisiana'],
       'Southeast': ['Florida', 'Georgia', 'Alabama', 'Tennessee', 'North Carolina', 'South Carolina', 'Mississippi', 'Virginia']}
for k, (name, sts) in enumerate(REG.items(), 1):
    d = b[b.state.isin(sts) & b.season.isin(['Summer', 'Winter'])]
    y = (d.lat - d.groupby('state').lat.transform('mean')).values; s = (d.season == 'Summer').values
    obs = y[s].mean() - y[~s].mean()
    null = np.array([(lambda q: y[q].mean() - y[~q].mean())(rng.permutation(s)) for _ in range(5000)])
    add('Seasonal north-south movement', name, obs * 69, 0, len(d), (np.abs(null) >= abs(obs)).mean(),
        'Miles that summer reports sit north of winter ones, within states; p from 5,000 shuffles of the season labels', k)
add('Drift over 50 years', 'North-south, within states', r1[0], 0, len(b), r1[1], 'Rank correlation of report year with latitude, each state centred on its own mean', 1)
add('Drift over 50 years', 'East-west, within states', r2[0], 0, len(b), r2[1], 'Rank correlation of report year with longitude, each state centred on its own mean', 2)
add('Drift over 50 years', 'East-west, whole country', r3[0], 0, len(b), r3[1], 'Rank correlation of report year with longitude; reflects which states file reports, since nothing moves within states', 3)
for k, (dec, r) in enumerate(g.iterrows(), 4):
    add('Drift over 50 years', 'Western share, %ds' % dec, r.west, None, r.n, None, 'Percent of the decade\'s reports west of longitude 104 W', k)
b['cell'] = np.floor(b.lat / 0.25).astype(int).astype(str) + '_' + np.floor(b.lon / 0.25).astype(int).astype(str)
def persist(dec):
    t = pd.DataFrame({'cell': b.cell.values, 'dec': dec}); c = t.groupby('cell').agg(n=('dec', 'size'), k=('dec', 'nunique')); c = c[c.n >= 5]
    return len(c), (c.k >= 4).sum(), c.k.mean()
o = persist(b.dec.values)
nulls = np.array([persist(b.groupby('state').dec.transform(lambda x: rng.permutation(x.values)).values)[1:] for _ in range(1000)])
add('Place persistence', 'Cells with reports in 4+ decades', o[1], nulls[:, 0].mean(), o[0], (nulls[:, 0] <= o[1]).mean(),
    'Quarter-degree cells with 5+ reports; expected is the mean when decades are shuffled within each state 1,000 times; fewer than expected means bursts', 1)
add('Place persistence', 'Mean decades spanned per cell', o[2], nulls[:, 1].mean(), o[0], (nulls[:, 1] <= o[2]).mean(), 'Same cells and shuffles', 2)
norm = lambda s: re.sub(r'[^a-z]', '', str(s).lower().replace('parish', '').replace('county', ''))
nw = pd.DataFrame(json.load(open('/home/claude/results/nawac_history.json'))['rows'])
S4 = ['Texas', 'Oklahoma', 'Arkansas', 'Louisiana']; FI = {'Texas': '48', 'Oklahoma': '40', 'Arkansas': '05', 'Louisiana': '22'}
gj = json.load(open('/home/claude/nawac/counties.geojson'))
allc = [(s, norm(f['properties']['name'])) for f in gj['features'] for s in S4 if f['id'][:2] == FI[s]]
bc = b[b.state.isin(S4)].assign(k=lambda d: d.county.map(norm)).groupby(['state', 'k']).size()
nc = nw[nw.state.isin(S4)].assign(k=lambda d: d.place.str.split(',').str[0].map(norm)).groupby(['state', 'k']).size()
t = pd.DataFrame(index=pd.MultiIndex.from_tuples(allc)); t['bfro'] = bc.reindex(t.index).fillna(0).values; t['nawac'] = nc.reindex(t.index).fillna(0).values
note = 'Rank correlation of BFRO and NAWAC report counts by county; not adjusted for population or forest, and the two groups share witnesses and history'
r = st.spearmanr(t.bfro, t.nawac); add('BFRO and NAWAC agreement', 'Counties, four states', r[0], 0, len(t), r[1], note, 1)
for k, s in enumerate(S4, 2):
    q = t.xs(s, level=0); r = st.spearmanr(q.bfro, q.nawac); add('BFRO and NAWAC agreement', 'Counties, ' + s, r[0], 0, len(q), r[1], 'Same test within the state; n is counties', k)
yb = b[b.state.isin(S4)].groupby('year').size().reindex(range(1970, 2021)).fillna(0)
yn = nw[nw.state.isin(S4) & nw.event_date.str.len().eq(4)].assign(y=lambda d: d.event_date.astype(int)).groupby('y').size().reindex(range(1970, 2021)).fillna(0)
r = st.spearmanr(yb, yn); add('BFRO and NAWAC agreement', 'Yearly counts, 1970 to 2020', r[0], 0, 51, r[1], 'Rank correlation of the two yearly series in the four states; n is years', 6)
r = st.spearmanr(yb.diff().dropna(), yn.diff().dropna()); add('BFRO and NAWAC agreement', 'Year-to-year changes', r[0], 0, 50, r[1], 'Same, on changes from one year to the next, which removes the shared long trend', 7)
both = t[(t.bfro >= 5) & (t.nawac >= 5)].sort_values('nawac', ascending=False)
for k, ((s, c), q) in enumerate(both.head(6).iterrows(), 8):
    add('BFRO and NAWAC agreement', 'Shared county: %s, %s' % (c.title(), s), q.nawac, q.bfro, int(q.nawac + q.bfro), None, 'Value is NAWAC reports, expected column holds BFRO reports, n is both', k)
meta = [{'label': 'pattern_tests.py', 'value': open(__file__).read()},
        {'label': 'Inputs', 'value': 'BFRO geocoded reports 1970 to 2021 (%d); NAWAC public database rows dated 2020 or earlier (%d); us-atlas county list' % (len(b), len(nw))}]
json.dump({'rows': rows, 'meta': meta}, open(sys.argv[1], 'w'), allow_nan=False)
for r in rows: print(r['group'], '|', r['label'], r['value'], r['expected'], r['n'], r['p'])
''')
r = subprocess.run([sys.executable, sp, 'pattern_tests.json'], capture_output=True, text=True); print(r.stdout, r.stderr[-1500:])

