# Test whether report locations sit closer to rivers or to lakes than random same-state points
# status: succeeded | started: 2026-12-31T02:59:50.054Z

import os, json, subprocess, sys, textwrap
cache = os.path.join(os.environ.get('CS_WORKDIR', '/home/claude'), '.cache'); os.makedirs(cache, exist_ok=True)
script = textwrap.dedent(r'''
# water_tests.py: are reports nearer to mapped rivers or to mapped lakes than random points in the same state?
import json, re, sys, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from matplotlib.path import Path
import statsmodels.api as sm
rng = np.random.default_rng(31)
T = '/home/claude/terrain_data/'; out_path = sys.argv[1]
FIPS = {'Alabama':'01','Arizona':'04','Arkansas':'05','California':'06','Colorado':'08','Connecticut':'09','Delaware':'10','Florida':'12','Georgia':'13','Idaho':'16','Illinois':'17','Indiana':'18','Iowa':'19','Kansas':'20','Kentucky':'21','Louisiana':'22','Maine':'23','Maryland':'24','Massachusetts':'25','Michigan':'26','Minnesota':'27','Mississippi':'28','Missouri':'29','Montana':'30','Nebraska':'31','Nevada':'32','New Hampshire':'33','New Jersey':'34','New Mexico':'35','New York':'36','North Carolina':'37','North Dakota':'38','Ohio':'39','Oklahoma':'40','Oregon':'41','Pennsylvania':'42','Rhode Island':'44','South Carolina':'45','South Dakota':'46','Tennessee':'47','Texas':'48','Utah':'49','Vermont':'50','Virginia':'51','Washington':'53','West Virginia':'54','Wisconsin':'55','Wyoming':'56'}
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021) & b.state.isin(FIPS)].copy()
b = b[(b.lat.between(24, 50)) & (b.lon.between(-125, -66))]
nw = pd.DataFrame(json.load(open('/home/claude/results/nawac_history.json'))['rows']); nw = nw[(nw.precision == 'exact') & nw.state.isin(FIPS)]
gj = json.load(open('/home/claude/nawac/counties.geojson')); bystate = {}
for f in gj['features']:
    polys = [f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']
    for p in polys:
        r = np.asarray(p[0]); a = 0.5 * abs(np.dot(r[:-1, 0], r[1:, 1]) - np.dot(r[1:, 0], r[:-1, 1]))
        bystate.setdefault(f['id'][:2], []).append((r, a))
def sample(fips, k):
    rings = bystate[fips]; w = np.array([a for _, a in rings]); w = w / w.sum(); out = []
    while len(out) < k:
        r = rings[rng.choice(len(rings), p=w)][0]; lo, hi = r.min(0), r.max(0)
        pts = rng.uniform(lo, hi, size=(8, 2)); ok = Path(r).contains_points(pts)
        if ok.any(): out.append(pts[ok][0])
    return np.array(out)
def controls(df, per=5):
    parts = []
    for s, n in df.state.value_counts().items():
        p = sample(FIPS[s], per * n); parts.append(pd.DataFrame({'state': s, 'lon': p[:, 0], 'lat': p[:, 1]}))
    return pd.concat(parts, ignore_index=True)
def xyz(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat); return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
def pts_of(paths, step=0.02):
    pts = []; nfeat = 0
    for path in paths:
        for f in json.load(open(path))['features']:
            g = f['geometry']
            if g is None: continue
            t = g['type']; c = g['coordinates']
            segs = [c] if t == 'LineString' else c if t in ('MultiLineString', 'Polygon') else [r for p in c for r in p] if t == 'MultiPolygon' else []
            used = False
            for s in segs:
                s = np.asarray(s, float)[:, :2]
                if len(s) < 2 or s[:, 0].max() < -128 or s[:, 0].min() > -62 or s[:, 1].max() < 22 or s[:, 1].min() > 53: continue
                used = True
                d = np.hypot(*np.diff(s, axis=0).T); n = np.maximum(1, np.ceil(d / step)).astype(int)
                for (a, e, k) in zip(s[:-1], s[1:], n): pts.append(a + (e - a) * np.linspace(0, 1, k, endpoint=False)[:, None])
                pts.append(s[-1:])
            nfeat += used
    p = np.vstack(pts); p = p[(p[:, 0] > -128) & (p[:, 0] < -62) & (p[:, 1] > 22) & (p[:, 1] < 53)]
    return cKDTree(xyz(p[:, 0], p[:, 1])), nfeat
G = T + 'ne/geojson/'
rivers, nriv = pts_of([G + 'ne_10m_rivers_lake_centerlines.geojson', G + 'ne_10m_rivers_north_america.geojson'])
lakes, nlak = pts_of([G + 'ne_10m_lakes.geojson', G + 'ne_10m_lakes_north_america.geojson'])
roads, _ = pts_of([G + 'ne_10m_roads.geojson'])
pp = json.load(open(G + 'ne_10m_populated_places_simple.geojson'))['features']
cp = np.array([f['geometry']['coordinates'][:2] for f in pp if (f['properties'].get('pop_max') or 0) >= 50000]); cities = cKDTree(xyz(cp[:, 0], cp[:, 1]))
print('mapped features in range: rivers', nriv, 'lakes', nlak)
miles = lambda chord: 3958.8 * 2 * np.arcsin(np.clip(chord / 2, 0, 1))
def feats(df):
    q = xyz(df.lon.values, df.lat.values); d = df.copy()
    d['river'] = miles(rivers.query(q)[0]); d['lake'] = miles(lakes.query(q)[0]); d['road'] = miles(roads.query(q)[0]); d['city'] = miles(cities.query(q)[0])
    return d
rows = []
def add(group, label, value, expected, n, p, reading):
    rows.append(dict(id='wat-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3),
                     expected=None if expected is None else round(float(expected), 3), n=int(n), p=None if p is None else float(p), reading=reading))
def run(cases, tag):
    ca = feats(cases[['state', 'lon', 'lat']]); co = feats(controls(cases)); ca['y'] = 1; co['y'] = 0; d = pd.concat([ca, co], ignore_index=True)
    names = [('river', 'Miles to a mapped river'), ('lake', 'Miles to a mapped lake shore')]
    for v, lab in names:
        add('Water type: %s against random points' % tag, lab, ca[v].median(), co[v].median(), len(ca), None,
            'Median for reports; expected column is the median for five random points per report in the same state')
    add('Water type: %s against random points' % tag, 'Nearest mapped water is a lake, %', 100 * (ca.lake < ca.river).mean(), 100 * (co.lake < co.river).mean(), len(ca), None,
        'Share of reports whose nearest mapped water is a lake rather than a river; expected column is the same share for random points')
    X = pd.DataFrame({v: (np.log1p(d[v]) - np.log1p(d[v]).mean()) / np.log1p(d[v]).std() for v in ['river', 'lake', 'road', 'city']})
    S = pd.get_dummies(d.state, drop_first=True).astype(float); X = sm.add_constant(pd.concat([X, S], axis=1))
    m = sm.Logit(d.y, X).fit(disp=0, maxiter=200); ci = m.conf_int()
    for v, lab in names:
        add('Water type: %s, adjusted odds' % tag, lab, np.exp(m.params[v]), 1.0, len(ca), m.pvalues[v],
            'Odds of a report per one standard deviation more distance (log scale), with the other water type, roads, cities and state held fixed; 95%% interval %.2f to %.2f' % (np.exp(ci.loc[v, 0]), np.exp(ci.loc[v, 1])))
    print(tag, len(ca), 'reports;', len(co), 'controls')
    for v, lab in names: print('  %-30s report median %.1f mi, random %.1f mi, odds per SD %.2f (%.2f to %.2f), p %.2g' % (lab, ca[v].median(), co[v].median(), np.exp(m.params[v]), np.exp(ci.loc[v, 0]), np.exp(ci.loc[v, 1]), m.pvalues[v]))
    print('  nearest water is a lake: reports %.1f%%, random %.1f%%' % (100 * (ca.lake < ca.river).mean(), 100 * (co.lake < co.river).mean()))
    return ca, co
ca, co = run(b, 'BFRO')
run(b[b.cls == 'A'], 'BFRO clear sightings')
run(nw.rename(columns={'lng': 'lon'}) if 'lng' in nw else nw, 'NAWAC')
mn = ca[ca.state == 'Minnesota']; mc = co[co.state == 'Minnesota']
for v, lab in [('river', 'Miles to a mapped river'), ('lake', 'Miles to a mapped lake shore')]:
    add('Water type: Minnesota', lab, mn[v].median(), mc[v].median(), len(mn), None, 'Median for Minnesota BFRO reports; expected column is the median for random Minnesota points; too few reports for a model')
    print('Minnesota  %-30s report median %.1f mi, random %.1f mi (n %d)' % (lab, mn[v].median(), mc[v].median(), len(mn)))
meta = [{'label': 'Layers', 'value': 'Natural Earth 1:10m river centerlines (%d features in range) and lake outlines (%d features in range), world and North America supplements combined; major features only, no wetlands, bogs, ponds or small streams' % (nriv, nlak)},
        {'label': 'water_tests.py', 'value': open(sys.argv[0]).read()}]
json.dump({'rows': rows, 'meta': meta}, open(out_path, 'w'), indent=1)
''')
sp = os.path.join(cache, 'water_tests.py'); open(sp, 'w').write(script)
r = subprocess.run([sys.executable, sp, 'water_tests.json'], capture_output=True, text=True)
print(r.stdout[-3500:]); print(r.stderr[-1500:])

