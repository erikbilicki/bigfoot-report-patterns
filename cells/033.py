# Test whether BFRO and NAWAC agree across different eras, and whether state report rates follow black bear density
# status: succeeded | started: 2026-12-31T03:07:00.832Z

import os, json, subprocess, sys, textwrap
cache = os.path.join(os.environ.get('CS_WORKDIR', '/home/claude'), '.cache')
script = textwrap.dedent(r'''
# followup_tests.py: (1) does BFRO-NAWAC county agreement survive across eras; (2) do state report rates follow black bear density
import json, sys, numpy as np, pandas as pd, scipy.stats as st
from matplotlib.path import Path
cache, out_path = sys.argv[1:3]
rows = []
def add(group, label, value, expected, n, p, reading):
    rows.append(dict(id='fol-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=None if expected is None else round(float(expected), 3),
                     n=int(n), p=None if p is None else float(p), reading=reading))
# ---------- counties of the four states
FOUR = {'48': 'Texas', '40': 'Oklahoma', '05': 'Arkansas', '22': 'Louisiana'}
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    if f['id'][:2] not in FOUR: continue
    g = f['geometry']; rings = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    for r in rings:
        a = np.asarray(r[0]); polys.append((f['id'], Path(a), a.min(0), a.max(0)))
def county_of(lon, lat):
    out = []
    for x, y in zip(lon, lat):
        hit = None
        for fid, path, lo, hi in polys:
            if lo[0] <= x <= hi[0] and lo[1] <= y <= hi[1] and path.contains_point((x, y)): hit = fid; break
        out.append(hit)
    return out
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021) & b.state.isin(FOUR.values())].copy()
b['fips'] = county_of(b.lon.values, b.lat.values); b = b.dropna(subset=['fips'])
nw = pd.DataFrame(json.load(open('/home/claude/results/nawac_history.json'))['rows']); nw = nw[nw.state.isin(FOUR.values())].copy()
nw['year'] = pd.to_numeric(nw.event_date.astype(str).str[:4], errors='coerce'); nw = nw.dropna(subset=['year']); nw['fips'] = county_of(nw.lon.values, nw.lat.values); nw = nw.dropna(subset=['fips'])
t = pd.read_csv(cache + '/county_model_table.csv', dtype={'fips': str}); t = t[t.fips.str[:2].isin(FOUR)].set_index('fips')
print('four states: counties', len(t), '| BFRO reports placed', len(b), '| NAWAC reports placed', len(nw))
def partial(x, y, Z):
    R = lambda v: st.rankdata(v); Zr = np.c_[np.ones(len(x)), *[R(z) for z in Z]]
    rx = R(x) - Zr @ np.linalg.lstsq(Zr, R(x), rcond=None)[0]; ry = R(y) - Zr @ np.linalg.lstsq(Zr, R(y), rcond=None)[0]
    r = np.corrcoef(rx, ry)[0, 1]; df = len(x) - 2 - len(Z); tt = r * np.sqrt(df / (1 - r * r)); return r, 2 * st.t.sf(abs(tt), df)
def agree(label, bm, nm, note):
    x = b[bm].fips.value_counts().reindex(t.index).fillna(0).values; y = nw[nm].fips.value_counts().reindex(t.index).fillna(0).values
    r, p = st.spearmanr(x, y); rp, pp = partial(x, y, [np.log(t.population_2020.values), np.log(t.exp1.values)])
    add('Agreement across eras: BFRO and NAWAC county counts', label, r, 0.0, len(t), p, note + '; BFRO reports %d, NAWAC reports %d; after removing population and the model expectation %.2f (p %.2g)' % (x.sum(), y.sum(), rp, pp))
    print('  %-52s rho %.3f (p %.2g) | adjusted %.3f (p %.2g) | BFRO %d, NAWAC %d' % (label, r, p, rp, pp, x.sum(), y.sum()))
A = pd.Series(True, index=b.index); N = pd.Series(True, index=nw.index)
agree('All years, 1970 to 2020', A, N, 'Rank correlation across counties in Texas, Oklahoma, Arkansas and Louisiana')
agree('Peak years 2003 to 2005 removed', ~b.year.between(2003, 2005), ~nw.year.between(2003, 2005), 'Both collections with their shared peak years left out')
agree('Both before 2000', b.year < 2000, nw.year < 2000, 'Same era, early')
agree('Both 2006 and later', b.year >= 2006, nw.year >= 2006, 'Same era, late')
agree('BFRO before 2000 against NAWAC 2006 and later', b.year < 2000, nw.year >= 2006, 'Different eras: places active early in one collection against places active late in the other')
agree('BFRO 2006 and later against NAWAC before 2000', b.year >= 2006, nw.year < 2000, 'Different eras, the other way round')
# ---------- bears, by state
fx = pd.read_excel('/home/claude/base_data/foxon/Data.xlsx'); fx = fx[fx.Abbreviation.astype(str).str.startswith('US-')].copy(); fx['ab'] = fx.Abbreviation.str[3:]
ct = pd.read_csv(cache + '/county_model_table.csv', dtype={'fips': str}); s = ct.groupby('state_abbr').agg(obs=('bfro', 'sum'), exp=('exp1', 'sum')).reset_index()
s = s.merge(fx[['ab', 'Black_Bear_Population', 'Forest_Area_Square_km', 'Human_Population']], left_on='state_abbr', right_on='ab', how='left')
print('states', len(s), '| with a bear figure', s.Black_Bear_Population.notna().sum(), '| with bears above zero', (s.Black_Bear_Population > 0).sum())
s['ratio'] = s.obs / s.exp; k = s.dropna(subset=['Black_Bear_Population']).copy(); k['dens'] = k.Black_Bear_Population / k.Forest_Area_Square_km * 1000
r, p = st.spearmanr(k.ratio, k.Black_Bear_Population); add('Bears: state report rate against black bears', 'Report ratio against bear numbers', r, 0.0, len(k), p, 'Rank correlation across states of observed over expected reports (county model without state terms) with the 2006 black bear population in Foxon (2024)')
print('  ratio vs bear numbers: rho %.3f p %.3g n %d' % (r, p, len(k)))
r, p = st.spearmanr(k.ratio, k.dens); add('Bears: state report rate against black bears', 'Report ratio against bears per 1,000 sq km of forest', r, 0.0, len(k), p, 'Same, with bears divided by forest area')
print('  ratio vs bears per 1,000 sq km forest: rho %.3f p %.3g n %d' % (r, p, len(k)))
kb = k[k.Black_Bear_Population > 0]; r, p = st.spearmanr(kb.ratio, kb.dens); add('Bears: state report rate against black bears', 'Same, states with bears only', r, 0.0, len(kb), p, 'States with a bear population above zero')
print('  states with bears only: rho %.3f p %.3g n %d' % (r, p, len(kb)))
has = k.Black_Bear_Population > 0; u = st.mannwhitneyu(k.ratio[has], k.ratio[~has])
add('Bears: state report rate against black bears', 'Median ratio, states with bears', k.ratio[has].median(), k.ratio[~has].median(), int(has.sum()), u.pvalue, 'Expected column is the median ratio in the %d states listed with no bears; Mann-Whitney test' % (~has).sum())
print('  median ratio with bears %.2f (n %d) vs without %.2f (n %d), p %.3g' % (k.ratio[has].median(), has.sum(), k.ratio[~has].median(), (~has).sum(), u.pvalue))
for ab in ['WA', 'OH', 'IL', 'FL', 'MN', 'WI', 'MI', 'ME']:
    q = k[k.state_abbr == ab]
    if len(q): print('   %s ratio %.2f, bears %d, per 1,000 sq km forest %.0f' % (ab, q.ratio.iloc[0], q.Black_Bear_Population.iloc[0], q.dens.iloc[0]))
print('NAWAC rows saved from the public page:', sum(1 for _ in open('/home/claude/nawac/rows.txt')))
json.dump({'rows': rows, 'meta': [{'label': 'followup_tests.py', 'value': open(sys.argv[0]).read()}]}, open(out_path, 'w'), indent=1)
''')
sp = os.path.join(cache, 'followup_tests.py'); open(sp, 'w').write(script)
r = subprocess.run([sys.executable, sp, cache, 'followup_tests.json'], capture_output=True, text=True)
print(r.stdout[-4000:]); print(r.stderr[-2000:])

